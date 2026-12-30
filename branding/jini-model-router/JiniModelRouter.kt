package ai.antigem.jini.router

import android.content.Context
import ai.antigem.domain.model.AgentKind
import ai.antigem.domain.model.AiModel
import ai.antigem.jini.sabha.JiniSabha
import org.json.JSONObject
import java.io.File
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CopyOnWriteArrayList

/**
 * HEY JINI Model Router — HISSA 3 (30 Dec 2026).
 *
 * - Score + lane faisla:
 *     REFLEX_LOCAL -> local deterministic router (0 tokens)
 *     FAST         -> live registry ka sabse fast healthy model
 *     DEEP_HIGH    -> Antigravity live High model
 *     DEEP_XHIGH   -> Antigravity live Extra High model (sirf sabse bhari par)
 * - ZERO hardcoded stale model names: sab naam live hub list se aate hain.
 * - Registry health-probe ("jo dikhe woh chale"): passive outcome tracking +
 *   cooldown + optional canary probe hook; mare model kabhi select nahi hote.
 * - Sabha auto-switch se juda: lane-aware next healthy agent/model pick.
 * - Strict minimal telemetry: SIRF {"model", "ms", "ok"} — prompt/text kabhi nahi.
 *
 * NOTE: Section 11 exact weights (docs/COMPUTER-USE-ENGINE-ARCHITECTURE-2026-12-30.md)
 * abhi push nahi hui thi; Weights data class parameterized hai taaki final
 * weights 1-line badlav se lag sakein bina code refactor ke.
 */
object JiniModelRouter {

    enum class Lane { REFLEX_LOCAL, FAST, DEEP_HIGH, DEEP_XHIGH }

    /** Transparent, capped weights summing to 100 max (no single factor can saturate). */
    data class Weights(
        val multiStepMax: Int = 20,
        val codeOrArchMax: Int = 20,
        val lengthAndContextMax: Int = 15,
        val uncertaintyOrRiskMax: Int = 15,
        val priorFailureMax: Int = 20,
        val explicitComplexityMax: Int = 10,
        val fastThreshold: Int = 25,
        val deepHighThreshold: Int = 60,
        val deepXHighThreshold: Int = 85,
    )

    @Volatile var weights: Weights = Weights()
    @Volatile var autoRouteEnabled: Boolean = true

    data class ModelCandidate(
        val agent: AgentKind,
        val id: String,
        val key: String,
        val displayName: String,
        val tier: String? = null,
        val levelKey: String = "",
        val supportsThinking: Boolean = false,
        val supportsImages: Boolean? = null,
        val quotaRemainingFraction: Float? = null,
        val verified: Boolean = false,
        val enabled: Boolean = true,
    ) {
        fun isQuotaExhausted(): Boolean =
            quotaRemainingFraction != null && quotaRemainingFraction * 100f < 0.05f
    }

    data class ProbeState(
        val ok: Boolean,
        val checkedAtMs: Long,
        val latencyMs: Long,
        val failUntilMs: Long,
        val failCount: Int,
        val reason: String,
    )

    data class ScoreBreakdown(
        val multiStep: Int,
        val codeOrArch: Int,
        val lengthAndContext: Int,
        val uncertaintyOrRisk: Int,
        val priorFailure: Int,
        val explicitComplexity: Int,
    ) {
        val total: Int
            get() = (multiStep + codeOrArch + lengthAndContext +
                uncertaintyOrRisk + priorFailure + explicitComplexity).coerceIn(0, 100)
    }

    data class Decision(
        val lane: Lane,
        val score: Int,
        val breakdown: ScoreBreakdown,
        val selected: ModelCandidate?,
        val reason: String,
    )

    private val probeStates = ConcurrentHashMap<String, ProbeState>()
    private val liveAgyCandidates = CopyOnWriteArrayList<ModelCandidate>()
    private val turnStartMs = ConcurrentHashMap<String, Long>()
    private val safeModelIdRegex = Regex("^[A-Za-z0-9._:/-]{1,80}$")

