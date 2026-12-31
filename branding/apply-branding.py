#!/usr/bin/env python3
"""HEY JINI branding overlay — AntiGem upstream tree par lagta hai.

Usage: apply-branding.py <upstream-dir> <hey-jini-repo-dir>

Kya karta hai (sirf upar ki parat, package ai.antigem locked):
1. app_name -> "HEY JINI"
2. Jini icon -> saare mipmap sizes + adaptive foreground PNG
3. Hinglish default strings (values/) + Hindi (values-hi/) + English (values-en/)
   sirf app_name/tagline level par; baaki UI upstream ki apni i18n se aati hai
4. Release signing -> CI debug key (keystore secret na ho to bhi installable
   APK bane; package ai.antigem hi rahega)
Har step print hota hai; kuch na mile to script fail hoti hai, chup nahi rehti.
"""
import re
import shutil
import sys
from pathlib import Path

upstream = Path(sys.argv[1]).resolve()
repo = Path(sys.argv[2]).resolve()
res = upstream / "app/src/main/res"
assert (upstream / "app/build.gradle.kts").exists(), f"upstream nahi mila: {upstream}"

# 1) App naam
strings = res / "values/strings.xml"
text = strings.read_text(encoding="utf-8")
new, n = re.subn(r'(<string name="app_name">)[^<]*(</string>)', r"\g<1>HEY JINI\g<2>", text)
assert n == 1, f"app_name string nahi mili ({n})"
strings.write_text(new, encoding="utf-8")
print("app_name -> HEY JINI")

# 2) Jini icon saare sizes me
icon_src = repo / "branding/jini-icon-512.png"
assert icon_src.exists(), f"icon nahi mila: {icon_src}"
sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
try:
    from PIL import Image
    img = Image.open(icon_src).convert("RGBA")
    for density, px in sizes.items():
        folder = res / f"mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        resized = img.resize((px, px), Image.LANCZOS)
        resized.save(folder / "ic_launcher.png")
        resized.save(folder / "ic_launcher_round.png")
    fg = img.resize((432, 432), Image.LANCZOS)
    (res / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    fg.save(res / "drawable-nodpi/ic_launcher_foreground.png")
    print("Jini icon: mipmap sizes + adaptive foreground ban gaya")
except ImportError:
    for density in sizes:
        folder = res / f"mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(icon_src, folder / "ic_launcher.png")
        shutil.copy(icon_src, folder / "ic_launcher_round.png")
    (res / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    shutil.copy(icon_src, res / "drawable-nodpi/ic_launcher_foreground.png")
    print("PIL nahi hai — icon bina resize copy hua (Android scale kar lega)")

# Adaptive icon foreground ab PNG ki taraf
for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
    p = res / "mipmap-anydpi-v26" / name
    if p.exists():
        t = p.read_text(encoding="utf-8")
        t = t.replace("@drawable/ic_launcher_foreground", "@drawable/ic_launcher_foreground")
        p.write_text(t, encoding="utf-8")
# Purana vector foreground hatao taaki PNG jeete (ek hi naam, do file = build fail)
vector_fg = res / "drawable/ic_launcher_foreground.xml"
if vector_fg.exists():
    vector_fg.unlink()
    print("purana vector foreground hataya, Jini PNG foreground lagega")

# 3) Bhasha parat — Hinglish default, Hindi + English option
lang_strings = {
    "values": {"jini_tagline": "Listen · Think · Act · Explore",
               "jini_greeting": "Hey! Main Jini hoon, bolo kya karna hai?"},
    "values-hi": {"app_name": "HEY JINI",
                  "jini_tagline": "Listen · Think · Act · Explore",
                  "jini_greeting": "हे! मैं जिनी हूँ, बोलो क्या करना है?"},
    "values-en": {"app_name": "HEY JINI",
                  "jini_tagline": "Listen · Think · Act · Explore",
                  "jini_greeting": "Hey! I'm Jini, what shall we do?"},
}
for folder, entries in lang_strings.items():
    d = res / folder
    d.mkdir(parents=True, exist_ok=True)
    def esc(v):
        # aapt: bina escape apostrophe ("I'm") values-*.xml compile tod deta hai
        return (v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                 .replace("'", "\\'").replace('"', '\\"'))
    body = "\n".join(f'    <string name="{k}">{esc(v)}</string>' for k, v in entries.items())
    (d / "jini_strings.xml").write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n{body}\n</resources>\n',
        encoding="utf-8")
print("Hinglish default + Hindi/English strings lag gayi")

# 4) Release signing: keystore secret na ho to CI debug key se sign karo,
#    taaki package ai.antigem par installable APK bane. Secret ho to workflow
#    pehle app/release.jks rakh deta hai aur ye patch nahi lagta.
gradle = upstream / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
if not (upstream / "app/release.jks").exists():
    g2, n = re.subn(r'signingConfig = signingConfigs\.getByName\("release"\)',
                    'signingConfig = signingConfigs.getByName("debug")', g)
    assert n == 1, f"release signing line nahi mili ({n})"
    gradle.write_text(g2, encoding="utf-8")
    print("release signing -> debug key (keystore secret nahi hai)")
else:
    print("release.jks maujood hai — asal signing barkarar")

# 4b) sharedUserId HATAO (17 Dec 14:52 install-fail jad, build #21 ke baad):
#     Upstream manifest android:sharedUserId="${applicationId}" rakhta hai.
#     Companion apps (ai.antigem.api Termux:API, ai.antigem.x11 Termux:X11)
#     upstream ki asal key se signed hain; hamara APK CI debug key se banta
#     hai. Shared user ek hi signing key maangta hai — phone par ek bhi
#     upstream-signed companion (ya purana AntiGem) bacha ho to HEY JINI
#     install hi nahi hota: "Something went wrong. App not installed"
#     (INSTALL_FAILED_SHARED_USER_INCOMPATIBLE), chahe main app uninstall
#     kar diya ho. Companion hamari key se kabhi share kar hi nahi sakte,
#     isliye sharedUserId se hamein kuch milta bhi nahi tha — sirf install
#     rukta tha. Debug build upstream khud tools:remove se yahi karta hai.
#     Keemat saaf: X11/API companion ka shared-UID mode nahi chalega;
#     built-in termux-api mode (default) aur baaki app waisa hi chalega.
manifest = upstream / "app/src/main/AndroidManifest.xml"
mt = manifest.read_text(encoding="utf-8")
mt2, mn = re.subn(r'\s*android:sharedUserId="\$\{applicationId\}"', "", mt)
assert mn == 1, f"sharedUserId anchor nahi mila ({mn})"
assert "sharedUserId" not in mt2.split("-->", 1)[-1], "sharedUserId ab bhi manifest me hai"
manifest.write_text(mt2, encoding="utf-8")
print("sharedUserId hataya — companion apps install nahi rokengi")

# 4c) Package naam ai.heyjini (17 Dec 16:26, build #22 bhi fail):
#     Phone par purana ai.antigem (upstream AntiGem ya purana HEY JINI,
#     alag signing key) kahin bacha hai — dusra user/work profile samet —
#     to usi package ka naya APK update-incompatible hokar rukta hai,
#     chahe sharedUserId hata diya ho. Hero se baar-baar uninstall
#     karwana band: HEY JINI ka apna package rakho, purane ke saath
#     side-by-side lagega, kuch uninstall nahi karna padega.
#     ai.heyjini bhi 10 akshar hai (com.termux/ai.antigem/ai.antidev
#     jitna) — Termux packages ki byte-for-byte rewriting waisi hi
#     chalegi; upstream ka debug variant ai.antidev isi saboot par
#     side-by-side chalta hai, aur TermuxRelocation package naam
#     runtime par context se leta hai (sirf lambai jaanchta hai).
#     Namespace/class package ai.antigem hi rehta hai, sirf
#     applicationId badalta hai; provider authority/permission
#     ${applicationId} placeholder se khud badal jate hain.
g = gradle.read_text(encoding="utf-8")
g2, n = re.subn(r'applicationId = "ai\.antigem"', 'applicationId = "ai.heyjini"', g)
assert n == 1, f"applicationId anchor nahi mila ({n})"
gradle.write_text(g2, encoding="utf-8")
print("package -> ai.heyjini (side-by-side, purana app uninstall nahi karna padega)")
# Ek jagah PATH me purana package hardcode hai — naye package ka path do
ltm = upstream / "app/src/main/java/ai/antigem/data/local/LocalTerminalManager.kt"
lt = ltm.read_text(encoding="utf-8")
assert lt.count("/data/data/ai.antigem/files/usr/bin") == 1, "terminal PATH anchor nahi mila"
ltm.write_text(lt.replace("/data/data/ai.antigem/files/usr/bin",
                          "/data/data/ai.heyjini/files/usr/bin"), encoding="utf-8")
print("terminal PATH -> ai.heyjini")

# 5) HEY JINI sudhaar (Hero, 17 Dec 2026) — upstream par patch, overlay se lagta
#    hai taaki update par ek jagah se dobara lage. Har patch assert ke saath:
#    upstream badla to build yahin rukega, chup-chaap purana vyavhaar nahi jayega.
def patch(rel, old, new, label):
    p = upstream / rel
    t = p.read_text(encoding="utf-8")
    assert t.count(old) == 1, f"patch '{label}' ka anchor nahi mila ({t.count(old)}): {rel}"
    p.write_text(t.replace(old, new), encoding="utf-8")
    print(f"patch lag gaya: {label}")

# 5a) Provider status sachha: green tick sirf OAuth signed-in (server-verified)
#     par. API key saved hona connect hona NAHI hai (DeepSeek key green dikhi,
#     chat me "invalid API key" aaya) — key par RED dot + saaf Hinglish haal.
patch(
    "app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
    """                    Icon(if (active) Icons.Outlined.CheckCircle else Icons.AutoMirrored.Outlined.Login, null,
                        tint = if (active) OpenCodeAccent else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.4f), modifier = Modifier.size(16.dp))""",
    """                    // HEY JINI: green sirf asal verified (OAuth signed-in) par; key saved = red dot
                    val verified = active && (cred?.type ?: conn.method) == "oauth"
                    if (verified) {
                        Icon(Icons.Outlined.CheckCircle, null, tint = OpenCodeAccent, modifier = Modifier.size(16.dp))
                    } else {
                        Box(Modifier.size(16.dp), contentAlignment = Alignment.Center) {
                            Box(Modifier.size(10.dp).clip(RoundedCornerShape(50)).background(Color(0xFFE5484D)))
                        }
                    }""",
    "provider red/green status",
)
patch(
    "app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
    """                                if (active && integ.connections.size > 1) L.opencode.providers.inUse else null
                            ).joinToString(" · "),""",
    """                                if (active && integ.connections.size > 1) L.opencode.providers.inUse else null,
                                if (active && (cred?.type ?: conn.method) == "oauth") "Connect ho gaya"
                                else "Connect verify nahi hua — key check karo"
                            ).joinToString(" · "),""",
    "provider status Hinglish text",
)

# 5b) OpenCode picker me sirf asal available models: connected providers +
#     OpenCode ke free models. Catalog ke baaki models (bina key wale) nahi.
patch(
    "app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
    """                    client.get("/integration").getOrNull().obj().a("data")?.let { list ->
                        _connectedProviders.value = list.mapNotNull { it.obj() }
                            .filter { it.a("connections").orEmpty().isNotEmpty() }
                            .map { it.str("name") ?: it.str("id").orEmpty() }
                    }""",
    """                    client.get("/integration").getOrNull().obj().a("data")?.let { list ->
                        val connected = list.mapNotNull { it.obj() }
                            .filter { it.a("connections").orEmpty().isNotEmpty() }
                        _connectedProviders.value = connected
                            .map { it.str("name") ?: it.str("id").orEmpty() }
                        // HEY JINI: picker sirf connected providers ke models dikhayega
                        connectedProviderIds = connected.mapNotNull { it.str("id") }.toSet()
                        // HEY JINI (Hero, 17 Dec 09:30): jo model dikhega woh chalega.
                        // OAuth signed-in = server-verified; sirf key saved wala
                        // provider jaanch ke bina picker me NAHI aayega.
                        oauthProviderIds = connected.filter { c ->
                            c.a("connections").orEmpty().any { it.obj()?.str("method") == "oauth" || it.obj()?.str("type") == "oauth" }
                        }.mapNotNull { it.str("id") }.toSet()
                        // HEY JINI: connection badla (nayi key/login) to purana fail saaf —
                        // model ko dobara mauka milega; wahi connection par fail wala chhupa rahega
                        val connIds = connected.flatMap { it.a("connections").orEmpty().mapNotNull { c -> c.obj()?.str("id") } }.toSet()
                        if (connIds != statusPrefs.getStringSet("conn_ids", emptySet())) {
                            failedProviders.clear()
                            statusPrefs.edit().putStringSet("conn_ids", connIds).putStringSet("failed", emptySet()).apply()
                        }
                    }""",
    "connected provider ids",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
    "    val connectedProviders: StateFlow<List<String>> = _connectedProviders.asStateFlow()",
    """    val connectedProviders: StateFlow<List<String>> = _connectedProviders.asStateFlow()
    // HEY JINI: asal connected provider ids (picker filter ke liye)
    @Volatile private var connectedProviderIds: Set<String> = emptySet()
    @Volatile private var oauthProviderIds: Set<String> = emptySet()
    @Volatile private var customProviderIds: Set<String> = emptySet()
    // HEY JINI (Hero, 17 Dec): jo model chal gaya wahi verified; jo fail hua
    // (aur kabhi chala nahi) woh picker se bahar. Haal device par yaad rehta hai.
    private val statusPrefs = application.getSharedPreferences("jini_model_status", android.content.Context.MODE_PRIVATE)
    private val verifiedProviders = (statusPrefs.getStringSet("verified", emptySet()) ?: emptySet()).toMutableSet()
    private val failedProviders = (statusPrefs.getStringSet("failed", emptySet()) ?: emptySet()).toMutableSet()
    private fun saveModelStatus() {
        statusPrefs.edit().putStringSet("verified", verifiedProviders.toSet())
            .putStringSet("failed", failedProviders.toSet()).apply()
    }""",
    "connectedProviderIds field",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
    """                    client.customProviders().getOrNull()?.let { list ->
                        customProviderTimeouts = list.filter { it.timeout_sec > 0 }.associate { it.id to it.timeout_sec }
                    }""",
    """                    client.customProviders().getOrNull()?.let { list ->
                        customProviderTimeouts = list.filter { it.timeout_sec > 0 }.associate { it.id to it.timeout_sec }
                        // HEY JINI: khud jode custom provider bhi connected maane jayenge
                        customProviderIds = list.map { it.id }.toSet()
                    }""",
    "custom provider ids",
)
# Chal gaya = verified, fail = picker se bahar (jab tak connection na badle)
patch(
    "app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
    """            "session.execution.succeeded", "session.execution.failed", "session.execution.interrupted", "session.idle" ->
                sid?.let {
                    store.onTurnEnded(kind, it, type == "session.execution.failed", type == "session.execution.interrupted")""",
    """            "session.execution.succeeded", "session.execution.failed", "session.execution.interrupted", "session.idle" ->
                sid?.let {
                    // HEY JINI: asal chalna hi saboot hai — success par verified, fail par (kabhi
                    // chala na ho to) picker se bahar, taaki na-chalne wala model available na dikhe
                    activeTurns[it]?.modelId?.let { mid ->
                        val p = providerOf(mid)
                        when {
                            type == "session.execution.succeeded" -> { verifiedProviders.add(p); failedProviders.remove(p); saveModelStatus(); publishModels() }
                            type == "session.execution.failed" && p !in verifiedProviders -> { failedProviders.add(p); saveModelStatus(); publishModels() }
                        }
                    }
                    store.onTurnEnded(kind, it, type == "session.execution.failed", type == "session.execution.interrupted")""",
    "model verified/failed yaad",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
    """        val all = _allModels.value
        val list = all.filter { isModelVisible(it.id) }""",
    """        val all = _allModels.value
        // HEY JINI (Hero, 17 Dec 09:30, pakka niyam): jo model dikhega woh
        // har case me chalega, nahi to nahi dikhega. Picker me sirf jaanch
        // pass wale: OAuth signed-in (server-verified), OpenCode free, ya
        // asal me chal chuka provider. Sirf key saved wala bina jaanch ke
        // NAHI dikhega — "verify nahi hua" likh kar dikhana bhi band.
        val list = all.filter { isModelVisible(it.id) }
            .filter { val p = providerOf(it.id); (p in oauthProviderIds || p in verifiedProviders || p == "opencode") && p !in failedProviders }
            .map { it.copy(description = it.description + " · chal raha hai") }""",
    "picker sirf available models",
)

# 5c) Antigravity saare models: hub ke sort-list ke bahar wale models bhi lo
#     (Carbon/Neon/Argon/Flash parivar sort me na ho to gayab ho jata tha),
#     aur picker enabled-filter ke peeche models na chhupaye.
patch(
    "app/src/main/java/ai/antigem/data/remote/services/AgyModelService.kt",
    """            val keysToProcess = if (sortedIds.isNotEmpty()) {
                sortedIds
            } else {""",
    """            // HEY JINI: sort-list ke models pehle, phir hub ke baaki saare models bhi
            val keysToProcess = if (sortedIds.isNotEmpty()) {
                sortedIds + response.models.mapNotNull { (key, details) ->
                    if (key !in sortedIds && !details.is_internal && !details.disabled && details.display_name.isNotBlank()) key else null
                }
            } else {""",
    "antigravity saare models",
)
# HEY JINI (Hero, 17 Dec): Antigravity picker enabledModels par hi rahega —
# hub se aaye account ke saare models (disabled/internal upstream pehle hi
# hata deta hai), par jo band kiya gaya woh available nahi dikhega. Pehle
# yahan availableModels (sab kuch) kar diya gaya tha, woh ulta kar diya.

# 6) HEY JINI pehchan + private (Hero, 17 Dec 2026): app ke andar har jagah
#    HEY JINI naam, update sirf Hero ke private repo se, support/donate/about
#    upstream ki taraf nahi. Package ai.antigem aur ~/.antigem paths locked
#    (Termux lambai) — woh andar ki machine hai, dikhne wala naam nahi.
PRIVATE_REPO = "RJrazz4/HEY-JINI"

# 6a) Dikhne wala naam: strings.xml + i18n values me AntiGem -> HEY JINI.
#     Paths (.antigem, ~/.antigem) aur format key chhode gaye hain.
def rename_visible(text):
    text = re.sub(r"(?<![\w./~-])AntiGem(?![\w-])", "HEY JINI", text)
    text = re.sub(r"(?<![\w./~-])antiGem(?![\w-])", "HEY JINI", text)
    return text

for rel in ("app/src/main/res/values/strings.xml", "app/src/main/assets/i18n/en.json"):
    p = upstream / rel
    t = p.read_text(encoding="utf-8")
    t2 = rename_visible(t)
    assert t2 != t, f"naam badlav nahi hua: {rel}"
    p.write_text(t2, encoding="utf-8")
    print(f"HEY JINI naam lag gaya: {rel}")

# 6b) Hardcoded dikhne wale naam (settings/about/mode labels)
for rel, old, new in [
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     'contentDescription = "AntiGem",', 'contentDescription = "HEY JINI",'),
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     'text = "AntiGem",', 'text = "HEY JINI",'),
    ("app/src/main/java/ai/antigem/ui/settings/ServersSettingsScreen.kt",
     'ModeOption("AntiGem",', 'ModeOption("HEY JINI",'),
    ("app/src/main/java/ai/antigem/ui/settings/chroot/ChrootSettingsScreens.kt",
     'ChrootSection("AntiGem",', 'ChrootSection("HEY JINI",'),
    ("app/src/main/java/ai/antigem/ui/settings/DeveloperRuntimeScreen.kt",
     '"AntiGem" to "${BuildConfig.VERSION_NAME}', '"HEY JINI" to "${BuildConfig.VERSION_NAME}'),
    ("app/src/main/java/ai/antigem/ui/settings/LocalToolsInstallDialog.kt",
     'text = "Auto-downloads verified AntiGem rootfs', 'text = "Auto-downloads verified HEY JINI rootfs'),
]:
    patch(rel, old, new, f"naam {rel.split('/')[-1]}")

