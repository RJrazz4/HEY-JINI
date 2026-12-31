# HEY JINI Fix — Dono Screen + Wake + WhatsApp (31 Dec 2026, Hero order)

Hero ki shikayat (31 Dec subah, screenshot ke saath): "WhatsApp open
karne ko bola, open nahi kar pa raha, screen nahi dikh raha bol raha
hai, virtual screen par sab open rehta hai phir bhi nahi kar pa raha."
Saath ke order: dono screen rakho (main moving cursor + virtual lock
par kaam), itna power do ki khud code/logic badle, ek baar "Hey Jini"
bolne se aaye, diya kaam pura karke hi offline jaye.

## Jad (workspace jaanch, andaza nahi)

1. **WhatsApp:** app kholna model ke bharose tha. Deterministic
   launcher route tha hi nahi, isliye model app-list/settings me
   bhatka aur "seedha access nahi hai" bola. `JiniHybrid.kt` me
   whatsapp->com.whatsapp naam tha, par open-intent chalane wala
   REFLEX kadam kahin wired nahi tha.
2. **Moving cursor:** `branding/jini-overlay/JiniCursorOverlay.kt`
   sirf hisaab (pure logic) hai aur `apply-branding.py` me uska
   naam hi nahi (grep Cursor = 0) — overlay view/service APK me
   gaya hi nahi. Isliye screen par kuch moving dikha nahi.
3. **Local tree sach:** `app/` yahan skeleton hai (18-line manifest,
   koi service nahi). Asal app upstream tree + `apply-branding.py`
   overlay se banta hai; branding `.kt` files wahi copy hoti hain
   (hybrid/reliability/voice/sabha/bridge). Naya code bhi usi
   raaste jayega — yahan "APK ban gaya" ka daava nahi hai.

## Fix code (is round me bana)

`branding/jini-computeruse/JiniComputerUse.kt` +
`test_computeruse_logic.py` (mirror test, pass):

- **REFLEX app-open:** "WhatsApp kholo/open karo" -> model se pehle
  seedha `com.whatsapp` launch intent, fallback wa.me, foreground
  package verify hue bina "khul gaya" nahi. 10 jaane-pehchane app.
- **Dono screen router:** screen on + unlock = MAIN (cursor slide,
  ring pulse, voice — OVERLAY-VOICE-TAP-SPEC); lock ya Hero ka
  background order = VIRTUAL; lock + virtual uplabdh nahi = kaam
  pending + sach, chup-chaap main screen par ghusna mana.
- **Wake gate:** "Hey Jini, ..." se kaam nikle, bina wake chup.
- **Task lease:** DONE+proof ya Hero-stop ke bina offline mana;
  FAILED par pehle sach, phir offline. Queue persisted rahegi taaki
  process mare to kaam wahi se uthe.
- **Khud code badalna:** branch + checkpoint + build/test auto;
  push/install/delete/paisa/message/system = Hero 1-tap
  (AGENTS.md niyam 4). Test fail = rollback.

## Wiring (build round me lazmi, bina iske fix phone par nahi)

1. `apply-branding.py`: `JiniComputerUse.kt` + `JiniCursorOverlay.kt`
   upstream `ai/antigem/jini/computeruse/` + `.../overlay/` me copy
   (hybrid/reliability wale pattern par), aur cursor overlay View +
   service asal drawing ke saath jodo — hisaab file akeli kaafi nahi.
2. Manifest: `SYSTEM_ALERT_WINDOW` (cursor), AccessibilityService
   (screen padhna + tap/type + foreground verify), foreground
   service type `microphone|specialUse` (wake + task lease),
   `RECORD_AUDIO`, `WAKE_LOCK`, `RECEIVE_BOOT_COMPLETED` (lease
   resume), battery-optimization chhoot ka ek-baari Hinglish kadam.
3. Wake engine: on-device keyword (chhota model) FGS ke andar;
   transcript `JiniWakeGate` se guzre. Sach seema: Android bina
   Assistant-role/privilege ke hamesha-sunna FGS+mic se hi hoga,
   notification dikhegi, battery kharcha hoga — chhupana nahi.
4. Virtual screen: dusre app ko virtual display par chalana shell/
   Shizuku/root maangta hai (VIRTUAL-WINDOW-DESKTOP-FIX.md). Woh
   access na ho to router VIRTUAL uplabdh nahi manega aur sach
   bolega — jhoothi virtual screen nahi dikhayega.
5. Self-patch: repo clone phone par, har patch alag branch,
   checkpoint backup, compile+test, phir gate. Install Hero ke tap
   se — ye bandish Hero ke apne niyam se hai, kamzori nahi.

## On-device QA (build ke baad, Hero ke saamne)

- "Hey Jini, WhatsApp kholo": wake -> voice -> cursor slide ->
  ring -> WhatsApp foreground, verify hara. Teleport/app-list = fail.
- Phone lock karke wahi kaam: virtual par ho, unlock par result +
  proof dikhe. Beech me app kill: lease se kaam wahi se uthe.
- Kaam adhoora chhod offline jaane ki koshish: service ruke nahi.
- Khud-patch drill: chhota logic badlav branch par, test pass,
  install par Hero tap maange.

## Haalat

Code + test + ye plan taiyaar. APK build/push/install is round me
NAHI hua — upstream wiring + CI build + on-device QA baaki hai.
Beta.23 install/cursor verdict bhi abhi Hero se baaki hai.
