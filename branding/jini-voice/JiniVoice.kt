package ai.antigem.jini.voice

import android.content.Context
import android.util.Log
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.security.MessageDigest
import java.util.concurrent.TimeUnit

/**
 * HEY JINI Voice (Hero, 17 Dec 2026 19:40): "pehla setup voice Hey Jini
 * wala ho, ElevenLabs API key se voice nikle, 2-3 account par setup ho,
 * free TTS model bhi rahe."
 *
 * Design (docs/VOICE-SETUP.md):
 * - Wake: "Hey Jini" default (overlay JarvisPreferences badalta hai).
 * - ElevenLabs: API-key field me 2-3 account ki key comma/newline se alag
 *   karke daalo. Bolne se pehle har account ka bacha quota
 *   (/v1/user/subscription) jaancha jata hai (10 min cache), sabse zyada
 *   bacha account pehle chalta hai. Quota/auth/rate fail par wahi kaam
 *   apne aap dusre account ko jata hai; fail account cooldown me rehta
 *   hai taaki mare account par baar-baar try na ho.
 * - Free fallback: koi key na ho, ya saare account fail hon, to device
 *   TTS (phone ki apni awaaz, muft, offline) bolta hai — awaaz kabhi
 *   band nahi hoti. Ye faisla JarvisVoice.playOne me hai; ye file sirf
 *   ElevenLabs se audio laati hai, na mile to null.
 * - Sachha haal: [lastStatus] me account number + wajah; key kabhi log
 *   ya status me nahi aati (sirf hash se pehchan).
 */
object JiniVoice {
    private const val TAG = "JiniVoice"
    const val DEFAULT_VOICE_ID = "pNInz6obpgDQGcFmaJgB" // Adam (Hero ki locked awaaz)
    const val DEFAULT_MODEL = "eleven_multilingual_v2" // Hindi/Hinglish chalta hai

    private val http = OkHttpClient.Builder()
        .callTimeout(60, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .build()

    @Volatile var lastStatus: String = ""
        private set

    private fun prefs(ctx: Context) =
        ctx.getSharedPreferences("jini_voice", Context.MODE_PRIVATE)

    private fun hash(key: String): String =
        MessageDigest.getInstance("SHA-256").digest(key.toByteArray())
            .joinToString("") { "%02x".format(it) }.take(16)

    /** Key field se 2-3 account ki keys: comma, semicolon ya newline alag. */
    fun parseKeys(raw: String): List<String> =
        raw.split(',', ';', '\n', ' ', '\t').map { it.trim() }
            .filter { it.length >= 20 }.distinct().take(5)

    private fun cooldownUntil(ctx: Context, key: String): Long =
        prefs(ctx).getLong("cool_" + hash(key), 0L)

    private fun setCooldown(ctx: Context, key: String, millis: Long) {
        prefs(ctx).edit()
            .putLong("cool_" + hash(key), System.currentTimeMillis() + millis)
            .apply()
    }

    /** Bacha hua character quota; jaanch fail ho to -1 (kram waisa hi rahega). 10 min cache. */
    private fun remaining(ctx: Context, key: String): Long {
        val p = prefs(ctx)
        val h = hash(key)
        val cachedAt = p.getLong("quota_at_$h", 0L)
        if (System.currentTimeMillis() - cachedAt < 10 * 60 * 1000L) {
            return p.getLong("quota_left_$h", -1L)
        }
        val left = runCatching {
            val req = Request.Builder()
                .url("https://api.elevenlabs.io/v1/user/subscription")
                .header("xi-api-key", key)
                .build()
            http.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return@use -1L
                val j = JSONObject(resp.body?.string().orEmpty())
                val limit = j.optLong("character_limit", -1L)
                val used = j.optLong("character_count", -1L)
                if (limit < 0 || used < 0) -1L else (limit - used).coerceAtLeast(0L)
            }
        }.getOrDefault(-1L)
        p.edit().putLong("quota_at_$h", System.currentTimeMillis())
            .putLong("quota_left_$h", left).apply()
        return left
    }

    private class Fail(val code: Int, val body: String) : Exception("HTTP $code")