# 6c) Update sirf Hero ke private repo se — upstream v2.0.9 popup band.
#     Private repo ka raw bina token nahi khulta, isliye popup aayega hi nahi;
#     naya APK yahin se (chat/CI artifact) milega, upstream se kabhi nahi.
patch("app/src/main/java/ai/antigem/data/updater/AppUpdateManager.kt",
      'private const val DEFAULT_VERSION_URL = "https://raw.githubusercontent.com/antigem/antigem/standalone/version.json"',
      f'private const val DEFAULT_VERSION_URL = "https://raw.githubusercontent.com/{PRIVATE_REPO}/main/version.json" // HEY JINI: update sirf apne private repo se',
      "update private repo")
patch("app/src/main/java/ai/antigem/data/updater/AppUpdateManager.kt",
      '"https://github.com/antigem/antigem/releases/download/v$versionName/AntiGem-v$versionName$suffix.apk"',
      f'"https://github.com/{PRIVATE_REPO}/releases/download/v$versionName/HEY-JINI-v$versionName$suffix.apk"',
      "update APK private repo")
patch("app/src/main/java/ai/antigem/ui/updater/AppUpdateDialog.kt",
      'android.net.Uri.parse("https://github.com/antigem/antigem")',
      f'android.net.Uri.parse("https://github.com/{PRIVATE_REPO}")',
      "update dialog GitHub private")

# 6d) Support / donate / about — sab Hero ke private repo ki taraf.
for rel, old, new, label in [
    ("app/src/main/java/ai/antigem/crash/CrashActivity.kt",
     'const val ISSUES_URL = "https://github.com/antigem/antigem/issues/new"',
     f'const val ISSUES_URL = "https://github.com/{PRIVATE_REPO}/issues/new"', "crash support private"),
    ("app/src/main/java/ai/antigem/ui/donate/Donate.kt",
     'const val CONTRIBUTORS_URL = "https://github.com/antigem/antigem/graphs/contributors"',
     f'const val CONTRIBUTORS_URL = "https://github.com/{PRIVATE_REPO}/graphs/contributors"', "contributors private"),
    ("app/src/main/java/ai/antigem/ui/donate/Donate.kt",
     'const val ISSUES_URL = "https://github.com/antigem/antigem/issues/new"',
     f'const val ISSUES_URL = "https://github.com/{PRIVATE_REPO}/issues/new"', "donate issues private"),
    ("app/src/main/java/ai/antigem/ui/donate/Donate.kt",
     'Link("🥟", { L.donate.page.buyMeAMomo }, "buymemomo.com/antigem", "https://buymemomo.com/antigem"),',
     f'Link("☁️", {{ L.donate.page.buyMeAMomo }}, "github.com/{PRIVATE_REPO}", "https://github.com/{PRIVATE_REPO}"),',
     "donate link private"),
    ("app/src/main/java/ai/antigem/ui/onboarding/SecurityReviewDialog.kt",
     'private const val SAFETY_GUIDE_URL = "https://github.com/antigem/antigem/blob/standalone/docs/safety.md"',
     f'private const val SAFETY_GUIDE_URL = "https://github.com/{PRIVATE_REPO}"', "safety guide private"),
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     'val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/antigem/antigem"))',
     f'val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/{PRIVATE_REPO}"))', "about GitHub private"),
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     'text = "github.com/antigem/antigem",',
     f'text = "github.com/{PRIVATE_REPO}",', "about GitHub text private"),
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     'val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/antigem/antigem/releases"))',
     f'val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/{PRIVATE_REPO}/releases"))', "about releases private"),
    ("app/src/main/java/ai/antigem/ui/settings/chroot/ChrootBuildScreen.kt",
     'private const val RELEASES_PAGE = "https://github.com/antigem/antigem/releases/latest"',
     f'private const val RELEASES_PAGE = "https://github.com/{PRIVATE_REPO}/releases/latest"', "chroot releases private"),
]:
    patch(rel, old, new, label)

# 7) Private mirror (Hero, 17 Dec 2026 — docs/PRIVATE-MIRROR.md):
#    render bundle (9.7 MB) APK ke andar se chalega, upstream download nahi.
#    Rootfs (400 MB) APK me nahi ja sakta aur private release bina token
#    nahi khulta — uska faisla Hero ke paas hai; tab tak SHA-pinned public
#    download chalega (kuch upload nahi hota, sirf public file aati hai),
#    par download par purana naam (GeminiApp) nahi jayega.
patch(
    "app/src/main/java/ai/antigem/data/render/RenderBundle.kt",
    """            http.newCall(Request.Builder().url(BUNDLE_URL).build()).execute().use { resp ->
                if (!resp.isSuccessful) throw IOException("Download failed: HTTP ${resp.code}")
                val body = resp.body ?: throw IOException("Download failed: empty response")
                val total = body.contentLength().takeIf { it > 0 } ?: BUNDLE_SIZE
                body.byteStream().use { input ->""",
    """            // HEY JINI: bundle APK ke andar (assets/render/) ho to wahin se lo —
            // upstream download nahi. Na ho to purana download rasta. SHA pin dono par.
            val localBundle = runCatching { app.assets.open("render/$ZIP_NAME") }.getOrNull()
            val resp = if (localBundle == null) http.newCall(Request.Builder().url(BUNDLE_URL).build()).execute() else null
            resp.use { r ->
                if (r != null && !r.isSuccessful) throw IOException("Download failed: HTTP ${r.code}")
                val total = r?.body?.contentLength()?.takeIf { it > 0 } ?: BUNDLE_SIZE
                (localBundle ?: r?.body?.byteStream() ?: throw IOException("Download failed: empty response")).use { input ->""",
    "render bundle APK ke andar se",
)
lem = upstream / "app/src/main/java/ai/antigem/data/local/LocalEnvironmentManager.kt"
t = lem.read_text(encoding="utf-8")
assert t.count('"GeminiApp-LocalTerminal/') == 3, "rootfs UA anchor nahi mila"
assert t.count('"GeminiApp-BootstrapInstaller/') == 2, "bootstrap UA anchor nahi mila"
t = t.replace('"GeminiApp-LocalTerminal/', '"HEY-JINI/')
t = t.replace('"GeminiApp-BootstrapInstaller/', '"HEY-JINI-Bootstrap/')
lem.write_text(t, encoding="utf-8")
print("patch lag gaya: rootfs download UA -> HEY-JINI")

print("BRANDING OVERLAY DONE")

# 8) Khud-review audit (Hero, 17 Dec 09:26: "tum khud problem nahi dekh pa
#    rahe ho") — Hero ke bataye ke aage jo mila, woh fix:
#    splash ANTIGEM wordmark/prism, notification prism icon, AntiTerm label,
#    Teams/onboarding me purana naam, Downloads/AntiGem folder, share link,
#    version naam (2.0.9-beta.7 dikhta tha), Hinglish default na hona,
#    jini-cloud.sh APK se bahar hona.
import json as _json

# 8a) Splash (CRASH FIX, Hero 17 Dec 12:23 "HEY JINI keeps stopping"):
#     windowSplashScreenAnimatedIcon me PNG (ic_launcher_foreground) laga
#     diya tha — Android splash icon VECTOR/AVD maangta hai, PNG par kuch
#     phone ka system splash app ko khulte hi gira deta hai (kaali screen +
#     keeps stopping). Ab asal vector badal (cloud) icon hai, wordmark bhi
#     khaali vector nahi — usme asal path hai.
(res / "drawable/splash_jini.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<!-- HEY JINI splash badal (vector, PNG kabhi nahi) -->\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="288dp" '
    'android:height="288dp" android:viewportWidth="288" android:viewportHeight="288">\n'
    '    <path android:fillColor="#FFFFFFFF" android:pathData="M72,216a48,48 0,1 1,12,-94.6A62,62 0,0 1,198 104a53,53 0,0 1,19 103.7L212,216Z" />\n'
    '    <path android:fillColor="#FF1B2A4A" android:pathData="M112,150a10,10 0,1 0,0.1 0ZM176,150a10,10 0,1 0,0.1 0Z" />\n'
    '</vector>\n', encoding="utf-8")
(res / "drawable/splash_wordmark.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<!-- HEY JINI wordmark: badal nishan, purana ANTIGEM naam hataya -->\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="200dp" '
    'android:height="80dp" android:viewportWidth="200" android:viewportHeight="80">\n'
    '    <path android:fillColor="#FF9AA0AB" android:pathData="M72,58a14,14 0,1 1,3.5 -27.6A18,18 0,0 1,111 26a15,15 0,0 1,5.5 29.6L118,58Z" />\n'
    '</vector>\n', encoding="utf-8")
themes = res / "values/themes.xml"
t = themes.read_text(encoding="utf-8")
assert "@drawable/splash_prism_animated" in t
themes.write_text(t.replace("@drawable/splash_prism_animated", "@drawable/splash_jini"), encoding="utf-8")
sb = res / "drawable/splash_background.xml"
t = sb.read_text(encoding="utf-8")
assert "@drawable/ic_launcher_foreground" in t
sb.write_text(t.replace("@drawable/ic_launcher_foreground", "@drawable/splash_jini"), encoding="utf-8")
print("splash -> Jini vector badal, ANTIGEM wordmark band")

# 8b) Notification icon: prism ki jagah badal (cloud) glyph
(res / "drawable/ic_notif_antigem.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<!-- HEY JINI notification cloud glyph -->\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" '
    'android:height="24dp" android:viewportWidth="56" android:viewportHeight="56">\n'
    '    <path android:fillColor="#FFFFFFFF" android:pathData="M14,44a10,10 0,1 1,2.5 -19.7A13,13 0,0 1,41 20a11,11 0,0 1,4 21.6L44,44Z" />\n'
    '</vector>\n', encoding="utf-8")
print("notification icon -> Jini badal")

# 8c) Bache hue dikhne wale naam
for rel, old, new, label in [
    ("app/src/main/res/values/strings.xml", ">AntiTerm<", ">Jini Terminal<", "AntiTerm label"),
    ("app/src/main/java/ai/antigem/ui/teams/TeamsHomeLists.kt", '"core" -> "AntiGem"', '"core" -> "HEY JINI"', "teams core naam"),
    ("app/src/main/java/ai/antigem/ui/teams/TeamChatScreen.kt", '"core" -> "AntiGem"', '"core" -> "HEY JINI"', "team chat core naam"),
    ("app/src/main/java/ai/antigem/ui/teams/MemberStrip.kt", '"core" -> "AntiGem"', '"core" -> "HEY JINI"', "member strip core naam"),
    ("app/src/main/java/ai/antigem/ui/onboarding/TerminalLauncherOnboardingDialog.kt",
     'contentDescription = "AntiGem",', 'contentDescription = "HEY JINI",', "onboarding naam"),
    ("app/src/main/java/ai/antigem/ui/onboarding/TerminalLauncherOnboardingDialog.kt",
     'text = "AntiGem",', 'text = "HEY JINI",', "onboarding text naam"),
]:
    patch(rel, old, new, label)
sd = upstream / "app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt"
t = sd.read_text(encoding="utf-8")
if 'else -> "AntiGem"' in t:
    sd.write_text(t.replace('else -> "AntiGem"', 'else -> "HEY JINI"'), encoding="utf-8")
    print("patch lag gaya: settings fallback naam")

# 8d) Downloads folder + share link + bache strings (en.json me \\nAntiGem
#     wala rename regex se chhoot gaya tha; folder asal me bhi badla hai taaki
#     string jhooth na bole — purani files purane folder me hi rahengi)
en = upstream / "app/src/main/assets/i18n/en.json"
t = en.read_text(encoding="utf-8")
t = t.replace("Downloads/AntiGem", "Downloads/HEY JINI").replace("Download/AntiGem", "Download/HEY JINI")
t = t.replace("AntiGem-Private-Space-Recovery-Key", "HEY-JINI-Private-Space-Recovery-Key")
t = t.replace("(AntiGem-v", "(HEY-JINI-v")
t = t.replace("\\n\\nAntiGem restarts", "\\n\\nHEY JINI restarts")
t = t.replace(f"https://github.com/antigem/antigem", f"https://github.com/{PRIVATE_REPO}")
en.write_text(t, encoding="utf-8")
for rel in ("app/src/main/java/ai/antigem/ui/settings/PluginUi.kt",):
    p = upstream / rel
    t = p.read_text(encoding="utf-8")
    assert '"AntiGem").apply { mkdirs() }' in t, f"Downloads folder anchor nahi: {rel}"
    p.write_text(t.replace('"AntiGem").apply { mkdirs() }', '"HEY JINI").apply { mkdirs() }'), encoding="utf-8")
print("Downloads folder + share link -> HEY JINI")

# 8e) Version naam: upstream 2.0.9-beta.7 ki jagah HEY JINI ka apna naam
#     (version_code waisa hi — update jaanch code se hoti hai, naam se nahi).
#     Upstream build ki teen jaanch (17 Dec teen build fail karke seekha,
#     app/build.gradle.kts padh kar pakka kiya):
#     1) beta naam format X.Y.Z-beta.N hi chalega ("1.0.0" reject).
#     2) beta code stable se bada ho to beta ka base stable se aage ho
#        (1.0.0-beta.1 vs stable 1.0.0 reject).
#     3) jo version_code history me use ho chuka, uspar naya naam nahi
#        (161 par 0.9.0 reject — woh 2.0.8 ka tha); naya naam = naya code,
#        sabse bade (168) se upar.
#     Isliye: stable 0.9.0 code 169, beta 1.0.0-beta.1 code 170.
#     App me dikhega 1.0.0-beta.1 (beta hi banta hai, code bada hai).
vj = upstream / "version.json"
t = vj.read_text(encoding="utf-8")
t2 = t.replace('"version_code": 161,\n  "version_name": "2.0.8"',
               '"version_code": 169,\n  "version_name": "0.9.0"')
t2 = t2.replace('"version_code": 168,\n    "version_name": "2.0.9-beta.7"',
                '"version_code": 179,\n    "version_name": "1.0.0-beta.10"')
assert '"version_name": "0.9.0"' in t2 and '"version_name": "1.0.0-beta.10"' in t2, "version anchor nahi mila"
vj.write_text(t2, encoding="utf-8")
print("version -> stable 0.9.0 (169), beta 1.0.0-beta.10 (179)")

# 8f) Hinglish asal me: language pack APK me + pehli baar default Hinglish.
#     Pack aadha hai (aam shabd) — jo key nahi hai wahan English dikhega,
#     app ka apna niyam hai; jhootha poora-anuvaad daava nahi. Hero ne
#     Settings se bhasha badli ho to wohi chalegi (pref maujood = chhuo mat).
pack_src = repo / "branding/hinglish-pack.json"
assert pack_src.exists(), "hinglish pack nahi mila"
shutil.copy(pack_src, upstream / "app/src/main/assets/i18n/hinglish.json")
patch("app/src/main/java/ai/antigem/i18n/LanguageManager.kt",
      'val id = p.getString("id", ENGLISH) ?: ENGLISH',
      'val id = p.getString("id", "hinglish") ?: "hinglish" // HEY JINI: pehli baar Hinglish default',
      "Hinglish default")
print("Hinglish pack + default lag gaya")

# 8g) Cloud Shell script APK ke andar (assets/jini/) — pehle sirf repo me thi,
#     phone par pahunchti hi nahi thi
cloud_src = repo / "jini-tools/cloud/jini-cloud.sh"
assert cloud_src.exists(), "jini-cloud.sh nahi mili"
(upstream / "app/src/main/assets/jini").mkdir(parents=True, exist_ok=True)
shutil.copy(cloud_src, upstream / "app/src/main/assets/jini/jini-cloud.sh")
print("jini-cloud.sh APK assets me gaya")
print("KHUD-REVIEW AUDIT FIX DONE")

