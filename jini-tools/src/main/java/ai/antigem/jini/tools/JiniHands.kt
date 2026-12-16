package ai.antigem.jini.tools

/**
 * Jini ke haath: phone-level actions. Audit ke hisaab se mera-agent me
 * tools/ Android module nahi tha — phone-control :app ke andar tha.
 * Phase 2 me wahi hisse kaat kar yahan aayenge. Har action ka naam aur
 * khatra-level yahin register hota hai taaki Ask-First gate (jini-ipc)
 * bina guess kiye faisla le sake.
 */
enum class RiskLevel { AUTO, ASK_FIRST }

data class JiniAction(val id: String, val risk: RiskLevel)

object JiniHands {
    val actions: List<JiniAction> = listOf(
        JiniAction("read_screen", RiskLevel.AUTO),
        JiniAction("open_app", RiskLevel.AUTO),
        JiniAction("delete_file", RiskLevel.ASK_FIRST),
        JiniAction("send_message", RiskLevel.ASK_FIRST),
        JiniAction("change_system_setting", RiskLevel.ASK_FIRST),
    )

    fun riskOf(actionId: String): RiskLevel =
        actions.firstOrNull { it.id == actionId }?.risk ?: RiskLevel.ASK_FIRST
}
