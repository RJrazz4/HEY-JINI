package ai.antigem.jini.overlay

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.RectF
import android.graphics.drawable.GradientDrawable
import android.hardware.input.InputManager
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.util.Log
import android.util.TypedValue
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import ai.antigem.data.jarvis.JarvisPreferences
import ai.antigem.data.jarvis.JarvisVoice
import ai.antigem.jini.hybrid.JiniApprovalStore
import ai.antigem.jini.hybrid.JiniGate
import ai.antigem.jini.reliability.JiniTelemetry
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.min

/**
 * HEY JINI Overlay Service — asal WindowManager overlay (Hero order 30 Dec 2026).
 *
 * - Cursor/scan full-screen non-touchable layer (Android 12+ passThroughAlpha <= 0.8)
 * - Chhota interactive status pill (tap = pause, long-press = stop)
 * - SYSTEM_ALERT_WINDOW permission check + Settings intent flow (crash-safe)
 * - Voice sync: voice pehle khatm, tap baad me — ulta kabhi nahi
 * - Private/OTP/banking screen par cursor + scan + private text turant band
 */
class JiniOverlayService : Service() {

    private val mainHandler = Handler(Looper.getMainLooper())
    private var wm: WindowManager? = null
    private var cursorView: JiniCursorView? = null
    private var pillContainer: LinearLayout? = null
    private var pillDot: View? = null
    private var pillText: TextView? = null
    private var hideRunnable: Runnable? = null

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        startForegroundSafe()
        ensureWindows()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            triggerStop(applicationContext, "User ne band kiya")
            stopSelf()
            return START_NOT_STICKY
        }
        ensureWindows()
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        hideRunnable?.let { mainHandler.removeCallbacks(it) }
        removeWindows()
        serviceScope.cancel()
        if (instance === this) instance = null
        super.onDestroy()
    }

    private fun startForegroundSafe() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            if (nm.getNotificationChannel(CHANNEL_ID) == null) {
                nm.createNotificationChannel(
                    NotificationChannel(
                        CHANNEL_ID,
                        "HEY JINI Cursor",
                        NotificationManager.IMPORTANCE_LOW,
                    ).apply {
                        description = "Live cursor aur status dikhata hai"
                        setShowBadge(false)
                    }
                )
            }
        }
        val stopIntent = Intent(this, JiniOverlayService::class.java).setAction(ACTION_STOP)
        val stopPi = PendingIntent.getService(
            this,
            0,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0,
        )
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        val notif = builder
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("HEY JINI saamne kaam kar raha hai")
            .setContentText("Rukne ke liye tap karo")
            .setOngoing(true)
            .setContentIntent(stopPi)
            .build()
        runCatching {
            if (Build.VERSION.SDK_INT >= 34) {
                startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
            } else {
                startForeground(NOTIF_ID, notif)
            }
        }.onFailure {
            Log.w(TAG, "startForeground failed: ${it.message}")
        }
    }

    private fun overlayWindowType(): Int =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

    /** Android 12+ lets touches pass through another app's overlay only at <= maxOpacity (0.8). */
    private fun passThroughAlpha(): Float {
        if (Build.VERSION.SDK_INT < 31) return 1f
        val max = runCatching {
            getSystemService(InputManager::class.java).maximumObscuringOpacityForTouch
        }.getOrDefault(0.8f)
        return min(0.8f, max)
    }

    private fun dp(v: Float): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, resources.displayMetrics).toInt()

    private fun ensureWindows() {
        if (!hasOverlayPermission(this)) {
            JiniTelemetry.log(this, "overlay_no_permission", "SYSTEM_ALERT_WINDOW")
            stopSelf()
            return
        }
        val windowManager = wm ?: getSystemService(WindowManager::class.java).also { wm = it }
        if (cursorView == null) {
            val view = JiniCursorView(this)
            val lp = WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.MATCH_PARENT,
                overlayWindowType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
                    WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT,
            ).apply {
                gravity = Gravity.TOP or Gravity.START
                alpha = passThroughAlpha()
            }
            runCatching {
                windowManager.addView(view, lp)
                cursorView = view
            }.onFailure {
                Log.w(TAG, "cursor window add fail: ${it.message}")
                JiniTelemetry.log(this, "overlay_add_fail", it.javaClass.simpleName)
                stopSelf()
                return
            }
        }
        if (pillContainer == null) {
            val dot = View(this).apply {
                layoutParams = LinearLayout.LayoutParams(dp(10f), dp(10f)).apply {
                    marginEnd = dp(8f)
                }
                background = GradientDrawable().apply {
                    shape = GradientDrawable.OVAL
                    setColor(Color.parseColor("#2196F3"))
                }
            }
            val label = TextView(this).apply {
                text = "Jini taiyaar"
                setTextColor(Color.WHITE)
                textSize = 12.5f
                maxLines = 1
            }
            val pill = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(12f), dp(7f), dp(14f), dp(7f))
                background = GradientDrawable().apply {
                    cornerRadius = dp(20f).toFloat()
                    setColor(Color.argb(225, 16, 26, 44))
                    setStroke(dp(1f), Color.argb(90, 255, 255, 255))
                }
                contentDescription = "Jini cursor — ek tap pause, long press stop"
                visibility = View.GONE
                addView(dot)
                addView(label)
            }
            attachPillGestures(pill)
            val lp = WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                overlayWindowType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT,
            ).apply {
                // Top-center safe zone so it never covers the floating Pages button on the edges.
                gravity = Gravity.TOP or Gravity.CENTER_HORIZONTAL
                y = dp(42f)
            }
            runCatching {
                windowManager.addView(pill, lp)
                pillContainer = pill
                pillDot = dot
                pillText = label
            }.onFailure {
                Log.w(TAG, "pill window add fail: ${it.message}")
            }
        }
    }

    private fun attachPillGestures(pill: View) {
        val longPressTimeout = ViewConfiguration.getLongPressTimeout().toLong()
        var longPressed = false
        val longPressTask = Runnable {
            longPressed = true
            pill.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
            triggerStop(applicationContext, "Long press — band")
        }
        pill.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    longPressed = false
                    mainHandler.postDelayed(longPressTask, longPressTimeout)
                    true
                }
                MotionEvent.ACTION_UP -> {
                    mainHandler.removeCallbacks(longPressTask)
                    if (!longPressed) {
                        v.performClick()
                        togglePause(applicationContext)
                    }
                    true
                }
                MotionEvent.ACTION_CANCEL -> {
                    mainHandler.removeCallbacks(longPressTask)
                    true
                }
                else -> false
            }
        }
    }

    private fun removeWindows() {
        val windowManager = wm ?: return
        cursorView?.let {
            it.hideAndStop()
            runCatching { windowManager.removeView(it) }
        }
        pillContainer?.let { runCatching { windowManager.removeView(it) } }
        cursorView = null
        pillContainer = null
        pillDot = null
        pillText = null
    }

    private fun updatePill(state: JiniCursorOverlay.CursorState, message: String) {
        val pill = pillContainer ?: return
        if (state == JiniCursorOverlay.CursorState.HIDDEN) {
            pill.visibility = View.GONE
            return
        }
        (pillDot?.background as? GradientDrawable)?.setColor(Color.parseColor(JiniCursorOverlay.colorFor(state)))
        // Status pill max 6 words (OVERLAY-VOICE-TAP-SPEC)
        pillText?.text = message.trim().split(Regex("\\s+")).take(6).joinToString(" ").ifBlank { "Jini" }
        pill.visibility = View.VISIBLE
    }

    private fun scheduleIdleHide(delayMs: Long = 2_000L) {
        hideRunnable?.let { mainHandler.removeCallbacks(it) }
        val r = Runnable {
            cursorView?.hideAndStop()
            pillContainer?.visibility = View.GONE
        }
        hideRunnable = r
        mainHandler.postDelayed(r, delayMs)
    }

    private fun cancelIdleHide() {
        hideRunnable?.let { mainHandler.removeCallbacks(it) }
        hideRunnable = null
    }

    companion object {
        private const val TAG = "JiniOverlayService"
        private const val CHANNEL_ID = "jini_overlay_channel"
        private const val NOTIF_ID = 4192
        private const val ACTION_STOP = "ai.antigem.jini.overlay.STOP"

        @Volatile private var instance: JiniOverlayService? = null
        private val paused = AtomicBoolean(false)
        private val stopped = AtomicBoolean(false)
        private val epoch = AtomicLong(0L)
        @Volatile private var pagesProtectedRect: RectF? = null

        private suspend fun awaitInstance(timeoutMs: Long = 800L): JiniOverlayService? {
            instance?.let { return it }
            val end = System.currentTimeMillis() + timeoutMs
            while (System.currentTimeMillis() < end) {
                instance?.let { return it }
                delay(25L)
            }
            return instance
        }

        fun hasOverlayPermission(context: Context): Boolean =
            Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(context)

        /**
         * Permission flow: opens Android "Display over other apps" settings for ai.heyjini.
         * Never crashes if the OEM hides that screen (falls back to app details).
         */
        fun requestOverlayPermission(context: Context) {
            if (hasOverlayPermission(context)) {
                Toast.makeText(context, "Cursor overlay permission chalu hai", Toast.LENGTH_SHORT).show()
                return
            }
            val pkgUri = Uri.parse("package:${context.packageName}")
            val primary = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, pkgUri)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            val ok = runCatching { context.startActivity(primary); true }.getOrDefault(false)
            if (!ok) {
                runCatching {
                    context.startActivity(
                        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, pkgUri)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    )
                }
            }
            Toast.makeText(
                context,
                "\"Display over other apps\" chalu karo taaki Jini cursor dikh sake",
                Toast.LENGTH_LONG,
            ).show()
        }

        fun setPagesButtonBounds(rect: RectF?) {
            pagesProtectedRect = rect
            instance?.cursorView?.protectedRect = rect
        }

        fun isPaused(): Boolean = paused.get()
        fun isStopped(): Boolean = stopped.get()
        fun resetForNewTask() {
            paused.set(false)
            stopped.set(false)
            epoch.incrementAndGet()
        }

        fun ensureStarted(context: Context): Boolean {
            if (!hasOverlayPermission(context)) {
                JiniTelemetry.log(context, "overlay_no_permission", "skip_start")
                return false
            }
            if (instance != null) return true
            return runCatching {
                val intent = Intent(context, JiniOverlayService::class.java)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    context.startForegroundService(intent)
                } else {
                    context.startService(intent)
                }
                true
            }.onFailure {
                Log.w(TAG, "overlay start fail: ${it.message}")
                JiniTelemetry.log(context, "overlay_start_fail", it.javaClass.simpleName)
            }.getOrDefault(false)
        }

        fun togglePause(context: Context) {
            val nowPaused = !paused.get()
            paused.set(nowPaused)
            epoch.incrementAndGet()
            val svc = instance ?: return
            svc.mainHandler.post {
                if (nowPaused) {
                    svc.cursorView?.setStateColor(JiniCursorOverlay.CursorState.PAUSED)
                    svc.updatePill(JiniCursorOverlay.CursorState.PAUSED, "Ruka — tap karo")
                    JarvisVoice.stop()
                } else {
                    svc.cursorView?.setStateColor(JiniCursorOverlay.CursorState.MOVING)
                    svc.updatePill(JiniCursorOverlay.CursorState.MOVING, "Phir chalu")
                }
            }
        }

        fun triggerStop(context: Context, label: String = "Band ho gaya") {
            stopped.set(true)
            paused.set(false)
            epoch.incrementAndGet()
            JiniApprovalStore.revokeAll()
            runCatching { JarvisVoice.stop() }
            val svc = instance ?: return
            svc.mainHandler.post {
                svc.cursorView?.setStateColor(JiniCursorOverlay.CursorState.STOPPED)
                svc.updatePill(JiniCursorOverlay.CursorState.STOPPED, label)
                svc.scheduleIdleHide(900L)
            }
        }

        fun hideForPrivate(context: Context) {
            val svc = instance ?: return
            svc.mainHandler.post {
                svc.cancelIdleHide()
                svc.cursorView?.hideAndStop()
                svc.pillContainer?.visibility = View.GONE
            }
        }

        /** Scan sweep (<1s) — sirf jab screen asal me padhi ja rahi ho, private screen par band. */
        fun showScanSweep(context: Context, foregroundPkg: String, isPrivateScreen: Boolean) {
            if (JiniCursorOverlay.shouldHide(isPrivateScreen || JiniGate.isPrivateApp(foregroundPkg))) {
                hideForPrivate(context)
                return
            }
            if (!ensureStarted(context)) return
            val svc = instance ?: return
            svc.mainHandler.post {
                svc.cancelIdleHide()
                svc.cursorView?.protectedRect = pagesProtectedRect
                svc.updatePill(JiniCursorOverlay.CursorState.SCANNING, "Screen dekh raha hoon")
                svc.cursorView?.showScanSweep {
                    svc.scheduleIdleHide(1_500L)
                }
            }
        }

        /**
         * Voice + cursor slide sync (OVERLAY-VOICE-TAP-SPEC):
         * 1) Private/OTP screen par turant chhupe.
         * 2) Cursor smooth slide kare + saath me voice narration chale.
         * 3) Dono (voice aur slide) khatm hone ke baad hi ring pulse + true return.
         * 4) Beech me pause/stop hua to false return — asal tap abort hoga!
         */
        suspend fun animateAndWaitForTap(
            context: Context,
            x: Float,
            y: Float,
            narration: String,
            foregroundPkg: String,
            isPrivateScreen: Boolean,
        ): Boolean {
            if (JiniCursorOverlay.shouldHide(isPrivateScreen || JiniGate.isPrivateApp(foregroundPkg))) {
                hideForPrivate(context)
                return true
            }
            if (paused.get() || stopped.get()) return false
            val myEpoch = epoch.get()
            if (!ensureStarted(context)) return true // permission missing = honest fallback, automation na ruke
            val svc = awaitInstance() ?: return true

            val slideDone = CompletableDeferred<Unit>()
            withContext(Dispatchers.Main.immediate) {
                svc.cancelIdleHide()
                svc.cursorView?.protectedRect = pagesProtectedRect
                svc.updatePill(JiniCursorOverlay.CursorState.MOVING, narration)
                val cv = svc.cursorView
                if (cv == null) {
                    slideDone.complete(Unit)
                } else {
                    cv.slideTo(x, y) { slideDone.complete(Unit) }
                }
            }

            // Voice pehle khatm, tap baad me (sirf jab voice enabled + quiet off ho).
            val shouldSpeak = narration.isNotBlank() &&
                JarvisPreferences.enabled.value &&
                JarvisPreferences.voiceAssistant.value &&
                !JarvisPreferences.quietMode.value
            val voiceJob = svc.serviceScope.async(Dispatchers.Default) {
                if (shouldSpeak) {
                    withTimeoutOrNull(4_500L) {
                        runCatching {
                            JarvisVoice.init(context.applicationContext)
                            JarvisVoice.speak(narration, wait = true)
                        }
                    }
                }
            }
            withTimeoutOrNull(1_200L) { slideDone.await() }
            voiceJob.await()

            if (paused.get() || stopped.get() || epoch.get() != myEpoch) return false

            val ringDone = CompletableDeferred<Unit>()
            withContext(Dispatchers.Main.immediate) {
                val cv = svc.cursorView
                if (cv == null) {
                    ringDone.complete(Unit)
                } else {
                    cv.playTapRing(x, y) { ringDone.complete(Unit) }
                }
            }
            withTimeoutOrNull(700L) { ringDone.await() }
            return !(paused.get() || stopped.get() || epoch.get() != myEpoch)
        }

        fun markTapResult(context: Context, success: Boolean, foregroundPkg: String, isPrivateScreen: Boolean) {
            if (JiniCursorOverlay.shouldHide(isPrivateScreen || JiniGate.isPrivateApp(foregroundPkg))) {
                hideForPrivate(context)
                return
            }
            val svc = instance ?: return
            svc.mainHandler.post {
                val st = if (success) JiniCursorOverlay.CursorState.TAPPED else JiniCursorOverlay.CursorState.STOPPED
                val msg = if (success) "Tap ho gaya" else "Tap fail hua"
                svc.cursorView?.setStateColor(st)
                svc.updatePill(st, msg)
                svc.scheduleIdleHide(1_500L)
            }
        }

        fun showTypingCaret(context: Context, x: Float, y: Float, foregroundPkg: String, isPrivateScreen: Boolean) {
            if (JiniCursorOverlay.shouldHide(isPrivateScreen || JiniGate.isPrivateApp(foregroundPkg))) {
                hideForPrivate(context)
                return
            }
            if (!ensureStarted(context)) return
            val svc = instance ?: return
            svc.mainHandler.post {
                svc.cancelIdleHide()
                svc.cursorView?.protectedRect = pagesProtectedRect
                svc.updatePill(JiniCursorOverlay.CursorState.TYPING, "Type kar raha hoon")
                svc.cursorView?.showTypingAt(x, y)
            }
        }

        fun hideIdle(context: Context) {
            instance?.mainHandler?.post { instance?.scheduleIdleHide(1_200L) }
        }
    }
}
