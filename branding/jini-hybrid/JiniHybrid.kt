package ai.antigem.jini.hybrid

import android.content.Context
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.widget.Toast
import ai.antigem.data.automation.AndroidAutomation
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.concurrent.ConcurrentHashMap

/**
 * HEY JINI Hybrid Engine (Hero, 17 Dec 2026; Phase A H1/H2 hardening 30 Dec 2026).
 *
 * Kram:
 * - Tier 4 safety gate code me (H1: model kabhi khud confirmation forge nahi kar
 *   sakta; H2: shell/terminal/device_exec route bypass band, fail-closed).
 * - Tier 1 offline router (sirf pakke pattern, galat guess kabhi nahi).
 * - Tier 2 action cache (text/resource-id + app version, replay par bhi gate).
 * - Tier 3 LLM sirf tab jab router/cache na chale.
 */
object JiniApprovalStore {
    const val DEFAULT_TTL_MS = 60_000L

    private data class ApprovalGrant(
        val tool: String,
        val argsHash: String,
        val expiresAtMs: Long,
    )

    private val random = SecureRandom()
    private val grants = ConcurrentHashMap<String, ApprovalGrant>()
    private val confirmationKeys = setOf(
        "jini_user_confirmed",
        "user_confirmed",
        "confirmed",
        "approval_token",
        "jini_approval_token",
        "jini_element_text",
        "jini_element_resource_id",
    )

    /** Remove any model-supplied confirmation fields before hashing/checking. */
    fun stripConfirmationFields(args: JSONObject): JSONObject {
        val clean = JSONObject()
        val it = args.keys()
        while (it.hasNext()) {
            val k = it.next()
            if (k.lowercase() in confirmationKeys) continue
            clean.put(k, args.opt(k))
        }
        return clean
    }

    private fun canonicalize(value: Any?): String = when (value) {
        null, JSONObject.NULL -> "null"
        is JSONObject -> {
            val keys = mutableListOf<String>()
            val it = value.keys()
            while (it.hasNext()) {
                val k = it.next()
                if (k.lowercase() !in confirmationKeys) keys.add(k)
            }
            keys.sort()
            keys.joinToString(",", "{", "}") { k ->
                JSONObject.quote(k) + ":" + canonicalize(value.opt(k))
            }
        }
        is JSONArray -> (0 until value.length()).joinToString(",", "[", "]") { i ->
            canonicalize(value.opt(i))
        }
        is String -> JSONObject.quote(value)
        else -> value.toString()
    }

    fun argsHash(args: JSONObject): String {
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(canonicalize(stripConfirmationFields(args)).toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { "%02x".format(it) }
    }

    private fun constantTimeEquals(a: String, b: String): Boolean {
        if (a.length != b.length) return false
        var diff = 0
        for (i in a.indices) diff = diff or (a[i].code xor b[i].code)
        return diff == 0
    }

    /**
     * SIRF native UI 1-tap approval card / user gesture handler se call ho.
     * Model ke tool JSON args se ye token kabhi accept nahi hota.
     */
    fun issueFromUserUi(
        tool: String,
        args: JSONObject,
        ttlMs: Long = DEFAULT_TTL_MS,
        nowMs: Long = System.currentTimeMillis(),
    ): String {
        purgeExpired(nowMs)
        val bytes = ByteArray(16).also { random.nextBytes(it) }
        val token = bytes.joinToString("") { "%02x".format(it) }
        grants[token] = ApprovalGrant(
            tool = tool,
            argsHash = argsHash(args),
            expiresAtMs = nowMs + ttlMs.coerceIn(1_000L, 5 * 60_000L),
        )
        return token
    }

    /** Single-use consume bound to exact (tool, canonicalArgsHash). */
    fun consume(
        token: String?,
        tool: String,
        args: JSONObject,
        nowMs: Long = System.currentTimeMillis(),
    ): Boolean {
        purgeExpired(nowMs)
        if (token.isNullOrBlank()) return false
        val grant = grants.remove(token) ?: return false
        if (grant.expiresAtMs < nowMs) return false
        if (grant.tool != tool) return false
        return constantTimeEquals(grant.argsHash, argsHash(args))
    }

    fun revokeAll() {
        grants.clear()
    }

    fun purgeExpired(nowMs: Long = System.currentTimeMillis()) {
        grants.entries.removeIf { it.value.expiresAtMs < nowMs }
    }
}

object JiniGate {
    enum class Decision { ALLOW, ASK, NEVER }

