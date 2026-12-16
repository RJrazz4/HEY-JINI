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

print("BRANDING OVERLAY DONE")
