# HEY JINI Hybrid Engine — Tier 4 gate, Tier 1 router, Tier 2 cache

Hero order 17 Dec 2026 10:25 IST: dusri AI ke "Hybrid 3-Tier Fast
Execution Engine" plan ka review ke baad jo sahi hai woh lagao.
Review faisla: haath (AndroidAutomation) pehle se the, dimaag ka
shortcut nahi tha. Kram: pehle safety gate, phir router, phir cache.

## Kya bana (overlay patch, `branding/apply-branding.py` section 10)

Code: `branding/jini-hybrid/JiniHybrid.kt` → build par app ke andar
`ai/antigem/jini/hybrid/JiniHybrid.kt` ban kar jata hai.

### Tier 4 — Safety gate code me (`JiniGate`)
- Har `android_*` tool call `AndroidAutomation.call()` ke darwaze par
  jaancha jata hai. Prompt par bharosa band.
- **OTP / verification code / password / PIN: kabhi nahi** (poochhna bhi nahi).
- Uninstall / install / force-stop, banking-UPI package, call/SMS/UPI
  intent, destructive shell (`rm -rf`, `pm uninstall`, `settings put
  secure` waghera): **ASK** — bina `jini_user_confirmed=true` ke tool
  code me ruk jata hai; model pehle chat me user se poochhega.
- Model instructions me gate ka niyam saaf likha hai.

### Tier 1 — Offline router (`JiniRouter`)
- Chat ke darwaze par (`ChatViewModel.sendNow`), LLM se pehle.
- Sirf pakke pattern: jaane-pehchane app kholo (`youtube kholo`),
  `youtube/maps/google par <query> search karo` deep link, torch on/off,
  volume up/down, back/home. Hinglish + English dono.
- Samajh na aaye ya anjaan app ho to **null — seedha LLM (Tier 3)**.
  Galat guess kabhi nahi ("YouTube par ye kholo" router nahi lega).
- Router ke route bhi gate se guzarte hain.

### Tier 2 — Action cache (`JiniActionCache`)
- LLM ka safal badlav-step yaad rehta hai: tool + element ka
  **text/resource-id** (node id kabhi nahi — har call par badalta hai)
  + app package/version.
- Router command ka safal route bhi yaad — agli baar bina parse.
- Replay (`replay(pkg)`): app version badla ho to entry khud
  invalidate; har step gate se guzarta hai (seekha sequence bina
  poochhe message/paisa wala kaam nahi dohrayega); tap/type text se
  element dhoondh kar, step fail = invalidate, phir Tier 3.

## Sachhi seema
- "<100ms" sirf router ke **faisle** ka hai; app khulne me 500ms–4s
  lagta hai (code khud rukta hai). Poora kaam 100ms ka daava galat tha.
- Gate ka ASK abhi **model-attested** hai (model chat me poochh kar
  `jini_user_confirmed=true` bhejta hai). Asli UI 1-tap card agla phase
  hai — tab tak bina-flag ke destructive tool chal hi nahi sakta.
- Tier 1 ke liye accessibility service ek baar on karna hoga (torch/
  volume bina uske bhi chalte hain).
- Parallel UI steps REJECT: screen ek hai, click ek ke baad ek.
- Compile verify taaza CI Full Build karega; overlay test yahan pass.