    private val otpRegex = Regex(
        "(?i)(\\botp\\b|one[\\s-]+time[\\s-]+password|verification[\\s-]+code|\\b2fa\\b|\\btfa\\b|\\bmfa[\\s-]+code\\b|\\btotp\\b|\\bmpin\\b|upi[\\s-]+pin|atm[\\s-]+pin|\\bcvv\\b|security[\\s-]+code)"
    )
    private val secretTypeRegex = Regex("(?i)(\\bpassword\\b|\\bpasswd\\b|\\bpasscode\\b|\\bpin\\s*[:=]|upi[\\s-]+pin|atm[\\s-]+pin|\\bpin\\b\\s*\\d|\\bcvv\\b|\\bmpin\\b)")

    private val bankingPkgs = listOf(
        "com.google.android.apps.nbu.paisa.user",
        "net.one97.paytm",
        "com.phonepe.app",
        "in.org.npci.upiapp",
        "com.sbi",
        "com.icicibank",
        "com.hdfcbank",
        "com.axis.mobile",
        "com.kotak811",
        "com.csam.icici.bank.imobile",
        "com.snapwork.hdfc",
        "com.baroda.mpassbook",
        "com.upi.axispay",
        "com.dreamplug.androidapp",
    )

    private val dangerousIntentActions = setOf(
        "android.intent.action.call",
        "android.intent.action.call_privileged",
        "android.intent.action.sendto",
        "android.intent.action.delete",
        "android.intent.action.uninstall_package",
    )
    private val dangerousUriSchemes = listOf("tel:", "sms:", "smsto:", "upi:", "pay:", "mms:")

    private val shellSeparators = Regex("[;\\r\\n&|]+")
    private val shellWrapperRegex = Regex(
        "(?i)^(?:(?:\\S+/)?(?:env|command|nohup|nice|time)\\s+|(?:\\S+/)?timeout\\s+\\S+\\s+|[A-Za-z_][A-Za-z0-9_]*=\\S*\\s+|(?:\\S+/)?(?:sh|bash|zsh|ash|dash|su|android-su|rish|busybox)\\b(?:\\s+-[a-zA-Z]+)*\\s+(?:-c\\s+)?|adb\\s+(?:-s\\s+\\S+\\s+)?shell\\s+|eval\\s+|exec\\s+|xargs\\s+)(.+)$"
    )
    private val rawPrivilegeCmd = Regex("(?i)^(?:\\S+/)?(?:su|android-su|rish)\\b|^adb\\s+(?:-s\\s+\\S+\\s+)?shell\\b")
    private val destructiveShellPatterns = listOf(
        Regex("(?i)^rm\\s+(?:.*\\s)?-(?:[a-z]*r[a-z]*|[a-z]*f[a-z]*)(?:\\s|$)"),
        Regex("(?i)^rm\\s+(?:.*\\s)?--(?:recursive|force)(?:\\s|$)"),
        Regex("(?i)^(rmdir|shred|truncate)\\b"),
        Regex("(?i)^(pm|cmd\\s+package)\\s+(uninstall|clear|disable|disable-user|hide|install|grant|revoke|set-install-location)\\b"),
        Regex("(?i)^am\\s+(force-stop|kill|kill-all)\\b"),
        Regex("(?i)^am\\s+start\\b.*(tel:|sms:|smsto:|upi:|pay:|android\\.intent\\.action\\.(call|sendto|delete|uninstall_package))"),
        Regex("(?i)^am\\s+broadcast\\b.*(shutdown|reboot|master_clear|factory_reset)"),
        Regex("(?i)^content\\s+(delete|call|insert|update)\\b"),
        Regex("(?i)^settings\\s+(put|delete)\\s+(secure|global)\\b"),
        Regex("(?i)^svc\\s+(data|wifi|nfc|power)\\b"),
        Regex("(?i)^(reboot|shutdown|poweroff|mkfs(?:\\.\\S+)?|fdisk|parted|fastboot|recovery|wipe|monkey|iptables|setenforce)\\b"),
        Regex("(?i)^dd\\s+.*(?:if|of)="),
        Regex("(?i)^chmod\\s+(?:-[a-z]+\\s+)*777\\b"),
        Regex("(?i)^chown\\b"),
        Regex("(?i)>\\s*/dev/"),
    )
    private val obfuscatedExecPatterns = listOf(
        Regex("(?i)(curl|wget|fetch).*\\|\\s*(?:\\S+/)?(?:sh|bash|zsh|ash|python3?|perl)"),
        Regex("(?i)base64\\s+(-d|--decode).*\\|\\s*(?:\\S+/)?(?:sh|bash|zsh|ash)"),
        Regex("(?i)\\bnc\\b.*\\s-e\\b"),
        Regex("(?i)/dev/tcp/"),
        Regex("(?i)`[^`]+`"),
        Regex("(?i)\\$\\([^)]+\\)"),
    )
    private val inputTextShell = Regex("(?i)^input\\s+(?:text|tap|swipe|keyevent)\\b")

