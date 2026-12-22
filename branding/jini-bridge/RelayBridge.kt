package ai.antigem.jini.bridge

import android.content.Context
import android.util.Base64
import android.util.Log
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.BufferedOutputStream
import java.io.ByteArrayOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.spec.ECGenParameterSpec
import java.security.spec.ECPoint
import java.security.spec.ECPrivateKeySpec
import java.security.spec.ECPublicKeySpec
import java.security.interfaces.ECPrivateKey
import java.security.interfaces.ECPublicKey
import java.math.BigInteger
import javax.crypto.Cipher
import javax.crypto.KeyAgreement
import javax.crypto.Mac
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec
import javax.net.ssl.SSLSocketFactory

/**
 * Direct relay bridge (Hero order 22 Dec 2026: "koi alag application
 * nahi, direct connect bridge").
 *
 * HEY JINI khud bahar (outbound) ek relay se judta hai — phone par koi
 * dusra app, VPN ya login nahi. Sirf ek switch. Pehli baar Settings me
 * 8-akshar ka pair code dikhega, woh Strider ko ek baar batana hai;
 * uske baad ECDH se bani chabi dono taraf save rehti hai aur har
 * message AES-GCM se band (encrypted) jaata hai. Relay sirf band
 * packet idhar-udhar karta hai, padh nahi sakta.
 *
 * Relay: MQTT over TLS (broker.emqx.io:8883, backup broker.hivemq.com).
 * Request aane par wohi Jarvis bridge (127.0.0.1:8767) ko forward hota
 * hai — full access wahi, OTP/banking Tier 4 gate ke andar band wahi.
 */
object RelayBridge {
    private const val TAG = "RelayBridge"
    private val BROKERS = listOf("broker.emqx.io" to 8883, "broker.hivemq.com" to 8883)
    private val PATHS = setOf("/jarvis", "/android", "/terminal", "/browser", "/notes", "/api/health")
    @Volatile private var running = false
    @Volatile private var thread: Thread? = null

