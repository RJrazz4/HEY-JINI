package ai.antigem.jini.bridge

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.util.Log
import jinitsnet.Jinitsnet
import java.io.File
import java.util.UUID

/**
 * Embedded tsnet (beta.18, Hero: "app khud tailnet member, alag VPN nahi").
 * HEY JINI khud "hey-jini" naam se tailnet me judta hai — Tailscale app
 * aur system VPN slot dono khatm. Pehli baar ek auth URL khulega, Hero
 * approve karega; uske baad identity app ke private storage me rehti hai.
 */
object JiniTsnet {
    private const val TAG = "JiniTsnet"
    @Volatile private var starting = false

    fun token(ctx: Context): String {
        val sp = ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
        var t = sp.getString("strider_tsnet_token", "") ?: ""
        if (t.isBlank()) {
            t = UUID.randomUUID().toString()
            sp.edit().putString("strider_tsnet_token", t).apply()
        }
        return t
    }

    fun status(ctx: Context): String =
        ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
            .getString("strider_tsnet_status", "band") ?: "band"

    /** Node chalu karo; auth URL mile to browser kholo (ek baar). */
    fun ensure(ctx: Context, openAuth: Boolean = false) {
        if (starting) return
        starting = true
        Thread {
            try {
                val dir = File(ctx.filesDir, "tsnet").apply { mkdirs() }
                val st = Jinitsnet.start(dir.absolutePath, token(ctx))
                Log.i(TAG, "tsnet status: $st")
                ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
                    .edit().putString("strider_tsnet_status", st).apply()
                if (openAuth && st.startsWith("auth:")) {
                    runCatching {
                        ctx.startActivity(
                            Intent(Intent.ACTION_VIEW, Uri.parse(st.removePrefix("auth:")))
                                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        )
                    }.onFailure { Log.w(TAG, "auth URL kholna fail", it) }
                }
            } catch (e: Throwable) {
                Log.w(TAG, "tsnet start fail", e)
            } finally {
                starting = false
            }
        }.apply { isDaemon = true; name = "jini-tsnet" }.start()
    }

    fun stop() {
        runCatching { Jinitsnet.stop() }
    }
}
