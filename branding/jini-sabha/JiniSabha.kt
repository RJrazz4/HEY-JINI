package ai.antigem.jini.sabha

import android.content.Context
import android.widget.Toast
import ai.antigem.domain.model.AgentKind
import ai.antigem.domain.model.ChatMessage
import ai.antigem.domain.model.MessageRole
import org.json.JSONObject
import java.io.File

/**
 * HEY JINI Sabha — Ek Chat, Saare Coder (Hero, 17 Dec 2026 19:17).
 * Master plan: docs/MASTER-PLAN-EK-CHAT-SABHA.md
 *
 * Jad: chaaron coder (Antigravity, Claude Code, Codex, OpenCode) app me
 * hain par har ek ki chat/context alag hai — coder badlo to poori
 * history dobara bhejni padti hai, wahi token tension hai.
 *
 * Phase 1 (ye file): @mention routing + shared ledger + handoff brief.
 * "@claude <kaam>" likho to current chat ka chhota brief (budget bandha
 * hua) us coder ko jata hai, poori history kabhi nahi. Har handoff
 * ledger (jini-sabha/ledger.jsonl) me record hota hai — shared memory
 * ki neev. Ek-dhara UI Phase 2 hai; tab tak jawab us coder ki chat me
 * dikhta hai, ye baat toast me saaf kahi jati hai, chhupayi nahi.
 */
object JiniSabha {

    /** Brief ka budget: ~5,000 akshar ≈ 1.2k token. History se 10-20x kam. */
    const val BRIEF_CHAR_BUDGET = 5000

    data class Mention(val target: AgentKind?, val task: String, val all: Boolean)

    private val names = mapOf(
        "claude" to AgentKind.CLAUDE,
        "codex" to AgentKind.CODEX,
        "agy" to AgentKind.AGY,
        "antigravity" to AgentKind.AGY,
        "opencode" to AgentKind.OPENCODE,
        "deepseek" to AgentKind.DSH,
    )

    fun displayName(agent: AgentKind): String = when (agent) {
        AgentKind.AGY -> "Antigravity"
        AgentKind.CLAUDE -> "Claude Code"
        AgentKind.OPENCODE -> "OpenCode"
        AgentKind.CODEX -> "Codex"
        AgentKind.DSH -> "DeepSeek"
        AgentKind.LOCAL -> "Local"
    }

    /**
     * Message ki shuruaat me @mention hai to pehchano. "@sab"/"@all" =
     * saare coder (Phase 3, abhi sachha toast). Mention na ho ya kaam
     * khaali ho to null — message purane raste jayega, guess kabhi nahi.
     */
    fun parseMention(content: String): Mention? {
        val t = content.trimStart()
        if (!t.startsWith("@")) return null
        val word = t.drop(1).takeWhile { it.isLetter() }.lowercase()
        if (word.isEmpty()) return null
        val task = t.drop(1 + word.length).trim()
        if (task.isEmpty()) return null
        if (word == "sab" || word == "all") return Mention(null, task, all = true)
        val target = names[word] ?: return null
        return Mention(target, task, all = false)
    }

    /** Token ka andaaz — dikhaya jaye to "~" ke saath, pakka daava nahi. */
    fun approxTokens(text: String): Int = (text.length + 3) / 4

    /**
     * Current chat ka handoff brief: taaza baat-cheet budget ke andar,
     * purani baat ek line me sikudi hui. Dusra coder khaali nahi
     * uthega, par poori history ka token bhi nahi lagega.
     */
    fun handoffBrief(messages: List<ChatMessage>, from: AgentKind?): String {
        val visible = messages.filter { it.content.isNotBlank() }
        if (visible.isEmpty()) return ""
        val lines = mutableListOf<String>()
        var used = 0
        for (m in visible.asReversed()) {
            val who = if (m.role == MessageRole.USER) "User" else displayName(from ?: AgentKind.AGY)
            val body = m.content.trim().replace(Regex("\\s+"), " ")
            val line = "$who: ${body.take(600)}"
            if (used + line.length > BRIEF_CHAR_BUDGET && lines.isNotEmpty()) break
            lines.add(line)
            used += line.length
        }
        lines.reverse()
        val skipped = visible.size - lines.size
        val head = buildString {
            append("[HEY JINI Sabha handoff brief — pichhli chat ka saar, poori history nahi bheji gayi taaki token bache. ")
            append("Kaam wahi se aage badhao jahan chhoda tha; kuch samajh na aaye to user se poochho, guess mat karo.")
            if (skipped > 0) append(" Isse pehle ke $skipped message brief me nahi hain.")
            append("]")
        }
        return head + "\n" + lines.joinToString("\n")
    }

    /** Shared ledger: har handoff ka record, user ki apni memory file. */
    fun recordHandoff(context: Context, from: AgentKind?, to: AgentKind, task: String, briefChars: Int) {
        runCatching {
            val dir = File(context.filesDir, "jini-sabha").apply { mkdirs() }
            val row = JSONObject()
                .put("ts", System.currentTimeMillis())
                .put("type", "handoff")
                .put("from", from?.name ?: "none")
                .put("to", to.name)
                .put("task", task.take(500))
                .put("briefChars", briefChars)
                .put("briefTokensApprox", approxTokens("x".repeat(briefChars)))
            File(dir, "ledger.jsonl").appendText(row.toString() + "\n")
        }
    }

