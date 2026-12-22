#!/usr/bin/env node
// HEY JINI direct relay bridge — Strider-side client.
// Raw MQTT 3.1.1 over TLS (Node tls module only, zero npm dependencies).
// Broker: broker.emqx.io:8883 (public relay; payloads are end-to-end
// AES-256-GCM encrypted with a key derived via ECDH P-256 + pairing code).
//
// Pairing note (live-verified 2026-12-22): broker.emqx.io public does NOT
// store/deliver retained messages, so the app re-publishes app-hello every
// few seconds while the code is shown; `pair` subscribes and waits for it.
//
// Commands:
//   node strider-relay.mjs pair <CODE>
//   node strider-relay.mjs call <path> '<json-body-string>'   (body "-" = read stdin)
//   node strider-relay.mjs chats
//   node strider-relay.mjs ping
//
// State: .relay-state.json next to this file (key + code). Never commit it.

import tls from 'node:tls';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const BROKER_HOST = process.env.RELAY_BROKER_HOST || 'broker.emqx.io';
const BROKER_PORT = Number(process.env.RELAY_BROKER_PORT || 8883);
const STATE_PATH = path.join(path.dirname(fileURLToPath(import.meta.url)), '.relay-state.json');
const ALLOWED_PATHS = new Set(['/jarvis', '/android', '/terminal', '/browser', '/notes', '/api/health']);
const CHUNK_THRESHOLD = 180 * 1024; // wire JSON larger than this is chunked
const CHUNK_DATA_SIZE = 120 * 1024; // chars of wire JSON per chunk publish
const CALL_TIMEOUT_MS = Number(process.env.RELAY_TIMEOUT_MS || 60_000);
const PAIR_TIMEOUT_MS = Number(process.env.RELAY_PAIR_TIMEOUT_MS || 60_000);

// ---------------------------------------------------------------- helpers

const sha256 = (data) => crypto.createHash('sha256').update(data).digest();
const sha256hex = (data) => crypto.createHash('sha256').update(data).digest('hex');

function rendezvousTopic(code) {
  return 'hey-jini/v1/pair/' + sha256hex('hey-jini-pair-v1:' + code);
}

function channelTopics(keyBytes) {
  const req = 'hey-jini/v1/' + sha256hex(Buffer.concat([keyBytes, Buffer.from('req', 'utf8')])).slice(0, 32);
  const resp = 'hey-jini/v1/' + sha256hex(Buffer.concat([keyBytes, Buffer.from('resp', 'utf8')])).slice(0, 32);
  return { req, resp };
}