    private val multiStepRegex = Regex(
        "(?i)\\b(then|phir|uske baad|after that|step by step|steps|aur phir|pehle .* phir|multi[- ]step|workflow|pipeline)\\b"
    )
    private val codeOrArchRegex = Regex(
        "(?i)(```|stack trace|exception|refactor|architect|architecture|debug|compile|gradle|security|review|audit|bypass|patch|schema|regex|coroutine|overlay)"
    )
    private val screenDeicticRegex = Regex(
        "(?i)\\b(this screen|yeh screen|ye screen|is screen|current screen|screenshot|what's on screen|on screen|is button|yeh page|read this)\\b"
    )
    private val heavyCueRegex = Regex(
        "(?i)\\b(extra[- ]high|xhigh|2[- ]round|two[- ]round|deep review|poora audit|production[- ]level|advance/production|full architecture)\\b"
    )

    fun probeKey(agent: AgentKind, modelId: String): String = "${agent.name}:${modelId.trim()}"

    fun sanitizeModelId(modelId: String?): String {
        val m = modelId?.trim().orEmpty()
        return if (safeModelIdRegex.matches(m)) m else "unknown"
    }

    // ---------------- scoring + lane faisla ----------------

    fun scoreTask(
        prompt: String,
        hasScreenContext: Boolean = false,
        hasAttachments: Boolean = false,
        stepCount: Int = 1,
        priorFailureCount: Int = 0,
        isOfflineRouteMatch: Boolean = false,
        w: Weights = weights,
    ): ScoreBreakdown {
        if (isOfflineRouteMatch && !hasAttachments && priorFailureCount == 0 && !hasScreenContext) {
            return ScoreBreakdown(0, 0, 0, 0, 0, 0)
        }
        val text = prompt.trim()
        val approxTokens = (text.length + 3) / 4

        val multiHits = multiStepRegex.findAll(text).count()
        val multiStep = ((stepCount - 1).coerceAtLeast(0) * 6 + multiHits * 7)
            .coerceIn(0, w.multiStepMax)

        val codeHits = codeOrArchRegex.findAll(text).count()
        val codeOrArch = (codeHits * 6).coerceIn(0, w.codeOrArchMax)

        val lenScore = when {
            approxTokens >= 240 -> 9
            approxTokens >= 90 -> 5
            approxTokens >= 40 -> 2
            else -> 0
        }
        val ctxBonus = (if (hasScreenContext) 4 else 0) + (if (hasAttachments) 4 else 0)
        val lengthAndContext = (lenScore + ctxBonus).coerceIn(0, w.lengthAndContextMax)

        val uncertainty = (if (screenDeicticRegex.containsMatchIn(text)) 8 else 0) +
            (if (text.contains("?")) 2 else 0) +
            (if (stepCount >= 3) 5 else 0)
        val uncertaintyOrRisk = uncertainty.coerceIn(0, w.uncertaintyOrRiskMax)

        val priorFailure = (priorFailureCount.coerceAtLeast(0) * 10).coerceIn(0, w.priorFailureMax)

        val heavyHits = heavyCueRegex.findAll(text).count()
        val explicitComplexity = (heavyHits * 5).coerceIn(0, w.explicitComplexityMax)

        return ScoreBreakdown(
            multiStep = multiStep,
            codeOrArch = codeOrArch,
            lengthAndContext = lengthAndContext,
            uncertaintyOrRisk = uncertaintyOrRisk,
            priorFailure = priorFailure,
            explicitComplexity = explicitComplexity,
        )
    }

    fun chooseLane(
        breakdown: ScoreBreakdown,
        isOfflineRouteMatch: Boolean = false,
        hasAttachments: Boolean = false,
        hasScreenContext: Boolean = false,
        priorFailureCount: Int = 0,
        userExplicitFast: Boolean = false,
        userExplicitDeep: Boolean = false,
        w: Weights = weights,
    ): Lane {
        if (isOfflineRouteMatch && !hasAttachments && !hasScreenContext && priorFailureCount == 0) {
            return Lane.REFLEX_LOCAL
        }
        val score = breakdown.total
        if (userExplicitFast && priorFailureCount == 0 && score < w.deepXHighThreshold) {
            return Lane.FAST
        }
        if (userExplicitDeep) {
            return if (score >= w.deepXHighThreshold) Lane.DEEP_XHIGH else Lane.DEEP_HIGH
        }
        return when {
            score >= w.deepXHighThreshold -> Lane.DEEP_XHIGH
            score >= w.deepHighThreshold -> Lane.DEEP_HIGH
            score >= w.fastThreshold -> Lane.FAST
            else -> if (breakdown.codeOrArch > 0 || hasAttachments || hasScreenContext) Lane.FAST else Lane.REFLEX_LOCAL
        }
    }

