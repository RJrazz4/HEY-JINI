package ai.antigem.jini.hybrid

import android.content.Context
import android.content.Intent
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.net.Uri
import android.widget.Toast
import ai.antigem.data.automation.AndroidAutomation
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder

/**
 * HEY JINI Hybrid Engine (Hero, 17 Dec 2026 — dusri AI ke plan ka review
 * ke baad ADOPT hissa). Kram: Tier 4 safety gate code me, Tier 1 offline
 * router (sirf pakke pattern, galat guess kabhi nahi), Tier 2 action cache
 * (text/resource-id + app version, replay par bhi gate). Tier 3 LLM sirf
 * tab jab router/cache na chale — woh purana chat rasta hi hai.
 *
 * Sachhi seema: router ka FAISLA <100ms hai, kaam pura hona nahi (app
 * khulne me 500ms–4s lagta hai). Gate ka ASK abhi model-attested hai:
 * model pehle user se chat me poochhe, tabhi jini_user_confirmed=true
 * bheje — bina uske tool code me hi ruk jata hai. UI 1-tap card agla phase.
 */
object JiniGate {
    enum class Decision { ALLOW, ASK, NEVER }

    private val otpWords = listOf("otp", "one time password", "verification code", "2fa code")
    private val bankingPkgs = listOf(
        "com.google.android.apps.nbu.paisa.user", "net.one97.paytm",
        "com.phonepe.app", "in.org.npci.upiapp", "com.sbi", "com.icicibank",
        "com.hdfcbank", "com.axis.mobile", "com.kotak811",
    )
    private val destructiveShell = Regex(
        "(?i)(^|[;&|]\\s*)(rm\\s+-[rf]|pm\\s+uninstall|pm\\s+clear|settings\\s+put\\s+secure|svc\\s+data|reboot|shutdown|mkfs|dd\\s+if=)"
    )

    /** Tool call ka faisla. args ka poora JSON text jaanch me aata hai. */
    fun check(tool: String, args: JSONObject): Pair<Decision, String> {
        val blob = args.toString().lowercase()
        // OTP: poochhna bhi nahi, kabhi nahi (Hero review faisla)
        if (otpWords.any { it in blob } && tool != "android_get_status") {
            return Decision.NEVER to "OTP/verification code wala kaam HEY JINI kabhi nahi karega — ye khud karo."
        }
        if (bankingPkgs.any { it in blob }) {
            return Decision.ASK to "Banking/UPI app wala kaam hai — pehle user se saaf haan lo."
        }
        return when (tool) {
            "android_uninstall_app", "android_install_apk", "android_force_stop_app" ->
                Decision.ASK to "App hatana/lagana/band karna — pehle user se saaf haan lo."
            "android_adb_shell" -> {
                val cmd = args.optString("command")
                if (destructiveShell.containsMatchIn(cmd))
                    Decision.ASK to "Shell command destructive lag raha hai — pehle user se saaf haan lo."
                else Decision.ALLOW to ""
            }
            "android_open_intent" -> {
                val uri = args.optString("uri").lowercase()
                if (uri.startsWith("tel:") || uri.startsWith("sms:") || uri.startsWith("smsto:") || uri.startsWith("upi:"))
                    Decision.ASK to "Call/SMS/payment wala intent hai — pehle user se saaf haan lo."
                else Decision.ALLOW to ""
            }
            "android_type_text" -> {
                val t = args.optString("text").lowercase()
                if (t.contains("password") || t.contains("pin:"))
                    Decision.NEVER to "Password/PIN type karna HEY JINI kabhi nahi karega."
                else Decision.ALLOW to ""
            }
            else -> Decision.ALLOW to ""
        }
    }

    /** null = chal sakta hai; warna rukne ki wajah (model ko wapas jati hai). */
    fun refusal(tool: String, args: JSONObject): String? {
        val (decision, why) = check(tool, args)
        return when (decision) {
            Decision.ALLOW -> null
            Decision.NEVER -> "HEY JINI SAFETY GATE (kabhi nahi): $why"
            Decision.ASK ->
                if (args.optBoolean("jini_user_confirmed")) null
                else "HEY JINI SAFETY GATE (ask-first): $why User se chat me poochho; " +
                    "woh saaf haan bole tabhi wahi call jini_user_confirmed=true ke saath dobara bhejo. " +
                    "Bina haan ke aage mat badho."
        }
    }
}

/** Tier 1: sirf pakke pattern. Samajh na aaye to null — seedha LLM (Tier 3). */
object JiniRouter {
    data class Route(val kind: String, val value: String, val extra: String = "")