    private fun synthesizeOnce(
        text: String, key: String, voiceId: String, model: String,
        speed: Float, previousText: String?, nextText: String?,
    ): ByteArray {
        // Pehle achhi quality; free plan par format band ho to halka format
        // usi key se dobara — account badalna iski wajah nahi hai.
        for (format in listOf("mp3_44100_128", "mp3_22050_32")) {
            val body = JSONObject().apply {
                put("text", text)
                put("model_id", model)
                // HEY JINI natural tone (Hero, 17 Dec 19:57): pehle/pichhle
                // tukde ka context mile to awaaz har tukde par nayi shuru
                // nahi hoti, ek hi dhara me behti hai — hichki kam hoti hai.
                if (!previousText.isNullOrBlank()) {
                    put("previous_text", previousText.takeLast(500))
                }
                if (!nextText.isNullOrBlank()) {
                    put("next_text", nextText.take(500))
                }
                put("voice_settings", JSONObject().apply {
                    // Stability thodi kam = saans/utar-chadhav natural;
                    // style halka sa, zyada style awaaz ko asthir karta hai.
                    put("stability", 0.45)
                    put("similarity_boost", 0.8)
                    put("style", 0.1)
                    put("use_speaker_boost", true)
                    // Speed sirf v2/flash/turbo model samajhte hain; purane
                    // model par bhejna error de sakta hai, isliye shart ke saath.
                    val m = model.lowercase()
                    if ("v2" in m || "flash" in m || "turbo" in m ||
                        "multilingual" in m
                    ) {
                        put("speed", speed.coerceIn(0.7f, 1.2f).toDouble())
                    }
                })
            }.toString()
            val req = Request.Builder()
                .url("https://api.elevenlabs.io/v1/text-to-speech/$voiceId?output_format=$format")
                .header("xi-api-key", key)
                .header("Accept", "audio/mpeg")
                .post(body.toRequestBody("application/json".toMediaType()))
                .build()
            http.newCall(req).execute().use { resp ->
                if (resp.isSuccessful) {
                    val bytes = resp.body?.bytes() ?: ByteArray(0)
                    if (bytes.isNotEmpty()) return bytes
                    throw Fail(resp.code, "empty audio")
                }
                val err = resp.body?.string().orEmpty().take(400)
                val formatBand = resp.code == 400 && err.contains("output_format", ignoreCase = true)
                if (!formatBand) throw Fail(resp.code, err)
            }
        }
        throw Fail(400, "output_format dono band")
    }

    /**
     * ElevenLabs se audio; 2-3 account rotation ke saath. Key na ho ya
     * saare account fail hon to null — caller device TTS (free) chalayega.
     * Blocking network call hai, IO thread par chalao.
     */
    fun synthesize(
        ctx: Context, text: String, keysRaw: String, voiceRaw: String,
        modelRaw: String, speed: Float = 0.95f,
        previousText: String? = null, nextText: String? = null,
    ): ByteArray? {
        val keys = parseKeys(keysRaw)
        if (keys.isEmpty()) {
            lastStatus = "ElevenLabs key nahi hai — free device awaaz chal rahi hai"
            return null
        }
        val voiceId = voiceRaw.trim().takeIf { it.length >= 15 && !it.contains(' ') } ?: DEFAULT_VOICE_ID
        val model = modelRaw.trim().ifBlank { DEFAULT_MODEL }
        val now = System.currentTimeMillis()
        // Kram: cooldown wala sabse peeche, phir sabse zyada bacha quota pehle
        val ordered = keys.withIndex()
            .sortedWith(compareBy(
                { if (cooldownUntil(ctx, it.value) > now) 1 else 0 },
                { -remaining(ctx, it.value) },
            ))
        var lastErr = ""
        for ((index, key) in ordered) {
            if (cooldownUntil(ctx, key) > now && ordered.size > 1) continue
            try {
                val bytes = synthesizeOnce(
                    text, key, voiceId, model, speed, previousText, nextText,
                )
                lastStatus = "ElevenLabs account ${index + 1} se awaaz aayi"
                Log.i(TAG, lastStatus)
                return bytes
            } catch (e: Fail) {
                lastErr = "account ${index + 1}: HTTP ${e.code}"
                val quota = e.body.contains("quota", ignoreCase = true) ||
                    e.body.contains("character", ignoreCase = true)
                when {
                    quota -> setCooldown(ctx, key, 12 * 60 * 60 * 1000L)
                    e.code == 401 || e.code == 403 -> setCooldown(ctx, key, 6 * 60 * 60 * 1000L)
                    e.code == 429 -> setCooldown(ctx, key, 60 * 60 * 1000L)
                    e.code >= 500 -> setCooldown(ctx, key, 10 * 60 * 1000L)
                }
                Log.w(TAG, "ElevenLabs $lastErr — agla account try hoga")
            } catch (e: Exception) {
                lastErr = "account ${index + 1}: ${e.message}"
                Log.w(TAG, "ElevenLabs $lastErr — agla account try hoga")
            }
        }
        lastStatus = "ElevenLabs ke saare account fail ($lastErr) — free device awaaz chalegi"
        return null
    }
}
