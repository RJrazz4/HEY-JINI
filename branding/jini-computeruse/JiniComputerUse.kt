package ai.antigem.jini.computeruse

import android.content.Context
import android.content.Intent
import android.net.Uri

/**
 * HEY JINI Computer-Use fix (Hero, 31 Dec 2026).
 *
 * Jad (31 Dec screenshot): "WhatsApp open karo" par model app-list /
 * settings me bhatak gaya aur bola "seedha access nahi hai" — kyunki
 * app kholna model ke bharose tha, deterministic REFLEX route tha hi
 * nahi. Cursor overlay ka hisaab code tha par apply-branding me wired
 * nahi tha (grep Cursor = 0), isliye screen par moving cursor dikha
 * hi nahi.
 *
 * Ye file woh paanch fix ek jagah rakhti hai:
 *  1. REFLEX app-open: jaana-pehchana app naam -> seedha launch intent,
 *     model ko poochha hi nahi jata. WhatsApp = com.whatsapp.
 *  2. Dono screen: MAIN (asli screen, moving cursor + voice) aur
 *     VIRTUAL (phone lock / Hero busy ho to background display).
 *     Ek hi task engine, screen sirf surface hai.
 *  3. Hey Jini wake gate: wake shabd mile tabhi sunna shuru.
 *  4. Task lease: kaam pura + proof verify hue bina offline nahi.
 *  5. Khud code badalna: branch + checkpoint + test pass ke baad hi
 *     aage; push/install/delete/paisa/message = Hero ki 1-tap haan
 *     (AGENTS.md niyam 4).
 */

// ---------------------------------------------------------------------
// 1) REFLEX app-open router — model se pehle, hamesha
// ---------------------------------------------------------------------

object JiniAppLauncher {

    /** Naam -> package. Naya app yahan judta hai, model guess nahi karta. */
    val KNOWN_APPS: Map<String, String> = mapOf(
        "whatsapp" to "com.whatsapp",
        "youtube" to "com.google.android.youtube",
        "chrome" to "com.android.chrome",
        "gmail" to "com.google.android.gm",
        "telegram" to "org.telegram.messenger",
        "instagram" to "com.instagram.android",
        "facebook" to "com.facebook.katana",
        "camera" to "com.android.camera2",
        "settings" to "com.android.settings",
        "phonepe" to "com.phonepe.app",
    )

    private val OPEN_WORDS = listOf(
        "kholo", "khol", "open", "chalao", "chala", "launch", "start karo", "shuru karo",
    )

    data class OpenRequest(val appName: String, val packageName: String)

    /**
     * "WhatsApp open karo" / "whatsapp kholo" -> OpenRequest.
     * App naam na mile ya open-shabd na ho -> null (tab model sochega).
     * Ye jaanch model call se PEHLE chalti hai — yahi WhatsApp fix hai.
     */
    fun parseOpenRequest(text: String): OpenRequest? {
        val low = text.lowercase()
        if (OPEN_WORDS.none { low.contains(it) }) return null
        val hit = KNOWN_APPS.entries.firstOrNull { low.contains(it.key) } ?: return null
        return OpenRequest(hit.key, hit.value)
    }

    /**
     * Asal launch. Kram: (a) launch intent, (b) deep-link fallback
     * (WhatsApp ke liye wa.me), (c) sachhi nakami — jhootha "khul gaya"
     * kabhi nahi. Caller foreground package verify karke hi hara dikhaye.
     */
    fun launch(context: Context, req: OpenRequest): Boolean {
        val pm = context.packageManager
        val intent = pm.getLaunchIntentForPackage(req.packageName)
        if (intent != null) {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            runCatching { context.startActivity(intent) }.onSuccess { return true }
        }
        if (req.packageName == "com.whatsapp") {
            val web = Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/"))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            return runCatching { context.startActivity(web) }.isSuccess
        }
        return false
    }

    /** Khula ya nahi — foreground package hi saboot hai, daava nahi. */
    fun verifyOpened(foregroundPackage: String?, req: OpenRequest): Boolean =
        foregroundPackage == req.packageName
}

// ---------------------------------------------------------------------
// 2) Dono screen — MAIN moving cursor / VIRTUAL lock-screen kaam
// ---------------------------------------------------------------------

object JiniScreenRouter {

    enum class Surface { MAIN, VIRTUAL }