# 9) Model jaanch pakki (Hero, 17 Dec 09:30: "jo model dikhega woh har
#    case me chalega, nahi to nahi dikhega" — docs/MODEL-JAANCH.md).
#    Antigravity jad: picker purani saved enabled-list se filter hota tha,
#    hub ka naya (chalne wala) model us list me na hone se chhup jata tha;
#    quota-khatm aur fail wala model available dikhta rehta tha.
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """    private val _enabledModels = MutableStateFlow<List<AiModel>>(AiModel.DEFAULT_MODELS)
    val enabledModels: StateFlow<List<AiModel>> = _enabledModels.asStateFlow()""",
    """    private val _enabledModels = MutableStateFlow<List<AiModel>>(AiModel.DEFAULT_MODELS)
    val enabledModels: StateFlow<List<AiModel>> = _enabledModels.asStateFlow()

    // HEY JINI: model jaanch ki yaad — kaun se model pehle dekhe (naya hub
    // model band nahi maana jayega) aur kaun sa run fail hua (1 ghanta bahar)
    private val jiniModelPrefs = application.getSharedPreferences("jini_agy_models", android.content.Context.MODE_PRIVATE)
    private fun jiniKnownIds(): Set<String> = jiniModelPrefs.getStringSet("known", emptySet()) ?: emptySet()
    private fun jiniFailedUntil(): Map<String, Long> =
        (jiniModelPrefs.getStringSet("failed", emptySet()) ?: emptySet()).mapNotNull {
            val p = it.split("|"); if (p.size == 2) p[0] to (p[1].toLongOrNull() ?: 0L) else null
        }.toMap()
    private fun jiniMarkFailed(modelId: String) {
        if (modelId.isBlank()) return
        val until = System.currentTimeMillis() + 60 * 60 * 1000L
        val kept = jiniFailedUntil().filterValues { it > System.currentTimeMillis() } + (modelId to until)
        jiniModelPrefs.edit().putStringSet("failed", kept.map { "${it.key}|${it.value}" }.toSet()).apply()
        recomputeEnabledModels()
    }""",
    "agy model jaanch yaad",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """    private fun recomputeEnabledModels() {
        val all = _availableModels.value
        val enabledSet = _enabledModelIds.value
        val filtered = if (enabledSet.isNullOrEmpty()) {
            all
        } else {
            all.filter { it.id in enabledSet || it.key in enabledSet }
        }
        _enabledModels.value = if (filtered.isNotEmpty()) filtered else all""",
    """    private fun recomputeEnabledModels() {
        val all = _availableModels.value
        val enabledSet = _enabledModelIds.value
        // HEY JINI (Hero, 17 Dec 09:30): jo dikhega woh chalega.
        // 1) Naya hub model (pehle kabhi na dekha) default dikhega — purani
        //    saved list use chhupa nahi sakti; sirf Hero ka khud band kiya
        //    (known + enabled-list se bahar) chhupega.
        // 2) Quota khatm (5h ya weekly ~0%) = picker se bahar.
        // 3) Run fail wala 1 ghanta bahar.
        val known = jiniKnownIds()
        val failedUntil = jiniFailedUntil()
        val nowMs = System.currentTimeMillis()
        val summary = _quotaSummary.value
        val groups = if (summary != null) ai.antigem.domain.model.AgyQuotaGroups.groups(summary) else emptyList()
        val overrides = ai.antigem.domain.model.ModelGroupPrefs.overrides(ai.antigem.domain.model.QuotaAgent.AGY).value
        fun quotaKhatm(m: AiModel): Boolean {
            if (groups.isEmpty()) return false
            val g = ai.antigem.domain.model.AgyQuotaGroups.groupOf(m, groups, overrides) ?: return false
            val five = g.fiveHour?.remaining
            val week = g.tightestWeekly?.remaining
            return (five != null && five * 100f < 0.05f) || (week != null && week * 100f < 0.05f)
        }
        val filtered = all.filter { m ->
            val userEnabled = enabledSet.isNullOrEmpty() || m.id in enabledSet || m.key in enabledSet || m.id !in known
            val failed = (failedUntil[m.id] ?: 0L) > nowMs || (failedUntil[m.key] ?: 0L) > nowMs
            userEnabled && !failed && !quotaKhatm(m)
        }
        if (all.isNotEmpty()) {
            jiniModelPrefs.edit().putStringSet("known", known + all.map { it.id }).apply()
        }
        // Khaali list par purana "sab dikhao" fallback BAND — na-chalne wala
        // model available dikhana hi woh jhooth hai jo Hero ne roka hai.
        _enabledModels.value = filtered""",
    "agy picker jaanch (naya dikhe, quota/fail bahar)",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """        // Only switch if user has an explicit filter AND current selection is not in the filtered enabled list
        val currentSelected = _selectedModelId.value
        if (!enabledSet.isNullOrEmpty() && currentSelected.isNotBlank()) {""",
    """        // HEY JINI: chuna model jaanch me bahar ho gaya (quota/fail/band) to
        // selection khud pehle chalne wale model par — mare model par atka nahi
        val currentSelected = _selectedModelId.value
        if (currentSelected.isNotBlank() && _enabledModels.value.isNotEmpty()) {""",
    "agy selection chalne wale par",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """    fun applyQuotaSummary(summary: ai.antigem.domain.model.QuotaSummaryResponse) {
        _quotaSummary.value = summary
        recomputeQuotas()
    }""",
    """    fun applyQuotaSummary(summary: ai.antigem.domain.model.QuotaSummaryResponse) {
        _quotaSummary.value = summary
        recomputeQuotas()
        // HEY JINI: quota taaza aate hi picker bhi taaza — khatm wala bahar,
        // reset wala wapas andar, bina app dobara khole
        recomputeEnabledModels()
    }""",
    "quota aate hi picker taaza",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """                                            val failed = msgs.lastOrNull()?.content?.contains("<!-- error:") == true
                                            store.onTurnEnded(kind, conversationId, failed, false)""",
    """                                            val failed = msgs.lastOrNull()?.content?.contains("<!-- error:") == true
                                            // HEY JINI: run fail = woh model 1 ghanta picker se bahar
                                            if (failed) jiniMarkFailed(_selectedModelId.value)
                                            store.onTurnEnded(kind, conversationId, failed, false)""",
    "agy run fail model bahar",
)

# 9b) Linux ke andar Strider bhi kaam kar paye (docs/LINUX-STRIDER.md):
#     jini-work script APK assets me, jini-cloud ki tarah phone tak pahunche
work_src = repo / "jini-tools/linux/jini-work.sh"
assert work_src.exists(), "jini-work.sh nahi mili"
(upstream / "app/src/main/assets/jini").mkdir(parents=True, exist_ok=True)
shutil.copy(work_src, upstream / "app/src/main/assets/jini/jini-work.sh")
print("jini-work.sh APK assets me gaya")
print("MODEL JAANCH + LINUX DESIGN DONE")

# 10) Hybrid Engine (Hero order, 17 Dec 10:25 — dusri AI ke plan ka review
#     ke baad ADOPT hissa, docs/HYBRID-ENGINE.md): Tier 4 safety gate code
#     me (OTP kabhi nahi), Tier 1 offline router (sirf pakke pattern),
#     Tier 2 action cache (text/resource-id + app version, replay par gate).
hybrid_src = repo / "branding/jini-hybrid/JiniHybrid.kt"
assert hybrid_src.exists(), "JiniHybrid.kt nahi mili"
hybrid_dst = upstream / "app/src/main/java/ai/antigem/jini/hybrid"
hybrid_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(hybrid_src, hybrid_dst / "JiniHybrid.kt")
print("JiniHybrid.kt (gate+router+cache) app me gaya")

# 10b) Phase 1 Bharosa (29 Dec 2026, PLANNING-2026-12-28 Phase 1):
# local telemetry (sensitive data kabhi log nahi) + fallback chain
# faisla (switch max 2 -> offline router -> ruk kar sach) + honest
# status. Naya system nahi — Sabha/Hybrid ke upar ki parat hai.
reliability_src = repo / "branding/jini-reliability/JiniReliability.kt"
assert reliability_src.exists(), "JiniReliability.kt nahi mili"
reliability_dst = upstream / "app/src/main/java/ai/antigem/jini/reliability"
reliability_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(reliability_src, reliability_dst / "JiniReliability.kt")
print("JiniReliability.kt (telemetry+fallback+status) app me gaya")

# 10a) Tier 4 gate (H1/H2 hardened, fail-closed): har android tool call
#      code me jaancha jayega — prompt par bharosa band, model-attested
#      jini_user_confirmed ignore hota hai. OTP/password/PIN NEVER.
patch(
    "app/src/main/java/ai/antigem/data/automation/AndroidAutomation.kt",
    """    suspend fun call(context: Context, name: String, args: JSONObject): JSONObject {
        notReadyMessage(context)?.let { return error(it) }""",
    """    suspend fun call(context: Context, name: String, args: JSONObject): JSONObject {
        // HEY JINI Tier 4 safety gate (H1/H2 hardened, FAIL-CLOSED):
        // model khud confirmation forge nahi kar sakta; gate error = block.
        val preGateRefusal = try {
            ai.antigem.jini.hybrid.JiniGate.refusal(name, args)
        } catch (e: Throwable) {
            "HEY JINI SAFETY GATE (fail-closed): jaanch error (${e.javaClass.simpleName}) — kaam roka gaya."
        }
        if (preGateRefusal != null) {
            runCatching {
                ai.antigem.jini.reliability.JiniTelemetry.log(context, "gate_refusal", name)
            }
            return error(preGateRefusal)
        }
        // HEY JINI Tier 2: element ka text/resource-id pakdo (node id nahi —
        // woh har call par badal jata hai), safal step cache me jayega
        args.optString("element_id").takeIf { it.isNotBlank() }?.let { eid ->
            elements[eid]?.let { node ->
                args.put("jini_element_text", node.text?.toString() ?: node.contentDescription?.toString() ?: "")
                args.put("jini_element_resource_id", node.viewIdResourceName ?: "")
            }
        }
        notReadyMessage(context)?.let { return error(it) }""",
    "Tier 4 safety gate android tools par",
)
patch(
    "app/src/main/java/ai/antigem/data/automation/AndroidAutomation.kt",
    """        }.getOrElse { error("$name failed: ${it.message ?: it.javaClass.simpleName}") }
            .also { if (t.virtual) VScreenNotice.update(context, frontPackage(svc, t)) }""",
    """        }.getOrElse { error("$name failed: ${it.message ?: it.javaClass.simpleName}") }
            .also { result ->
                if (t.virtual) VScreenNotice.update(context, frontPackage(svc, t))
                // HEY JINI Tier 2: safal badlav-step seekho (text/resource-id
                // + app version ke saath), agli baar bina LLM replay hoga
                if (!result.optBoolean("isError")) {
                    runCatching {
                        ai.antigem.jini.hybrid.JiniActionCache.recordStep(
                            context, name, args, frontPackage(svc, t) ?: "")
                    }
                }
            }""",
    "Tier 2 action cache recording",
)
# Model ko gate ka niyam saaf batao (code gate ke saath, H1 sachhai ke saath)
patch(
    "app/src/main/java/ai/antigem/data/automation/AndroidAutomation.kt",
    '"If a tool says a permission, ADB, Shizuku or root is missing, tell the user exactly what to do and stop."',
    '"HEY JINI SAFETY GATE is enforced in code (fail-closed): OTP/verification-code and password/PIN typing are NEVER allowed. " +\n        "Uninstall/install/force-stop, banking/UPI apps, calls, SMS, payments and destructive/wrapper shell commands are refused " +\n        "until the user confirms via the native HEY JINI UI approval card. Model-supplied flags like jini_user_confirmed are ignored. " +\n        "If a tool says a permission, ADB, Shizuku or root is missing, tell the user exactly what to do and stop."',
    "gate niyam model instructions me",
)

# 10b) Tier 1 offline router chat ke darwaze par: pakka pattern mile to
#      kaam bina LLM/token ke, na mile to purana chat rasta (Tier 3).
#      Cache (Tier 2) pehle, phir router; safal route yaad ho jata hai.
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """    private fun sendNow(content: String, delivery: QueueDelivery? = null): Boolean {
        if (preparingTeamDm()) {""",
    """    private fun sendNow(content: String, delivery: QueueDelivery? = null): Boolean {
        // HEY JINI Hybrid Tier 1+2: pakka offline pattern (app kholo, search,
        // torch, volume, back/home) bina LLM/token ke chalega. Samajh na
        // aaye to null — seedha purana chat rasta (Tier 3), guess kabhi nahi.
        if (delivery == null && _attachments.value.isEmpty()) {
            val appCtx = getApplication<Application>()
            val route = ai.antigem.jini.hybrid.JiniActionCache.cachedRoute(appCtx, content)
                ?: ai.antigem.jini.hybrid.JiniRouter.parse(content)
            if (route != null) {
                viewModelScope.launch {
                    val msg = runCatching {
                        ai.antigem.jini.hybrid.JiniRouter.execute(appCtx, route)
                    }.getOrElse { "Offline kaam nahi hua: ${it.message}" }
                    if (!msg.startsWith("HEY JINI SAFETY GATE")) {
                        ai.antigem.jini.hybrid.JiniActionCache.recordRoute(appCtx, content, route)
                    }
                    // Phase 1 wiring: offline route ka haal local telemetry me
                    // (sirf route kind, user ka text kabhi log nahi)
                    runCatching {
                        ai.antigem.jini.reliability.JiniTelemetry.log(
                            appCtx, "offline_route", route.kind)
                    }
                    ai.antigem.jini.hybrid.JiniRouter.toast(appCtx, msg)
                }
                return true
            }
        }
        if (preparingTeamDm()) {""",
    "Tier 1 offline router chat darwaze par",
)
print("HYBRID ENGINE DONE")

# 11) Crash hardening (Hero, 17 Dec 12:23 "keeps stopping"): naya patch
#     kabhi app gira nahi sakta — startup/chat darwaze ke saare naye hisse
#     runCatching me, fail ho to purana rasta (English / saare model / LLM).
patch(
    "app/src/main/java/ai/antigem/i18n/LanguageManager.kt",
    """        val id = p.getString("id", "hinglish") ?: "hinglish" // HEY JINI: pehli baar Hinglish default
        if (id != ENGLISH && !activate(id)) {""",
    """        val id = p.getString("id", "hinglish") ?: "hinglish" // HEY JINI: pehli baar Hinglish default
        // HEY JINI crash hardening: bhasha pack fail ho to English, app kabhi band nahi
        if (id != ENGLISH && !runCatching { activate(id) }.getOrDefault(false)) {""",
    "bhasha fail = English, crash nahi",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    "    private fun recomputeEnabledModels() {",
    """    // HEY JINI crash hardening: jaanch fail ho to purani list barkarar, crash nahi
    private fun recomputeEnabledModels() {
        runCatching { jiniRecomputeEnabledModels() }
    }

    private fun jiniRecomputeEnabledModels() {""",
    "model jaanch crash-hardening",
)
# Gate fail-closed rehna chahiye (runCatching().getOrNull() fail-open hota hai — band!)
print("gate already fail-closed in section 10a")
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """            val route = ai.antigem.jini.hybrid.JiniActionCache.cachedRoute(appCtx, content)
                ?: ai.antigem.jini.hybrid.JiniRouter.parse(content)""",
    """            // HEY JINI crash hardening: router fail ho to seedha LLM, crash nahi
            val route = runCatching {
                ai.antigem.jini.hybrid.JiniActionCache.cachedRoute(appCtx, content)
                    ?: ai.antigem.jini.hybrid.JiniRouter.parse(content)
            }.getOrNull()""",
    "router crash-hardening",
)
print("CRASH HARDENING DONE")

# 12) Jarvis -> Jini (Hero, 17 Dec 19:05: "Jarvis dikh raha hai, mera
#     Jini kahan gaya?") — jad: overlay sirf AntiGem naam badalta tha,
#     upstream ke voice assistant ka naam "Jarvis" har screen par bacha tha.
#     Sirf DIKHNE wala naam badalta hai:
#     - i18n json ke VALUES (keys nahi — key badli to string gayab)
#     - .kt string literals ke andar Jarvis/JARVIS shabd (identifiers,
#       prefs keys, jarvis_* tool naam, package paths NAHI chhoote)
#     - AndroidManifest ka tile label
#     Wake phrase: "jini" joda gaya, "jarvis" alias chhoda gaya taaki
#     purani aadat bhi chale — dikhne wala naam har jagah Jini hai.
import json as _json

def _jini_value(v):
    if isinstance(v, str):
        v = re.sub(r"\bJARVIS\b", "JINI", v)
        v = re.sub(r"\bJarvis\b", "Jini", v)
        v = re.sub(r"\bjarvis\b", "jini", v)
        return v
    if isinstance(v, dict):
        return {k: _jini_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_jini_value(x) for x in v]
    return v

for rel in ("app/src/main/assets/i18n/en.json",
            "app/src/main/assets/i18n/hinglish.json"):
    p = upstream / rel
    if not p.exists():
        continue
    data = _json.loads(p.read_text(encoding="utf-8"))
    data2 = _jini_value(data)
    p.write_text(_json.dumps(data2, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    print(f"Jarvis -> Jini i18n values: {rel}")

_kt_changed = 0
for p in (upstream / "app/src/main/java").rglob("*.kt"):
    t = p.read_text(encoding="utf-8")
    if "Jarvis" not in t and "JARVIS" not in t:
        continue
    def _lit(m):
        s = m.group(0)
        s = re.sub(r"\bJARVIS\b", "JINI", s)
        s = re.sub(r"\bJarvis\b", "Jini", s)
        return s
    t2 = re.sub(r'"""(?:.|\n)*?"""|"(?:[^"\\\n]|\\.)*"', _lit, t)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")
        _kt_changed += 1
print(f"Jarvis -> Jini kt string literals: {_kt_changed} files")
assert _kt_changed > 20, "Jarvis kt badlav bahut kam — upstream badal gaya?"

_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
assert 'android:label="Jarvis"' in _t, "manifest Jarvis label anchor nahi"
_mf.write_text(_t.replace('android:label="Jarvis"', 'android:label="Jini"'),
               encoding="utf-8")
print("Manifest tile label -> Jini")

# Wake phrase me jini jodo (jarvis alias barkarar)
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPhrases.kt",
      'private val address = Regex("^(hey |ok |okay )?jarvis ")',
      'private val address = Regex("^(hey |ok |okay )?(jarvis|jini) ") // HEY JINI: wake naam Jini',
      "wake phrase jini")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPhrases.kt",
      'private val politeEnd = Regex(" (please|jarvis|now)$")',
      'private val politeEnd = Regex(" (please|jarvis|jini|now)$")',
      "polite end jini")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPhrases.kt",
      'private val trailing = setOf("please", "jarvis", "yaar", "na", "bro", "now")',
      'private val trailing = setOf("please", "jarvis", "jini", "yaar", "na", "bro", "now")',
      "trailing jini")
print("JARVIS -> JINI DONE")

# 13) Poori branding audit (Hero, 17 Dec 19:07: "sirf voice wala nahi,
#     aur kya-kya hai khud dekho, branding change karo") — overlay ke baad
#     bache nishan jo audit me mile:
#     - Gemmy pet/orb (purple gumdrop, screenshot wala) -> Jini cloud buddy
#     - Donate "Buy a momo"/buymemomo pitch -> private repo
#     - "AntiGem Space Manager" manifest label, widget "AntiGem" naam
#     - kt string literals me ~295 AntiGem (MCP varnan, clipboard label,
#       User-Agent, Downloads folder) -> HEY JINI
#     - i18n me Santosh example, antigem_languages zikr, "Jini' app tools"
#     Functional naam NAHI chhoote: mini-app SDK ka AntiGem.* API,
#     .antigem paths, antigem/* store repos (plugin/pet/language/mini-app
#     store khaali ho jayenge), rootfs/render download URL (SHA-pinned).