function encryptWire(keyBytes, plaintextObj) {
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', keyBytes, iv);
  const ct = Buffer.concat([cipher.update(JSON.stringify(plaintextObj), 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag(); // 16 bytes
  return JSON.stringify({ iv: iv.toString('base64'), ct: Buffer.concat([ct, tag]).toString('base64') });
}

function decryptWire(keyBytes, wireStr) {
  const { iv, ct } = JSON.parse(wireStr);
  const ctBuf = Buffer.from(ct, 'base64');
  const tag = ctBuf.subarray(ctBuf.length - 16);
  const data = ctBuf.subarray(0, ctBuf.length - 16);
  const decipher = crypto.createDecipheriv('aes-256-gcm', keyBytes, Buffer.from(iv, 'base64'));
  decipher.setAuthTag(tag);
  return JSON.parse(Buffer.concat([decipher.update(data), decipher.final()]).toString('utf8'));
}

// Reassembles chunked wire JSON. feed() returns the full wire string when
// complete, or null while waiting for more chunks.
class ChunkReassembler {
  constructor() { this.pending = new Map(); } // chunkId -> {n, parts:Map, timer}
  feed(payloadStr) {
    let obj;
    try { obj = JSON.parse(payloadStr); } catch { return null; }
    if (!obj || typeof obj.chunk !== 'string') return payloadStr; // unchunked wire
    let entry = this.pending.get(obj.chunk);
    if (!entry) {
      entry = { n: obj.n, parts: new Map() };
      entry.timer = setTimeout(() => this.pending.delete(obj.chunk), 120_000);
      entry.timer.unref?.();
      this.pending.set(obj.chunk, entry);
    }
    entry.parts.set(obj.i, obj.data);
    if (entry.parts.size < entry.n) return null;
    clearTimeout(entry.timer);
    this.pending.delete(obj.chunk);
    let wire = '';
    for (let i = 0; i < entry.n; i++) {
      if (!entry.parts.has(i)) return null;
      wire += entry.parts.get(i);
    }
    return wire;
  }
}

async function sendWire(mqtt, topic, wireStr) {
  if (wireStr.length <= CHUNK_THRESHOLD) {
    await mqtt.publish(topic, wireStr);
    return;
  }
  const id = crypto.randomBytes(8).toString('hex');
  const n = Math.ceil(wireStr.length / CHUNK_DATA_SIZE);
  for (let i = 0; i < n; i++) {
    const data = wireStr.slice(i * CHUNK_DATA_SIZE, (i + 1) * CHUNK_DATA_SIZE);
    await mqtt.publish(topic, JSON.stringify({ chunk: id, i, n, data }));
  }
}

// ------------------------------------------------------- raw MQTT 3.1.1

function encodeRemainingLength(len) {
  const bytes = [];
  do {
    let b = len % 128;
    len = Math.floor(len / 128);
    if (len > 0) b |= 0x80;
    bytes.push(b);
  } while (len > 0);
  return Buffer.from(bytes);
}

function encodeString(str) {
  const buf = Buffer.from(str, 'utf8');
  const len = Buffer.alloc(2);
  len.writeUInt16BE(buf.length, 0);
  return Buffer.concat([len, buf]);
}

function mqttPacket(firstByte, payload) {
  return Buffer.concat([Buffer.from([firstByte]), encodeRemainingLength(payload.length), payload]);
}

class MqttClient {
  constructor() {
    this.socket = null;
    this.buffer = Buffer.alloc(0);
    this.nextPacketId = 1;
    this.pendingAcks = new Map(); // packetId -> {resolve, reject, timer}
    this.messageHandlers = [];
    this.keepAliveTimer = null;
    this.closed = false;
  }

  onMessage(fn) { this.messageHandlers.push(fn); }

  connect(clientId) {
    return new Promise((resolve, reject) => {
      const socket = tls.connect({ host: BROKER_HOST, port: BROKER_PORT, servername: BROKER_HOST });
      this.socket = socket;
      let settled = false;
      const fail = (err) => { if (!settled) { settled = true; reject(err); } };
      socket.setTimeout(20_000, () => { socket.destroy(); fail(new Error('TLS/connect timeout')); });
      socket.on('error', (err) => { fail(err); this.#failPending(err); });
      socket.on('close', () => {
        this.closed = true;
        clearInterval(this.keepAliveTimer);
        this.#failPending(new Error('MQTT connection closed'));
      });
      socket.on('data', (chunk) => this.#onData(chunk));
      socket.on('secureConnect', () => {
        // CONNECT: protocol "MQTT", level 4, clean session, keepalive 60s
        const variableHeader = Buffer.concat([
          encodeString('MQTT'),
          Buffer.from([4, 0x02, 0x00, 0x3c]),
        ]);
        socket.write(mqttPacket(0x10, Buffer.concat([variableHeader, encodeString(clientId)])));
      });
      this._connackResolve = (rc) => {
        if (settled) return;
        settled = true;
        socket.setTimeout(0);
        if (rc !== 0) { reject(new Error(`CONNACK refused, return code ${rc}`)); return; }
        this.keepAliveTimer = setInterval(() => {
          if (!this.closed) socket.write(Buffer.from([0xc0, 0x00])); // PINGREQ
        }, 30_000);
        this.keepAliveTimer.unref?.();
        resolve();
      };
    });
  }

  #failPending(err) {
    for (const [, p] of this.pendingAcks) { clearTimeout(p.timer); p.reject(err); }
    this.pendingAcks.clear();
  }

  #onData(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    for (;;) {
      if (this.buffer.length < 2) return;
      // decode remaining length varint
      let multiplier = 1, remaining = 0, pos = 1, complete = false;
      while (pos < this.buffer.length && pos <= 5) {
        const b = this.buffer[pos++];
        remaining += (b & 0x7f) * multiplier;
        multiplier *= 128;
        if ((b & 0x80) === 0) { complete = true; break; }
      }
      if (!complete) return;
      if (this.buffer.length < pos + remaining) return; // wait for full packet
      const firstByte = this.buffer[0];
      const payload = this.buffer.subarray(pos, pos + remaining);
      this.buffer = this.buffer.subarray(pos + remaining);
      this.#handlePacket(firstByte, payload);
    }
  }

  #handlePacket(firstByte, payload) {
    const type = firstByte >> 4;
    if (type === 2) { // CONNACK
      this._connackResolve?.(payload[1]);
    } else if (type === 3) { // PUBLISH
      const qos = (firstByte >> 1) & 0x03;
      const retain = (firstByte & 0x01) !== 0;
      const topicLen = payload.readUInt16BE(0);
      const topic = payload.subarray(2, 2 + topicLen).toString('utf8');
      let offset = 2 + topicLen;
      if (qos > 0) {
        const packetId = payload.readUInt16BE(offset);
        offset += 2;
        if (qos === 1) { // PUBACK
          const ack = Buffer.alloc(2);
          ack.writeUInt16BE(packetId, 0);
          this.socket.write(mqttPacket(0x40, ack));
        }
      }
      const body = payload.subarray(offset);
      for (const fn of this.messageHandlers) {
        try { fn(topic, body, retain); } catch (e) { console.error('message handler error:', e.message); }
      }
    } else if (type === 4 || type === 9) { // PUBACK / SUBACK
      const packetId = payload.readUInt16BE(0);
      const pending = this.pendingAcks.get(packetId);
      if (pending) {
        this.pendingAcks.delete(packetId);
        clearTimeout(pending.timer);
        pending.resolve(payload);
      }
    }
    // PINGRESP (13) and anything else: ignore
  }

  #awaitAck(packetId, label) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pendingAcks.delete(packetId);
        reject(new Error(`${label} ack timeout`));
      }, 20_000);
      this.pendingAcks.set(packetId, { resolve, reject, timer });
    });
  }

  async subscribe(topic) {
    const packetId = this.nextPacketId++ & 0xffff || 1;
    const idBuf = Buffer.alloc(2);
    idBuf.writeUInt16BE(packetId, 0);
    const payload = Buffer.concat([idBuf, encodeString(topic), Buffer.from([1])]); // QoS 1
    const ackPromise = this.#awaitAck(packetId, 'SUBSCRIBE');
    this.socket.write(mqttPacket(0x82, payload));
    const suback = await ackPromise;
    if (suback[2] === 0x80) throw new Error(`SUBSCRIBE rejected for ${topic}`);
  }

  async publish(topic, payload, { retain = false } = {}) {
    const packetId = this.nextPacketId++ & 0xffff || 1;
    const idBuf = Buffer.alloc(2);
    idBuf.writeUInt16BE(packetId, 0);
    const body = Buffer.isBuffer(payload) ? payload : Buffer.from(payload, 'utf8');
    const packetPayload = Buffer.concat([encodeString(topic), idBuf, body]);
    const firstByte = 0x30 | (1 << 1) | (retain ? 1 : 0); // PUBLISH QoS 1
    const ackPromise = this.#awaitAck(packetId, 'PUBLISH');
    this.socket.write(mqttPacket(firstByte, packetPayload));
    await ackPromise;
  }

  close() {
    try { if (!this.closed) this.socket.write(Buffer.from([0xe0, 0x00])); } catch { /* ignore */ }
    clearInterval(this.keepAliveTimer);
    this.socket?.end();
  }
}

