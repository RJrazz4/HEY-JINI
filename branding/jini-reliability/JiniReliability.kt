package ai.antigem.jini.reliability

import android.content.Context
import org.json.JSONObject
import java.io.File

/**
 * HEY JINI Phase 1 — Bharosa (reliability / fallback / telemetry).
 * Planning: PLANNING-2026-12-28.md Phase 1. Ye naya system NAHI hai:
 * Sabha auto-switch (JiniSabha) aur Hybrid router/gate (JiniHybrid)
 * pehle se hain — ye file unke upar teen cheezein jodti hai:
 *  1. Local telemetry log (sirf phone par, bahar kabhi nahi,
 *     OTP/banking/password wala data kabhi log nahi).
 *  2. Fallback chain ka saaf faisla: model fail -> Sabha switch
 *     (max 2) -> offline router -> ruk kar Hinglish me sach.
 *  3. Honest status: jo connect nahi woh laal, jo chalta hai woh
 *     dikhe — jhootha hara kabhi nahi.
 */
object JiniTelemetry {

    private val sensitiveWords = listOf(
        "otp", "password", "passwd", "pwd", "passcode", "cvv", "upi",
        "bank", "card number", "verification code", "one time password",
        "token", "api key", "api-key", "secret", "aadhaar", "aadhar",
        "pan card",
    )
    // "pin" alag shabd ke roop me hi — "shipping" par false-positive nahi (M1)
    private val pinWord = Regex("\\bpin\\b")

    /** Log se pehle jaanch: sensitive shabd ho to detail kaat do. */
    fun redact(detail: String): String {
        val low = detail.lowercase()
        if (sensitiveWords.any { it in low } || pinWord.containsMatchIn(low)) {
            return "[sensitive — log nahi kiya]"
        }
        return detail
            .replace(Regex("[\\w.+-]+@[\\w-]+\\.[\\w.]+"), "[email]")
            // Spaced digits "4 8 2 1" aur 4+ digit code bhi log me nahi (M1)
            .replace(Regex("(\\d[ -]){3,}\\d"), "[number]")
            .replace(Regex("\\d{4,}"), "[number]")
            .take(300)
    }

    /**
     * Ek event local file me. Sirf event ka naam + chhoti wajah.
     * Screen ka content, message, number — kabhi nahi.
     * File 512KB se badi ho to purani aadhi kaat do (battery/storage).
     */
    fun log(context: Context, event: String, detail: String = "") {
        runCatching {
            val dir = File(context.filesDir, "jini-telemetry").apply { mkdirs() }
            val file = File(dir, "events.jsonl")
            if (file.length() > 512 * 1024) {
                val lines = file.readLines()
                file.writeText(lines.drop(lines.size / 2).joinToString("\n") + "\n")
            }
            val row = JSONObject()
                .put("ts", System.currentTimeMillis())
                // Event naam bhi redact (M1) — naam me sensitive ghusa to kata
                .put("event", redact(event).take(60))
                .put("detail", redact(detail))
            file.appendText(row.toString() + "\n")
        }
    }

    /** Aakhri N event (settings/debug screen ke liye, local hi). */
    fun recent(context: Context, n: Int = 50): List<String> = runCatching {
        val file = File(File(context.filesDir, "jini-telemetry"), "events.jsonl")
        if (!file.exists()) emptyList() else file.readLines().takeLast(n)
    }.getOrDefault(emptyList())
}

/**
 * Fallback chain ka faisla — shudh logic, koi side-effect nahi,
 * taaki test ho sake. Kram planning se pakka:
 * model fail -> Sabha switch (max 2) -> offline router try ->
 * ruk kar sach. User ne khud roka ho to kuch nahi.
 */
object JiniFallback {

    enum class Step { SWITCH_MODEL, OFFLINE_ROUTER, STOP_AND_TELL, USER_STOPPED }

    const val MAX_SWITCHES = 2

    fun decide(
        userStopped: Boolean,
        switchesDone: Int,
        anotherModelReady: Boolean,
        routerCanHandle: Boolean,
    ): Step = when {
        userStopped -> Step.USER_STOPPED
        switchesDone < MAX_SWITCHES && anotherModelReady -> Step.SWITCH_MODEL
        routerCanHandle -> Step.OFFLINE_ROUTER
        else -> Step.STOP_AND_TELL
    }

    /**
     * Rukne par user ko Hinglish me sach — jhootha "ho gaya" kabhi nahi,
     * aur jo try hi nahi hua uska dawa bhi nahi (H5 fix).
     */
    fun stopMessage(
        reasonLabel: String,
        triedSwitch: Boolean = false,
        triedRouter: Boolean = false,
    ): String {
        val tried = when {
            triedSwitch && triedRouter -> "Maine doosra model aur offline rasta dono try kiye, "
            triedSwitch -> "Maine doosra model try kiya, "
            triedRouter -> "Maine offline rasta try kiya, "
            else -> ""
        }
        return "Ruk gaya — $reasonLabel. ${tried}kaam pura nahi hua. " +
            "Thodi der baad phir bolo, ya doosra coder chun lo."
    }
}

/**
 * Honest status ek jagah: har hisse ka haal sach me.
 * UI isse rang chune — laal = band/connect nahi, peela = ruka/
 * haan chahiye, hara = asal chal raha hai, neela = dekh raha hai.
 */
object JiniStatus {

    enum class Health { WORKING, WAITING, OFF }

    data class Part(val name: String, val health: Health, val hinglish: String)

    fun part(name: String, connected: Boolean, busy: Boolean, waitingForUser: Boolean): Part =
        when {
            !connected -> Part(name, Health.OFF, "$name connect nahi hai")
            waitingForUser -> Part(name, Health.WAITING, "$name ruka hai — tumhari haan chahiye")
            busy -> Part(name, Health.WORKING, "$name kaam kar raha hai")
            else -> Part(name, Health.WORKING, "$name taiyaar hai")
        }
}