    // ---------------- health probe registry ----------------

    fun recordOutcome(
        agent: AgentKind,
        modelId: String,
        durationMs: Long,
        ok: Boolean,
        reason: String = "",
        nowMs: Long = System.currentTimeMillis(),
    ) {
        if (modelId.isBlank()) return
        val key = probeKey(agent, modelId)
        if (ok) {
            probeStates[key] = ProbeState(
                ok = true,
                checkedAtMs = nowMs,
                latencyMs = durationMs.coerceAtLeast(0L),
                failUntilMs = 0L,
                failCount = 0,
                reason = "ok",
            )
            return
        }
        val prev = probeStates[key]
        val fails = (prev?.failCount ?: 0) + 1
        // Exponential cooldown: 5m -> 15m -> 60m (cap)
        val cooldownMs = when (fails) {
            1 -> 5 * 60_000L
            2 -> 15 * 60_000L
            else -> 60 * 60_000L
        }
        probeStates[key] = ProbeState(
            ok = false,
            checkedAtMs = nowMs,
            latencyMs = durationMs.coerceAtLeast(0L),
            failUntilMs = nowMs + cooldownMs,
            failCount = fails,
            reason = reason.ifBlank { "fail" }.take(60),
        )
    }

    fun markExternalCooldown(
        agent: AgentKind,
        modelId: String,
        failUntilMs: Long,
        nowMs: Long = System.currentTimeMillis(),
    ) {
        if (modelId.isBlank() || failUntilMs <= nowMs) return
        val key = probeKey(agent, modelId)
        val existing = probeStates[key]
        if (existing == null || existing.failUntilMs < failUntilMs) {
            probeStates[key] = ProbeState(
                ok = false,
                checkedAtMs = nowMs,
                latencyMs = existing?.latencyMs ?: 0L,
                failUntilMs = failUntilMs,
                failCount = (existing?.failCount ?: 0).coerceAtLeast(1),
                reason = "cooldown",
            )
        }
    }

    fun isHealthy(c: ModelCandidate, nowMs: Long = System.currentTimeMillis()): Boolean {
        if (!c.enabled || c.id.isBlank()) return false
        if (c.isQuotaExhausted()) return false
        val st = probeStates[probeKey(c.agent, c.id)]
        if (st != null && st.failUntilMs > nowMs) return false
        // "jo dikhe woh chale": unverified model allowed only when hub listed it with healthy status
        return c.verified || (c.agent == AgentKind.AGY && st?.ok != false)
    }

    /** True only when model is past cooldown or stale (for optional single canary probe, never spam). */
    fun needsCanaryProbe(
        c: ModelCandidate,
        nowMs: Long = System.currentTimeMillis(),
        staleTtlMs: Long = 30 * 60_000L,
    ): Boolean {
        val st = probeStates[probeKey(c.agent, c.id)] ?: return true
        return if (st.failUntilMs > 0L) st.failUntilMs <= nowMs
        else (nowMs - st.checkedAtMs) >= staleTtlMs
    }

    /** Optional active probe runner (caller passes lightweight canary lambda — zero hardcoded HTTP). */
    suspend fun probeCandidate(
        c: ModelCandidate,
        canary: suspend (ModelCandidate) -> Boolean,
        nowMs: Long = System.currentTimeMillis(),
    ): Boolean {
        val start = System.currentTimeMillis()
        val ok = runCatching { canary(c) }.getOrDefault(false)
        val elapsed = (System.currentTimeMillis() - start).coerceAtLeast(0L)
        recordOutcome(c.agent, c.id, elapsed, ok, if (ok) "probe_ok" else "probe_fail", nowMs)
        return ok
    }

    fun healthyRegistry(
        candidates: List<ModelCandidate>,
        nowMs: Long = System.currentTimeMillis(),
    ): List<ModelCandidate> = candidates.filter { isHealthy(it, nowMs) }

    // ---------------- live Antigravity model role matching ----------------

    private fun isXHigh(c: ModelCandidate): Boolean {
        val lk = c.levelKey.lowercase()
        val t = c.tier.orEmpty().lowercase()
        val d = c.displayName.lowercase()
        val k = c.key.lowercase()
        return lk == "xhigh" || lk == "extra-high" || lk == "extra_high" ||
            "extra high" in t || "xhigh" in t || "extra high" in d ||
            k.endsWith("-xhigh") || k.endsWith("-extra-high")
    }

