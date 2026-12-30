package ai.heyjini.branding.overlay

import kotlin.math.hypot
import kotlin.math.min

/**
 * Jini mouse-cursor overlay — Hero order 30 Dec 2026.
 *
 * Badi company ke agents jaisa: cursor screen par chal kar tap/type
 * jagah tak jata hai, screen padhte samay scan sweep dikhta hai.
 * Ye file sirf animation ka hisaab (pure logic) rakhti hai taaki
 * bina Android ke test ho sake; asal drawing overlay view karega
 * jo in values ko padh kar cursor/ring/scan banayega.
 *
 * Niyam (docs/OVERLAY-VOICE-TAP-SPEC.md):
 * - Teleport kabhi nahi: hamesha smooth ease-in-out slide.
 * - Slide 300–700ms, doori ke hisaab se.
 * - Ring pulse aur tap ek hi point par.
 * - Scan sweep <1s, private screen par band.
 * - Rang sach bataye, jhootha "ho gaya" kabhi nahi.
 */
object JiniCursorOverlay {

    enum class CursorState { MOVING, SCANNING, TAPPED, PAUSED, STOPPED, HIDDEN }

    /** Rang sach: neela ja raha/dekh raha, hara ho gaya, peela ruka, laal band. */
    fun colorFor(state: CursorState): String = when (state) {
        CursorState.MOVING, CursorState.SCANNING -> "#2196F3" // neela
        CursorState.TAPPED -> "#4CAF50"                        // hara
        CursorState.PAUSED -> "#FFC107"                        // peela
        CursorState.STOPPED -> "#F44336"                       // laal
        CursorState.HIDDEN -> "#00000000"                      // gayab
    }

    /**
     * Slide ka samay: chhoti doori 300ms, badi doori zyada,
     * par kabhi 700ms se upar nahi (user ko intezaar na lage).
     */
    fun slideDurationMs(fromX: Float, fromY: Float, toX: Float, toY: Float): Long {
        val dist = hypot(toX - fromX, toY - fromY)
        if (dist < 1f) return 0L // wahi jagah, slide nahi chahiye
        val ms = 300f + dist * 0.25f
        return min(ms, 700f).toLong()
    }

    /** Ease-in-out cubic: shuru dheere, beech tez, ant dheere. t 0..1. */
    fun easeInOut(t: Float): Float {
        val x = t.coerceIn(0f, 1f)
        return if (x < 0.5f) 4f * x * x * x
        else 1f - ((-2f * x + 2f).let { it * it * it }) / 2f
    }

    /** Slide ke beech cursor ki jagah. progress 0..1. */
    fun cursorAt(
        fromX: Float, fromY: Float, toX: Float, toY: Float, progress: Float
    ): Pair<Float, Float> {
        val e = easeInOut(progress)
        return Pair(fromX + (toX - fromX) * e, fromY + (toY - fromY) * e)
    }

    /**
     * Tap ring pulse: 2 baar phail kar gayab.
     * progress 0..1 par ring ka radius (dp) aur alpha (0..1).
     * Ring hamesha tap point par hi banta hai — jagah caller deta hai,
     * yahan sirf size/alpha ka hisaab hai taaki alag jagah ban hi na sake.
     */
    fun ringPulse(progress: Float): Pair<Float, Float> {
        val p = progress.coerceIn(0f, 1f)
        val cycle = (p * 2f) % 1f           // do pulse
        val radiusDp = 12f + cycle * 36f    // 12dp se 48dp tak phailta hai
        val alpha = 1f - cycle              // phailte hue halka
        return Pair(radiusDp, alpha)
    }

    /**
     * Scan sweep: screen padhte samay upar se neeche halki line.
     * progress 0..1 par line ki Y jagah (screen height ke hisse me).
     * Kul samay 900ms se kam rakho (spec: <1s).
     */
    const val SCAN_DURATION_MS = 900L

    fun scanLineY(progress: Float): Float = easeInOut(progress)

    /** Private/OTP/banking screen par overlay + scan dono band. */
    fun shouldHide(isPrivateScreen: Boolean): Boolean = isPrivateScreen

    /** Idle me cursor gayab — battery bache, screen saaf rahe. */
    fun stateWhenIdle(hasActiveTask: Boolean): CursorState =
        if (hasActiveTask) CursorState.MOVING else CursorState.HIDDEN
}