    private val apps = mapOf(
        "youtube" to "com.google.android.youtube", "whatsapp" to "com.whatsapp",
        "instagram" to "com.instagram.android", "chrome" to "com.android.chrome",
        "maps" to "com.google.android.apps.maps", "gmail" to "com.google.android.gm",
        "settings" to "com.android.settings", "camera" to "com.android.camera2",
        "photos" to "com.google.android.apps.photos", "spotify" to "com.spotify.music",
        "telegram" to "org.telegram.messenger", "facebook" to "com.facebook.katana",
        "x" to "com.twitter.android", "twitter" to "com.twitter.android",
        "clock" to "com.google.android.deskclock", "calendar" to "com.google.android.calendar",
    )

    fun parse(raw: String): Route? {
        val s = raw.trim().lowercase().removeSuffix(".").trim()
        if (s.isEmpty() || s.length > 80) return null
        // System controls — pakke shabd hi
        when (s) {
            "torch on", "torch on karo", "flashlight on", "flashlight on karo" -> return Route("torch", "on")
            "torch off", "torch off karo", "torch band karo", "flashlight off", "flashlight band karo" -> return Route("torch", "off")
            "volume badhao", "volume up", "awaaz badhao" -> return Route("volume", "up")
            "volume kam karo", "volume down", "awaaz kam karo" -> return Route("volume", "down")
            "back jao", "wapas jao", "back" -> return Route("global", "back")
            "home jao", "home" -> return Route("global", "home")
        }
        // Search deep links — "<jagah> par <query> search karo/dhoondho"
        Regex("^(youtube|maps|google) (?:par|pe|mein|me) (.+) (?:search karo|search|dhoondho|dhundho)$")
            .matchEntire(s)?.let { m ->
                val q = m.groupValues[2].trim()
                if (q.isNotBlank()) return Route("search", m.groupValues[1], q)
            }
        // App launch — "<app> kholo/open karo/chalao" sirf jaane-pehchane app
        Regex("^([a-z ]+) (?:kholo|open karo|open|chalao|launch karo)$")
            .matchEntire(s)?.let { m ->
                val name = m.groupValues[1].trim()
                apps[name]?.let { return Route("launch", it, name) }
                return null // anjaan app = guess nahi, LLM
            }
        return null
    }

    suspend fun execute(context: Context, route: Route): String {
        // Replay/gate: router ke route bhi gate se guzrenge
        val gateTool = when (route.kind) {
            "launch" -> "android_launch_app"; "search" -> "android_open_intent"
            "global" -> "android_global_action"; else -> "jini_system"
        }
        val gateArgs = JSONObject().put("package", route.value).put("uri", route.extra)
        JiniGate.refusal(gateTool, gateArgs)?.let { return it }
        return when (route.kind) {
            "torch" -> {
                val cm = context.getSystemService(Context.CAMERA_SERVICE) as CameraManager
                val id = cm.cameraIdList.firstOrNull { cm.getCameraCharacteristics(it)
                    .get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == true }
                    ?: return "Torch wala camera nahi mila."
                cm.setTorchMode(id, route.value == "on")
                "Torch ${route.value} ho gaya."
            }
            "volume" -> {
                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                am.adjustStreamVolume(AudioManager.STREAM_MUSIC,
                    if (route.value == "up") AudioManager.ADJUST_RAISE else AudioManager.ADJUST_LOWER,
                    AudioManager.FLAG_SHOW_UI)
                "Volume ${route.value} kar diya."
            }
            "global" -> resultText(AndroidAutomation.call(context, "android_global_action",
                JSONObject().put("action", route.value)))
            "launch" -> resultText(AndroidAutomation.call(context, "android_launch_app",
                JSONObject().put("package", route.value)))
            "search" -> {
                val q = URLEncoder.encode(route.extra, "UTF-8")
                val uri = when (route.value) {
                    "youtube" -> "https://www.youtube.com/results?search_query=$q"
                    "maps" -> "geo:0,0?q=$q"
                    else -> "https://www.google.com/search?q=$q"
                }
                resultText(AndroidAutomation.call(context, "android_open_intent",
                    JSONObject().put("uri", uri)))
            }
            else -> "Route samajh nahi aaya."
        }
    }

    private fun resultText(result: JSONObject): String {
        // H6 fix: fail hua kaam "Ho gaya" kabhi nahi bolega
        val text = result.optJSONArray("content")?.optJSONObject(0)
            ?.optString("text")?.ifBlank { null }
        if (result.optBoolean("isError")) {
            return text ?: "Kaam nahi hua — wajah saaf nahi mili."
        }
        return text ?: "Ho gaya."
    }

    fun toast(context: Context, msg: String) {
        Toast.makeText(context, msg.take(120), Toast.LENGTH_SHORT).show()
    }
}