    private fun isHigh(c: ModelCandidate): Boolean {
        if (isXHigh(c)) return false
        val lk = c.levelKey.lowercase()
        val t = c.tier.orEmpty().lowercase()
        val d = c.displayName.lowercase()
        val k = c.key.lowercase()
        return lk == "high" || t == "high" || "(high)" in d || k.endsWith("-high")
    }

    private fun isFast(c: ModelCandidate): Boolean {
        val d = c.displayName.lowercase()
        val k = c.key.lowercase()
        val lk = c.levelKey.lowercase()
        return "flash" in d || "lite" in d || "mini" in d || "fast" in d ||
            "flash" in k || "lite" in k || lk == "low" || lk == "minimal"
    }

    private fun latencyOf(c: ModelCandidate): Long =
        probeStates[probeKey(c.agent, c.id)]?.takeIf { it.ok }?.latencyMs ?: Long.MAX_VALUE / 2

    fun pickFromLive(
        lane: Lane,
        candidates: List<ModelCandidate>,
        requireImages: Boolean = false,
        nowMs: Long = System.currentTimeMillis(),
    ): ModelCandidate? {
        if (lane == Lane.REFLEX_LOCAL) return null
        val healthy = healthyRegistry(candidates, nowMs).filter {
            !requireImages || it.supportsImages != false
        }
        if (healthy.isEmpty()) return null

        val agy = healthy.filter { it.agent == AgentKind.AGY }
        return when (lane) {
            Lane.FAST -> healthy.filter { isFast(it) }
                .minWithOrNull(compareBy<ModelCandidate> { latencyOf(it) }.thenByDescending { it.quotaRemainingFraction ?: 0.5f })
                ?: agy.firstOrNull { !isXHigh(it) && !isHigh(it) }
                ?: healthy.minByOrNull { latencyOf(it) }
            Lane.DEEP_HIGH -> agy.filter { isHigh(it) }
                .maxByOrNull { it.quotaRemainingFraction ?: 0.5f }
                ?: agy.firstOrNull { it.supportsThinking && !isXHigh(it) }
                ?: healthy.firstOrNull { isHigh(it) }
                ?: healthy.firstOrNull { it.supportsThinking && !isXHigh(it) }
                ?: healthy.firstOrNull()
            Lane.DEEP_XHIGH -> agy.filter { isXHigh(it) }
                .maxByOrNull { it.quotaRemainingFraction ?: 0.5f }
                ?: agy.filter { isHigh(it) }.maxByOrNull { it.quotaRemainingFraction ?: 0.5f }
                ?: healthy.firstOrNull { isXHigh(it) }
                ?: healthy.firstOrNull { isHigh(it) }
                ?: healthy.firstOrNull()
            Lane.REFLEX_LOCAL -> null
        }
    }

    /** Sync live Antigravity registry from AgyChatBackend (never hardcoded). */
    fun updateAgyLiveRegistry(
        models: List<AiModel>,
        quotaOf: (AiModel) -> Float?,
        failedUntil: Map<String, Long>,
        nowMs: Long = System.currentTimeMillis(),
    ) {
        val mapped = models.map { m ->
            val rem = quotaOf(m)
            val until = maxOf(failedUntil[m.id] ?: 0L, failedUntil[m.key] ?: 0L)
            if (until > nowMs) markExternalCooldown(AgentKind.AGY, m.id, until, nowMs)
            ModelCandidate(
                agent = AgentKind.AGY,
                id = m.id,
                key = m.key,
                displayName = m.displayName,
                tier = m.tier,
                levelKey = m.levelKey,
                supportsThinking = m.supportsThinking,
                supportsImages = m.supportsImages,
                quotaRemainingFraction = rem,
                verified = true, // signed-in hub list + quota/fail check
                enabled = true,
            )
        }
        liveAgyCandidates.clear()
        liveAgyCandidates.addAll(mapped)
    }

    fun agyLiveCandidates(): List<ModelCandidate> = liveAgyCandidates.toList()

    // ---------------- main routing decision ----------------