    // ---- Auto-switch (Hero, 17 Dec 19:21: "automatic switch hoga") ----
    // Coder quota khatm / auth fail / rate-limit / model band / network
    // fail ho to kaam apne aap dusre ready coder ko jayega, handoff brief
    // ke saath. Niyam: user ne khud roka (stop) to switch NAHI; ek kaam
    // par zyada se zyada 2 switch (loop band); fail coder cooldown me
    // jayega taaki baar-baar mare coder par kaam na jaye; jo coder
    // enabled hi nahi woh kabhi nahi chuna jayega (laal dot sach).

    enum class FailKind(val label: String, val cooldownMs: Long) {
        QUOTA("quota khatm", 60 * 60 * 1000L),
        RATE("rate limit", 15 * 60 * 1000L),
        AUTH("login/key fail", 6 * 60 * 60 * 1000L),
        MODEL("model available nahi", 60 * 60 * 1000L),
        NETWORK("network fail", 5 * 60 * 1000L),
        SERVER("server fail", 10 * 60 * 1000L),
    }

    /** Error text se wajah pehchano. Samajh na aaye to null — guess par
     *  switch nahi hoga (aadha kaam do jagah hone ka khatra). */
    fun classifyFailure(errorText: String?): FailKind? {
        val e = errorText?.lowercase().orEmpty()
        if (e.isBlank()) return null
        return when {
            listOf("quota", "usage limit", "credit", "out of credits", "limit exceeded", "insufficient").any { it in e } -> FailKind.QUOTA
            listOf("429", "rate limit", "rate_limit", "too many requests").any { it in e } -> FailKind.RATE
            listOf("not signed in", "sign in", "login", "unauthorized", "401", "invalid api key", "missing or invalid", "authentication", "forbidden", "403").any { it in e } -> FailKind.AUTH
            listOf("model not found", "model unavailable", "no such model", "not available").any { it in e } -> FailKind.MODEL
            listOf("network", "timeout", "timed out", "connection", "unreachable", "offline").any { it in e } -> FailKind.NETWORK
            listOf("500", "502", "503", "server error", "internal error", "overloaded").any { it in e } -> FailKind.SERVER
            else -> null
        }
    }

    data class PendingTask(
        val agent: AgentKind,
        val task: String,
        val brief: String,
        val ts: Long,
        val switches: Int = 0,
        val tried: Set<AgentKind> = emptySet(),
    )

    @Volatile private var pending: PendingTask? = null

    fun rememberTask(agent: AgentKind, task: String, brief: String, switches: Int = 0, tried: Set<AgentKind> = emptySet()) {
        if (task.isBlank()) return
        pending = PendingTask(agent, task.take(4000), brief, System.currentTimeMillis(), switches, tried)
    }

    fun pendingTask(): PendingTask? = pending
    fun clearPending() { pending = null }

    private fun healthPrefs(context: Context) =
        context.getSharedPreferences("jini_sabha_health", Context.MODE_PRIVATE)

    fun markFailed(context: Context, agent: AgentKind, kind: FailKind) {
        runCatching {
            healthPrefs(context).edit()
                .putLong("cool_${agent.name}", System.currentTimeMillis() + kind.cooldownMs)
                .putString("why_${agent.name}", kind.label)
                .apply()
        }
    }

    fun markSuccess(context: Context, agent: AgentKind) {
        runCatching {
            healthPrefs(context).edit().remove("cool_${agent.name}").remove("why_${agent.name}").apply()
        }
    }

    fun coolingReason(context: Context, agent: AgentKind): String? = runCatching {
        val until = healthPrefs(context).getLong("cool_${agent.name}", 0L)
        if (until > System.currentTimeMillis()) healthPrefs(context).getString("why_${agent.name}", "fail") else null
    }.getOrNull()

    /** Fallback kram: pehle bade coder, phir sasta/free, Local sabse aakhir. */
    val fallbackOrder = listOf(
        AgentKind.AGY, AgentKind.CLAUDE, AgentKind.CODEX,
        AgentKind.OPENCODE, AgentKind.DSH, AgentKind.LOCAL,
    )

    /**
     * Agla ready coder: current ke baad kram se ghumo, enabled + cooldown
     * se bahar + is kaam par pehle try na hua ho. Koi na mile to null —
     * sachha toast jayega, jhootha switch nahi.
     */
    fun pickNext(context: Context, current: AgentKind, enabled: Set<AgentKind>, tried: Set<AgentKind>): AgentKind? {
        val start = fallbackOrder.indexOf(current).coerceAtLeast(0)
        val rotated = (1..fallbackOrder.size).map { fallbackOrder[(start + it) % fallbackOrder.size] }
        return rotated.firstOrNull { it != current && it in enabled && it !in tried && coolingReason(context, it) == null }
    }

    fun recordAutoSwitch(context: Context, from: AgentKind, to: AgentKind, kind: FailKind, task: String, briefChars: Int) {
        runCatching {
            val dir = File(context.filesDir, "jini-sabha").apply { mkdirs() }
            val row = JSONObject()
                .put("ts", System.currentTimeMillis())
                .put("type", "auto-switch")
                .put("from", from.name).put("to", to.name)
                .put("reason", kind.name)
                .put("task", task.take(500))
                .put("briefChars", briefChars)
                .put("briefTokensApprox", approxTokens("x".repeat(briefChars)))
            File(dir, "ledger.jsonl").appendText(row.toString() + "\n")
        }
    }

    fun toast(context: Context, msg: String) {
        runCatching { Toast.makeText(context, msg, Toast.LENGTH_LONG).show() }
    }
}
