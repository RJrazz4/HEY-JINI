package ai.antigem.jini.core

/**
 * Jini ka dimaag (boss layer). Phase 2 me mera-agent ka :core yahan
 * toolchain upgrade ke saath aayega; abhi ye asal entry point hai jise
 * app aur jini-ipc dono use karte hain — khaali folder nahi.
 */
object JiniBrain {

    /** Default bhasha. Hinglish pakka, baaki i18n/ se. */
    const val DEFAULT_LANGUAGE: String = "hinglish"

    /** Listen · Think · Act · Explore — app ka vaada. */
    val pillars: List<String> = listOf("Listen", "Think", "Act", "Explore")

    fun greeting(language: String = DEFAULT_LANGUAGE): String = when (language) {
        "hi" -> "नमस्ते! मैं जिनी हूँ, बोलिए क्या करना है?"
        "en" -> "Hey! I am Jini, tell me what to do."
        else -> "Hey! Main Jini hoon, bolo kya karna hai?"
    }
}
