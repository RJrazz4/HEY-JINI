# HEY JINI — Poori Branding Audit (17 Dec 2026, Hero order 19:07 IST)

Hero: "sirf voice wala nahi, aur kya-kya hai khud dekho, branding change
karo, research karo, isko alag tool banane ka socho."

## Alag tool ban gaya
`branding/branding-audit.py` — overlay lage upstream tree ko jaanchta hai:
i18n values, .kt string literals, manifest labels me Jarvis/Gemmy/AntiGem/
Santosh/momo mile to FAIL. CI me lagane se branding kabhi chup-chaap
wapas nahi aayegi. Functional naam allowlist me: mini-app SDK `AntiGem.*`
API, `.antigem` paths, `antigem/*` store repos, package/class naam.

## Audit me mila aur fix hua (overlay section 13)
1. **Gemmy pet/orb** — purple gumdrop, naam Gemmy, "Gem buddy" tag,
   onboarding "Show Gemmy", "I'm Gemmy! 💜" → Jini cloud buddy,
   safed-neela cloud rang, "Main Jini hoon! ☁️".
2. **Donate momo pitch** — "Buy a momo", buymemomo notes → private repo.
3. **"AntiGem Space Manager"** manifest label → HEY JINI Space Manager.
4. **.kt literals me ~295 AntiGem** (109 files) — MCP varnan, clipboard
   label, User-Agent, widget naam, Downloads folder → HEY JINI.
5. **Santosh example** (upstream maintainer ka naam) → Hero example.
6. **antigem_languages zikr, "Jini' app tools (jarvis_mcp)"** → saaf text.
7. Version 1.0.0-beta.5 (174).

## Bacha hai (functional, jaan-bujh kar)
- Mini-app SDK `AntiGem.*` API naam — badla to mini apps tootenge.
- Store repos `antigem/antigem_plugins|pets|languages|mini_apps` —
  private mirror = store khaali; Hero ka faisla (rootfs jaisa hi).
- Rootfs/render download URL upstream, SHA-pinned.
- Orb ki shakal abhi gumdrop hai, rang cloud wala — asal cloud shape
  alag kaam hai.
- `.antigem` paths, package/class naam — andar ki machine, dikhta nahi.

## Verify
Overlay upstream copy par chala, `branding-audit.py` PASS.
Compile verify CI Full Build karega.