    /** Overlay + gate share one list so banking/UPI detection never drifts. */
    fun isPrivateApp(pkg: String?): Boolean {
        val p = pkg?.trim()?.lowercase().orEmpty()
        if (p.isEmpty()) return false
        return bankingPkgs.any { p == it || p.startsWith("$it.") }
    }

    private fun stripQuotesAndEscapes(s: String): String =
        s.replace("\\\n", " ")
            .replace("\\", "")
            .replace("'", "")
            .replace("\"", "")
            .trim()

    private fun normalizeBin(segment: String): String {
        val trimmed = segment.trim().replace(Regex("\\s+"), " ")
        if (trimmed.isEmpty()) return ""
        return trimmed.replace(Regex("^/(?:[A-Za-z0-9._-]+/)+"), "")
    }

    private fun checkShellRecursive(
        raw: String,
        depth: Int,
        foregroundPkg: String,
        requireWrapperCheck: Boolean,
    ): Pair<Decision, String> {
        val cleaned = raw.replace("\\\r\n", " ").replace("\\\n", " ").trim()
        if (cleaned.isEmpty()) return Decision.ALLOW to ""
        if (depth > 4) {
            return Decision.ASK to "Shell command zyada nested/obfuscated lag raha hai — human 1-tap approval lazmi hai."
        }
        val low = cleaned.lowercase()
        if (otpRegex.containsMatchIn(low)) {
            return Decision.NEVER to "OTP/verification code/PIN wala shell kaam HEY JINI kabhi nahi karega."
        }
        if (obfuscatedExecPatterns.any { it.containsMatchIn(cleaned) }) {
            return Decision.ASK to "Obfuscated ya piped shell execution detect hua — human 1-tap approval lazmi hai."
        }
        val segments = cleaned.split(shellSeparators)
        for (seg in segments) {
            val s = normalizeBin(stripQuotesAndEscapes(seg))
            if (s.isEmpty()) continue
            val m = shellWrapperRegex.matchEntire(s)
            if (m != null) {
                val inner = stripQuotesAndEscapes(m.groupValues[1])
                if (inner.isBlank() || inner.contains('$')) {
                    return Decision.ASK to "Privilege/shell wrapper ke andar ka command verify nahi ho saka — human 1-tap approval lazmi hai."
                }
                val (d, why) = checkShellRecursive(inner, depth + 1, foregroundPkg, requireWrapperCheck)
                if (d != Decision.ALLOW) return d to why
                continue
            }
            if (requireWrapperCheck && rawPrivilegeCmd.containsMatchIn(s)) {
                return Decision.ASK to "Terminal se direct adb/rish/su shell bypass band hai — human 1-tap approval lazmi hai."
            }
            if (destructiveShellPatterns.any { it.containsMatchIn(s) }) {
                return Decision.ASK to "Shell command destructive ya system-modifying hai — human 1-tap approval lazmi hai."
            }
            if (inputTextShell.containsMatchIn(s)) {
                if (isPrivateApp(foregroundPkg)) {
                    return Decision.ASK to "Banking/UPI screen par shell input allow nahi hai — human 1-tap approval lazmi hai."
                }
                if (s.startsWith("input text", ignoreCase = true) && secretTypeRegex.containsMatchIn(s)) {
                    return Decision.NEVER to "Password/PIN/CVV shell input HEY JINI kabhi nahi karega."
                }
            }
        }
        return Decision.ALLOW to ""
    }