    fun decide(
        prompt: String,
        candidates: List<ModelCandidate> = agyLiveCandidates(),
        hasScreenContext: Boolean = false,
        hasAttachments: Boolean = false,
        stepCount: Int = 1,
        priorFailureCount: Int = 0,
        isOfflineRouteMatch: Boolean = false,
        userExplicitFast: Boolean = false,
        userExplicitDeep: Boolean = false,
        nowMs: Long = System.currentTimeMillis(),
    ): Decision {
        val breakdown = scoreTask(
            prompt = prompt,
            hasScreenContext = hasScreenContext,
            hasAttachments = hasAttachments,
            stepCount = stepCount,
            priorFailureCount = priorFailureCount,
            isOfflineRouteMatch = isOfflineRouteMatch,
        )
        val lane = chooseLane(
            breakdown = breakdown,
            isOfflineRouteMatch = isOfflineRouteMatch,
            hasAttachments = hasAttachments,
            hasScreenContext = hasScreenContext,
            priorFailureCount = priorFailureCount,
            userExplicitFast = userExplicitFast,
            userExplicitDeep = userExplicitDeep,
        )
        val selected = pickFromLive(lane, candidates, requireImages = hasAttachments, nowMs = nowMs)
        val reason = when {
            lane == Lane.REFLEX_LOCAL -> "local_reflex"
            selected == null -> "no_healthy_model_${lane.name.lowercase()}"
            else -> "${lane.name.lowercase()}_score_${breakdown.total}"
        }
        return Decision(
            lane = lane,
            score = breakdown.total,
            breakdown = breakdown,
            selected = selected,
            reason = reason,
        )
    }

    // ---------------- Sabha auto-switch integration ----------------

    /**
     * Picks next healthy agent + model for Sabha auto-switch, honoring
     * enabledAgents, tried set, JiniSabha cooldowns, and health-probe state.
     * Skips agents whose registered candidates are all unhealthy.
     */
    fun pickNextForSabha(
        context: Context,
        currentAgent: AgentKind,
        enabledAgents: Set<AgentKind>,
        triedAgents: Set<AgentKind>,
        lane: Lane,
        extraCandidates: List<ModelCandidate> = emptyList(),
        nowMs: Long = System.currentTimeMillis(),
    ): Pair<AgentKind, ModelCandidate?>? {
        val all = agyLiveCandidates() + extraCandidates
        val order = JiniSabha.fallbackOrder
        val start = order.indexOf(currentAgent).coerceAtLeast(0)
        val rotated = (1..order.size).map { order[(start + it) % order.size] }
        for (agent in rotated) {
            if (agent == currentAgent || agent !in enabledAgents || agent in triedAgents) continue
            if (JiniSabha.coolingReason(context, agent) != null) continue
            val agentCandidates = all.filter { it.agent == agent }
            if (agentCandidates.isNotEmpty()) {
                val picked = pickFromLive(lane, agentCandidates, nowMs = nowMs) ?: continue
                return agent to picked
            }
            return agent to null
        }
        return null
    }

    // ---------------- strict minimal telemetry ----------------

    fun markTurnStart(key: String, nowMs: Long = System.currentTimeMillis()) {
        if (key.isNotBlank()) turnStartMs[key] = nowMs
    }

    fun rekeyTurnStart(from: String, to: String) {
        if (from.isBlank() || to.isBlank() || from == to) return
        val started = turnStartMs.remove(from) ?: return
        turnStartMs[to] = started
    }

    fun consumeTurnDurationMs(key: String, nowMs: Long = System.currentTimeMillis()): Long {
        val start = turnStartMs.remove(key) ?: return 0L
        return (nowMs - start).coerceAtLeast(0L)
    }

    /** Build strict 3-field telemetry JSON: SIRF model + samay (ms) + safal (ok). */
    fun telemetryRowJson(modelId: String?, durationMs: Long, ok: Boolean): String =
        JSONObject()
            .put("model", sanitizeModelId(modelId))
            .put("ms", durationMs.coerceAtLeast(0L))
            .put("ok", ok)
            .toString()

    /** Local file only — prompt/text/args/errors kabhi log nahi. */
    fun recordModelTelemetry(context: Context, modelId: String?, durationMs: Long, ok: Boolean) {
        runCatching {
            val dir = File(context.filesDir, "jini-telemetry").apply { mkdirs() }
            val file = File(dir, "model-router.jsonl")
            if (file.length() > 512 * 1024) {
                val lines = file.readLines()
                file.writeText(lines.drop(lines.size / 2).joinToString("\n") + "\n")
            }
            file.appendText(telemetryRowJson(modelId, durationMs, ok) + "\n")
        }
    }

    fun clearForTest() {
        probeStates.clear()
        liveAgyCandidates.clear()
        turnStartMs.clear()
    }
}