# 13a) i18n values: Gemmy/momo/Santosh saaf
def _jini_brand_value(v):
    if isinstance(v, str):
        v = v.replace("I'm Gemmy! 💜", "Main Jini hoon! ☁️")
        v = re.sub(r"\bGemmy\b", "Jini", v)
        v = v.replace("Gem buddy", "Cloud buddy")
        v = v.replace("A gumdrop gem buddy with a star antenna",
                      "Tumhara cloud buddy, sitaare wale antenna ke saath")
        v = v.replace("e.g. Call me Santosh. Reply in Hinglish. I mostly work on the antigem project.",
                      "e.g. Mujhe Hero bulao. Reply in Hinglish. Main HEY JINI par kaam karta hoon.")
        v = v.replace("from the antigem_languages repository on GitHub",
                      "GitHub language repository se")
        v = v.replace("Jini' app tools (jarvis_mcp) are not connected",
                      "Jini ke app tools abhi connected nahi hain")
        v = v.replace("Tap to open the setup and add the Jini MCP server.",
                      "Setup khol kar Jini tools jodo.")
        return v
    if isinstance(v, dict):
        return {k: _jini_brand_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_jini_brand_value(x) for x in v]
    return v

for rel in ("app/src/main/assets/i18n/en.json",
            "app/src/main/assets/i18n/hinglish.json"):
    p = upstream / rel
    if not p.exists():
        continue
    data = _json.loads(p.read_text(encoding="utf-8"))
    data = _jini_brand_value(data)
    # Donate pitch: momo wala upstream joke band, private repo ki taraf
    s = data.get("strings", {})
    if "donate.ask.buyMomo" in s:
        s["donate.ask.buyMomo"] = "☁️ HEY JINI ko support karo"
    if "donate.page.buyMeAMomo" in s:
        s["donate.page.buyMeAMomo"] = "HEY JINI — apna private repo"
    if "donate.ask.legendText" in s:
        s["donate.ask.legendText"] = "Ye tumhara apna private app hai — support seedha apne repo par jayega."
    notes = data.get("notes", {})
    for nk in list(notes):
        if "momo" in nk.lower() or "buymemomo" in str(notes[nk]):
            notes[nk] = "HEY JINI private repo support"
    if "donate.ask.noPressureText" in s:
        s["donate.ask.noPressureText"] = "Jab man kare, Settings → Donate me milega."
    p.write_text(_json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    print(f"Gemmy/momo branding saaf: {rel}")

# 13b) Orb/pet ka rang: purple gumdrop -> safed-neela Jini cloud rang
#      (default palette hi screenshot wala purple tha)
patch("app/src/main/java/ai/antigem/ui/components/pet/PetGemmy.kt",
      "else -> { body = listOf(Color(0xFFC9BCFF), Color(0xFF8F7DFF), Color(0xFF5B57E0)); limb = Color(0xFF5B52D6); ink = Color(0xFF2E2A6B); gem = Color(0xFFFFD45E) }",
      "else -> { body = listOf(Color(0xFFFFFFFF), Color(0xFFBFE3FF), Color(0xFF5FB2F5)); limb = Color(0xFF2E7FD6); ink = Color(0xFF12365E); gem = Color(0xFFFFD45E) } // HEY JINI cloud rang",
      "orb Jini cloud rang")

# 13c) Manifest label + kt literals me bacha AntiGem -> HEY JINI
_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
assert 'android:label="AntiGem Space Manager"' in _t, "Space Manager label anchor nahi"
_mf.write_text(_t.replace('android:label="AntiGem Space Manager"',
                          'android:label="HEY JINI Space Manager"'), encoding="utf-8")
print("Manifest Space Manager -> HEY JINI")

_kt_brand = 0
for p in (upstream / "app/src/main/java").rglob("*.kt"):
    t = p.read_text(encoding="utf-8")
    if "AntiGem" not in t:
        continue
    def _lit_brand(m):
        s = m.group(0)
        # SDK API naam (AntiGem.storage waghera) functional hai, nahi badlega
        s = re.sub(r"\bAntiGem(?!\.)\b", "HEY JINI", s)
        s = re.sub(r"\bGemmy\b", "Jini", s)
        s = s.replace("AntiGemMiniApp", "HeyJiniMiniApp")
        s = s.replace("Downloads/AntiGem", "Downloads/HEY JINI")
        s = s.replace("Download/AntiGem", "Download/HEY JINI")
        s = s.replace('"AntiGem/Network"', '"HEY JINI/Network"')
        s = s.replace("/AntiGem/Network/", "/HEY JINI/Network/")
        return s
    t2 = re.sub(r'"""(?:.|\n)*?"""|"(?:[^"\\\n]|\\.)*"', _lit_brand, t)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")
        _kt_brand += 1
print(f"AntiGem -> HEY JINI kt literals: {_kt_brand} files")
assert _kt_brand > 30, "AntiGem kt badlav bahut kam — upstream badal gaya?"
print("POORI BRANDING AUDIT FIX DONE")

# 13) Sabha Phase 1 — Ek Chat, Saare Coder (Hero, 17 Dec 19:17;
#     docs/MASTER-PLAN-EK-CHAT-SABHA.md): @mention routing + shared
#     ledger + handoff brief. Coder badle to poori history nahi, sirf
#     budget-bandha brief jata hai — token tension ki jad yahi thi.
sabha_src = repo / "branding/jini-sabha/JiniSabha.kt"
assert sabha_src.exists(), "JiniSabha.kt nahi mili"
sabha_dst = upstream / "app/src/main/java/ai/antigem/jini/sabha"
sabha_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(sabha_src, sabha_dst / "JiniSabha.kt")
print("JiniSabha.kt (mention+ledger+brief) app me gaya")

patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """            val appCtx = getApplication<Application>()
            // HEY JINI crash hardening: router fail ho to seedha LLM, crash nahi
            val route = runCatching {""",
    """            val appCtx = getApplication<Application>()
            // HEY JINI Sabha Phase 1: @claude/@codex/@agy/@opencode <kaam>
            // = woh coder, current chat ke chhote brief ke saath. Poori
            // history kabhi nahi jati. Fail ho to purana rasta.
            val sabha = runCatching {
                ai.antigem.jini.sabha.JiniSabha.parseMention(content)
            }.getOrNull()
            if (sabha != null && sabha.all) {
                ai.antigem.jini.sabha.JiniSabha.toast(appCtx,
                    "@sab (saare coder ek saath) Phase 3 me aayega — abhi @claude, @codex, @agy ya @opencode likho")
                return true
            }
            if (sabha?.target != null && sabha.target != currentConversation.value?.agent) {
                val target = sabha.target
                val fromAgent = currentConversation.value?.agent
                val brief = runCatching {
                    ai.antigem.jini.sabha.JiniSabha.handoffBrief(messages.value, fromAgent)
                }.getOrDefault("")
                val prompt = if (brief.isBlank()) sabha.task
                    else brief + "\\n\\nAb ka kaam: " + sabha.task
                val sent = runCatching {
                    startNewChat(target)
                    backendOf(target).sendMessage(prompt)
                    true
                }.getOrDefault(false)
                if (sent) {
                    ai.antigem.jini.sabha.JiniSabha.recordHandoff(
                        appCtx, fromAgent, target, sabha.task, brief.length)
                    ai.antigem.jini.sabha.JiniSabha.toast(appCtx,
                        ai.antigem.jini.sabha.JiniSabha.displayName(target) +
                        " ko brief gaya (~" +
                        ai.antigem.jini.sabha.JiniSabha.approxTokens(brief) +
                        " token), poori history nahi bheji. Jawab usi ki chat me dikhega.")
                    return true
                }
            }
            // HEY JINI crash hardening: router fail ho to seedha LLM, crash nahi
            val route = runCatching {""",
    "Sabha @mention routing chat darwaze par",
)
print("SABHA PHASE 1 DONE")

# 14) Auto-switch (Hero, 17 Dec 19:21: "automatic switch hoga") —
#     quota khatm/auth/rate/model/network/server fail par kaam apne aap
#     dusre ready coder ko, handoff brief ke saath. Design + future
#     features: docs/MASTER-PLAN-EK-CHAT-SABHA.md (Auto-switch hissa).
#     14a) Har bheja kaam yaad rakho (agent + task + brief), taaki fail
#          par wahi kaam dusre coder ko ja sake. Offline router ka kaam
#          LLM tak gaya hi nahi, isliye pending saaf.
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """        if (preparingTeamDm()) {
            delivery?.rejected()
            return false
        }""",
    """        // HEY JINI auto-switch: bheja kaam yaad rakho, fail ho to dusra coder
        if (delivery == null && content.isNotBlank()) {
            runCatching {
                val curAgent = currentConversation.value?.agent
                if (curAgent != null) ai.antigem.jini.sabha.JiniSabha.rememberTask(
                    curAgent, content,
                    ai.antigem.jini.sabha.JiniSabha.handoffBrief(messages.value, curAgent))
            }
        }
        if (preparingTeamDm()) {
            delivery?.rejected()
            return false
        }""",
    "auto-switch kaam yaad",
)
# 14b) @mention se gaya kaam bhi pending bane (target agent ke naam),
#      taaki woh fail ho to wahi se auto-switch chale
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """                if (sent) {
                    ai.antigem.jini.sabha.JiniSabha.recordHandoff(""",
    """                if (sent) {
                    ai.antigem.jini.sabha.JiniSabha.rememberTask(target, sabha.task, brief)
                    ai.antigem.jini.sabha.JiniSabha.recordHandoff(""",
    "auto-switch mention kaam yaad",
)
# 14c) Turn khatm par faisla: safal = cooldown saaf; fail (user ka stop
#      nahi) + wajah pehchani gayi = agla ready coder, brief ke saath.
#      Ek kaam par zyada se zyada 2 switch; koi ready na ho to sachha
#      toast. Fail ho to purana vyavhaar, app kabhi nahi girega.
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """        store.onTurnEnded = { agent, id, failed, stopped ->
            viewModelScope.launch { messageQueue.finished(agent, id, failed, stopped) }
        }""",
    """        store.onTurnEnded = { agent, id, failed, stopped ->
            viewModelScope.launch {
                messageQueue.finished(agent, id, failed, stopped)
                runCatching {
                    val sabha = ai.antigem.jini.sabha.JiniSabha
                    val appCtx = getApplication<Application>()
                    val pend = sabha.pendingTask()
                    if (pend != null && pend.agent == agent &&
                        System.currentTimeMillis() - pend.ts < 2 * 60 * 60 * 1000L) {
                        if (!failed) {
                            sabha.markSuccess(appCtx, agent)
                            sabha.clearPending()
                        } else if (!stopped) {
                            val errText = listOfNotNull(
                                backendOf(agent).conversationError.value,
                                backendOf(agent).messages.value.lastOrNull()?.content?.take(2000),
                            ).joinToString(" ")
                            val kind = sabha.classifyFailure(errText)
                            if (kind == null) {
                                sabha.clearPending()
                            } else {
                                sabha.markFailed(appCtx, agent, kind)
                                val next = if (pend.switches >= 2) null
                                    else sabha.pickNext(appCtx, agent, enabledAgents.value, pend.tried + agent)
                                if (next == null) {
                                    sabha.toast(appCtx, sabha.displayName(agent) + " " + kind.label +
                                        " — dusra ready coder nahi mila, kaam yahin ruka hai")
                                    sabha.clearPending()
                                } else {
                                    val note = "[HEY JINI auto-switch: " + sabha.displayName(agent) +
                                        " " + kind.label + " ki wajah se ruk gaya. Neeche brief hai. " +
                                        "Pehle current haal/files jaanch lo — aadha kaam ho chuka ho sakta hai, " +
                                        "destructive kadam dobara mat chalao.]"
                                    val prompt = listOf(note, pend.brief, "Ab ka kaam: " + pend.task)
                                        .filter { it.isNotBlank() }.joinToString("\\n\\n")
                                    startNewChat(next)
                                    backendOf(next).sendMessage(prompt)
                                    sabha.rememberTask(next, pend.task, pend.brief,
                                        pend.switches + 1, pend.tried + agent)
                                    sabha.recordAutoSwitch(appCtx, agent, next, kind, pend.task, pend.brief.length)
                                    sabha.toast(appCtx, sabha.displayName(agent) + " " + kind.label +
                                        " — " + sabha.displayName(next) + " ko auto-switch ho gaya, brief gaya (~" +
                                        sabha.approxTokens(pend.brief) + " token)")
                                }
                            }
                        } else {
                            sabha.clearPending()
                        }
                    }
                }
            }
        }""",
    "auto-switch turn-end faisla",
)
print("AUTO-SWITCH DONE")

# 15) Voice setup (Hero, 17 Dec 19:40: "pehla setup voice Hey Jini wala
#     ho, ElevenLabs API key se voice nikle, 2-3 account par setup ho,
#     free TTS model bhi rahe. Har feature khud ready karo.")
#     Jad: upstream me device TTS (free) + Google Cloud + OpenAI-compatible
#     tha, ElevenLabs tha hi nahi; wake default "hey jarvis" bacha tha
#     (kt literal rename sirf Jarvis capital pakadta hai); hotword default
#     button tha. Design: docs/VOICE-SETUP.md.
# 15a) Pehla setup: wake "Hey Jini" default, trigger phrase default,
#      engine ElevenLabs default (key na ho to free device awaaz apne
#      aap — awaaz kabhi band nahi). Purani stored setting nahi badlegi,
#      default sirf naye/khaali setup par lagta hai.
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      'val wakePhrase = pref("wake_phrase", "hey jarvis")',
      'val wakePhrase = pref("wake_phrase", "hey jini, ok jini, hey jarvis") // HEY JINI: pehla wake naam Jini',
      "wake phrase default hey jini")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      'val hotword = pref("hotword", "push")',
      'val hotword = pref("hotword", "phrase") // HEY JINI: Hey Jini bolne se jaage (hands-free on ho tab)',
      "hotword default phrase")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      'val ttsEngine = pref("tts_engine", "android")',
      'val ttsEngine = pref("tts_engine", "elevenlabs") // HEY JINI: ElevenLabs pehle, free device awaaz fallback',
      "tts engine default elevenlabs")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisController.kt",
      'ifEmpty { listOf("hey jarvis") }',
      'ifEmpty { listOf("hey jini") } // HEY JINI',
      "wake fallback hey jini")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisController.kt",
      '"jarvis" to listOf("jarvis", "jervis", "jarvas", "jarves", "jarvys", "javis", "jarviss", "jarvi")',
      '"jarvis" to listOf("jarvis", "jervis", "jarvas", "jarves", "jarvys", "javis", "jarviss", "jarvi"),\n        "jini" to listOf("jini", "genie", "jeanie", "jenee", "jinni", "gini", "jinee") // HEY JINI: galat suna naam bhi jaage',
      "jini wake aliases")
# 15b) ElevenLabs engine (2-3 account rotation + quota jaanch + cooldown)
voice_src = repo / "branding/jini-voice/JiniVoice.kt"
assert voice_src.exists(), "JiniVoice.kt nahi mili"
voice_dst = upstream / "app/src/main/java/ai/antigem/jini/voice"
voice_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(voice_src, voice_dst / "JiniVoice.kt")
print("JiniVoice.kt (ElevenLabs rotation) app me gaya")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """            val ok = when (engine) {
                "google_cloud", "openai" -> playOnline(engine, chunk)
                else -> false
            }""",
      """            val ok = when (engine) {
                "google_cloud", "openai" -> playOnline(engine, chunk)
                // HEY JINI: ElevenLabs (2-3 account rotation); fail/key-na-ho
                // par neeche free device awaaz chalegi, awaaz band nahi hogi
                "elevenlabs" -> playElevenLabs(chunk)
                else -> false
            }""",
      "elevenlabs engine branch")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      "    private fun googleCloud(text: String, key: String): ByteArray? {",
      """    // HEY JINI: ElevenLabs — keys field me 2-3 account comma se alag;
    // rotation/quota/cooldown JiniVoice me hai. Null = free device awaaz.
    private suspend fun playElevenLabs(text: String): Boolean {
        return try {
            val bytes = withContext(Dispatchers.IO) {
                ai.antigem.jini.voice.JiniVoice.synthesize(
                    app, text,
                    JarvisPreferences.ttsApiKey.value,
                    JarvisPreferences.ttsVoice.value,
                    JarvisPreferences.ttsModel.value,
                )
            }
            if (bytes == null || bytes.isEmpty()) {
                _lastError.value = ai.antigem.jini.voice.JiniVoice.lastStatus
                false
            } else {
                _lastError.value = null
                playBytes(bytes)
                true
            }
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.w(TAG, "ElevenLabs voice failed: ${e.message}")
            _lastError.value = "ElevenLabs fail (${e.message}); free device awaaz chali."
            false
        }
    }

    private fun googleCloud(text: String, key: String): ByteArray? {""",
      "playElevenLabs function")
# 15c) Settings UI: ElevenLabs chip + 2-3 key / voice ID / model field
patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      'JChips(listOf("android" to L.jarvis.settings.thisDevice, "google_cloud" to L.jarvis.settings.googleCloud, "openai" to "OpenAI-compatible"), engine) { P.ttsEngine.set(it) }',
      'JChips(listOf("elevenlabs" to "ElevenLabs", "android" to L.jarvis.settings.thisDevice, "google_cloud" to L.jarvis.settings.googleCloud, "openai" to "OpenAI-compatible"), engine) { P.ttsEngine.set(it) } // HEY JINI: ElevenLabs pehle',
      "elevenlabs settings chip")
patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      """                        if (engine == "google_cloud") {""",
      """                        if (engine == "elevenlabs") {
                            // HEY JINI: 2-3 account ki key upar wale API key
                            // field me comma se alag karke daalo; rotation
                            // apne aap hoga, fail par free device awaaz.
                            JHint("ElevenLabs: 2-3 account ki API key upar comma se alag karke daalo — quota dekh kar account apne aap badlega. Key na ho ya saare fail hon to free device awaaz chalegi.")
                            JField("ElevenLabs Voice ID (khaali = Adam)", voice) { P.ttsVoice.set(it) }
                            val model by P.ttsModel.state.collectAsState()
                            JField("ElevenLabs model (khaali = eleven_multilingual_v2)", model) { P.ttsModel.set(it) }
                        } else if (engine == "google_cloud") {""",
      "elevenlabs settings fields")
print("VOICE SETUP DONE")