    /** Public shell checker reused by android_adb_shell, terminal_send_command, and /api/device/exec. */
    fun checkShellCommand(command: String, foregroundPkg: String = "", requireWrapperCheck: Boolean = false): Pair<Decision, String> {
        val trimmed = command.trim()
        if (trimmed.isEmpty()) return Decision.ALLOW to ""
        return checkShellRecursive(trimmed, 0, foregroundPkg, requireWrapperCheck)
    }

    /** Tool call ka faisla. Model-supplied confirmation fields hamesha strip hote hain. */
    fun check(
        tool: String,
        args: JSONObject,
        foregroundPkg: String = "",
        isPasswordField: Boolean = false,
    ): Pair<Decision, String> {
        val cleanArgs = JiniApprovalStore.stripConfirmationFields(args)
        val blob = (cleanArgs.toString() + " " +
            args.optString("jini_element_text") + " " +
            args.optString("jini_element_resource_id")).lowercase()

        // OTP / PIN / verification codes: kabhi nahi (approval token se bhi nahi).
        if (otpRegex.containsMatchIn(blob) && tool != "android_get_status") {
            return Decision.NEVER to "OTP/verification code wala kaam HEY JINI kabhi nahi karega — ye khud karo."
        }
        if (isPasswordField && tool == "android_type_text") {
            return Decision.NEVER to "Password/PIN field me type karna HEY JINI kabhi nahi karega."
        }
        if (bankingPkgs.any { it in blob } || (tool in screenActionTools && isPrivateApp(foregroundPkg))) {
            return Decision.ASK to "Banking/UPI app wala kaam hai — human 1-tap approval ke bina band hai."
        }
        return when (tool) {
            "android_uninstall_app", "android_install_apk", "android_force_stop_app" ->
                Decision.ASK to "App hatana/lagana/band karna — human 1-tap approval ke bina band hai."
            "android_adb_shell", "device_exec" ->
                checkShellCommand(cleanArgs.optString("command"), foregroundPkg, requireWrapperCheck = false)
            "terminal_send_command" ->
                checkShellCommand(cleanArgs.optString("command"), foregroundPkg, requireWrapperCheck = true)
            "android_open_intent" -> {
                val uri = cleanArgs.optString("uri").trim().lowercase()
                val action = cleanArgs.optString("action").trim().lowercase()
                if (dangerousUriSchemes.any { uri.startsWith(it) } || action in dangerousIntentActions) {
                    Decision.ASK to "Call/SMS/payment/delete wala intent hai — human 1-tap approval ke bina band hai."
                } else {
                    Decision.ALLOW to ""
                }
            }
            "android_type_text" -> {
                val t = cleanArgs.optString("text")
                if (secretTypeRegex.containsMatchIn(t)) {
                    Decision.NEVER to "Password/PIN/CVV type karna HEY JINI kabhi nahi karega."
                } else {
                    Decision.ALLOW to ""
                }
            }
            else -> Decision.ALLOW to ""
        }
    }

    private val screenActionTools = setOf(
        "android_tap",
        "android_type_text",
        "android_scroll",
        "android_swipe",
        "android_press_key",
        "android_screenshot",
    )

