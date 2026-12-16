# HEY JINI — Cloud Shell Logic (Bada Kaam Bahar)

Hero ka faisla (17 Dec 2026): bada-bada kaam Google Cloud Shell par hoga,
ek-do ghante ke liye logic lagega. Ye file usi ka design hai — pehle asal
seema, phir app ke andar ka flow. Code baad ke phase me aayega; ye design
pakka hai taaki banana shuru ho to dobara sochna na pade.

## 1. Asal seema (Google ke docs se verify, 17 Dec 2026)

| Cheez | Seema | Matlab hamare liye |
|---|---|---|
| Hafta quota | 50 ghante, har 7 din reset | Roz ~7 ghante ka bada kaam free; zyada khareeda nahi ja sakta |
| Ek session | Zyada se zyada 12 ghante, phir apne aap band; naya turant shuru ho sakta hai | 1–2 ghante ka kaam aaram se ek session me |
| Idle timeout | 40 minute bina activity = VM band, chal raha kaam bhi gaya | **Sabse badi seema.** Kaam ko "zinda" rakhna padega ya tukdo me baantna padega |
| Non-interactive | Google kehta hai Cloud Shell sirf interactive use ke liye hai; non-interactive session 40 min par band | Background daemon / cron wala bharosa NAHI chalega |
| Storage | 5 GB `$HOME` bacha rehta hai session ke beech; `$HOME` ke bahar sab ud jata hai | Kaam ki file, result, checkpoint — sab `$HOME` me |
| Home deletion | 120 din bina session = home delete, wapas nahi | Mahine me ek baar session khulna chahiye (app khud kar dega) |
| Machine | CPU/RAM Google publish nahi karta | Bhaari build chalega, par speed ka waada nahi |
| Paisa | Free, Google account se | Billing account ki zaroorat nahi sirf Shell ke liye |

Sources: cloud.google.com/shell/docs/quotas-limits,
docs.cloud.google.com/sdk/gcloud/reference/cloud-shell/ssh

## 2. Official rasta (koi jugaad nahi)

Phone ke Termux ke andar gcloud CLI chalega. Ek baar ka sign-in:

```
gcloud auth login          # Hero ek baar browser me approve karega
gcloud cloud-shell ssh --authorize-session   # session khulta hai, credentials saath jate hain
gcloud cloud-shell ssh --command="..."       # ek command chala kar result wapas
gcloud cloud-shell scp cloudshell:~/file localhost:~/file   # file idhar-udhar
```

- `gcloud cloud-shell ssh` session band ho to pehle khud khada karta hai —
  yahi "session mare to dobara khada" wala aadhar hai.
- `--authorize-session` Hero ke credentials session ko deta hai, taaki
  andar gcloud/API bina dobara login chale.
- SSH key `~/.ssh/google_compute_engine` me rehti hai, phone par hi.

## 3. HEY JINI ke andar design

### 3.1 Kaam kab bahar jayega (routing niyam)
Agent (Antigravity / dusra harness) khud tay karega, Hero ko nahi poochhega,
sirf status dikhayega:
- Phone par 2 minute se zyada lagne wala kaam (bada build, repo clone+test,
  video render, badi file process) → Cloud Shell.
- Chhota kaam, file edit, chat → phone par hi. Cloud kholna bhi samay leta hai.
- Hero "cloud par karo" bole to hamesha bahar.

### 3.2 Job ka jeevan (ek bada kaam)
1. **Pack:** agent kaam ko ek script + input files me bandhta hai,
   `~/jini-jobs/<job-id>/` me `$HOME` ke andar rakhta hai (scp se bheja).
2. **Run:** `gcloud cloud-shell ssh --command` se script chalti hai.
   Script har step ke baad `status.json` likhti hai (step, % , log ki aakhri line).
3. **Heartbeat:** app har 5 minute me ek halki command bhejta hai
   (status padhna hi activity hai) — isse 40-min idle wala band nahi lagta
   jab tak kaam chal raha hai. Ye Google ke interactive niyam ke andar hai:
   session asal me istemal ho raha hai, khaali nahi pada.
4. **Status:** Hero ko app me dikhta hai — "Cloud par chal raha hai, 62%,
   ~40 min bacha" + red/green sachha dot (connect verify ho tabhi green,
   17 Dec wala niyam yahan bhi).
5. **Result:** khatm hote hi result files scp se phone par, summary chat me.
   Job folder `$HOME` me rehta hai taaki dobara mangne par mile.