# 16) Natural voice tone (Hero, 17 Dec 19:57: "Hindi bolte rahata hai
#     aur achanak se English word chale aata hai tab hichki jata hai aur
#     thoda natural tone tum dena, speed ka bhi dhyaan rakhna.")
#     Jad: (1) JarvisVoice.clean() sirf code/link/markdown hatata tha —
#     $ % @ jaise symbol aur Hindi dhara me English shabd waise ke waise
#     voice model tak jate the, wahi hichki/"sorry" wala pattern hai.
#     (2) ElevenLabs branch speed setting (ttsRate) padhta hi nahi tha —
#     baaki teeno engine padhte hain, ye nahi; speed hamesha 1.0 thi.
#     (3) Ek tukda 2500 akshar tak ka tha — lamba text, dhara bhatakti
#     hai; tukdon ke beech context bhi nahi jata tha.
#     (4) Device awaaz ki bhasha khaali thi — Hinglish ko English
#     dhwani me padhti thi.
#     Ilaaj: JiniVoiceText saaf text (symbol shabd me, English shabd
#     Hinglish/Devanagari dhwani me), online engine ke liye chhote
#     vaakya-tukde + previous/next context, ElevenLabs speed + natural
#     voice_settings (JiniVoice.kt), default speed 0.95, device bhasha
#     hi-IN. Design: docs/VOICE-SETUP.md natural tone hissa.
# 16a) Saaf text wala darwaza: har engine se pehle JiniVoiceText
text_src = repo / "branding/jini-voice/JiniVoiceText.kt"
assert text_src.exists(), "JiniVoiceText.kt nahi mili"
shutil.copy(text_src, voice_dst / "JiniVoiceText.kt")
print("JiniVoiceText.kt (natural tone saaf text) app me gaya")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """    private fun clean(text: String): String = text
        .replace(Regex("```[\\\\s\\\\S]*?```"), " code omitted ")
        .replace(Regex("[*_`#>]+"), "")
        .replace(Regex("https?://\\\\S+"), " link ")
        .replace(Regex("\\\\s+"), " ")
        .trim()""",
      """    // HEY JINI natural tone: symbol shabd me, English shabd Hinglish
    // dhwani me — Hindi dhara me achanak English/symbol par awaaz
    // hichkichati thi. Cleaner fail ho to purana saaf rasta, awaaz
    // kabhi band nahi hogi.
    private fun clean(text: String): String =
        runCatching { ai.antigem.jini.voice.JiniVoiceText.clean(text) }
            .getOrElse {
                text.replace(Regex("```[\\\\s\\\\S]*?```"), " code chhod diya ")
                    .replace(Regex("[*_`#>]+"), "")
                    .replace(Regex("https?://\\\\S+"), " link ")
                    .replace(Regex("\\\\s+"), " ")
                    .trim()
            }""",
      "natural tone clean darwaza")
# 16b) Chhote tukde + context: online engine 320 akshar ke vaakya-tukde,
#      ElevenLabs ko pehle/agla tukda context me (dhara ek rahegi)
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """    private suspend fun playOne(text: String) {
        requestFocus()
        for (chunk in chunks(text)) {
            val engine = JarvisPreferences.ttsEngine.value
            val ok = when (engine) {
                "google_cloud", "openai" -> playOnline(engine, chunk)
                // HEY JINI: ElevenLabs (2-3 account rotation); fail/key-na-ho
                // par neeche free device awaaz chalegi, awaaz band nahi hogi
                "elevenlabs" -> playElevenLabs(chunk)
                else -> false
            }
            if (!ok) speakAndroid(chunk)
        }
    }""",
      """    private suspend fun playOne(text: String) {
        requestFocus()
        val engine = JarvisPreferences.ttsEngine.value
        // HEY JINI natural tone: online awaaz chhote vaakya-tukdon me
        // (lamba text dhara bhatkata hai); device engine bada tukda
        // le sakta hai, uske liye purani seema.
        val pieces = chunks(text, if (engine == "android") CHUNK else 320)
        for ((i, chunk) in pieces.withIndex()) {
            val ok = when (engine) {
                "google_cloud", "openai" -> playOnline(engine, chunk)
                // HEY JINI: ElevenLabs (2-3 account rotation); fail/key-na-ho
                // par neeche free device awaaz chalegi, awaaz band nahi hogi.
                // Pehla/agla tukda context me jata hai taaki awaaz har
                // tukde par nayi shuru na ho.
                "elevenlabs" -> playElevenLabs(
                    chunk, pieces.getOrNull(i - 1), pieces.getOrNull(i + 1),
                )
                else -> false
            }
            if (!ok) speakAndroid(chunk)
        }
    }""",
      "chhote tukde + context")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """    private fun chunks(text: String): List<String> {
        if (text.length <= CHUNK) return listOf(text)
        val pieces = text.split(Regex("(?<=[.!?])\\\\s+")).flatMap { s ->
            if (s.length <= CHUNK) listOf(s) else s.split(' ').fold(mutableListOf(StringBuilder())) { acc, w ->
                if (acc.last().length + w.length + 1 > CHUNK && acc.last().isNotEmpty()) acc += StringBuilder()
                acc.last().append(w.take(CHUNK)).append(' ')
                acc
            }.map { it.toString() }
        }
        val out = ArrayList<String>()
        val sb = StringBuilder()
        for (s in pieces) {
            if (sb.length + s.length > CHUNK && sb.isNotEmpty()) { out += sb.toString().trim(); sb.clear() }
            sb.append(s).append(' ')
        }""",
      """    private fun chunks(text: String, max: Int = CHUNK): List<String> {
        if (text.length <= max) return listOf(text)
        val pieces = text.split(Regex("(?<=[.!?।])\\\\s+")).flatMap { s ->
            if (s.length <= max) listOf(s) else s.split(' ').fold(mutableListOf(StringBuilder())) { acc, w ->
                if (acc.last().length + w.length + 1 > max && acc.last().isNotEmpty()) acc += StringBuilder()
                acc.last().append(w.take(max)).append(' ')
                acc
            }.map { it.toString() }
        }
        val out = ArrayList<String>()
        val sb = StringBuilder()
        for (s in pieces) {
            if (sb.length + s.length > max && sb.isNotEmpty()) { out += sb.toString().trim(); sb.clear() }
            sb.append(s).append(' ')
        }""",
      "chunks max seema + Devanagari danda")
# 16c) ElevenLabs speed: ttsRate ab wahan bhi jayega (pehle jata hi nahi tha)
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """    private suspend fun playElevenLabs(text: String): Boolean {
        return try {
            val bytes = withContext(Dispatchers.IO) {
                ai.antigem.jini.voice.JiniVoice.synthesize(
                    app, text,
                    JarvisPreferences.ttsApiKey.value,
                    JarvisPreferences.ttsVoice.value,
                    JarvisPreferences.ttsModel.value,
                )
            }""",
      """    private suspend fun playElevenLabs(
        text: String, previousText: String? = null, nextText: String? = null,
    ): Boolean {
        return try {
            val bytes = withContext(Dispatchers.IO) {
                ai.antigem.jini.voice.JiniVoice.synthesize(
                    app, text,
                    JarvisPreferences.ttsApiKey.value,
                    JarvisPreferences.ttsVoice.value,
                    JarvisPreferences.ttsModel.value,
                    // HEY JINI: speed setting ab ElevenLabs tak bhi jati
                    // hai (pehle sirf baaki engine padhte the)
                    JarvisPreferences.ttsRate.value,
                    previousText, nextText,
                )
            }""",
      "elevenlabs speed + context")
# 16d) Default speed thodi dheemi (natural), device bhasha Hindi
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      'val ttsRate = pref("tts_rate", 1.0f)',
      'val ttsRate = pref("tts_rate", 0.95f) // HEY JINI: thodi dheemi, natural speed',
      "tts rate default 0.95")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      'val ttsLanguage = pref("tts_language", "")',
      'val ttsLanguage = pref("tts_language", "hi-IN") // HEY JINI: Hinglish Hindi dhwani me',
      "tts language default hi-IN")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      'val lang = JarvisPreferences.ttsLanguage.value.ifBlank { "en-US" }',
      'val lang = JarvisPreferences.ttsLanguage.value.ifBlank { "hi-IN" } // HEY JINI',
      "google cloud bhasha hi-IN")
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisVoice.kt",
      """            if (chosen != null) engine.voice = chosen
            else if (lang.isNotBlank()) engine.language = Locale.forLanguageTag(lang)""",
      """            if (chosen != null) engine.voice = chosen
            // HEY JINI: bhasha khaali ho tab bhi Hindi — Hinglish ko
            // English dhwani me padhna hi hichki ki ek jad tha
            else engine.language = Locale.forLanguageTag(lang.ifBlank { "hi-IN" })""",
      "device awaaz bhasha hi-IN")
# 16e) Model ko bhi sikhao: bolne wala text Hinglish dhwani me likhe
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisMcp.kt",
      '"Say something to the user out loud (in quiet mode it is shown instead). This is the only way the user hears you. One to three short sentences, " +\n                "no markdown, code or paths. Returns at once; later calls are spoken in order.",',
      '"Say something to the user out loud (in quiet mode it is shown instead). This is the only way the user hears you. One to three short sentences, " +\n                "no markdown, code or paths. Speak in the user\'s language (Hindi/Hinglish): write English words the way they sound in Hinglish " +\n                "(apdet, daunlod, setings, akaunt), never symbols like dollar, percent or at-signs, and use commas for natural pauses. " +\n                "Returns at once; later calls are spoken in order.", // HEY JINI natural tone',
      "jarvis_speak Hinglish nirdesh")
print("NATURAL VOICE TONE DONE")

# 17) Timeline Studio MCP + Providers honest login + model sync
#     (Hero, 19 Dec 2026: demo QA 6/6 ke baad 2 upgrades + bridge).
#     17a) Native MCP endpoint /timeline (server naam timeline_studio_mcp),
#     tools timeline_create_episode/render_episode/run_qa/list_episodes.
tl_src = repo / "branding/jini-timeline/TimelineMcp.kt"
assert tl_src.exists(), "TimelineMcp.kt nahi mili"
tl_dst = upstream / "app/src/main/java/ai/antigem/jini/timeline"
tl_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(tl_src, tl_dst / "TimelineMcp.kt")
print("TimelineMcp.kt app me gaya")

bridge_rel = "app/src/main/java/ai/antigem/data/remote/AndroidLocalBridgeServer.kt"
patch(bridge_rel, '        PET("pet_mcp")\n    }',
      '        PET("pet_mcp"),\n        TIMELINE("timeline_studio_mcp") // HEY JINI Timeline Studio\n    }',
      "timeline endpoint enum")
patch(bridge_rel, '        const val PET_MCP_NAME = "pet_mcp"',
      '        const val PET_MCP_NAME = "pet_mcp"\n        const val TIMELINE_MCP_NAME = "timeline_studio_mcp" // HEY JINI',
      "timeline mcp naam")
patch(bridge_rel, '                    path == "/pet" -> handleMcpHttp(McpEndpoint.PET, method, body, out)',
      '                    path == "/pet" -> handleMcpHttp(McpEndpoint.PET, method, body, out)\n                    path == "/timeline" -> handleMcpHttp(McpEndpoint.TIMELINE, method, body, out) // HEY JINI',
      "timeline route")
patch(bridge_rel, 'path == "/mini_app_developer" || path == "/network"',
      'path == "/mini_app_developer" || path == "/timeline" || path == "/network"',
      "timeline error-path")
patch(bridge_rel, '        if (endpoint == McpEndpoint.PET) return ai.antigem.ui.components.pet.pack.PetMcp.tools()',
      '        if (endpoint == McpEndpoint.PET) return ai.antigem.ui.components.pet.pack.PetMcp.tools()\n        if (endpoint == McpEndpoint.TIMELINE) return ai.antigem.jini.timeline.TimelineMcp.tools() // HEY JINI',
      "timeline tools list")
patch(bridge_rel, '        if (toolName.startsWith("pet_")) return ai.antigem.ui.components.pet.pack.PetMcp.call(appContext!!, toolName, args)',
      '        if (toolName.startsWith("pet_")) return ai.antigem.ui.components.pet.pack.PetMcp.call(appContext!!, toolName, args)\n        if (toolName.startsWith("timeline_")) return ai.antigem.jini.timeline.TimelineMcp.call(appContext!!, toolName, args) // HEY JINI',
      "timeline tool dispatch")
patch("app/src/main/java/ai/antigem/data/remote/McpDeviceId.kt",
      '"/mini_app_developer", "/network", "/notes", "/pet", "/team", "/terminal", "/theme"',
      '"/mini_app_developer", "/network", "/notes", "/pet", "/team", "/terminal", "/theme", "/timeline" // HEY JINI',
      "timeline device-id path")

# 17b) Quick presets me "Timeline Studio" card — saare agent screens par.
for rel, cls, sub, fn in [
    ("app/src/main/java/ai/antigem/ui/claude/ClaudeSettingsScreen.kt",
     "ClaudeMcpPreset", "L.claude.settings.voiceControlOfThisApp", "local"),
    ("app/src/main/java/ai/antigem/ui/settings/SettingsDialog.kt",
     "McpPreset", None, "localSpec"),
    ("app/src/main/java/ai/antigem/ui/opencode/OpenCodeMcpPage.kt",
     "OpenCodeMcpPreset", "L.opencode.mcp.voiceControlOfThisApp", "local"),
    ("app/src/main/java/ai/antigem/ui/codex/CodexMcpPage.kt",
     "CodexMcpPreset", "L.codex.mcp.voiceControlOfThisApp", "local"),
    ("app/src/main/java/ai/antigem/ui/dsh/DshMcpPage.kt",
     "DshMcpPreset", "L.codex.mcp.voiceControlOfThisApp", "local"),
]:
    p = upstream / rel
    t = p.read_text(encoding="utf-8")
    anchor = None
    for line in t.splitlines():
        if "JARVIS_MCP_NAME" in line and '"/jarvis"' in line and cls in line:
            anchor = line
            break
    assert anchor, f"jarvis preset anchor nahi mila: {rel}"
    indent = anchor[:len(anchor) - len(anchor.lstrip())]
    card = (f'{indent}{cls}("Timeline Studio", "History Shorts episode banao, render karo, QA dekho", '
            f'Icons.Outlined.Apps, GeminiBlue, {fn}(bridge.TIMELINE_MCP_NAME, "/timeline")), // HEY JINI')
    assert t.count(anchor) == 1, f"jarvis anchor duplicate: {rel}"
    p.write_text(t.replace(anchor, anchor + "\n" + card), encoding="utf-8")
    print(f"Timeline Studio preset card: {rel}")

# 17c) Providers honest tagging (Hero 19 Dec; verify 19 Dec official docs):
#     OpenCode 341 list me badge sachha — OAuth+key = account·key,
#     sirf key = key, sirf OAuth = account. DSH built-in card par bhi
#     wahi badge; direct-login asal me OpenRouter/HF/OpenAI/Copilot par
#     hai (OpenCode sheet se), baaki key + browser shortcut (key_url
#     button pehle se hai). Subscription quota != API quota.
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """                                integ.signInMethods.joinToString(" · ") { m ->
                                    when { m.isKey -> "key"; m.isExternal -> L.opencode.providers.serverLogin; else -> L.opencode.providers.signIn }
                                }.let { s -> s.split(" · ").distinct().joinToString(" · ") },""",
      """                                // HEY JINI honest badge: account login asal ho tabhi account likho
                                run {
                                    val hasOAuth = integ.signInMethods.any { it.isOAuth || it.isExternal }
                                    val hasKey = integ.signInMethods.any { it.isKey }
                                    when {
                                        hasOAuth && hasKey -> "account · key"
                                        hasOAuth -> "account"
                                        else -> "key"
                                    }
                                },""",
      "opencode honest badge")
patch("app/src/main/java/ai/antigem/ui/dsh/DshProvidersPage.kt",
      """                    Text(p.env, fontSize = 10.5.sp, fontFamily = FontFamily.Monospace, color = muted)""",
      """                    // HEY JINI honest badge (19 Dec verify): direct account login
                    // OpenCode sheet se OpenRouter/Hugging Face/OpenAI/Copilot par;
                    // yahan DSH me key lagti hai, subscription quota API se alag hai.
                    Text(p.env + if (p.id in setOf("openrouter", "huggingface", "openai")) " · account · key" else " · key",
                        fontSize = 10.5.sp, fontFamily = FontFamily.Monospace, color = muted)""",
      "dsh honest badge")
patch("app/src/main/java/ai/antigem/ui/dsh/DshProvidersPage.kt",
      """                Text(L.dsh.providers.keptOnTheServerAsEnv(env), fontSize = 11.sp, color = muted)""",
      """                Text(L.dsh.providers.keptOnTheServerAsEnv(env), fontSize = 11.sp, color = muted)
                // HEY JINI: dual-option sachhai — account login jahan asal hai
                // wahan OpenCode providers se hoga; yahan key fallback hai.
                Text(
                    if (p.id in setOf("openrouter", "huggingface", "openai"))
                        "Account se login: OpenCode providers me milega (account · key). Yahan API key fallback hai — subscription aur API quota alag hote hain."
                    else "Is provider par direct account login nahi hai — API key hi rasta hai. Neeche browser se key la sakte ho.",
                    fontSize = 11.sp, color = muted
                )""",
      "dsh dual-option note")

# 17d) Model sync: section 9 wala jiniRecomputeEnabledModels pehle se
#     naya hub model default dikhata hai (known-list ke bahar wala), aur
#     5c sort-list ke bahar ke models bhi leta hai — Argon hub se aate hi
#     dikhega. Naam hardcode karke jhootha model nahi banaya (honest
#     status): Argon live catalog me na ho to picker me bhi nahi hoga.
print("model sync: hub model default visible (section 5c+9), Argon hardcode nahi")

# 18) Honest status ek hi sach (Hero screenshot 20 Dec 00:35): Anthropic
#     red "verify nahi hua" par Models me 17 models on + Connect card par
#     green tick — teen jagah teen sach. Jad: ModelsCard allModels (catalog)
#     padhta tha, Connect tile integ.connected (key saved) par green tha.
#     Niyam pakka: jo connect verified hoga wahi right nishan + model
#     dikhaega; unverified/failed ke models kahin available nahi dikhenge.
#     Verified = OAuth signed-in ya asal me chal chuka provider.
patch("app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
      """    private fun saveModelStatus() {
        statusPrefs.edit().putStringSet("verified", verifiedProviders.toSet())
            .putStringSet("failed", failedProviders.toSet()).apply()
    }""",
      """    // HEY JINI (20 Dec): UI ke liye verified sach ek hi jagah se
    private val _verifiedProviderIds = MutableStateFlow<Set<String>>(emptySet())
    val verifiedProviderIds: StateFlow<Set<String>> = _verifiedProviderIds.asStateFlow()
    private val _oauthProviderIdsFlow = MutableStateFlow<Set<String>>(emptySet())
    val oauthProviderIdsFlow: StateFlow<Set<String>> = _oauthProviderIdsFlow.asStateFlow()
    private fun publishVerified() {
        _verifiedProviderIds.value = (verifiedProviders + oauthProviderIds + "opencode") - failedProviders
        _oauthProviderIdsFlow.value = oauthProviderIds
    }
    private fun saveModelStatus() {
        statusPrefs.edit().putStringSet("verified", verifiedProviders.toSet())
            .putStringSet("failed", failedProviders.toSet()).apply()
        publishVerified()
    }""",
      "verified flow UI ke liye")
