package ai.antigem.jini.bridge

import android.app.Activity
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Strider Window — mini-desktop page (Hero order 22 Dec 2026:
 * "yahan per window aana chahie, kahan gaya").
 *
 * Pages me "Strider Window" page aur floating/notification tap se
 * yahi khulta hai. Yahan Strider ka kaam live dikhta hai: bridge
 * haal, pair code, aur har bahar wali call ka audit log (kya hua,
 * kab hua). Har option kaam karta hai: bridge on/off, log saaf,
 * taaza haal khud refresh hota hai.
 */
fun buildStriderWindowView(ctx: Context): ScrollView {
    val root = LinearLayout(ctx).apply {
        orientation = LinearLayout.VERTICAL
        gravity = Gravity.TOP
        setPadding(48, 48, 48, 48)
        setBackgroundColor(Color.parseColor("#0B1220"))
    }
    fun text(s: String, size: Float, color: String, bold: Boolean = false) =
        TextView(ctx).apply {
            text = s; textSize = size
            setTextColor(Color.parseColor(color))
            if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, 12, 0, 12)
        }
    val title = text("🪟 Strider Window", 26f, "#FFFFFF", true)
    val sub = text("Strider ka kaam yahan live dikhta hai", 14f, "#9FB3C8")
    val status = text("", 16f, "#7EE2A8", true)
    val code = text("", 20f, "#FFD166", true)
    val logTitle = text("Live kaam (audit log)", 16f, "#FFFFFF", true)
    val log = text("", 13f, "#D7E3F4").apply { typeface = Typeface.MONOSPACE }
    val toggle = Button(ctx).apply { text = "Bridge band karo" }
    val clear = Button(ctx).apply { text = "Log saaf karo" }
    root.addView(title); root.addView(sub); root.addView(status)
    root.addView(code); root.addView(toggle); root.addView(clear)
    root.addView(logTitle); root.addView(log)

    val fmt = SimpleDateFormat("HH:mm:ss", Locale.US)
    fun refresh() {
        status.text = RelayBridge.statusLine(ctx)
        code.text = if (RelayBridge.paired(ctx)) "Pair ho gaya ✓"
            else "Pair code: ${RelayBridge.pairCode(ctx)}"
        toggle.text = if (StriderBridge.approved(ctx)) "Bridge band karo"
            else "Bridge chalu karo"
        val f = File(ctx.filesDir, "strider-audit.log")
        log.text = if (f.exists()) {
            f.readLines().takeLast(60).reversed().joinToString("\n") { line ->
                val parts = line.split(" ", limit = 4)
                val ts = parts.getOrNull(0)?.toLongOrNull()
                if (ts != null) "${fmt.format(Date(ts))}  ${parts.drop(2).joinToString(" ")}"
                else line
            }.ifBlank { "Abhi koi kaam nahi hua" }
        } else "Abhi koi kaam nahi hua — Strider judte hi yahan dikhega"
    }
    toggle.setOnClickListener {
        val sp = ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
        if (StriderBridge.approved(ctx)) {
            sp.edit().putBoolean("strider_pairing_approved", false).apply()
            StriderBridge.stop(ctx)
        } else {
            sp.edit().putBoolean("strider_pairing_approved", true).apply()
            StriderBridge.ensure(ctx)
        }
        refresh()
    }
    clear.setOnClickListener {
        runCatching { File(ctx.filesDir, "strider-audit.log").writeText("") }
        refresh()
    }
    refresh()
    val handler = Handler(Looper.getMainLooper())
    val ticker = object : Runnable {
        override fun run() {
            if (root.isAttachedToWindow) { refresh(); handler.postDelayed(this, 3_000) }
        }
    }
    root.addOnAttachStateChangeListener(object : android.view.View.OnAttachStateChangeListener {
        override fun onViewAttachedToWindow(v: android.view.View) { handler.post(ticker) }
        override fun onViewDetachedFromWindow(v: android.view.View) {
            handler.removeCallbacks(ticker)
        }
    })
    return ScrollView(ctx).apply {
        setBackgroundColor(Color.parseColor("#0B1220"))
        addView(root)
        layoutParams = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.MATCH_PARENT)
        // ScrollView par gravity nahi hota (LinearLayout ka hai) — jad fix
        isFillViewport = true
    }
}

class StriderWindowActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        title = "Strider Window"
        setContentView(buildStriderWindowView(this))
        StriderBridge.ensure(this)
    }
}