6. **Session mar jaye to:** app pehchanta hai (ssh fail / status purana),
   naya session khada karta hai (`gcloud cloud-shell ssh` khud karta hai),
   `status.json` ke aakhri checkpoint se kaam aage badhata hai — shuru se nahi.
   Isi liye har bada kaam checkpoint wala likha jayega: tukde-tukde, har
   tukda apna result file me chhodta hai.

### 3.3 Quota ki hifazat
- App hafta ke ghante ginata hai (session khulne-band hone ka hisaab phone par).
- 40 ghante cross ho to Hero ko saaf batao: "is hafte X ghante bache hain",
  kaam phone par ya agle reset par — jhootha "ho jayega" nahi.
- Kaam khatm = session band karne ki zaroorat nahi; idle 40 min me khud
  band hoga, par quota ghante session ke jeevan se kat-te hain, isliye
  lamba khaali session mat rakho.

### 3.4 Sign-in sirf ek baar
- Pehli baar: app gcloud install check karega (Termux package), phir
  `gcloud auth login` ka link Hero ko dega — ek tap approve.
- Uske baad token phone par rehta hai; session har baar
  `--authorize-session` se bina Hero ke khulta hai.
- Token expire/revoke ho to app red dot + "dobara connect karo" button —
  chup-chaap fail nahi.

### 3.5 Suraksha (Ask-First gate yahan bhi)
- Cloud par sirf kaam jayega, Hero ki API keys nahi — keys phone par rehti
  hain, zaroorat pade to ek job ke liye env me jaati hain, job ke baad saaf.
- Delete / paisa / push wala kaam cloud par bhi ek-tap approval mangega.
- Job script chat me dikhayi ja sakti hai — Hero mange to pehle dikhao.

## 4. Kya NAHI hoga (saaf seema)
- 24×7 server nahi hai. Raat bhar chalne wala daemon, cron, website host —
  ye Cloud Shell se nahi hoga (40-min non-interactive band). Uske liye
  alag rasta (Render/VM) lagega, Hero se poochh kar.
- 5 GB se badi file home me nahi rahegi; bade result turant phone/GitHub par.
- Ek saath kai bade kaam = ek hi session, ek ke baad ek (queue). Parallel
  chahiye to dusra Google account, Hero ka faisla.

## 5. Banane ka kram (phase)
1. Termux me gcloud install + ek-baar login flow (app ke andar button).
2. Job pack/run/status/result wala chhota engine (`jini-cloud` tool),
   heartbeat + checkpoint-resume ke saath.
3. Agent routing niyam (2-min wala) + status UI (sachha dot, % , bacha samay).
4. Quota hisaab + 120-din wala home-bachao session (mahine me ek khud).
Har phase build-verify ke saath; upstream AntiGem ko chhue bina overlay/patch
route se, jaise baaki HEY JINI layer hai.

## 6. Phase-1 sthiti (17 Dec 2026, autopilot)

**Code taiyaar hai:** `jini-tools/cloud/jini-cloud.sh` (+ `README.md`,
`tests/mock-test.sh`). Upstream nahi chhua, package `ai.antigem` waisa hi.

- `check` — gcloud hai ya nahi (PATH + `~/google-cloud-sdk/bin`).
- `install` — Termux me official SDK installer se (pkg package hai hi nahi;
  `python curl openssh` pehle, installer file me utaarkar, phir
  `--override-components`; aakhir me verify, na mile to saaf fail).
  Pehle se hai to kuch nahi karta.
- `login` — ek-baar `gcloud auth login --no-launch-browser`: link dikhega,
  Hero approve karke code paste karega. **Yahi ek tap bacha hai.**
- `status [--json] [--deep]` — sachha dot: green sirf token live verify par;
  `NOT_INSTALLED`/`NO_LOGIN`/`TOKEN_DEAD` sab red + wajah. Token kabhi
  print nahi hota. `--deep` session khol kar test karta hai (quota kat
  sakta hai, isliye sirf mangne par).
- `quota` / `quota-start` / `quota-stop` — hafta-hisaab ka aadhar:
  ledger `~/.jini/cloud/quota.tsv`, rolling 7 din, 50 ghante seema,
  40 par chetaavni, `last-session` 120-din bachao ke liye.
- Verify: `bash -n` saaf + mock-gcloud test 10/10 pass (saare dot-haal,
  token-leak check, quota hisaab, install idempotent). Shellcheck is VM
  me uplabdh nahi tha — phone/CI par ek baar chalana bacha hai.
- **Asli phone par abhi test nahi hua** — install + login Hero ke phone
  par hi hoga; uske baad `status --deep` se session pakka hoga.
  Tab tak dot phone par red hi dikhega, aur wahi sach hai.