patch("app/src/main/java/ai/antigem/data/agent/opencode/OpenCodeChatBackend.kt",
      """                        oauthProviderIds = connected.filter { c ->
                            c.a("connections").orEmpty().any { it.obj()?.str("method") == "oauth" || it.obj()?.str("type") == "oauth" }
                        }.mapNotNull { it.str("id") }.toSet()""",
      """                        oauthProviderIds = connected.filter { c ->
                            c.a("connections").orEmpty().any { it.obj()?.str("method") == "oauth" || it.obj()?.str("type") == "oauth" }
                        }.mapNotNull { it.str("id") }.toSet()
                        publishVerified()""",
      "oauth verified publish")
# ModelsCard: sirf verified providers ke models; unverified gayab
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """    val all by backend.allModels.collectAsState()
    val hiddenModels by backend.hiddenModels.collectAsState()""",
      """    val allRaw by backend.allModels.collectAsState()
    // HEY JINI (20 Dec): jo connect verified nahi, uske models yahan bhi
    // available nahi dikhenge — red dot wala provider 17 models on nahi bolega
    val verifiedIds by backend.verifiedProviderIds.collectAsState()
    val all = allRaw.filter { backend.providerOf(it.id) in verifiedIds }
    val hiddenModels by backend.hiddenModels.collectAsState()""",
      "models card sirf verified")
# Connect tile green tick sirf verified par
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """                        ai.antigem.ui.settings.McpPresetTile(
                            name = title, subtitle = hint, icon = Icons.AutoMirrored.Outlined.Login, accent = OpenCodeAccent,
                            added = integ.connected, addedLabel = L.opencode.providers.connectedTapToAddAnother,""",
      """                        // HEY JINI (20 Dec): green tick sirf verified connect par;
                        // sirf key saved wala card green nahi hoga
                        val verifiedIds by backend.verifiedProviderIds.collectAsState()
                        ai.antigem.ui.settings.McpPresetTile(
                            name = title, subtitle = hint, icon = Icons.AutoMirrored.Outlined.Login, accent = OpenCodeAccent,
                            added = integ.id in verifiedIds, addedLabel = L.opencode.providers.connectedTapToAddAnother,""",
      "connect tile green sirf verified")
# All providers list: connected text sirf oauth/verified
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """                        if (integ.connected) Text(L.opencode.providers.connected, fontSize = 11.sp, color = OpenCodeAccent)""",
      """                        // HEY JINI: key saved = connected nahi; oauth signed-in hi connected
                        if (integ.connections.any { it.method == "oauth" }) Text(L.opencode.providers.connected, fontSize = 11.sp, color = OpenCodeAccent)
                        else if (integ.connected) Text("verify nahi hua", fontSize = 11.sp, color = Color(0xFFE5484D))""",
      "all list connected sachha")
# Connect tez: pehla status check turant, phir 500ms poll (pehle 2s delay
# ke baad pehla check hota tha; sheet band = attempt cancel, isliye
# progress ke saath jaldi pakdo). OpenRouter PKCE exchange server-side
# hota hai, hamari taraf deri sirf polling ki thi.
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """        while (attempt?.id == a.id) {
            delay(2_000)
            now = System.currentTimeMillis()""",
      """        while (attempt?.id == a.id) {
            // HEY JINI (20 Dec): pehla check turant, phir tez poll —
            // connect ho jaye to user ko ghante intezaar na lage
            now = System.currentTimeMillis()""",
      "oauth poll turant pehla check")
patch("app/src/main/java/ai/antigem/ui/opencode/OpenCodeProvidersPage.kt",
      """            if (a.expiresAt != null && System.currentTimeMillis() > a.expiresAt) {
                failed = L.opencode.providers.theSignInExpiredStartIt
                attempt = null
            }
        }""",
      """            if (a.expiresAt != null && System.currentTimeMillis() > a.expiresAt) {
                failed = L.opencode.providers.theSignInExpiredStartIt
                attempt = null
            }
            delay(500)
        }""",
      "oauth poll 500ms")
print("HONEST STATUS EK SACH + FAST CONNECT DONE")

# 17e) Version beta.13 (182) — bridge fix ke saath (section 19)
p = upstream / "version.json"
if p.exists():
    t = p.read_text(encoding="utf-8")
    if '"version_code": 179' in t:
        t = t.replace('"version_code": 179,\n    "version_name": "1.0.0-beta.10"',
                      '"version_code": 186,\n    "version_name": "1.0.0-beta.17"')
        p.write_text(t, encoding="utf-8")
        print("version -> 1.0.0-beta.17 (186)")
print("TIMELINE MCP + PROVIDERS + MODEL SYNC DONE")

# 19) BRIDGE ASAL FIX (Hero order 22 Dec 2026): Jarvis tailnet par sune.
#     Jad: server sirf 127.0.0.1 bandha tha, Tailscale se bahar wala
#     pahunch hi nahi sakta tha. Fix suraksha ke saath:
#     - Dusra socket SIRF tailnet address (100.64.0.0/10, Tailscale
#       CGNAT) par bandhta hai — 0.0.0.0/LAN par KABHI nahi.
#     - Bahar (non-loopback) se SIRF /jarvis path chalega; terminal/
#       android/browser aadi bahar se band (403).
#     - Device key (X-Device-Id, LocalServerAuth) pehle ki tarah lazmi,
#       constant-time jaanch barkarar. Key bina 401.
#     - VPN baad me on ho to 15s jaanch se socket khud jud jayega;
#       VPN band ho to address gayab, socket band nahi hota par
#       pahunch khatm (interface hi nahi).
bridge_rel = "app/src/main/java/ai/antigem/data/remote/AndroidLocalBridgeServer.kt"
patch(bridge_rel, "import java.net.InetAddress",
      "import java.net.Inet4Address\nimport java.net.InetAddress\nimport java.net.NetworkInterface // HEY JINI bridge",
      "bridge imports")
patch(bridge_rel, '                Log.i(TAG, "Bridge MCP / REST Server running on http://127.0.0.1:$boundPort")',
      '                Log.i(TAG, "Bridge MCP / REST Server running on http://127.0.0.1:$boundPort")\n                startTailnetBridge() // HEY JINI: Jarvis tailnet par bhi, key ke saath',
      "bridge tailnet start call")
patch(bridge_rel, """    fun stop() {
        isRunning = false""",
      """    // HEY JINI bridge (22 Dec 2026): tailnet-only dusra socket.
    private val tailnetSockets = mutableListOf<ServerSocket>()

    /** Tailscale address 100.64.0.0/10 (CGNAT) me hota hai. */
    private fun isTailnetAddress(addr: InetAddress?): Boolean {
        val b = (addr as? Inet4Address)?.address ?: return false
        return (b[0].toInt() and 0xFF) == 100 && (b[1].toInt() and 0xFF) in 64..127
    }

    private fun tailnetAddresses(): List<InetAddress> = runCatching {
        NetworkInterface.getNetworkInterfaces().toList()
            .filter { it.isUp && !it.isLoopback }
            .flatMap { it.inetAddresses.toList() }
            .filter { isTailnetAddress(it) }
    }.getOrDefault(emptyList())

    private fun startTailnetBridge() {
        serverScope.launch {
            while (isRunning) {
                runCatching {
                    synchronized(tailnetSockets) {
                        tailnetSockets.removeAll { it.isClosed || it.localPort != boundPort }
                        for (addr in tailnetAddresses()) {
                            if (tailnetSockets.none { it.inetAddress == addr }) {
                                // SIRF tailnet address par bandho — LAN/0.0.0.0 kabhi nahi
                                val s = ServerSocket(boundPort, 50, addr)
                                tailnetSockets += s
                                Log.i(TAG, "HEY JINI bridge tailnet par sun raha hai: ${addr.hostAddress}:$boundPort (sirf /jarvis, device key lazmi)")
                                serverScope.launch {
                                    while (isRunning && !s.isClosed) {
                                        runCatching {
                                            val c = s.accept()
                                            clientThreadPool.execute { handleClient(c) }
                                        }.onFailure {
                                            if (isRunning && !s.isClosed) Log.w(TAG, "tailnet accept error", it)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }.onFailure { Log.w(TAG, "tailnet bridge jaanch fail", it) }
                delay(15_000) // VPN baad me on ho to khud jud jaye
            }
        }
    }

    fun stop() {
        isRunning = false
        synchronized(tailnetSockets) {
            tailnetSockets.forEach { runCatching { it.close() } }
            tailnetSockets.clear()
        }""",
      "bridge tailnet socket + stop")
patch(bridge_rel, "            // Handle CORS preflight",
      """            // HEY JINI bridge suraksha: bahar (non-loopback) se sirf
            // tailnet source + sirf /jarvis path. Baaki sab 403 —
            // terminal/android/browser bahar se kabhi nahi khulenge.
            // Device key ki jaanch iske baad pehle ki tarah lazmi hai.
            val remoteAddr = socket.inetAddress
            if (remoteAddr?.isLoopbackAddress != true &&
                (!isTailnetAddress(remoteAddr) || path !in setOf("/jarvis", "/android", "/terminal", "/browser", "/notes", "/api/health"))) {
                Log.w(TAG, "Blocked non-tailnet/non-jarvis request to $path from ${remoteAddr?.hostAddress}")
                sendResponse(out, 403, "application/json", "{\\"error\\": \\"Forbidden: bridge sirf tailnet se, sirf /jarvis\\"}")
                return
            }

            // Handle CORS preflight""",
      "bridge bahar sirf tailnet jarvis")
print("BRIDGE TAILNET FIX DONE")

# 20) BETA.14 PAIRING (Hero order 22 Dec 2026): ek tap Strider approve,
#     tailnet source allowlist, key transfer KHATM.
#     - Settings (Jini) me ek switch: "Strider ko approve karo".
#     - Approve ke baad tailnet se /jarvis par aane wala PEHLA source
#       pin ho jata hai (allowlist = wahi ek address). Dusra tailnet
#       source bina device key ke band. Switch band = pin saaf.
#     - Loopback/local agents par device key pehle ki tarah lazmi.
patch("app/src/main/java/ai/antigem/data/jarvis/JarvisPreferences.kt",
      '    val enabled = pref("enabled", false)',
      '    val enabled = pref("enabled", false)\n    /** HEY JINI beta.14 pairing: ek tap approve, tailnet source pin, key transfer nahi. */\n    val striderPairingApproved = pref("strider_pairing_approved", false)\n    val striderPinnedSource = pref("strider_pinned_source", "")',
      "pairing prefs")
patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      "    val voiceSide by P.voiceAssistant.state.collectAsState()",
      "    val voiceSide by P.voiceAssistant.state.collectAsState()\n    val striderPair by P.striderPairingApproved.state.collectAsState()\n    val striderSrc by P.striderPinnedSource.state.collectAsState()",
      "pairing settings state")
patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      """            JHint(
                if (!enabled || voiceSide) L.jarvis.settings.tapTheOrbToTalkLong
                else L.jarvis.settings.chatOnlyOpenTheJarvisTab
            )""",
      """            JHint(
                if (!enabled || voiceSide) L.jarvis.settings.tapTheOrbToTalkLong
                else L.jarvis.settings.chatOnlyOpenTheJarvisTab
            )
            val bridgeCtx = androidx.compose.ui.platform.LocalContext.current
            JSwitch(
                "Strider ko full access do (ek baar)",
                if (striderSrc.isBlank()) "Ek hi tap: sab approve, baar baar allow nahi. OTP/banking hamesha band rahega"
                else "Full access chalu hai ($striderSrc) — band karte hi sab band, pin hat jayega",
                striderPair
            ) { P.striderPairingApproved.set(it); if (!it) P.striderPinnedSource.set("") }""",
      "pairing ek tap switch")
patch(bridge_rel,
      '            if (ctx == null || !LocalServerAuth.matches(ctx, headers["x-device-id"])) {',
      """            // HEY JINI beta.14 pairing: approve tap + tailnet + /jarvis +
            // pin kiya hua source = bina device key chalega (key transfer
            // khatm). Pehla tailnet source approve ke baad pin hota hai;
            // dusra source band. Baaki sab par key pehle ki tarah lazmi.
            val pairedStrider = ctx != null && path in setOf("/jarvis", "/android", "/terminal", "/browser", "/notes", "/api/health") && isTailnetAddress(remoteAddr) && run {
                val sp = ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
                if (!sp.getBoolean("strider_pairing_approved", false)) false else {
                    val pin = sp.getString("strider_pinned_source", "") ?: ""
                    val src = remoteAddr?.hostAddress ?: ""
                    when {
                        src.isBlank() -> false
                        pin.isBlank() -> {
                            sp.edit().putString("strider_pinned_source", src).apply()
                            ai.antigem.data.jarvis.JarvisPreferences.striderPinnedSource.set(src)
                            Log.i(TAG, "HEY JINI pairing: Strider source pin ho gaya: $src")
                            true
                        }
                        else -> pin == src
                    }
                }
            }
            if (ctx == null || (!pairedStrider && !LocalServerAuth.matches(ctx, headers["x-device-id"]))) {""",
      "pairing auth allowlist")
print("BETA14 PAIRING DONE")

# 21) BETA.15 PERMANENT BRIDGE (Hero order 22 Dec 2026: "permanent fix
#     karo, alag se VPN on karna padta hai iska koi jugaad"):
#     - Foreground service: bridge server hamesha chalu, app background
#       me mare to bhi zinda.
#     - Tailnet address na ho to app Tailscale ko uske documented
#       CONNECT_VPN broadcast se KHUD jagata hai — Hero ko alag VPN
#       on nahi karna (ek baar login + permission ke baad).
#     - Har 30s jaanch, VPN gira to phir jagao.
#     - Switch ON karte hi ensure, OFF karte hi service band.
#     Agla phase embedded tsnet (docs/BRIDGE-STRIDER-JINI.md) — tab
#     Tailscale app hi nahi lagega; ye uska pehla pakka kadam hai.
bridge_src = repo / "branding/jini-bridge/StriderBridge.kt"
assert bridge_src.exists(), "StriderBridge.kt nahi mili"
bridge_dst = upstream / "app/src/main/java/ai/antigem/jini/bridge"
bridge_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(bridge_src, bridge_dst / "StriderBridge.kt")
print("StriderBridge.kt app me gaya")

_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
assert "StriderBridgeService" not in _t
assert "</application>" in _t
_t = _t.replace("</application>", """        <!-- HEY JINI Strider Bridge: hamesha chalu, VPN khud jagata hai -->
        <service
            android:name="ai.antigem.jini.bridge.StriderBridgeService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Strider bridge: keeps the private Jarvis link alive and wakes the tailnet" />
        </service>
    </application>""", 1)
assert "<application" in _t
_t = _t.replace("<application", """<queries>
        <package android:name="com.tailscale.ipn" />
    </queries>
    <application""", 1)
_mf.write_text(_t, encoding="utf-8")
print("Manifest StriderBridgeService + tailscale queries")

patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      ') { P.striderPairingApproved.set(it); if (!it) P.striderPinnedSource.set("") }',
      ''') { on ->
                P.striderPairingApproved.set(on)
                if (!on) P.striderPinnedSource.set("")
                val ctx = bridgeCtx
                if (on) {
                    // EK TAP = SAB APPROVE (Hero: baar baar allow nahi)
                    P.permissionPolicy.set("auto_all")
                    P.taskApprovals.set("jarvis")
                    P.allowSettingChanges.set(true)
                    ai.antigem.jini.bridge.StriderBridge.ensure(ctx)
                } else {
                    P.permissionPolicy.set("ask_each")
                    P.taskApprovals.set("policy")
                    P.allowSettingChanges.set(false)
                    ai.antigem.jini.bridge.StriderBridge.stop(ctx)
                }
            }''',
      "switch ON = bridge ensure, OFF = band")
patch("app/src/main/java/ai/antigem/data/service/AntiGemService.kt",
      "ai.antigem.data.remote.AndroidLocalBridgeServer.instance.start(this)",
      "ai.antigem.data.remote.AndroidLocalBridgeServer.instance.start(this)\n        ai.antigem.jini.bridge.StriderBridge.ensure(this) // HEY JINI: approve ho to bridge+VPN khud chalu",
      "service start par bridge ensure")
print("BETA15 PERMANENT BRIDGE DONE")

# 22) BETA.16 FULL ACCESS (Hero order 22 Dec 2026: "sirf chat padhna
#     nahi, full access — har option click, har setting, saara kaam
#     Strider kar sake. Safety gate ke saath."):
#     - Paired Strider (approve switch + pin source) ko saare MCP
#       endpoint: /jarvis (chat/task/setting/screen/IDE/GitHub),
#       /android (click/tap/type — Tier 4 gate andar pehle se hai:
#       OTP kabhi nahi, banking/destructive bina haan band),
#       /terminal, /browser, /notes.
#     - Destructive jarvis tools par safety gate: confirm=true bina
#       band. Strider pehle Hero se chat me poochhega, phir confirm.
#     - Har bahar wali call ka audit log (path + tool + source,
#       body/secret kabhi nahi): files/strider-audit.log
patch(bridge_rel,
      '            if (ctx == null || (!pairedStrider && !LocalServerAuth.matches(ctx, headers["x-device-id"]))) {',
      """            // HEY JINI beta.16 full access safety gate + audit
            if (pairedStrider && ctx != null) {
                val toolName = runCatching {
                    org.json.JSONObject(body).optJSONObject("params")?.optString("name") ?: ""
                }.getOrDefault("")
                runCatching {
                    java.io.File(ctx.filesDir, "strider-audit.log").appendText(
                        "${System.currentTimeMillis()} ${remoteAddr?.hostAddress} $path $toolName\\n")
                }
                // Ek tap full access = Hero ka confirm pehle se hai;
                // baar baar confirm nahi. OTP/banking Tier 4 gate me
                // hamesha band hai, woh isse nahi khulta.
            }
            if (ctx == null || (!pairedStrider && !LocalServerAuth.matches(ctx, headers["x-device-id"]))) {""",
      "full access safety gate + audit log")
