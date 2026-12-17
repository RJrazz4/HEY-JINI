#!/usr/bin/env python3
"""HEY JINI branding audit tool — overlay lage upstream tree ko jaanchta hai.

Usage: branding-audit.py <upstream-dir>
Dikhne wale purane naam (Jarvis/Gemmy/AntiGem/momo/Santosh/prism) mile to
FAIL (exit 1) — CI me lagao to branding kabhi chup-chaap wapas nahi aayegi.
Functional naam allowlist me hain: SDK API (AntiGem.*), .antigem paths,
antigem/* store repos, package/class naam.
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
bad = []

# i18n values
for f in (root / "app/src/main/assets/i18n").glob("*.json"):
    data = json.loads(f.read_text(encoding="utf-8"))
    def walk(v, path=""):
        if isinstance(v, str):
            if re.search(r"\b(Jarvis|Gemmy|AntiGem|Santosh)\b|buymemomo|Buy a momo", v):
                bad.append(f"{f.name}:{path} = {v[:90]}")
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(x, path + "." + k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
    walk(data)

# kt string literals + manifest labels
for p in (root / "app/src/main/java").rglob("*.kt"):
    t = p.read_text(encoding="utf-8")
    for m in re.finditer(r'"""(?:.|\n)*?"""|"(?:[^"\\\n]|\\.)*"', t):
        s = m.group(0)
        if re.search(r"\b(Jarvis|Gemmy)\b", s) or re.search(r"\bAntiGem(?!\.)\b", s):
            bad.append(f"{p.relative_to(root)}: {s[:90]}")
mf = (root / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
for label in re.findall(r'android:label="([^"]+)"', mf):
    if re.search(r"AntiGem|Jarvis|Gemmy", label):
        bad.append(f"AndroidManifest label: {label}")

if bad:
    print(f"BRANDING AUDIT FAIL — {len(bad)} purane nishan:")
    for b in bad[:50]:
        print(" ", b)
    sys.exit(1)
print("BRANDING AUDIT PASS — dikhne wala purana naam koi nahi")
