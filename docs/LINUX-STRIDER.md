# HEY JINI — Linux ke andar Strider bhi kaam kar paye

Hero ka faisla (17 Dec 2026, 09:30 IST): "Linux aisa design karo, future
me main tumko kaam karne ke liye uske andar bataunga, tab tum bhi kar
paoge." Matlab: Hero app ke Linux ke andar jo kaam bataye, woh sirf andar
ke agent (Antigravity / dusra harness) ka nahi — bahar wala Strider bhi
wahi kaam utha kar kar paye, aur result wapas andar dikhe.

## 1. Jad: aaj kyun nahi ho pata

- App ka Linux (Termux/rootfs) phone ke andar band hai. Bahar se koi
  rasta nahi — na SSH, na shared folder, na task queue.
- Hero chat me kaam batata hai to woh sirf usi chat ke agent ko milta
  hai. Strider ko woh kaam dikhta hi nahi, isliye "andar bataunga, tum
  bhi kar paoge" wala hissa aaj jhooth hoga agar daava karein.
- Andar ke agent aur bahar ke Strider ke beech koi pakka kaam-format,
  status-format ya result-format nahi hai.

## 2. Design: ek kaam, teen darwaze, ek hi sach

Siddhant: **kaam file hai, chat nahi.** Jo kaam file me likha hai wahi
sach hai; jo bhi agent use uthaye (andar ka harness, Cloud Shell, ya
bahar ka Strider), status aur result wahi file me wapas likhega.

### 2.1 Kaam ki jagah (Linux ke andar, pakki)

```
~/jini-work/
  AGENTS.md          # andar ke har agent ke niyam (ye design ka chhota roop)
  inbox/             # naye kaam: TASK-<id>.md (Hero ya koi agent rakhe)
  doing/             # jo kaam chal raha hai (uthane wala yahan le jata hai)
  done/              # khatm kaam + result usi file ke neeche
  status.json        # sachha haal: kaun sa kaam, kis ke paas, kab se
  log/               # har kaam ka chhota log
```

- `jini-work` script (`jini-tools/linux/jini-work.sh`, APK assets me
  jata hai) ye dhacha banata hai, kaam jodta hai, status sachha dikhata
  hai. Script idempotent hai — dobara chalane se kaam nahi udta.
- Kaam file ka format pakka hai: `id`, `title`, `bola-kisne`
  (hero/antigravity/strider), `kya-karna-hai`, `rok` (kya NAHI karna),
  `safalta` (kaise pata chalega ho gaya), phir `## Result` khaali.
- Uthane ka niyam: file ko `inbox/` se `doing/` me le jana hi "maine
  uthaya" hai (atomic move — do agent ek kaam nahi uthayenge).
  `status.json` me uthane wale ka naam + samay. Khatm par result likh
  kar `done/` me. Fail ho to wajah likh kar wapas `inbox/` me, chup
  nahi.

### 2.2 Teen darwaze (kaun kaam utha sakta hai)

1. **Andar ka agent** (Antigravity/OpenCode/Codex harness): Linux ke
   andar hai, `~/jini-work/inbox/` seedha padhta hai. AGENTS.md use
   yahi niyam sikhata hai.
2. **Cloud Shell** (bada kaam, docs/CLOUD-SHELL.md): kaam file scp se
   jati hai, result file wapas aati hai. Wahi format, wahi status.
3. **Bahar ka Strider**: do raste, dono Hero ke faisle par —
   - **Git bridge (pehle yahi):** `~/jini-work/` ka ek private repo
     (Hero ka apna). Phone push kare to Strider kaam dekhta hai; Strider
     result push kare to phone pull karke andar dikhata hai. Koi port
     khula nahi, koi token APK me nahi — push/pull Hero ke sign-in se.
   - **SSH/Tailscale (baad me, sirf Hero bole to):** phone ke Linux me
     sshd + Tailscale, Strider seedha andar ghus kar kaam kare. Ye
     darwaza sabse tez hai par sabse zyada suraksha-jimmedari wala —
     bina Hero ke saaf "haan" ke nahi khulega.

### 2.3 Sachha status (jhootha green band, yahan bhi)

- `status.json` me dot ka niyam wahi: **green sirf tab jab kaam asal me
  chal raha ho aur pichhle 5 minute me heartbeat likha gaya ho.**
  Heartbeat purana = red + wajah ("agent chup hai, aakhri nishan
  12:40"). Kaam `doing/` me pada hai par heartbeat nahi = atka hua,
  chal raha NAHI dikhega.
- Hero ko app me ek line: kaun sa kaam, kis ke paas (andar/cloud/
  Strider), kitni der se, result aaya ya nahi.

### 2.4 Approval (Ask-First, andar bhi wahi)

- Auto: padhna, khojna, code, build, test, draft, result likhna.
- Ek-tap (Hero): delete, git push (bahar), paisa, message bhejna,
  system change, SSH darwaza kholna. Strider andar kaam kare tab bhi
  yahi niyam — bahar wala hone se chhoot nahi.

## 3. Kya ban gaya, kya bacha (saaf)

Ban gaya (17 Dec 2026):
- Ye design + `jini-work.sh` (init / new / list / status / claim /
  finish / fail), test ke saath. APK assets me jata hai taaki phone
  par pahunche.
- Model-jaanch ka pakka niyam isi ke saath bandha hai
  (docs/MODEL-JAANCH.md): jo model dikhega woh chalega, nahi to nahi
  dikhega — andar ka agent bhi wahi sachha model use karega.

Bacha hai, Hero ke kadam/faisle par:
- Phone par ek baar `jini-work init` (ya app ka pehla-run hook, Phase 3
  me app ke andar button).
- Git bridge ka private repo banana + phone se pehla push (Hero ka
  sign-in). Tab tak Strider andar ka kaam NAHI dekh sakta — ye seema
  saaf hai, daava nahi.
- SSH/Tailscale darwaza: sirf Hero ke saaf haan par.
- App ke andar kaam-list/status screen (Phase 3, Ask-First wiring ke
  saath).