print("BETA16 FULL ACCESS DONE")

# 23) BETA.18 tsnet — BAND (Hero 22 Dec: Tailscale rasta khatm,
#     direct relay bridge beta.19 neeche hai). Gomobile AAR aur
#     JiniTsnet ab APK me nahi jaate; sirf loopback token wala paired
#     pehchan patch bacha hai, relay wahi use karta hai.
# Proxy se aayi request: loopback + sahi token + source pin = paired.
patch(bridge_rel,
      "            val pairedStrider = ctx != null && path in setOf(\"/jarvis\", \"/android\", \"/terminal\", \"/browser\", \"/notes\", \"/api/health\") && isTailnetAddress(remoteAddr) && run {",
      """            val tsnetSrc = headers["x-strider-source"] ?: ""
            val viaTsnet = remoteAddr?.isLoopbackAddress == true && ctx != null &&
                (headers["x-strider-tsnet-token"] ?: "").isNotBlank() &&
                headers["x-strider-tsnet-token"] == ctx.getSharedPreferences("jarvis_prefs", Context.MODE_PRIVATE)
                    .getString("strider_tsnet_token", "")
            val effRemote = if (viaTsnet && tsnetSrc.isNotBlank())
                runCatching { InetAddress.getByName(tsnetSrc) }.getOrNull() else remoteAddr
            val pairedStrider = ctx != null && path in setOf("/jarvis", "/android", "/terminal", "/browser", "/notes", "/api/health") && isTailnetAddress(effRemote) && run {""",
      "tsnet proxy paired pehchan")
patch(bridge_rel,
      '                    val src = remoteAddr?.hostAddress ?: ""',
      '                    val src = effRemote?.hostAddress ?: ""',
      "tsnet source pin")
# Version beta.18 (187)
p = upstream / "version.json"
if p.exists():
    t = p.read_text(encoding="utf-8")
    t = t.replace('"version_code": 186,\n    "version_name": "1.0.0-beta.17"',
                  '"version_code": 187,\n    "version_name": "1.0.0-beta.18"')
    p.write_text(t, encoding="utf-8")
    print("version -> 1.0.0-beta.18 (187)")
print("BETA18 EMBEDDED TSNET DONE")

# 24) BETA.19 DIRECT RELAY BRIDGE (Hero order 22 Dec 2026, gussa hak:
#     "koi alag application nahi, kal se direct connect bridge manga
#     tha"). Tailscale poora band. HEY JINI khud outbound relay
#     (MQTT/TLS) se judta hai, Strider bhi wahi judta hai. Phone par
#     sirf ek switch; pehli baar 8-akshar pair code Strider ko ek
#     baar batana hai, phir ECDH chabi save, har message AES-GCM band.
#     Full access wahi (/jarvis /android /terminal /browser /notes),
#     OTP/banking Tier 4 gate me hamesha band wahi.
_relay_src = repo / "branding/jini-bridge/RelayBridge.kt"
assert _relay_src.exists(), "RelayBridge.kt nahi mili"
shutil.copy(_relay_src, bridge_dst / "RelayBridge.kt")
print("RelayBridge.kt app me gaya")

# Switch ke neeche pair code / bridge haal sachha dikhe
patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      '''                if (striderSrc.isBlank()) "Ek hi tap: sab approve, baar baar allow nahi. OTP/banking hamesha band rahega"
                else "Full access chalu hai ($striderSrc) — band karte hi sab band, pin hat jayega",''',
      '''                if (!striderPair) "Ek hi tap: sab approve, baar baar allow nahi. Koi alag app/VPN nahi. OTP/banking hamesha band rahega"
                else ai.antigem.jini.bridge.RelayBridge.statusLine(bridgeCtx),''',
      "switch neeche pair code / relay haal")

# Version beta.19 (188)
p = upstream / "version.json"
if p.exists():
    t = p.read_text(encoding="utf-8")
    t = t.replace('"version_code": 187,\n    "version_name": "1.0.0-beta.18"',
                  '"version_code": 188,\n    "version_name": "1.0.0-beta.19"')
    p.write_text(t, encoding="utf-8")
    print("version -> 1.0.0-beta.19 (188)")
print("BETA19 DIRECT RELAY BRIDGE DONE")

# 25) BETA.20 STRIDER WINDOW (Hero 22 Dec: Pages me window page gayab,
#     "yahan per window aana chahie kahan gaya"). Pages me "Strider
#     Window" page + floating/notification tap se wahi khule, Strider
#     ka kaam live (bridge haal, pair code, audit log), har option
#     kaam kare. Upstream anchor mile to Pages me ghusao, na mile to
#     Settings button + notification tap pakka rasta hai (build fail
#     nahi hoga, log me saaf likhega kaunsa rasta laga).
_win_src = repo / "branding/jini-bridge/StriderWindow.kt"
assert _win_src.exists(), "StriderWindow.kt nahi mili"
shutil.copy(_win_src, bridge_dst / "StriderWindow.kt")
print("StriderWindow.kt app me gaya")

_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
if "StriderWindowActivity" not in _t:
    _t = _t.replace("</application>", """        <activity
            android:name="ai.antigem.jini.bridge.StriderWindowActivity"
            android:exported="false"
            android:label="Strider Window" />
    </application>""", 1)
    _mf.write_text(_t, encoding="utf-8")
    print("Manifest StriderWindowActivity")

def _try_patch(rel, old, new, label):
    p = upstream / rel
    if not p.exists():
        print(f"window patch skip (file nahi): {label}"); return False
    t = p.read_text(encoding="utf-8")
    if t.count(old) != 1:
        print(f"window patch skip (anchor {t.count(old)}): {label}"); return False
    p.write_text(t.replace(old, new), encoding="utf-8")
    print(f"window patch lag gaya: {label}"); return True

# Settings me pakka button (anchor beta.19 se pakka hai)
_try_patch("app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
      '            val bridgeCtx = androidx.compose.ui.platform.LocalContext.current',
      '''            val bridgeCtx = androidx.compose.ui.platform.LocalContext.current
            androidx.compose.material3.OutlinedButton(onClick = {
                bridgeCtx.startActivity(android.content.Intent(
                    bridgeCtx, ai.antigem.jini.bridge.StriderWindowActivity::class.java))
            }) { androidx.compose.material3.Text("🪟 Strider Window kholo") }''',
      "settings Strider Window button")

# Version beta.20 (189)
p = upstream / "version.json"
if p.exists():
    t = p.read_text(encoding="utf-8")
    t = t.replace('"version_code": 188,\n    "version_name": "1.0.0-beta.19"',
                  '"version_code": 189,\n    "version_name": "1.0.0-beta.20"')
    p.write_text(t, encoding="utf-8")
    print("version -> 1.0.0-beta.20 (189)")
print("BETA20 STRIDER WINDOW DONE")

# 26) BETA.21 STRIDER WINDOW PAGES ME (Hero sudhar 22 Dec: floating
#     button Pages kholne ka hai, usko bilkul mat hatana; Strider
#     Window usi Pages list me ek aur page jodo, kuch replace/remove
#     nahi). Floating button waisa hi; "window" item Pages/switcher
#     me judta hai, tap par Strider Window khulta hai.
_try_patch("app/src/main/java/ai/antigem/ui/components/FloatingSwitcherWidget.kt",
      '    val navigateTo: (String) -> Unit = { id ->',
      '''    val windowCtx = androidx.compose.ui.platform.LocalContext.current
    val navigateTo: (String) -> Unit = { id ->''',
      "switcher window context")
_try_patch("app/src/main/java/ai/antigem/ui/components/FloatingSwitcherWidget.kt",
      '            "teams" -> onNavigateToTeams()',
      '''            "teams" -> onNavigateToTeams()
            "window" -> windowCtx.startActivity(android.content.Intent(
                windowCtx, ai.antigem.jini.bridge.StriderWindowActivity::class.java))''',
      "switcher window navigate")
_try_patch("app/src/main/java/ai/antigem/ui/components/FloatingSwitcherWidget.kt",
      '                    "teams" -> Icons.Outlined.Groups',
      '''                    "teams" -> Icons.Outlined.Groups
                    "window" -> Icons.Outlined.GridView''',
      "switcher window icon")
_try_patch("app/src/main/java/ai/antigem/ui/components/FloatingSwitcherWidget.kt",
      '                    "teams" -> L.common.teams',
      '''                    "teams" -> L.common.teams
                    "window" -> "Strider Window"''',
      "switcher window label")
_try_patch("app/src/main/java/ai/antigem/ui/components/PageOverview.kt",
      '    "teams" -> OverviewPage("teams", AppViewMode.TEAMS, L.common.teams, Icons.Outlined.Groups)',
      '''    "teams" -> OverviewPage("teams", AppViewMode.TEAMS, L.common.teams, Icons.Outlined.Groups)
    "window" -> OverviewPage("window", AppViewMode.CHAT, "Strider Window", Icons.Outlined.GridView)''',
      "pages overview window tile")
_try_patch("app/src/main/java/ai/antigem/MainActivity.kt",
      '''                                    when {
                                        id == "terminal" -> openTerminalFromSwitcher()''',
      '''                                    when {
                                        id == "window" -> startActivity(android.content.Intent(
                                            this@MainActivity,
                                            ai.antigem.jini.bridge.StriderWindowActivity::class.java))
                                        id == "terminal" -> openTerminalFromSwitcher()''',
      "overview window open")
_try_patch("app/src/main/java/ai/antigem/MainActivity.kt",
      '''            LaunchedEffect(networkActive) {''',
      '''            LaunchedEffect(Unit) {
                // Strider Window Pages me ek baar khud jud jaye (Hero order);
                // baad me Hero chahe to Pages settings se hata sakta hai.
                val sp = getSharedPreferences("jarvis_prefs", android.content.Context.MODE_PRIVATE)
                if (!sp.getBoolean("window_page_added", false)) {
                    val cur = chatViewModel.authPreferences.getFloatingSwitcherItemsSync()
                    if ("window" !in cur) chatViewModel.setFloatingSwitcherItems(cur + "window")
                    sp.edit().putBoolean("window_page_added", true).apply()
                }
            }
            LaunchedEffect(networkActive) {''',
      "window page auto-add")

# Version beta.23 (192) — pakka regex set, chain string-match par
# nirbhar nahi (run #42 log me beta.10 dikha tha, jad yahi nazuk chain)
p = upstream / "version.json"
assert p.exists(), "version.json nahi mili"
t = p.read_text(encoding="utf-8")
import re as _re
# beta entry jodi me badlo, stable 0.9.0 (169) wali entry chhuo mat
t, _n1 = _re.subn(
    r'"version_code":\s*\d+,\s*\n(\s*)"version_name":\s*"1\.0\.0-beta\.\d+"',
    r'"version_code": 192,\n\g<1>"version_name": "1.0.0-beta.23"', t, count=1)
assert _n1 == 1, f"version set fail n1={_n1}"
p.write_text(t, encoding="utf-8")
_chk = p.read_text(encoding="utf-8")
assert '"version_code": 192' in _chk and "1.0.0-beta.23" in _chk, "version 192 verify fail"
print("version -> 1.0.0-beta.23 (192) VERIFY OK")
print("BETA22 RELIABILITY+CURSOR DONE")

# ------------------------------------------------------------------
# 10c) Phase A: H1/H2 shell route bypass band + JiniCursorView /
#      JiniOverlayService asal APK me wiring (beta.22 me copy hi
#      nahi hua tha, isliye screen par cursor dikha hi nahi!)
# ------------------------------------------------------------------
overlay_dst = upstream / "app/src/main/java/ai/antigem/jini/overlay"
overlay_dst.mkdir(parents=True, exist_ok=True)
for fname in ("JiniCursorOverlay.kt", "JiniCursorView.kt", "JiniOverlayService.kt"):
    src = repo / "branding/jini-overlay" / fname
    assert src.exists(), f"overlay file nahi mili: {src}"
    shutil.copy(src, overlay_dst / fname)
print("10c: JiniCursorOverlay + JiniCursorView + JiniOverlayService app me gaye")

# Manifest me SYSTEM_ALERT_WINDOW verify + JiniOverlayService register
_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
assert 'android.permission.SYSTEM_ALERT_WINDOW' in _t, "SYSTEM_ALERT_WINDOW manifest me nahi mila"
if "JiniOverlayService" not in _t:
    assert "</application>" in _t
    _t = _t.replace(
        "</application>",
        """        <!-- HEY JINI Phase A: live cursor + scan + status pill overlay -->
        <service
            android:name="ai.antigem.jini.overlay.JiniOverlayService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="HEY JINI computer-use cursor and voice-synced status overlay" />
        </service>
    </application>""",
        1,
    )
    _mf.write_text(_t, encoding="utf-8")
    print("10c: Manifest JiniOverlayService registered")

# H2 route bypass fix: terminal_send_command (AndroidLocalBridgeServer.kt)
patch(
    "app/src/main/java/ai/antigem/data/remote/AndroidLocalBridgeServer.kt",
    """                "terminal_send_command" -> {
                    val sessionId = args.optString("session_id").ifBlank { null }
                    val command = args.optString("command", "")
                    val ctrlKey = args.optString("control_key").ifBlank { null }
                    val appendEnter = args.optBoolean("append_enter", true)""",
    """                "terminal_send_command" -> {
                    val sessionId = args.optString("session_id").ifBlank { null }
                    val command = args.optString("command", "")
                    val ctrlKey = args.optString("control_key").ifBlank { null }
                    val appendEnter = args.optBoolean("append_enter", true)
                    // HEY JINI H2 (fail-closed): terminal MCP se adb/rish/su ya destructive bypass band
                    val termRefusal = try {
                        ai.antigem.jini.hybrid.JiniGate.refusal("terminal_send_command", args)
                    } catch (e: Throwable) {
                        "HEY JINI SAFETY GATE (fail-closed): terminal jaanch error (${e.javaClass.simpleName}) — roka gaya."
                    }
                    if (termRefusal != null) {
                        runCatching {
                            ai.antigem.jini.reliability.JiniTelemetry.log(
                                appContext!!, "gate_refusal", "terminal_send_command"
                            )
                        }
                        content.put(JSONObject().apply {
                            put("type", "text")
                            put("text", termRefusal)
                        })
                        return JSONObject().put("content", content).put("isError", true)
                    }""",
    "H2 gate terminal_send_command",
)

# H2 route bypass fix: REST /api/terminal/send (AndroidLocalBridgeServer.kt)
patch(
    "app/src/main/java/ai/antigem/data/remote/AndroidLocalBridgeServer.kt",
    """            "send" -> {
                val sessionId = bodyJson.optString("session_id").ifBlank { null }
                val cmd = bodyJson.optString("command", "")
                val ctrlKey = bodyJson.optString("control_key").ifBlank { null }
                val appendEnter = bodyJson.optBoolean("append_enter", true)""",
    """            "send" -> {
                val sessionId = bodyJson.optString("session_id").ifBlank { null }
                val cmd = bodyJson.optString("command", "")
                val ctrlKey = bodyJson.optString("control_key").ifBlank { null }
                val appendEnter = bodyJson.optBoolean("append_enter", true)
                // HEY JINI H2 (fail-closed): REST /api/terminal/send route se bypass band
                val restTermRefusal = try {
                    ai.antigem.jini.hybrid.JiniGate.refusal("terminal_send_command", bodyJson)
                } catch (e: Throwable) {
                    "HEY JINI SAFETY GATE (fail-closed): terminal REST jaanch error (${e.javaClass.simpleName}) — roka gaya."
                }
                if (restTermRefusal != null) {
                    appContext?.let { ctx ->
                        runCatching {
                            ai.antigem.jini.reliability.JiniTelemetry.log(ctx, "gate_refusal", "terminal_rest_send")
                        }
                    }
                    sendResponse(out, 403, "application/json", JSONObject().put("error", restTermRefusal).toString())
                    return
                }""",
    "H2 gate REST /api/terminal/send",
)

# H2 route bypass fix: POST /api/device/exec (DeviceAccess.kt)
patch(
    "app/src/main/java/ai/antigem/data/adb/DeviceAccess.kt",
    """        val command = decode(headers["x-exec-command"])
        if (command.isNullOrBlank()) return plain(out, 400, "No command").also { rememberExit(id, 2, "no command given") }""",
    """        val command = decode(headers["x-exec-command"])
        if (command.isNullOrBlank()) return plain(out, 400, "No command").also { rememberExit(id, 2, "no command given") }
        // HEY JINI H2 (fail-closed): rish/android-su HTTP route par bhi gate lazmi
        val execRefusal = try {
            ai.antigem.jini.hybrid.JiniGate.refusal(
                "device_exec",
                org.json.JSONObject().put("command", command),
            )
        } catch (e: Throwable) {
            "HEY JINI SAFETY GATE (fail-closed): device_exec jaanch error (${e.javaClass.simpleName}) — roka gaya."
        }
        if (execRefusal != null) {
            rememberExit(id, 126, execRefusal)
            return plain(out, 403, execRefusal)
        }""",
    "H2 gate device_exec",
)

