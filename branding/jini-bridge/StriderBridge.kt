package ai.antigem.jini.bridge

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.util.Log
import java.net.Inet4Address
import java.net.NetworkInterface

/**
 * HEY JINI bridge permanent fix (Hero order, 22 Dec 2026):
 * "VPN alag on na karna pade."
 *
 * Switch ON hote hi ye foreground service:
 *  1. Bridge server (Jarvis /jarvis) hamesha chalu rakhta hai.
 *  2. Tailnet address na dikhe to Tailscale app ko uske documented
 *     CONNECT_VPN broadcast se khud jaga deta hai — Hero ko alag se
 *     VPN on nahi karna padta (ek baar login + VPN permission ke baad).
 *  3. Har 30s jaanch: VPN gira ho to phir jagao, server band ho to
 *     phir chalao. Status prefs me likhta hai taaki Settings sach dikhaye.
 *
 * Agla phase (docs/BRIDGE-STRIDER-JINI.md): embedded tsnet node app ke
 * andar — tab Tailscale app hi nahi lagega. Ye service usi ka pehla
 * pakka kadam hai: aaj ke build me kaam karega, daawa utna hi jitna hai.
 */
object StriderBridge {
    private const val TAG = "StriderBridge"

    fun approved(ctx: Context): Boolean =
        ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
            .getBoolean("strider_pairing_approved", false)

    fun tailnetAddress(): String? = runCatching {
        NetworkInterface.getNetworkInterfaces().toList()
            .filter { it.isUp && !it.isLoopback }
            .flatMap { it.inetAddresses.toList() }
            .filterIsInstance<Inet4Address>()
            .firstOrNull {
                val b = it.address
                (b[0].toInt() and 0xFF) == 100 && (b[1].toInt() and 0xFF) in 64..127
            }?.hostAddress
    }.getOrNull()

    /** Tailscale ko khud jagao — documented external CONNECT_VPN receiver. */
    fun wakeTailscale(ctx: Context) {
        runCatching {
            val i = Intent("com.tailscale.ipn.CONNECT_VPN")
            i.component = ComponentName("com.tailscale.ipn", "com.tailscale.ipn.IPNReceiver")
            ctx.sendBroadcast(i)
            Log.i(TAG, "Tailscale CONNECT_VPN broadcast bheja")
        }.onFailure { Log.w(TAG, "Tailscale jagana fail (app hai?)", it) }
    }

    fun ensure(ctx: Context) {
        if (!approved(ctx)) return
        runCatching {
            val i = Intent(ctx, StriderBridgeService::class.java)
            if (Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(i)
            else ctx.startService(i)
        }.onFailure { Log.w(TAG, "bridge service start fail", it) }
        // Embedded tsnet pehle (alag VPN nahi); purana Tailscale rasta
        // sirf backup jab tak tsnet login na ho jaye.
        JiniTsnet.ensure(ctx)
        if (tailnetAddress() == null && !JiniTsnet.status(ctx).startsWith("running:")) wakeTailscale(ctx)
        runCatching { ai.antigem.data.remote.AndroidLocalBridgeServer.instance.start(ctx) }
    }

    fun stop(ctx: Context) {
        runCatching { ctx.stopService(Intent(ctx, StriderBridgeService::class.java)) }
    }

    fun statusLine(ctx: Context): String {
        val sp = ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
        val addr = tailnetAddress()
        val pin = sp.getString("strider_pinned_source", "") ?: ""
        val ts = JiniTsnet.status(ctx)
        return when {
            ts.startsWith("running:") && pin.isNotBlank() -> "Bridge chalu hai — Strider juda hai ($pin)"
            ts.startsWith("running:") -> "Bridge chalu hai (${ts.removePrefix("running:")}) — Strider ke judne ka intezaar"
            ts.startsWith("auth:") -> "Ek baar approve karo — auth page khulega"
            addr != null && pin.isNotBlank() -> "Bridge chalu hai — Strider juda hai ($pin)"
            addr != null -> "Bridge chalu hai — Strider ke judne ka intezaar"
            else -> "Bridge VPN jaga raha hai — Tailscale login ek baar lazmi hai"
        }
    }
}

class StriderBridgeService : Service() {
    @Volatile private var running = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val nm = getSystemService(NotificationManager::class.java)
        nm?.createNotificationChannel(
            NotificationChannel("strider_bridge", "Strider Bridge", NotificationManager.IMPORTANCE_LOW)
        )
        val notif: Notification = Notification.Builder(this, "strider_bridge")
            .setContentTitle("HEY JINI — Strider Bridge")
            .setContentText("Bridge chalu hai, VPN khud sambhalega")
            .setSmallIcon(android.R.drawable.stat_sys_data_bluetooth)
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(4711, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(4711, notif)
        }
        if (!running) {
            running = true
            Thread {
                while (running) {
                    if (!StriderBridge.approved(this)) { stopSelf(); break }
                    runCatching {
                        ai.antigem.data.remote.AndroidLocalBridgeServer.instance.start(this)
                    }
                    if (StriderBridge.tailnetAddress() == null) {
                        StriderBridge.wakeTailscale(this)
                    }
                    runCatching { Thread.sleep(30_000) }
                }
            }.apply { isDaemon = true; name = "strider-bridge" }.start()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        running = false
        super.onDestroy()
    }
}