    private fun prefs(ctx: Context) =
        ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)

    fun pairCode(ctx: Context): String {
        val sp = prefs(ctx)
        var code = sp.getString("relay_pair_code", "") ?: ""
        if (code.isBlank()) {
            val alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
            val rnd = SecureRandom()
            code = (1..8).map { alphabet[rnd.nextInt(alphabet.length)] }.joinToString("")
            sp.edit().putString("relay_pair_code", code).apply()
        }
        return code
    }

    fun paired(ctx: Context): Boolean =
        (prefs(ctx).getString("relay_key", "") ?: "").isNotBlank()

    fun statusLine(ctx: Context): String {
        val st = prefs(ctx).getString("relay_status", "") ?: ""
        return when {
            paired(ctx) && st == "connected" -> "Direct bridge chalu hai — Strider jud sakta hai"
            paired(ctx) -> "Direct bridge jud raha hai..."
            else -> "Pair code: ${pairCode(ctx)} — ye code Strider ko ek baar batao, phir direct jud jayega"
        }
    }

    fun ensure(ctx: Context) {
        if (running) return
        running = true
        thread = Thread { loop(ctx.applicationContext) }
            .apply { isDaemon = true; name = "jini-relay"; start() }
    }

    fun stop() { running = false }

    // ---------- crypto ----------
    private fun sha256(data: ByteArray): ByteArray =
        MessageDigest.getInstance("SHA-256").digest(data)

    private fun hex(data: ByteArray): String =
        data.joinToString("") { "%02x".format(it) }

    private fun b64(data: ByteArray): String = Base64.encodeToString(data, Base64.NO_WRAP)
    private fun unb64(s: String): ByteArray = Base64.decode(s, Base64.NO_WRAP)

    /** App ka P-256 keypair; private scalar prefs me, public point b64. */
    private fun keyPair(ctx: Context): Pair<ECPrivateKey, String> {
        val sp = prefs(ctx)
        val kf = KeyFactory.getInstance("EC")
        val params = java.security.AlgorithmParameters.getInstance("EC")
            .apply { init(ECGenParameterSpec("secp256r1")) }
            .getParameterSpec(java.security.spec.ECParameterSpec::class.java)
        val savedPriv = sp.getString("relay_priv", "") ?: ""
        val savedPub = sp.getString("relay_pub", "") ?: ""
        if (savedPriv.isNotBlank() && savedPub.isNotBlank()) {
            val priv = kf.generatePrivate(
                ECPrivateKeySpec(BigInteger(1, unb64(savedPriv)), params)) as ECPrivateKey
            return priv to savedPub
        }
        val gen = KeyPairGenerator.getInstance("EC")
        gen.initialize(ECGenParameterSpec("secp256r1"))
        val kp = gen.generateKeyPair()
        val priv = kp.private as ECPrivateKey
        val pub = kp.public as ECPublicKey
        val point = ByteArray(65)
        point[0] = 4
        fun put32(v: BigInteger, off: Int) {
            val b = v.toByteArray()
            val src = if (b.size > 32) b.copyOfRange(b.size - 32, b.size) else b
            System.arraycopy(src, 0, point, off + (32 - src.size), src.size)
        }
        put32(pub.w.affineX, 1); put32(pub.w.affineY, 33)
        var scalar = priv.s.toByteArray()
        if (scalar.size > 32) scalar = scalar.copyOfRange(scalar.size - 32, scalar.size)
        sp.edit().putString("relay_priv", b64(scalar))
            .putString("relay_pub", b64(point)).apply()
        return priv to b64(point)
    }

    private fun deriveKey(ctx: Context, peerPubB64: String): ByteArray {
        val (priv, _) = keyPair(ctx)
        val point = unb64(peerPubB64)
        require(point.size == 65 && point[0].toInt() == 4)
        val x = BigInteger(1, point.copyOfRange(1, 33))
        val y = BigInteger(1, point.copyOfRange(33, 65))
        val params = java.security.AlgorithmParameters.getInstance("EC")
            .apply { init(ECGenParameterSpec("secp256r1")) }
            .getParameterSpec(java.security.spec.ECParameterSpec::class.java)
        val peerPub = KeyFactory.getInstance("EC")
            .generatePublic(ECPublicKeySpec(ECPoint(x, y), params))
        val ka = KeyAgreement.getInstance("ECDH")
        ka.init(priv); ka.doPhase(peerPub, true)
        val shared = ka.generateSecret()
        return sha256(shared + pairCode(ctx).toByteArray(Charsets.UTF_8))
    }

    private fun encrypt(key: ByteArray, plain: String): String {
        val iv = ByteArray(12).also { SecureRandom().nextBytes(it) }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(128, iv))
        val ct = cipher.doFinal(plain.toByteArray(Charsets.UTF_8))
        return JSONObject().put("iv", b64(iv)).put("ct", b64(ct)).toString()
    }

    private fun decrypt(key: ByteArray, wire: String): String {
        val o = JSONObject(wire)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, SecretKeySpec(key, "AES"),
            GCMParameterSpec(128, unb64(o.getString("iv"))))
        return String(cipher.doFinal(unb64(o.getString("ct"))), Charsets.UTF_8)
    }

    private fun topic(key: ByteArray, kind: String): String =
        "hey-jini/v1/" + hex(sha256(key + kind.toByteArray(Charsets.UTF_8))).substring(0, 32)

    private fun pairTopic(ctx: Context): String =
        "hey-jini/v1/pair/" + hex(sha256("hey-jini-pair-v1:${pairCode(ctx)}"
            .toByteArray(Charsets.UTF_8)))

    // ---------- MQTT 3.1.1 raw ----------
    private class Mqtt(host: String, port: Int) {
        private val socket = (SSLSocketFactory.getDefault() as SSLSocketFactory)
            .createSocket(host, port).apply { soTimeout = 45_000 }
        private val inp = BufferedInputStream(socket.getInputStream())
        private val out = BufferedOutputStream(socket.getOutputStream())
        @Volatile var alive = true

        private fun writePacket(type: Int, body: ByteArray) {
            synchronized(out) {
                out.write(type)
                var len = body.size
                do {
                    var b = len % 128; len /= 128
                    if (len > 0) b = b or 0x80
                    out.write(b)
                } while (len > 0)
                out.write(body); out.flush()
            }
        }

        private fun utf(s: String): ByteArray {
            val b = s.toByteArray(Charsets.UTF_8)
            return byteArrayOf((b.size shr 8).toByte(), b.size.toByte()) + b
        }

        fun connect(clientId: String) {
            val vh = utf("MQTT") + byteArrayOf(4, 2, 0, 60)
            writePacket(0x10, vh + utf(clientId))
            val (t, body) = readPacket()
            require(t == 0x20 && body.size >= 2 && body[1].toInt() == 0) { "MQTT connect reject" }
        }

        fun subscribe(topic: String) {
            writePacket(0x82, byteArrayOf(0, 1) + utf(topic) + byteArrayOf(0))
        }

        fun publish(topic: String, payload: String, retain: Boolean = false) {
            val body = utf(topic) + payload.toByteArray(Charsets.UTF_8)
            // Bade payload chunk me (broker limit se bachne ke liye)
            if (payload.length <= 180_000) {
                writePacket(if (retain) 0x31 else 0x30, body)
            } else {
                val id = System.currentTimeMillis().toString()
                val parts = payload.chunked(150_000)
                parts.forEachIndexed { i, part ->
                    val chunk = JSONObject().put("chunk", id).put("i", i)
                        .put("n", parts.size).put("data", part).toString()
                    writePacket(0x30, utf(topic) + chunk.toByteArray(Charsets.UTF_8))
                }
            }
        }

        fun ping() = writePacket(0xC0, ByteArray(0))
        fun close() { alive = false; runCatching { socket.close() } }

        /** Ek packet padho; (type, body). Publish ho to (topic, payload) alag se. */
        fun readPacket(): Pair<Int, ByteArray> {
            val first = inp.read()
            if (first < 0) throw java.io.EOFException("relay band")
            var len = 0; var shift = 0
            while (true) {
                val b = inp.read()
                if (b < 0) throw java.io.EOFException("relay band")
                len = len or ((b and 0x7F) shl shift); shift += 7
                if (b and 0x80 == 0) break
            }
            val body = ByteArray(len)
            var got = 0
            while (got < len) {
                val n = inp.read(body, got, len - got)
                if (n < 0) throw java.io.EOFException("relay band")
                got += n
            }
            return first to body
        }

        fun parsePublish(body: ByteArray): Pair<String, String> {
            val tlen = ((body[0].toInt() and 0xFF) shl 8) or (body[1].toInt() and 0xFF)
            val topic = String(body, 2, tlen, Charsets.UTF_8)
            val payload = String(body, 2 + tlen, body.size - 2 - tlen, Charsets.UTF_8)
            return topic to payload
        }
    }

    // ---------- asal loop ----------
    private fun loop(ctx: Context) {
        var brokerIdx = 0
        while (running) {
            try {
                val (host, port) = BROKERS[brokerIdx % BROKERS.size]
                val mqtt = Mqtt(host, port)
                mqtt.connect("hey-jini-" + pairCode(ctx).lowercase())
                prefs(ctx).edit().putString("relay_status", "connected").apply()
                Log.i(TAG, "relay juda: $host")
                serve(ctx, mqtt)
            } catch (e: Exception) {
                Log.w(TAG, "relay gira, dobara judenge", e)
                prefs(ctx).edit().putString("relay_status", "retry").apply()
                brokerIdx++
            }
            if (running) runCatching { Thread.sleep(5_000) }
        }
    }

    private fun serve(ctx: Context, mqtt: Mqtt) {
        val sp = prefs(ctx)
        val keyRef = java.util.concurrent.atomic.AtomicReference<ByteArray?>(
            (sp.getString("relay_key", "") ?: "")
                .takeIf { it.isNotBlank() }?.let { unb64(it) })
        val chunks = HashMap<String, Array<String?>>()

        fun subscribeAll() {
            val k = keyRef.get()
            if (k != null) {
                mqtt.subscribe(topic(k, "req"))
                mqtt.publish(topic(k, "resp"),
                    encrypt(k, JSONObject().put("t", "presence")
                        .put("ts", System.currentTimeMillis()).toString()))
            } else {
                mqtt.subscribe(pairTopic(ctx))
                val (_, pub) = keyPair(ctx)
                mqtt.publish(pairTopic(ctx), JSONObject()
                    .put("t", "app-hello").put("pub", pub)
                    .put("ts", System.currentTimeMillis()).toString(), retain = true)
            }
        }
        subscribeAll()

        // EMQX public retained deliver nahi karta (live test se pakka):
        // pairing tak app-hello har 4s phir bhejo; paired ke baad
        // presence har 30s. Ping bhi yahi thread sambhalta hai.
        val pinger = Thread {
            var tick = 0
            while (running && mqtt.alive) {
                runCatching {
                    Thread.sleep(4_000); tick++
                    val k = keyRef.get()
                    if (k == null) {
                        val (_, pub) = keyPair(ctx)
                        mqtt.publish(pairTopic(ctx), JSONObject()
                            .put("t", "app-hello").put("pub", pub)
                            .put("ts", System.currentTimeMillis()).toString(), retain = true)
                    } else if (tick % 7 == 0) {
                        mqtt.ping()
                        mqtt.publish(topic(k, "resp"),
                            encrypt(k, JSONObject().put("t", "presence")
                                .put("ts", System.currentTimeMillis()).toString()))
                    }
                }.onFailure { mqtt.close() }
            }
        }.apply { isDaemon = true; start() }

        try {
            while (running) {
                val (type, body) = mqtt.readPacket()
                if (type and 0xF0 != 0x30) continue // sirf publish
                val (tpc, payload) = mqtt.parsePublish(body)
                // Chunk jodo
                var full = payload
                val maybeChunk = runCatching { JSONObject(payload) }.getOrNull()
                if (maybeChunk != null && maybeChunk.has("chunk")) {
                    val id = maybeChunk.getString("chunk")
                    val n = maybeChunk.getInt("n")
                    val arr = chunks.getOrPut(id) { arrayOfNulls(n) }
                    arr[maybeChunk.getInt("i")] = maybeChunk.getString("data")
                    if (arr.any { it == null }) continue
                    chunks.remove(id)
                    full = arr.joinToString("") { it!! }
                }
                val k = keyRef.get()
                if (k == null) {
                    // Pairing: Strider ka hello, proof jaanch ke saath
                    val o = runCatching { JSONObject(full) }.getOrNull() ?: continue
                    if (o.optString("t") != "strider-hello") continue
                    val pub = o.optString("pub")
                    val proofKey = sha256("hey-jini-proof-v1:${pairCode(ctx)}"
                        .toByteArray(Charsets.UTF_8))
                    val mac = Mac.getInstance("HmacSHA256")
                    mac.init(SecretKeySpec(proofKey, "HmacSHA256"))
                    val expect = hex(mac.doFinal(pub.toByteArray(Charsets.UTF_8)))
                    if (expect != o.optString("proof")) {
                        Log.w(TAG, "pair proof galat, ignore")
                        continue
                    }
                    val derived = deriveKey(ctx, pub)
                    sp.edit().putString("relay_key", b64(derived)).apply()
                    keyRef.set(derived)
                    Log.i(TAG, "pairing ho gaya — direct bridge taiyaar")
                    subscribeAll()
                } else if (tpc == topic(k, "req")) {
                    Thread { handleRequest(ctx, mqtt, k, full) }
                        .apply { isDaemon = true; start() }
                }
            }
        } finally {
            mqtt.close()
        }
    }

    private fun handleRequest(ctx: Context, mqtt: Mqtt, key: ByteArray, wire: String) {
        var id = ""
        try {
            val req = JSONObject(decrypt(key, wire))
            id = req.optString("id")
            val path = req.optString("path")
            require(path in PATHS) { "path band hai: $path" }
            val conn = URL("http://127.0.0.1:8767$path").openConnection() as HttpURLConnection
            conn.requestMethod = req.optString("method", "POST")
            conn.connectTimeout = 10_000
            conn.readTimeout = 120_000
            conn.setRequestProperty("Content-Type", "application/json")
            // Relay se aayi request = paired Strider (wahi token rasta
            // jo tsnet proxy use karta tha); audit me source dikhega.
            conn.setRequestProperty("x-strider-tsnet-token", JiniToken.get(ctx))
            conn.setRequestProperty("x-strider-source", "100.64.0.1")
            val bodyStr = req.optString("body")
            if (bodyStr.isNotEmpty()) {
                conn.doOutput = true
                conn.outputStream.use { it.write(bodyStr.toByteArray(Charsets.UTF_8)) }
            }
            val status = conn.responseCode
            val stream = if (status in 200..299) conn.inputStream else conn.errorStream
            val respBody = stream?.use {
                val buf = ByteArrayOutputStream()
                it.copyTo(buf); buf.toString("UTF-8")
            } ?: ""
            val resp = JSONObject().put("id", id).put("status", status).put("body", respBody)
            mqtt.publish(topic(key, "resp"), encrypt(key, resp.toString()))
        } catch (e: Exception) {
            Log.w(TAG, "relay request fail", e)
            runCatching {
                val resp = JSONObject().put("id", id).put("status", 500)
                    .put("body", JSONObject().put("error", e.message ?: "fail").toString())
                mqtt.publish(topic(key, "resp"), encrypt(key, resp.toString()))
            }
        }
    }
}

/** Local bridge token (tsnet wala hi prefs key, taaki auth rasta ek rahe). */
object JiniToken {
    fun get(ctx: Context): String {
        val sp = ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
        var t = sp.getString("strider_tsnet_token", "") ?: ""
        if (t.isBlank()) {
            t = java.util.UUID.randomUUID().toString()
            sp.edit().putString("strider_tsnet_token", t).apply()
        }
        return t
    }
}