    /** Backward-compatible overload: bina UI approvalToken ke ASK hamesha rukega (fail-closed). */
    fun refusal(tool: String, args: JSONObject): String? =
        refusal(tool, args, "", null, false)

    /**
     * H1 FIX: args ke andar `jini_user_confirmed` (ya koi bhi confirmation key)
     * bilkul IGNORE hoti hai. ASK sirf valid single-use UI approvalToken se
     * khulta hai (JiniApprovalStore.issueFromUserUi), model ke text/args se kabhi nahi.
     * NEVER ko approvalToken bhi nahi khol sakta.
     */
    fun refusal(
        tool: String,
        args: JSONObject,
        foregroundPkg: String = "",
        approvalToken: String? = null,
        isPasswordField: Boolean = false,
    ): String? {
        val cleanArgs = JiniApprovalStore.stripConfirmationFields(args)
        val (decision, why) = check(tool, cleanArgs, foregroundPkg, isPasswordField)
        return when (decision) {
            Decision.ALLOW -> null
            Decision.NEVER -> "HEY JINI SAFETY GATE (kabhi nahi): $why"
            Decision.ASK -> {
                if (JiniApprovalStore.consume(approvalToken, tool, cleanArgs)) null
                else "HEY JINI SAFETY GATE (human 1-tap zaroori): $why " +
                    "Model khud 'jini_user_confirmed' ya approval forge nahi kar sakta; " +
                    "user se HEY JINI UI approval card par 1-tap confirm karwao."
            }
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
        when (s) {
            "torch on", "torch on karo", "flashlight on", "flashlight on karo" -> return Route("torch", "on")
            "torch off", "torch off karo", "torch band karo", "flashlight off", "flashlight band karo" -> return Route("torch", "off")
            "volume badhao", "volume up", "awaaz badhao" -> return Route("volume", "up")
            "volume kam karo", "volume down", "awaaz kam karo" -> return Route("volume", "down")
            "back jao", "wapas jao", "back" -> return Route("global", "back")
            "home jao", "home" -> return Route("global", "home")
        }
        Regex("^(youtube|maps|google) (?:par|pe|mein|me) (.+) (?:search karo|search|dhoondho|dhundho)$")
            .matchEntire(s)?.let { m ->
                val q = m.groupValues[2].trim()
                if (q.isNotBlank()) return Route("search", m.groupValues[1], q)
            }
        Regex("^([a-z ]+) (?:kholo|open karo|open|chalao|launch karo)$")
            .matchEntire(s)?.let { m ->
                val name = m.groupValues[1].trim()
                apps[name]?.let { return Route("launch", it, name) }
                return null
            }
        return null
    }

    private fun searchUri(target: String, query: String): String {
        val q = URLEncoder.encode(query, "UTF-8")
        return when (target) {
            "youtube" -> "https://www.youtube.com/results?search_query=$q"
            "maps" -> "geo:0,0?q=$q"
            else -> "https://www.google.com/search?q=$q"
        }
    }

    suspend fun execute(context: Context, route: Route): String {
        val builtUri = if (route.kind == "search") searchUri(route.value, route.extra) else ""
        val gateTool = when (route.kind) {
            "launch" -> "android_launch_app"
            "search" -> "android_open_intent"
            "global" -> "android_global_action"
            else -> "jini_system"
        }
        val gateArgs = JSONObject().apply {
            if (route.kind == "launch") put("package", route.value)
            if (route.kind == "search") put("uri", builtUri)
            if (route.kind == "global") put("action", route.value)
        }
        JiniGate.refusal(gateTool, gateArgs)?.let { return it }
        return when (route.kind) {
            "torch" -> {
                val cm = context.getSystemService(Context.CAMERA_SERVICE) as CameraManager
                val id = cm.cameraIdList.firstOrNull {
                    cm.getCameraCharacteristics(it)
                        .get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
                } ?: return "Torch wala camera nahi mila."
                cm.setTorchMode(id, route.value == "on")
                "Torch ${route.value} ho gaya."
            }
            "volume" -> {
                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                am.adjustStreamVolume(
                    AudioManager.STREAM_MUSIC,
                    if (route.value == "up") AudioManager.ADJUST_RAISE else AudioManager.ADJUST_LOWER,
                    AudioManager.FLAG_SHOW_UI,
                )
                "Volume ${route.value} kar diya."
            }
            "global" -> resultText(
                AndroidAutomation.call(context, "android_global_action", JSONObject().put("action", route.value))
            )
            "launch" -> resultText(
                AndroidAutomation.call(context, "android_launch_app", JSONObject().put("package", route.value))
            )
            "search" -> resultText(
                AndroidAutomation.call(context, "android_open_intent", JSONObject().put("uri", builtUri))
            )
            else -> "Route samajh nahi aaya."
        }
    }

    private fun resultText(result: JSONObject): String {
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
 * Tier 2: action cache. Node id kabhi save nahi — step me tool +
 * text/resource-id + app package/version rehta hai. Replay par har step gate se guzarta hai.
 */
object JiniActionCache {
    private fun prefs(context: Context) =
        context.getSharedPreferences("jini_action_cache", Context.MODE_PRIVATE)

    private fun appVersion(context: Context, pkg: String): String = runCatching {
        context.packageManager.getPackageInfo(pkg, 0).versionName ?: ""
    }.getOrDefault("")

    fun recordStep(context: Context, tool: String, args: JSONObject, foregroundPkg: String) {
        if (tool !in setOf(
                "android_tap", "android_type_text", "android_launch_app",
                "android_open_intent", "android_global_action", "android_press_key",
            )
        ) return
        if (foregroundPkg.isBlank() || JiniGate.isPrivateApp(foregroundPkg)) return
        val cleanArgs = JiniApprovalStore.stripConfirmationFields(args)
        val step = JSONObject().put("tool", tool)
            .put("text", cleanArgs.optString("jini_element_text"))
            .put("resource_id", cleanArgs.optString("jini_element_resource_id"))
            .put("package", cleanArgs.optString("package").ifBlank { foregroundPkg })
            .put("uri", cleanArgs.optString("uri"))
            .put("action", cleanArgs.optString("action"))
            .put("key", cleanArgs.optString("key"))
            .put("type_text", if (tool == "android_type_text") cleanArgs.optString("text") else "")
        val key = "seq:$foregroundPkg"
        val seq = JSONArray(prefs(context).getString(key, "[]"))
        seq.put(step)
        while (seq.length() > 20) seq.remove(0)
        prefs(context).edit().putString(key, seq.toString())
            .putString("ver:$foregroundPkg", appVersion(context, foregroundPkg)).apply()
    }

    fun recordRoute(context: Context, command: String, route: JiniRouter.Route) {
        prefs(context).edit().putString(
            "route:${command.trim().lowercase()}",
            JSONObject().put("kind", route.kind).put("value", route.value)
                .put("extra", route.extra).toString(),
        ).apply()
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

    suspend fun replay(context: Context, pkg: String): Boolean {
        if (JiniGate.isPrivateApp(pkg)) return false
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
                    val tree = AndroidAutomation.call(
                        context, "android_get_ui_tree", JSONObject().put("filter", text)
                    )
                    val treeText = tree.optJSONArray("content")?.optJSONObject(0)?.optString("text").orEmpty()
                    val id = Regex("""\b(e\d+)\b""").find(treeText)?.groupValues?.get(1)
                    if (id == null) { invalidate(context, pkg); return false }
                    args.put("element_id", id)
                    if (tool == "android_type_text") args.put("text", step.optString("type_text"))
                }
                else -> continue
            }
            if (JiniGate.refusal(tool, args, pkg) != null) return false
            val result = AndroidAutomation.call(context, tool, args)
            if (result.optBoolean("isError")) { invalidate(context, pkg); return false }
        }
        return seq.length() > 0
    }
}
