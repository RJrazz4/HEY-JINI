# HEY JINI — Full Action Plan + UX Details (16 Dec 2026)

Audit: `PHASE1-AUDIT-2026-12-16.md` (dono codebase khol kar verify).
Ye file usi ko aage badhati hai — single app ka poora user experience,
phase-wise plan, build-verify gates.

## Single app — user ko kya dikhega

Ek hi app, ek hi pehchan: **HEY JINI**. Upar Jini character (fluffy cloud,
blue neon hoodie/headphones), neeche kaam. Chaar shabd poori app ka vaada:
**Listen · Think · Act · Explore**.

### Screens (antigem Pages + Razz brain mila kar)
1. **Home / Chat** — Jini pet upar, voice button sabse bada. Bolna ya likhna,
   dono. Jawab awaaz + text dono me. Hinglish default.
2. **IDE** — projects, code editor, Git (antigem se jaisa hai).
3. **Terminal** — asli Linux (Termux), pkg/Python/Node/Git/Go.
4. **Agents** — Antigravity, Claude Code, OpenCode, DeepSeek Harness, Codex;
   ek tap me agent badlo, model chuno.
5. **Browser** — agent ke control wala browser.
6. **Notes / Notebook** — Jini ki yaad; jo seekha, yahan dikhta hai, user
   padh/badla sakta hai.
7. **Files** — phone + project files.
8. **Private Space** — locked hissa (keys, personal data).
9. **Settings** — bhasha, awaaz, approval level, model keys.

### Voice flow
"Hey Jini" ya button → sunna (waveform) → sochna (pet expression badalta hai)
→ kaam (agent/terminal/phone action live dikhta hai) → jawab awaaz me +
notebook me save. Beech me rokna ek tap.

### Bhasha — har language ka option, Hinglish pakka
- Default: **Hinglish** (Roman, roz ki boli — "kaam ho gaya bhai").
- Options: Hindi (Devanagari), English, aur aage Urdu/Bangla/Tamil/Telugu/
  Marathi/Gujarati/Punjabi — strings ek `i18n/` folder me, nayi bhasha =
  ek file, code nahi badlega.
- Voice sunna/bolna chuni hui bhasha me; Hinglish me Roman padhna-bolna dono.

### Approval logic — human kam, control pura
- **Auto (bina tap):** padhna, khojna, code likhna, build, test, draft,
  notebook save — sab auto, har kaam ka log.
- **1-tap approval sirf:** delete, git push, paisa/payment, message bhejna,
  system setting badalna. Card par saaf likha: kya hoga, undo hai ya nahi.
- **Pre-approved rules:** user ek baar rule bana de ("is project me push
  bina poochhe") to wohi chalta hai; rule kabhi bhi band.
- Har auto kaam ka **undo** jahan mumkin; log hamesha dikhta hai.

## Phase-wise plan (har phase build-verify gate ke saath)

### Phase 1 — Foundation (shuru ho gaya 16 Dec)
- Private repo `HEY-JINI` (RJrazz4) — GitHub App se creation 403 atka hai,
  Hero ko repo bana kar App ko select karna hai, phir push yahin se hoga.
- antigem base import (submodules ke saath), package `ai.antigem` barkarar.
- `branding/` layer alag: Jini master/icon/banner taiyaar
  (`branding/jini-master.jpg`, `jini-icon-1024.png`, `jini-banner.jpg`),
  naam/rang/awaaz yahin se — upstream update par branding nahi mitegi.
- README professional: logo, badges (Kotlin, Compose, Go bridge, private),
  screenshots section, Listen/Think/Act/Explore.
- **Gate:** debug APK build pass + phone par install + purani pehchan kahin
  na dikhe (naam/icon/Jini har jagah).

### Phase 2 — Brain andar
- mera-agent `:core` → `:core-jini`, toolchain upgrade (AGP 8.3.1→9.5.1,
  Kotlin 2.1.21→2.3.20) alag step me, compile verify har kadam.
- `:app` se phone-control kaat kar `:jini-tools`.
- **Gate:** brain compile + voice sunna/bolna + notebook save/load test.

### Phase 3 — Bridge + safety
- `:jini-ipc` event bus: voice/chat → agy_ide_bridge/terminal → result
  notebook + awaaz. Ask-First gate upar wale approval logic par.
- Hinglish i18n strings + language picker.
- **Gate:** "Hey Jini, ek chhota app banao" bolne se code bane, build ho,
  jawab awaaz me aaye — bina tap, sirf push par tap.

### Phase 4 — CI + release taiyaari
- GitHub Actions APK build, 16 KB alignment verify, versioning.
- **Gate:** CI green + release APK phone par saaf install.

## Licence saaf baat
Repo private. antigem GPLv3 hai; Andee Apache 2.0 + Part A (no
white-labelling, public distribution = KUAFUAI permission). Khud ke use ke
liye theek; public karna ho to pehle permission + licence review.

## Hero ka sirf kaam
1. GitHub par private repo `HEY-JINI` banao (RJrazz4) aur Muse GitHub App
   ko us repo par select karo — creation mere connector se 403 aaya hai.
2. Uske baad push, branding, Phase 1 build — sab yahin se hoga.