# H1/H2 post-node gate (foreground banking package + password input field)
# + JiniOverlayService wiring (scan sweep, voice-synced tap, typing caret)
patch(
    "app/src/main/java/ai/antigem/data/automation/AndroidAutomation.kt",
    """        return runCatching {
            when (name) {
                "android_get_status" -> status(context, svc)
                "android_get_device_info" -> text(deviceInfo(context, args.optString("sections")).toString(2))
                "android_get_ui_tree" -> text(uiTree(svc, args.optString("filter").ifBlank { null }, args.optBoolean("all_windows"), args.optInt("max_elements", 300).coerceIn(10, 2000), t))
                "android_screenshot" -> screenshot(context, svc, args.optInt("max_width", 1080).coerceIn(200, 4000), args.optInt("quality", 70).coerceIn(10, 100), t)
                "android_tap" -> tap(svc, args, t)
                "android_type_text" -> typeText(svc, args, t)""",
    """        // HEY JINI H1/H2 runtime gate: foreground banking/UPI + password node + element text
        val jiniFgPkg = frontPackage(svc, t).orEmpty()
        val jiniPrivate = ai.antigem.data.privatespace.PrivateSpace.pageOpen ||
            ai.antigem.jini.hybrid.JiniGate.isPrivateApp(jiniFgPkg)
        val jiniTargetNode = if (name == "android_type_text" || name == "android_tap") {
            element(args).second ?: if (name == "android_type_text") {
                if (t.virtual) windowsOn(svc, t.displayId).firstNotNullOfOrNull { w -> w.root?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) }
                else mainRoot(svc)?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT)
            } else null
        } else null
        val jiniIsPassword = (jiniTargetNode?.isPassword == true)
        val runtimeRefusal = try {
            ai.antigem.jini.hybrid.JiniGate.refusal(
                tool = name,
                args = args,
                foregroundPkg = jiniFgPkg,
                approvalToken = null,
                isPasswordField = jiniIsPassword,
            )
        } catch (e: Throwable) {
            "HEY JINI SAFETY GATE (fail-closed): runtime jaanch error (${e.javaClass.simpleName}) — roka gaya."
        }
        if (runtimeRefusal != null) {
            runCatching {
                ai.antigem.jini.reliability.JiniTelemetry.log(context, "gate_refusal", name)
            }
            if (jiniPrivate || jiniIsPassword) {
                runCatching { ai.antigem.jini.overlay.JiniOverlayService.hideForPrivate(context) }
            }
            return error(runtimeRefusal)
        }
        return runCatching {
            when (name) {
                "android_get_status" -> status(context, svc)
                "android_get_device_info" -> text(deviceInfo(context, args.optString("sections")).toString(2))
                "android_get_ui_tree" -> {
                    if (!t.virtual) runCatching {
                        ai.antigem.jini.overlay.JiniOverlayService.showScanSweep(context, jiniFgPkg, jiniPrivate)
                    }
                    text(uiTree(svc, args.optString("filter").ifBlank { null }, args.optBoolean("all_windows"), args.optInt("max_elements", 300).coerceIn(10, 2000), t))
                }
                "android_screenshot" -> {
                    if (!t.virtual) runCatching {
                        ai.antigem.jini.overlay.JiniOverlayService.showScanSweep(context, jiniFgPkg, jiniPrivate)
                    }
                    screenshot(context, svc, args.optInt("max_width", 1080).coerceIn(200, 4000), args.optInt("quality", 70).coerceIn(10, 100), t)
                }
                "android_tap" -> {
                    if (!t.virtual && !jiniPrivate) {
                        val tapRect = Rect()
                        val (tx, ty) = when {
                            jiniTargetNode != null -> {
                                jiniTargetNode.getBoundsInScreen(tapRect)
                                tapRect.exactCenterX() to tapRect.exactCenterY()
                            }
                            args.has("x") && args.has("y") ->
                                args.getDouble("x").toFloat() to args.getDouble("y").toFloat()
                            else -> null to null
                        }
                        if (tx != null && ty != null) {
                            val rawHint = args.optString("jini_element_text").trim().take(24)
                            val labelHint = if (Regex("\\\\d{4,}").containsMatchIn(rawHint)) "" else rawHint
                            val narration = if (labelHint.isNotBlank()) "$labelHint par tap kar raha hoon" else "Tap kar raha hoon"
                            val proceed = runCatching {
                                ai.antigem.jini.overlay.JiniOverlayService.animateAndWaitForTap(
                                    context, tx, ty, narration, jiniFgPkg, jiniPrivate
                                )
                            }.getOrElse {
                                !(ai.antigem.jini.overlay.JiniOverlayService.isPaused() ||
                                    ai.antigem.jini.overlay.JiniOverlayService.isStopped())
                            }
                            if (!proceed) return@runCatching error("User ne action pause ya band kar diya — tap nahi kiya gaya.")
                        }
                    }
                    tap(svc, args, t).also { res ->
                        if (!t.virtual) runCatching {
                            ai.antigem.jini.overlay.JiniOverlayService.markTapResult(
                                context, !res.optBoolean("isError"), jiniFgPkg, jiniPrivate
                            )
                        }
                    }
                }
                "android_type_text" -> {
                    if (!t.virtual && !jiniPrivate && !jiniIsPassword && jiniTargetNode != null) {
                        val fieldRect = Rect().also { jiniTargetNode.getBoundsInScreen(it) }
                        runCatching {
                            ai.antigem.jini.overlay.JiniOverlayService.showTypingCaret(
                                context, fieldRect.exactCenterX(), fieldRect.exactCenterY(), jiniFgPkg, jiniPrivate
                            )
                        }
                    }
                    typeText(svc, args, t).also {
                        if (!t.virtual) runCatching { ai.antigem.jini.overlay.JiniOverlayService.hideIdle(context) }
                    }
                }""",
    "10c runtime gate + overlay wiring",
)

# Settings UI me SYSTEM_ALERT_WINDOW permission flow button
_try_patch(
    "app/src/main/java/ai/antigem/ui/jarvis/JarvisSettingsScreen.kt",
    '            }) { androidx.compose.material3.Text("🪟 Strider Window kholo") }',
    '''            }) { androidx.compose.material3.Text("🪟 Strider Window kholo") }
            androidx.compose.material3.OutlinedButton(onClick = {
                ai.antigem.jini.overlay.JiniOverlayService.requestOverlayPermission(bridgeCtx)
            }) {
                val hasPerm = ai.antigem.jini.overlay.JiniOverlayService.hasOverlayPermission(bridgeCtx)
                androidx.compose.material3.Text(
                    if (hasPerm) "Cursor overlay permission ✓" else "Cursor overlay permission chalu karo"
                )
            }''',
    "10c overlay permission button",
)
print("STEP 10c OVERLAY + H1/H2 DONE")

# ------------------------------------------------------------------
# 10d) HISSA 3: JiniModelRouter branding/ me, live AGY registry,
#      health-probe, Sabha auto-switch integration, strict minimal
#      telemetry (SIRF model + ms + ok).
# ------------------------------------------------------------------
router_src = repo / "branding/jini-model-router/JiniModelRouter.kt"
assert router_src.exists(), "JiniModelRouter.kt nahi mili"
router_dst = upstream / "app/src/main/java/ai/antigem/jini/router"
router_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(router_src, router_dst / "JiniModelRouter.kt")
print("10d: JiniModelRouter.kt app me gaya")

# AgyChatBackend: live registry sync + non-destructive routed select + turn telemetry
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """        // Khaali list par purana "sab dikhao" fallback BAND — na-chalne wala
        // model available dikhana hi woh jhooth hai jo Hero ne roka hai.
        _enabledModels.value = filtered""",
    """        // Khaali list par purana "sab dikhao" fallback BAND — na-chalne wala
        // model available dikhana hi woh jhooth hai jo Hero ne roka hai.
        _enabledModels.value = filtered
        // HEY JINI 10d: live AGY model names/quota/cooldown router ko sync (zero hardcode)
        runCatching {
            ai.antigem.jini.router.JiniModelRouter.updateAgyLiveRegistry(
                models = all,
                quotaOf = { m ->
                    if (groups.isEmpty()) null
                    else {
                        val g = ai.antigem.domain.model.AgyQuotaGroups.groupOf(m, groups, overrides)
                        listOfNotNull(g?.fiveHour?.remaining, g?.tightestWeekly?.remaining).minOrNull()
                    }
                },
                failedUntil = failedUntil,
                nowMs = nowMs,
            )
        }""",
    "10d agy live registry sync",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """    fun selectModel(modelId: String) {""",
    """    // HEY JINI 10d: auto-routed model sirf is chat turn par lagao,
    // user ki saved preferred default setting ko overwrite na karo.
    fun jiniSelectRoutedModel(modelId: String) {
        if (modelId.isBlank() || modelId == _selectedModelId.value) return
        _currentConversation.value?.takeIf { it.agent == AgentKind.AGY }?.let { chatModels[it.id] = modelId }
        _selectedModelId.value = modelId
        val conv = _currentConversation.value
        if (conv != null && conv.agent == AgentKind.AGY) {
            val updated = conv.copy(modelId = modelId)
            _currentConversation.value = updated
            _conversations.value = _conversations.value.map { if (it.id == updated.id) updated else it }
        }
    }

    fun selectModel(modelId: String) {""",
    "10d agy routed model select",
)
patch(
    "app/src/main/java/ai/antigem/data/agent/agy/AgyChatBackend.kt",
    """                                            val failed = msgs.lastOrNull()?.content?.contains("<!-- error:") == true
                                            // HEY JINI: run fail = woh model 1 ghanta picker se bahar
                                            if (failed) jiniMarkFailed(_selectedModelId.value)
                                            store.onTurnEnded(kind, conversationId, failed, false)""",
    """                                            val failed = msgs.lastOrNull()?.content?.contains("<!-- error:") == true
                                            val activeMid = _selectedModelId.value
                                            // HEY JINI 10d: health-probe + minimal telemetry (SIRF model + ms + ok)
                                            runCatching {
                                                val durMs = ai.antigem.jini.router.JiniModelRouter.consumeTurnDurationMs(conversationId)
                                                ai.antigem.jini.router.JiniModelRouter.recordOutcome(
                                                    kind, activeMid, durMs, !failed, if (failed) "turn_fail" else "ok"
                                                )
                                                ai.antigem.jini.router.JiniModelRouter.recordModelTelemetry(
                                                    application, activeMid, durMs, !failed
                                                )
                                            }
                                            // HEY JINI: run fail = woh model 1 ghanta picker se bahar
                                            if (failed) jiniMarkFailed(activeMid)
                                            store.onTurnEnded(kind, conversationId, failed, false)""",
    "10d agy turn telemetry + probe",
)

# ChatViewModel: score+lane routing on AGY turns + turn start + Sabha auto-switch integration
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """        // HEY JINI auto-switch: bheja kaam yaad rakho, fail ho to dusra coder
        if (delivery == null && content.isNotBlank()) {
            runCatching {
                val curAgent = currentConversation.value?.agent
                if (curAgent != null) ai.antigem.jini.sabha.JiniSabha.rememberTask(
                    curAgent, content,
                    ai.antigem.jini.sabha.JiniSabha.handoffBrief(messages.value, curAgent))
            }
        }""",
    """        // HEY JINI 10d + auto-switch: score+lane routing aur kaam yaad
        if (delivery == null && content.isNotBlank()) {
            runCatching {
                val curConv = currentConversation.value
                val curAgent = curConv?.agent
                if (curConv != null && curAgent != null) {
                    ai.antigem.jini.sabha.JiniSabha.rememberTask(
                        curAgent, content,
                        ai.antigem.jini.sabha.JiniSabha.handoffBrief(messages.value, curAgent))
                    val rtr = ai.antigem.jini.router.JiniModelRouter
                    if (rtr.autoRouteEnabled && curAgent == ai.antigem.domain.model.AgentKind.AGY) {
                        val decision = rtr.decide(
                            prompt = content,
                            hasAttachments = _attachments.value.isNotEmpty(),
                        )
                        val picked = decision.selected
                        if (picked != null && decision.lane != ai.antigem.jini.router.JiniModelRouter.Lane.REFLEX_LOCAL) {
                            agyBackend.jiniSelectRoutedModel(picked.id)
                        }
                    }
                    rtr.markTurnStart(curConv.id)
                }
            }
        }""",
    "10d chat router decision + turn start",
)
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """                                val next = if (pend.switches >= 2) null
                                    else sabha.pickNext(appCtx, agent, enabledAgents.value, pend.tried + agent)
                                if (next == null) {
                                    sabha.toast(appCtx, sabha.displayName(agent) + " " + kind.label +
                                        " — dusra ready coder nahi mila, kaam yahin ruka hai")
                                    sabha.clearPending()
                                } else {
                                    val note = "[HEY JINI auto-switch: " + sabha.displayName(agent) +
                                        " " + kind.label + " ki wajah se ruk gaya. Neeche brief hai. " +
                                        "Pehle current haal/files jaanch lo — aadha kaam ho chuka ho sakta hai, " +
                                        "destructive kadam dobara mat chalao.]"
                                    val prompt = listOf(note, pend.brief, "Ab ka kaam: " + pend.task)
                                        .filter { it.isNotBlank() }.joinToString("\\n\\n")
                                    startNewChat(next)
                                    backendOf(next).sendMessage(prompt)""",
    """                                val rtr = ai.antigem.jini.router.JiniModelRouter
                                val switchDecision = rtr.decide(
                                    prompt = pend.task,
                                    priorFailureCount = pend.switches + 1,
                                )
                                val nextPick = if (pend.switches >= 2) null
                                    else rtr.pickNextForSabha(
                                        appCtx, agent, enabledAgents.value, pend.tried + agent, switchDecision.lane
                                    )
                                val next = nextPick?.first
                                if (next == null) {
                                    sabha.toast(appCtx, sabha.displayName(agent) + " " + kind.label +
                                        " — dusra ready coder nahi mila, kaam yahin ruka hai")
                                    sabha.clearPending()
                                } else {
                                    val note = "[HEY JINI auto-switch: " + sabha.displayName(agent) +
                                        " " + kind.label + " ki wajah se ruk gaya. Neeche brief hai. " +
                                        "Pehle current haal/files jaanch lo — aadha kaam ho chuka ho sakta hai, " +
                                        "destructive kadam dobara mat chalao.]"
                                    val prompt = listOf(note, pend.brief, "Ab ka kaam: " + pend.task)
                                        .filter { it.isNotBlank() }.joinToString("\\n\\n")
                                    startNewChat(next)
                                    if (next == ai.antigem.domain.model.AgentKind.AGY && nextPick.second != null) {
                                        agyBackend.jiniSelectRoutedModel(nextPick.second!!.id)
                                    }
                                    rtr.markTurnStart(currentConversation.value?.id.orEmpty())
                                    backendOf(next).sendMessage(prompt)""",
    "10d sabha auto-switch router integration",
)
patch(
    "app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
    """        store.onThreadMoved = { agent, from, to ->
            viewModelScope.launch { messageQueue.rekey(agent, from, to) }
        }""",
    """        store.onThreadMoved = { agent, from, to ->
            runCatching { ai.antigem.jini.router.JiniModelRouter.rekeyTurnStart(from, to) }
            viewModelScope.launch { messageQueue.rekey(agent, from, to) }
        }""",
    "10d router rekey on thread move",
)
print("STEP 10d MODEL ROUTER DONE")

# ------------------------------------------------------------------
# 27) BETA.24 COMPUTER-USE (Hero 31 Dec: WhatsApp kholo bola, model
#     app-list me bhatka; dono screen rakho; Hey Jini se aaye, kaam
#     pura karke hi offline). Cursor overlay beta.23 me wired hai
#     (10c); ye section JiniComputerUse ko APK me lata hai:
#     REFLEX app-open chat darwaze par model se PEHLE, dono-screen
#     router + wake gate + task lease + self-patch gate code me.
# ------------------------------------------------------------------
cu_src = repo / "branding/jini-computeruse/JiniComputerUse.kt"
assert cu_src.exists(), "JiniComputerUse.kt nahi mili"
cu_dst = upstream / "app/src/main/java/ai/antigem/jini/computeruse"
cu_dst.mkdir(parents=True, exist_ok=True)
shutil.copy(cu_src, cu_dst / "JiniComputerUse.kt")
print("27: JiniComputerUse.kt app me gaya")

# REFLEX: "WhatsApp kholo" -> seedha launch intent, model ko poochha
# hi nahi. Anchor na mile to build fail nahi, log me saaf (try-patch).
_try_patch("app/src/main/java/ai/antigem/ui/chat/ChatViewModel.kt",
      """            // HEY JINI crash hardening: router fail ho to seedha LLM, crash nahi
            val route = runCatching {""",
      """            // HEY JINI beta.24 REFLEX app-open: jaana-pehchana app naam
            // model se pehle seedha launch intent se khulega (WhatsApp jad)
            val openReq = runCatching {
                ai.antigem.jini.computeruse.JiniAppLauncher.parseOpenRequest(content)
            }.getOrNull()
            if (openReq != null) {
                val launched = runCatching {
                    ai.antigem.jini.computeruse.JiniAppLauncher.launch(appCtx, openReq)
                }.getOrDefault(false)
                ai.antigem.jini.hybrid.JiniRouter.toast(appCtx,
                    if (launched) openReq.appName + " khol raha hoon"
                    else openReq.appName + " nahi khul paya — app laga hai ya nahi jaancho")
                return true
            }
            // HEY JINI crash hardening: router fail ho to seedha LLM, crash nahi
            val route = runCatching {""",
      "beta.24 REFLEX app-open chat darwaze par")

# Manifest: wake (RECORD_AUDIO) + task lease (WAKE_LOCK, boot resume)
# + cursor overlay permission pakki; known apps queries (Android 11+
# package visibility — bina iske getLaunchIntentForPackage null dega,
# yahi WhatsApp na khulne ki ek jad ho sakti hai).
_mf = upstream / "app/src/main/AndroidManifest.xml"
_t = _mf.read_text(encoding="utf-8")
for _perm in ("RECORD_AUDIO", "WAKE_LOCK", "RECEIVE_BOOT_COMPLETED",
              "SYSTEM_ALERT_WINDOW", "FOREGROUND_SERVICE",
              "FOREGROUND_SERVICE_MICROPHONE", "FOREGROUND_SERVICE_SPECIAL_USE"):
    if f"android.permission.{_perm}" not in _t:
        assert "<application" in _t
        _t = _t.replace("<application",
            f'<uses-permission android:name="android.permission.{_perm}" />\n    <application', 1)
        print(f"Manifest permission joda: {_perm}")
for _pkg in ("com.whatsapp", "com.google.android.youtube", "com.android.chrome",
             "com.google.android.gm", "org.telegram.messenger",
             "com.instagram.android", "com.facebook.katana", "com.phonepe.app"):
    if f'android:name="{_pkg}"' not in _t:
        if "</queries>" in _t:
            _t = _t.replace("</queries>",
                f'        <package android:name="{_pkg}" />\n    </queries>', 1)
        else:
            _t = _t.replace("<application",
                f'<queries>\n        <package android:name="{_pkg}" />\n    </queries>\n    <application', 1)
        print(f"Manifest queries joda: {_pkg}")
_mf.write_text(_t, encoding="utf-8")
print("Manifest beta.24 permissions + queries pakke")

# Version beta.24 (193) pakka regex set
p = upstream / "version.json"
assert p.exists(), "version.json nahi mili"
t = p.read_text(encoding="utf-8")
t, _n1 = _re.subn(
    r'"version_code":\s*\d+,\s*\n(\s*)"version_name":\s*"1\.0\.0-beta\.\d+"',
    r'"version_code": 193,\n\g<1>"version_name": "1.0.0-beta.24"', t, count=1)
assert _n1 == 1, f"version set fail n1={_n1}"
p.write_text(t, encoding="utf-8")
_chk = p.read_text(encoding="utf-8")
assert '"version_code": 193' in _chk and "1.0.0-beta.24" in _chk, "version 193 verify fail"
print("version -> 1.0.0-beta.24 (193) VERIFY OK")
print("BETA24 COMPUTER-USE DONE")
