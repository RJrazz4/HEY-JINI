# HEY JINI — Full Build

Skeleton ke baad ka asal build: poora AntiGem base + HEY JINI parat.

- **Base:** antigem/antigem pinned commit `a804599` (upstream.lock.json).
  Chat/IDE/Terminal/Browser/Notes/Files/Private Space/Teams, Antigravity /
  Claude Code / OpenCode / Codex / DeepSeek agents, multi-model connect,
  Termux — sab base se. Code copy karke repo me nahi rakha: CI pinned
  commit checkout karta hai, taaki upstream update ek commit-number badalne
  se aaye aur branding kabhi na toote.
- **Branding:** `branding/apply-branding.py` — naam HEY JINI, Jini icon
  saare sizes me, Hinglish default + Hindi/English strings.
- **Package:** `ai.antigem` locked (Termux rewriting). Release build isiliye
  purane AntiGem ki jagah install hoga — pehle AntiGem ke andar se backup
  (Settings → Backups) lazmi, warna connect/API setup jayega.
- **Signing:** keystore secret ho to asal release key; na ho to CI debug key
  (har build ki signature alag — update par reinstall padega). Pakki key
  Hero ka ek-baari step hai (docs/RELEASE.md).
- **Workflow:** `docs/workflows/full-build.yml` ko `.github/workflows/`
  me daalte hi CI chalega (connector ko workflow likhne ki permission nahi).
  Artifact: `hey-jini-full-apk`.
- **Ask-First gate:** abhi `:jini-ipc` skeleton me hai, full app ke andar
  wire hona Phase 3 ka kaam hai — is build me nahi hai, saaf likha hai.