/**
 * Tier 2: action cache. Node id kabhi save nahi (har call par badal jate
 * hain) — step me tool + text/resource-id + app package/version rehta hai.
 * Replay par har step gate se guzarta hai; app version badla ya step fail
 * hua to entry khud invalidate, phir Tier 3 (LLM) sambhalega.
 */
object JiniActionCache {
    private fun prefs(context: Context) =
        context.getSharedPreferences("jini_action_cache", Context.MODE_PRIVATE)

    private fun appVersion(context: Context, pkg: String): String = runCatching {
        context.packageManager.getPackageInfo(pkg, 0).versionName ?: ""
    }.getOrDefault("")

    /** LLM ka safal step yaad rakho (sirf badlav wale tool). */
    fun recordStep(context: Context, tool: String, args: JSONObject, foregroundPkg: String) {
        if (tool !in setOf("android_tap", "android_type_text", "android_launch_app",
                "android_open_intent", "android_global_action", "android_press_key")) return
        if (foregroundPkg.isBlank()) return
        val step = JSONObject().put("tool", tool)
            .put("text", args.optString("jini_element_text"))
            .put("resource_id", args.optString("jini_element_resource_id"))
            .put("package", args.optString("package").ifBlank { foregroundPkg })
            .put("uri", args.optString("uri"))
            .put("action", args.optString("action"))
            .put("key", args.optString("key"))
            .put("type_text", if (tool == "android_type_text") args.optString("text") else "")
        val key = "seq:$foregroundPkg"
        val seq = JSONArray(prefs(context).getString(key, "[]"))
        seq.put(step)
        while (seq.length() > 20) seq.remove(0)
        prefs(context).edit().putString(key, seq.toString())
            .putString("ver:$foregroundPkg", appVersion(context, foregroundPkg)).apply()
    }

    /** Router command ka safal route yaad rakho — agli baar bina parse/LLM. */
    fun recordRoute(context: Context, command: String, route: JiniRouter.Route) {
        prefs(context).edit().putString("route:${command.trim().lowercase()}",
            JSONObject().put("kind", route.kind).put("value", route.value)
                .put("extra", route.extra).toString()).apply()
    }

    fun cachedRoute(context: Context, command: String): JiniRouter.Route? {
        val raw = prefs(context).getString("route:${command.trim().lowercase()}", null) ?: return null
        val o = runCatching { JSONObject(raw) }.getOrNull() ?: return null
        return JiniRouter.Route(o.optString("kind"), o.optString("value"), o.optString("extra"))
            .takeIf { it.kind.isNotBlank() }
    }

    fun invalidate(context: Context, pkg: String) {
        prefs(context).edit().remove("seq:$pkg").remove("ver:$pkg").apply()
    }

    /**
     * Package ki seekhi sequence dobara chalao. Version badla ho to
     * invalidate karke false. Har step gate se guzrega; tap/type text se
     * element dhoondh kar (ui tree filter), id se kabhi nahi.
     */
    suspend fun replay(context: Context, pkg: String): Boolean {
        val p = prefs(context)
        val raw = p.getString("seq:$pkg", null) ?: return false
        if (p.getString("ver:$pkg", "") != appVersion(context, pkg)) {
            invalidate(context, pkg); return false
        }
        val seq = runCatching { JSONArray(raw) }.getOrNull() ?: return false
        for (i in 0 until seq.length()) {
            val step = seq.optJSONObject(i) ?: continue
            val tool = step.optString("tool")
            val args = JSONObject()
            when (tool) {
                "android_launch_app" -> args.put("package", step.optString("package"))
                "android_open_intent" -> args.put("uri", step.optString("uri"))
                "android_global_action" -> args.put("action", step.optString("action"))
                "android_press_key" -> args.put("key", step.optString("key"))
                "android_tap", "android_type_text" -> {
                    val text = step.optString("text")
                    if (text.isBlank()) { invalidate(context, pkg); return false }
                    val tree = AndroidAutomation.call(context, "android_get_ui_tree",
                        JSONObject().put("filter", text))
                    val treeText = tree.optJSONArray("content")?.optJSONObject(0)?.optString("text").orEmpty()
                    val id = Regex("""\b(e\d+)\b""").find(treeText)?.groupValues?.get(1)
                    if (id == null) { invalidate(context, pkg); return false }
                    args.put("element_id", id)
                    if (tool == "android_type_text") args.put("text", step.optString("type_text"))
                }
                else -> continue
            }
            // Replay par bhi Tier 4 gate — seekha sequence bina poochhe
            // message/paisa wala kaam kabhi nahi dohrayega
            if (JiniGate.refusal(tool, args) != null) return false
            val result = AndroidAutomation.call(context, tool, args)
            if (result.optBoolean("isError")) { invalidate(context, pkg); return false }
        }
        return seq.length() > 0
    }
}