    /**
     * Faisla:
     * - Hero dekh raha hai (screen on, unlock) -> MAIN: cursor chalega,
     *   voice bolegi, tap ring dikhega (OVERLAY-VOICE-TAP-SPEC).
     * - Phone lock hai ya Hero ne background bola -> VIRTUAL: kaam
     *   virtual display par, asli screen khaali.
     * - Virtual uplabdh nahi (shell/Shizuku nahi) aur screen lock hai
     *   -> kaam ruke, sach batao; chup-chaap MAIN par mat ghuso.
     * null = abhi koi surface nahi, task lease me pending rahega.
     */
    fun choose(
        screenOn: Boolean,
        locked: Boolean,
        heroAskedBackground: Boolean,
        virtualAvailable: Boolean,
    ): Surface? = when {
        heroAskedBackground && virtualAvailable -> Surface.VIRTUAL
        locked && virtualAvailable -> Surface.VIRTUAL
        locked -> null
        screenOn -> Surface.MAIN
        virtualAvailable -> Surface.VIRTUAL
        else -> null
    }
}

// ---------------------------------------------------------------------
// 3) Hey Jini wake gate
// ---------------------------------------------------------------------

object JiniWakeGate {

    private val WAKE_PHRASES = listOf("hey jini", "he jini", "ae jini", "jini suno", "jini")

    /**
     * Wake shabd ke baad ka kaam nikalo. "Hey Jini, WhatsApp kholo"
     * -> "whatsapp kholo". Sirf "Hey Jini" -> "" (sun raha hoon, bolo).
     * Wake na mile -> null (chup raho, har baat par mat jaago).
     * Asal sunna foreground service + on-device keyword engine karega;
     * ye gate uske transcript par lagta hai taaki galat jaag na ho.
     */
    fun commandAfterWake(transcript: String): String? {
        val low = transcript.lowercase().trim()
        for (phrase in WAKE_PHRASES) {
            val idx = low.indexOf(phrase)
            if (idx >= 0) {
                return low.substring(idx + phrase.length)
                    .trim(' ', ',', '.', '!', ':', '-')
            }
        }
        return null
    }
}

// ---------------------------------------------------------------------
// 4) Task lease — kaam pura hue bina offline nahi
// ---------------------------------------------------------------------

object JiniTaskLease {

    enum class State { QUEUED, RUNNING, VERIFYING, DONE, FAILED, USER_STOPPED }

    /**
     * Offline jaane ki shart: state DONE (proof verify ke saath) ya
     * USER_STOPPED (Hero ne khud roka). RUNNING/VERIFYING me service
     * band karna = kaam adhoora chhodna — mana hai. FAILED par bhi
     * pehle Hero ko sach batao, phir hi offline.
     */
    fun mayGoOffline(state: State, proofVerified: Boolean, heroToldTruth: Boolean): Boolean =
        when (state) {
            State.DONE -> proofVerified
            State.USER_STOPPED -> true
            State.FAILED -> heroToldTruth
            State.QUEUED, State.RUNNING, State.VERIFYING -> false
        }

    /** Agla state; DONE sirf proof ke saath, warna VERIFYING me atka rahe. */
    fun next(state: State, workFinished: Boolean, proofVerified: Boolean): State = when {
        state == State.RUNNING && workFinished && proofVerified -> State.DONE
        state == State.RUNNING && workFinished -> State.VERIFYING
        state == State.VERIFYING && proofVerified -> State.DONE
        state == State.QUEUED -> State.RUNNING
        else -> state
    }
}

// ---------------------------------------------------------------------
// 5) Khud code badalna — power ke saath bandish
// ---------------------------------------------------------------------

object JiniSelfPatch {

    enum class Gate { AUTO, HERO_TAP }

    /**
     * Auto (bina poochhe): padhna, branch par patch, build, test, draft.
     * Hero 1-tap: push, install, delete, paisa, message bhejna,
     * system change (AGENTS.md niyam 4 — Hero ka hi pakka niyam).
     * Har patch se pehle checkpoint backup lazmi; test fail = rollback,
     * aadha code kabhi live nahi.
     */
    fun gateFor(action: String): Gate {
        val a = action.lowercase()
        val heroActions = listOf(
            "push", "install", "delete", "uninstall", "payment", "paisa",
            "send message", "message bhejo", "system change", "format",
        )
        return if (heroActions.any { a.contains(it) }) Gate.HERO_TAP else Gate.AUTO
    }

    /** Patch aage badhe tabhi jab checkpoint + test dono pakke hon. */
    fun mayApply(checkpointSaved: Boolean, testsPassed: Boolean, gate: Gate, heroApproved: Boolean): Boolean =
        checkpointSaved && testsPassed && (gate == Gate.AUTO || heroApproved)
}
