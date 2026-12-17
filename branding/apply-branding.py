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
        // HEY JINI (Hero, 17 Dec): jo connect hai aur chalta hai wahi dikhe.
        // Catalog ke baaki models (bina connect wale) picker me NAHI — pehle ids
        // khaali hone par poora catalog dikh jata tha, wahi jad thi. Fail hue
        // provider ke models bhi bahar. Har model par sachha haal likha hai.
        val list = all.filter { isModelVisible(it.id) }
            .filter { val p = providerOf(it.id); (p in connectedProviderIds || p in customProviderIds || p == "opencode") && p !in failedProviders }
            .map { val p = providerOf(it.id)
                it.copy(description = it.description + if (p in verifiedProviders) " · chal raha hai" else " · verify nahi hua") }""",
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
