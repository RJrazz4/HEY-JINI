package ai.antigem.jini.overlay

import android.animation.Animator
import android.animation.AnimatorListenerAdapter
import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Shader
import android.view.View
import android.view.animation.LinearInterpolator
import kotlin.math.max

/**
 * Asal Android Canvas View for HEY JINI computer-use cursor overlay.
 *
 * Pure rendering driven by JiniCursorOverlay math:
 * - Smooth ease-in-out slide (never teleports)
 * - Dual expanding tap ring pulse centered at exact tap coordinates
 * - Blinking caret while typing
 * - <1s scan sweep line + soft highlight band when reading screen
 * - Zero idle redraws (stops all animators + hides when idle/private)
 */
class JiniCursorView(context: Context) : View(context) {

    private val density = context.resources.displayMetrics.density
    private fun dp(v: Float): Float = v * density

    private var state: JiniCursorOverlay.CursorState = JiniCursorOverlay.CursorState.HIDDEN
    private var cursorX: Float = dp(48f)
    private var cursorY: Float = dp(120f)
    private var ringX: Float = 0f
    private var ringY: Float = 0f
    private var ringProgress: Float = -1f
    private var scanProgress: Float = -1f
    private var typingStartMs: Long = 0L
    private var caretOn: Boolean = false

    /** Optional protected rect (e.g. floating Pages button) the cursor must not park on. */
    @Volatile var protectedRect: RectF? = null

    private var slideAnimator: ValueAnimator? = null
    private var ringAnimator: ValueAnimator? = null
    private var scanAnimator: ValueAnimator? = null
    private val caretTicker = object : Runnable {
        override fun run() {
            if (state != JiniCursorOverlay.CursorState.TYPING) return
            caretOn = JiniCursorOverlay.caretVisible(System.currentTimeMillis() - typingStartMs)
            invalidate()
            postDelayed(this, JiniCursorOverlay.CARET_BLINK_MS / 2)
        }
    }

