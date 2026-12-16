package ai.antigem.jini.ipc

import ai.antigem.jini.tools.JiniHands
import ai.antigem.jini.tools.RiskLevel

/**
 * Boss–worker bridge + Ask-First safety gate (Phase 3 ka dil, pillar
 * abhi se asal code ke saath). Approval logic locked hai: padhna,
 * khojna, code, build, test, draft = auto; delete, git push, paisa,
 * message bhejna, system change = 1-tap approval. Pre-approved rule
 * user bana de to wohi chalta hai.
 */
object AskFirstGate {

    private val alwaysAsk: Set<String> = setOf(
        "delete_file", "git_push", "payment", "send_message",
        "change_system_setting",
    )

    /** @return true agar kaam bina tap ke chal sakta hai. */
    fun canRunAutomatically(actionId: String, preApproved: Set<String> = emptySet()): Boolean {
        if (actionId in preApproved) return true
        if (actionId in alwaysAsk) return false
        return JiniHands.riskOf(actionId) == RiskLevel.AUTO
    }
}

/** Voice/chat goal ko worker (agy_ide_bridge / terminal) tak bhejne ka rasta. */
data class JiniGoal(val text: String, val language: String = "hinglish")
