package ai.antigem.jini.overlay

import kotlin.math.hypot
import kotlin.math.min

/**
 * Jini mouse-cursor overlay — Hero order 30 Dec 2026.
 *
 * Pure animation/geometry logic (bina Android ke testable).
 * Asal drawing JiniCursorView karega aur WindowManager lifecycle +
 * voice sync + SYSTEM_ALERT_WINDOW flow JiniOverlayService sambhalega.
 *
 * Niyam (docs/OVERLAY-VOICE-TAP-SPEC.md):
 * - Teleport kabhi nahi: hamesha smooth ease-in-out slide.
 * - Slide 300–700ms, doori ke hisaab se.
 * - Ring pulse aur tap ek hi point par.
 * - Scan sweep <1s (900ms), private screen par band.
 * - Floating Pages button ke upar cursor kabhi na ruke.
 * - Rang sach bataye, jhootha "ho gaya" kabhi nahi.
 */
object JiniCursorOverlay {

    enum class CursorState { MOVING, SCANNING, TYPING, TAPPED, PAUSED, STOPPED, HIDDEN }

    const val SCAN_DURATION_MS = 900L
    const val RING_DURATION_MS = 420L
    const val CARET_BLINK_MS = 500L

    /** Rang sach: neela ja raha/dekh raha/type, hara ho gaya, peela ruka, laal band. */
    fun colorFor(state: CursorState): String = when (state) {
        CursorState.MOVING, CursorState.SCANNING, CursorState.TYPING -> "#2196F3"
        CursorState.TAPPED -> "#4CAF50"
        CursorState.PAUSED -> "#FFC107"
        CursorState.STOPPED -> "#F44336"
        CursorState.HIDDEN -> "#00000000"
    }

    /** Slide ka samay: chhoti doori 300ms, badi doori zyada, max 700ms. */
    fun slideDurationMs(fromX: Float, fromY: Float, toX: Float, toY: Float): Long {
        val dist = hypot(toX - fromX, toY - fromY)
        if (dist < 1f) return 0L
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
        fromX: Float, fromY: Float, toX: Float, toY: Float, progress: Float,
    ): Pair<Float, Float> {
        val e = easeInOut(progress)
        return Pair(fromX + (toX - fromX) * e, fromY + (toY - fromY) * e)
    }

    /** Tap ring pulse: 2 baar phail kar gayab (radiusDp, alpha). */
    fun ringPulse(progress: Float): Pair<Float, Float> {
        val p = progress.coerceIn(0f, 1f)
        val cycle = (p * 2f) % 1f
        val radiusDp = 12f + cycle * 36f
        val alpha = 1f - cycle
        return Pair(radiusDp, alpha)
    }

    /** Typing caret blink: har 500ms on/off. */
    fun caretVisible(elapsedMs: Long): Boolean =
        ((elapsedMs.coerceAtLeast(0L) / CARET_BLINK_MS) % 2L) == 0L

    /** Scan sweep line Y (0..1 fraction of screen height), <1s. */
    fun scanLineY(progress: Float): Float = easeInOut(progress)

    /** Private/OTP/banking screen par overlay + scan dono band. */
    fun shouldHide(isPrivateScreen: Boolean): Boolean = isPrivateScreen

    /** Idle me cursor gayab — battery bache, screen saaf rahe. */
    fun stateWhenIdle(hasActiveTask: Boolean): CursorState =
        if (hasActiveTask) CursorState.MOVING else CursorState.HIDDEN

    /**
     * Cursor ko floating Pages button ke upar rukne se roko.
     * Agar (x, y) protected rect ke andar aata hai to usko closest
     * safe edge (left ya top) ke bahar margin ke saath nudge karta hai.
     */
    fun avoidProtectedRect(
        x: Float,
        y: Float,
        rectLeft: Float,
        rectTop: Float,
        rectRight: Float,
        rectBottom: Float,
        marginPx: Float = 16f,
    ): Pair<Float, Float> {
        if (x !in rectLeft..rectRight || y !in rectTop..rectBottom) return x to y
        val safeX = (rectLeft - marginPx).coerceAtLeast(0f)
        val safeY = (rectTop - marginPx).coerceAtLeast(0f)
        val distLeft = x - rectLeft
        val distTop = y - rectTop
        return if (distLeft <= distTop) safeX to y else x to safeY
    }
}