function newClientId(role) {
  return `hey-jini-${role}-${crypto.randomBytes(6).toString('hex')}`;
}

// ------------------------------------------------------------------ state

function saveState(state) {
  fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2) + '\n', { mode: 0o600 });
  fs.chmodSync(STATE_PATH, 0o600);
}

function loadState() {
  if (!fs.existsSync(STATE_PATH)) {
    throw new Error(`not paired yet (no ${STATE_PATH}) — run: pair <CODE>`);
  }
  const state = JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));
  const keyBytes = Buffer.from(state.keyB64, 'base64');
  if (keyBytes.length !== 32) throw new Error('corrupt state: key is not 32 bytes');
  return { ...state, keyBytes };
}

// ----------------------------------------------------------------- pair

async function cmdPair(code) {
  if (!code || code.length < 4 || code.length > 64) {
    throw new Error('usage: pair <CODE>  (the 8-char code shown in the app Settings)');
  }
  const topic = rendezvousTopic(code);
  const mqtt = new MqttClient();

  const appHelloPromise = new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new Error('timed out waiting for app-hello — is the app open with this code shown?')),
      PAIR_TIMEOUT_MS,
    );
    mqtt.onMessage((msgTopic, payload) => {
      if (msgTopic !== topic) return;
      let obj;
      try { obj = JSON.parse(payload.toString('utf8')); } catch { return; }
      if (obj.t !== 'app-hello' || typeof obj.pub !== 'string') return; // ignore our own/other msgs
      clearTimeout(timer);
      resolve(obj);
    });
  });

  await mqtt.connect(newClientId('strider'));
  try {
    await mqtt.subscribe(topic);
    console.error('subscribed to rendezvous topic, waiting for app-hello…');
    const hello = await appHelloPromise;
    const appPub = Buffer.from(hello.pub, 'base64');
    if (appPub.length !== 65 || appPub[0] !== 0x04) {
      throw new Error(`bad app public key (len=${appPub.length}) — expected 65-byte uncompressed P-256 point`);
    }

    const ecdh = crypto.createECDH('prime256v1');
    ecdh.generateKeys();
    const pubB64 = ecdh.getPublicKey(null, 'uncompressed').toString('base64');
    const proof = crypto
      .createHmac('sha256', sha256('hey-jini-proof-v1:' + code))
      .update(pubB64, 'utf8') // msg = Strider's own pub base64 string
      .digest('hex');

    const shared = ecdh.computeSecret(appPub);
    const keyBytes = sha256(Buffer.concat([shared, Buffer.from(code, 'utf8')]));

    await mqtt.publish(topic, JSON.stringify({ t: 'strider-hello', pub: pubB64, proof }));
    saveState({ v: 1, code, keyB64: keyBytes.toString('base64'), pairedAt: new Date().toISOString() });
    console.log(JSON.stringify({ paired: true, broker: `${BROKER_HOST}:${BROKER_PORT}` }));
  } finally {
    mqtt.close();
  }
}

