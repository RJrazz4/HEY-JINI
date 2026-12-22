# HEY JINI relay bridge — Strider side

Direct relay, no Tailscale, no extra app/login for Hero. MQTT 3.1.1 over TLS
to `broker.emqx.io:8883`, payloads end-to-end AES-256-GCM encrypted.

## Files
- `strider-relay.mjs` — Strider client (raw MQTT via Node `tls`, zero npm deps)
- `test-fake-app.mjs` — fake app implementing the app side, for live tests
- `.relay-state.json` — pairing state (key + code, mode 600). **Never commit**
  (covered by `.gitignore` in this folder).

## Commands
```
node strider-relay.mjs pair <CODE>                  # code shown in app Settings
node strider-relay.mjs ping                         # presence + /api/health
node strider-relay.mjs chats                        # /jarvis jarvis_list_chats
node strider-relay.mjs call <path> '<json-body>'    # body "-" reads stdin
```
Paths: `/jarvis /android /terminal /browser /notes /api/health`.
Env: `RELAY_TIMEOUT_MS` (default 60000), `RELAY_PAIR_TIMEOUT_MS`,
`RELAY_PRESENCE_WAIT_MS` (ping, default 6000), `RELAY_BROKER_HOST/PORT`.

## Protocol (as implemented both sides)
- Rendezvous topic: `hey-jini/v1/pair/` + sha256hex(`hey-jini-pair-v1:`+code)
- App → `{t:"app-hello", pub:<b64 65-byte uncompressed P-256>, ts}` (retained flag set)
- Strider → `{t:"strider-hello", pub, proof}` where
  proof = HMAC-SHA256(key=sha256(`hey-jini-proof-v1:`+code), msg=**Strider's pub base64 string**) hex
- Key = SHA256(ECDH shared secret bytes || utf8(code))
- Topics: `hey-jini/v1/` + sha256hex(keyBytes||`req`|`resp`).slice(0,32)
- Wire: AES-256-GCM, IV 12B random, JSON `{iv:b64, ct:b64}` (ct = ciphertext+16B tag)
- Wire > 180KB → chunks `{chunk:id, i, n, data}` (120KB data slices), both directions
- Request plaintext `{id, path, method:"POST", body:"<string>"}`;
  response `{id, status, body}`; presence `{t:"presence", ts}` on resp topic

## App-side MUST-DOs (live-verified 2026-12-22)
1. **broker.emqx.io public does NOT store/deliver retained messages** to late
   subscribers (verified twice: live delivery works, retained never arrives).
   → App must **re-publish app-hello every ~3–5s while the pairing code is
   shown**, until a valid strider-hello arrives. Keep the retain flag set
   (harmless; correct if broker changes).
2. Subscribe to the rendezvous topic **before** first app-hello publish,
   else the non-retained strider-hello can be missed.
3. Verify `proof` (above) before deriving/storing the key; then stop
   re-publishing hello and clear retained (empty retained publish).
4. Publish encrypted `{t:"presence", ts}` on resp topic periodically
   (fake uses 2s) so `ping` can see the app is alive.
5. QoS 1 both directions; handle chunk reassembly on req topic and chunking
   on resp topic.

## Live test (2026-12-22, real EMQX relay)
Fake app + real client: pair (proof VALID) → ping (presence + health 200) →
chats (jarvis_list_chats fake list) → 250KB response chunking app→Strider →
250KB request chunking Strider→app (sha256 echo matched). All exit 0.
Re-run: start `node test-fake-app.mjs`, note `CODE=…`, then pair/ping/chats.
Delete `.relay-state.json` afterwards so real pairing starts fresh.