    private val cursorFillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
    }
    private val cursorStrokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(2f)
        strokeJoin = Paint.Join.ROUND
        color = Color.WHITE
    }
    private val cursorShadowPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
        color = Color.argb(90, 0, 0, 0)
    }
    private val ringPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(3f)
    }
    private val scanLinePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
        color = Color.parseColor("#2196F3")
    }
    private val scanGlowPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
    }
    private val caretPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(2.5f)
        strokeCap = Paint.Cap.ROUND
        color = Color.parseColor("#2196F3")
    }
    private val arrowPath = Path()

    init {
        isClickable = false
        isFocusable = false
        importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_NO
        visibility = GONE
    }

    fun currentPosition(): Pair<Float, Float> = cursorX to cursorY

    private fun safePoint(x: Float, y: Float): Pair<Float, Float> {
        val r = protectedRect ?: return x to y
        return JiniCursorOverlay.avoidProtectedRect(x, y, r.left, r.top, r.right, r.bottom, dp(12f))
    }

    fun slideTo(toX: Float, toY: Float, onArrived: (() -> Unit)? = null) {
        val (safeX, safeY) = safePoint(toX, toY)
        slideAnimator?.cancel()
        val fromX = cursorX
        val fromY = cursorY
        val dur = JiniCursorOverlay.slideDurationMs(fromX, fromY, safeX, safeY)
        state = JiniCursorOverlay.CursorState.MOVING
        visibility = VISIBLE
        if (dur <= 0L) {
            cursorX = safeX
            cursorY = safeY
            invalidate()
            onArrived?.invoke()
            return
        }
        slideAnimator = ValueAnimator.ofFloat(0f, 1f).apply {
            duration = dur
            interpolator = LinearInterpolator()
            addUpdateListener { anim ->
                val (nx, ny) = JiniCursorOverlay.cursorAt(
                    fromX, fromY, safeX, safeY, anim.animatedValue as Float
                )
                cursorX = nx
                cursorY = ny
                invalidate()
            }
            addListener(object : AnimatorListenerAdapter() {
                private var cancelled = false
                override fun onAnimationCancel(animation: Animator) { cancelled = true }
                override fun onAnimationEnd(animation: Animator) {
                    if (!cancelled) {
                        cursorX = safeX
                        cursorY = safeY
                        invalidate()
                        onArrived?.invoke()
                    }
                }
            })
            start()
        }
    }

    fun playTapRing(atX: Float, atY: Float, onDone: (() -> Unit)? = null) {
        ringAnimator?.cancel()
        ringX = atX
        ringY = atY
        ringProgress = 0f
        visibility = VISIBLE
        ringAnimator = ValueAnimator.ofFloat(0f, 1f).apply {
            duration = JiniCursorOverlay.RING_DURATION_MS
            interpolator = LinearInterpolator()
            addUpdateListener { anim ->
                ringProgress = anim.animatedValue as Float
                invalidate()
            }
            addListener(object : AnimatorListenerAdapter() {
                private var cancelled = false
                override fun onAnimationCancel(animation: Animator) { cancelled = true }
                override fun onAnimationEnd(animation: Animator) {
                    ringProgress = -1f
                    invalidate()
                    if (!cancelled) onDone?.invoke()
                }
            })
            start()
        }
    }

    fun showScanSweep(onDone: (() -> Unit)? = null) {
        scanAnimator?.cancel()
        state = JiniCursorOverlay.CursorState.SCANNING
        scanProgress = 0f
        visibility = VISIBLE
        scanAnimator = ValueAnimator.ofFloat(0f, 1f).apply {
            duration = JiniCursorOverlay.SCAN_DURATION_MS
            interpolator = LinearInterpolator()
            addUpdateListener { anim ->
                scanProgress = anim.animatedValue as Float
                invalidate()
            }
            addListener(object : AnimatorListenerAdapter() {
                override fun onAnimationEnd(animation: Animator) {
                    scanProgress = -1f
                    invalidate()
                    onDone?.invoke()
                }
            })
            start()
        }
    }

    fun showTypingAt(x: Float, y: Float) {
        slideTo(x, y) {
            state = JiniCursorOverlay.CursorState.TYPING
            typingStartMs = System.currentTimeMillis()
            caretOn = true
            removeCallbacks(caretTicker)
            post(caretTicker)
            invalidate()
        }
    }

    fun setStateColor(newState: JiniCursorOverlay.CursorState) {
        state = newState
        if (newState != JiniCursorOverlay.CursorState.TYPING) {
            removeCallbacks(caretTicker)
            caretOn = false
        }
        if (newState == JiniCursorOverlay.CursorState.HIDDEN) {
            hideAndStop()
        } else {
            visibility = VISIBLE
            invalidate()
        }
    }

    fun hideAndStop() {
        slideAnimator?.cancel()
        ringAnimator?.cancel()
        scanAnimator?.cancel()
        removeCallbacks(caretTicker)
        ringProgress = -1f
        scanProgress = -1f
        caretOn = false
        state = JiniCursorOverlay.CursorState.HIDDEN
        visibility = GONE
        invalidate()
    }

    override fun onDetachedFromWindow() {
        hideAndStop()
        super.onDetachedFromWindow()
    }

    override fun onDraw(canvas: Canvas) {
        if (state == JiniCursorOverlay.CursorState.HIDDEN && ringProgress < 0f && scanProgress < 0f) return
        val w = max(width, 1).toFloat()
        val h = max(height, 1).toFloat()

        // 1) Scan sweep line + subtle translucent highlight band (<1s)
        if (scanProgress in 0f..1f) {
            val y = JiniCursorOverlay.scanLineY(scanProgress) * h
            val bandH = dp(72f)
            scanGlowPaint.shader = LinearGradient(
                0f, y - bandH, 0f, y,
                intArrayOf(Color.TRANSPARENT, Color.argb(65, 33, 150, 243)),
                null,
                Shader.TileMode.CLAMP,
            )
            canvas.drawRect(0f, y - bandH, w, y, scanGlowPaint)
            canvas.drawRect(0f, y - dp(2f), w, y + dp(1.5f), scanLinePaint)
        }

        // 2) Dual tap ring pulse centered at exact tap point
        if (ringProgress in 0f..1f) {
            val (radiusDp, alpha) = JiniCursorOverlay.ringPulse(ringProgress)
            val baseColor = Color.parseColor(
                JiniCursorOverlay.colorFor(
                    if (state == JiniCursorOverlay.CursorState.HIDDEN) JiniCursorOverlay.CursorState.MOVING
                    else state
                )
            )
            ringPaint.color = Color.argb(
                (alpha.coerceIn(0f, 1f) * 230f).toInt(),
                Color.red(baseColor),
                Color.green(baseColor),
                Color.blue(baseColor),
            )
            canvas.drawCircle(ringX, ringY, dp(radiusDp), ringPaint)
            // Exact center pinpoint dot
            val dotAlpha = (alpha.coerceIn(0f, 1f) * 180f).toInt()
            cursorFillPaint.color = Color.argb(dotAlpha, Color.red(baseColor), Color.green(baseColor), Color.blue(baseColor))
            canvas.drawCircle(ringX, ringY, dp(4f), cursorFillPaint)
        }

        // 3) Arrow cursor + optional blinking typing caret
        if (state != JiniCursorOverlay.CursorState.HIDDEN) {
            val tipX = cursorX
            val tipY = cursorY
            val fill = Color.parseColor(JiniCursorOverlay.colorFor(state))
            arrowPath.reset()
            arrowPath.moveTo(tipX, tipY)
            arrowPath.lineTo(tipX, tipY + dp(24f))
            arrowPath.lineTo(tipX + dp(6.5f), tipY + dp(18.5f))
            arrowPath.lineTo(tipX + dp(11.5f), tipY + dp(28f))
            arrowPath.lineTo(tipX + dp(15.5f), tipY + dp(26f))
            arrowPath.lineTo(tipX + dp(10.5f), tipY + dp(16.5f))
            arrowPath.lineTo(tipX + dp(18.5f), tipY + dp(16.5f))
            arrowPath.close()

            canvas.save()
            canvas.translate(dp(1.5f), dp(2f))
            canvas.drawPath(arrowPath, cursorShadowPaint)
            canvas.restore()

            cursorFillPaint.color = fill
            canvas.drawPath(arrowPath, cursorFillPaint)
            canvas.drawPath(arrowPath, cursorStrokePaint)

            if (state == JiniCursorOverlay.CursorState.TYPING && caretOn) {
                canvas.drawLine(tipX - dp(4f), tipY - dp(10f), tipX - dp(4f), tipY + dp(10f), caretPaint)
            }
        }
    }
}