// ----------------------------------------------------------------- call

async function doCall(reqPath, bodyStr, { timeoutMs = CALL_TIMEOUT_MS, presenceWaitMs = 0 } = {}) {
  if (!ALLOWED_PATHS.has(reqPath)) {
    throw new Error(`path not allowed: ${reqPath} (allowed: ${[...ALLOWED_PATHS].join(' ')})`);
  }
  const { keyBytes } = loadState();
  const { req, resp } = channelTopics(keyBytes);
  const id = crypto.randomUUID();
  const mqtt = new MqttClient();
  const reassembler = new ChunkReassembler();
  let presenceTs = null;
  let presenceResolve;
  const presencePromise = new Promise((r) => { presenceResolve = r; });

  const responsePromise = new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new Error(`timed out after ${timeoutMs}ms waiting for response to ${reqPath} (app offline?)`)),
      timeoutMs,
    );
    mqtt.onMessage((msgTopic, payload) => {
      if (msgTopic !== resp) return;
      const wire = reassembler.feed(payload.toString('utf8'));
      if (wire === null) return;
      let obj;
      try { obj = decryptWire(keyBytes, wire); } catch { return; } // not ours / corrupt
      if (obj.t === 'presence') { presenceTs = obj.ts; presenceResolve(obj.ts); return; }
      if (obj.id === id) {
        clearTimeout(timer);
        resolve({ ...obj, presenceTs });
      }
    });
  });

  await mqtt.connect(newClientId('strider'));
  try {
    await mqtt.subscribe(resp);
    if (presenceWaitMs > 0) {
      // give the app a window to emit a presence beat before the health call
      await Promise.race([
        presencePromise,
        new Promise((r) => setTimeout(r, presenceWaitMs)),
      ]);
    }
    const wire = encryptWire(keyBytes, { id, path: reqPath, method: 'POST', body: bodyStr });
    await sendWire(mqtt, req, wire);
    return await responsePromise;
  } finally {
    mqtt.close();
  }
}

async function cmdCall(reqPath, bodyArg) {
  if (!reqPath || bodyArg === undefined) {
    throw new Error(`usage: call <path> '<json-body-string>'  (paths: ${[...ALLOWED_PATHS].join(' ')})`);
  }
  let bodyStr = bodyArg;
  if (bodyArg === '-') bodyStr = fs.readFileSync(0, 'utf8');
  const res = await doCall(reqPath, bodyStr);
  console.error(`status=${res.status}`);
  process.stdout.write(typeof res.body === 'string' ? res.body : JSON.stringify(res.body));
  process.stdout.write('\n');
  if (res.status >= 400) process.exitCode = 1;
}

async function cmdChats() {
  const body = JSON.stringify({
    jsonrpc: '2.0',
    id: 1,
    method: 'tools/call',
    params: { name: 'jarvis_list_chats', arguments: {} },
  });
  const res = await doCall('/jarvis', body);
  console.error(`status=${res.status}`);
  process.stdout.write(typeof res.body === 'string' ? res.body : JSON.stringify(res.body));
  process.stdout.write('\n');
  if (res.status >= 400) process.exitCode = 1;
}

async function cmdPing() {
  // Presence messages are collected while the /api/health call is in flight;
  // the health response itself is the proof the app is reachable end-to-end.
  const started = Date.now();
  const res = await doCall('/api/health', '{}', {
    presenceWaitMs: Number(process.env.RELAY_PRESENCE_WAIT_MS || 6_000),
  });
  console.log(JSON.stringify({
    ok: res.status >= 200 && res.status < 300,
    status: res.status,
    presenceTs: res.presenceTs ?? null,
    roundTripMs: Date.now() - started,
    body: res.body,
  }));
  if (!(res.status >= 200 && res.status < 300)) process.exitCode = 1;
}

// ------------------------------------------------------------------ main

const [cmd, ...args] = process.argv.slice(2);
try {
  if (cmd === 'pair') await cmdPair(args[0]);
  else if (cmd === 'call') await cmdCall(args[0], args[1]);
  else if (cmd === 'chats') await cmdChats();
  else if (cmd === 'ping') await cmdPing();
  else {
    console.error('usage: strider-relay.mjs pair <CODE> | call <path> \'<json>\' | chats | ping');
    process.exitCode = 2;
  }
} catch (err) {
  console.error('ERROR:', err.message);
  process.exitCode = 1;
}
