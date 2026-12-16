# jini-cloud — Cloud Shell Phase 1

Design: `docs/CLOUD-SHELL.md`. Ye overlay tool hai — upstream AntiGem
code ko nahi chhuta, package `ai.antigem` se alag, Termux ke andar chalta hai.

## Kya hai

`jini-cloud.sh` — ek script, saare Phase-1 kaam:

| Command | Kaam |
|---|---|
| `jini-cloud check` | gcloud hai ya nahi + version |
| `jini-cloud install` | Termux me gcloud install (pehle se hai to kuch nahi karta) |
| `jini-cloud login` | Ek-baar sign-in — link khulega, Hero approve karega, code paste |
| `jini-cloud status [--json]` | Sachha dot: green sirf token live verify par, warna red + wajah |
| `jini-cloud status --deep` | Cloud Shell session bhi khol kar test (quota kat sakta hai) |
| `jini-cloud quota` | Pichhle 7 din ke ghante, bache ghante, aakhri session |
| `jini-cloud quota-start/stop` | Session ka nishan (Phase-2 engine bulayega) |

## Sachha-dot niyam (17 Dec 2026)

- `NOT_INSTALLED` / `NO_LOGIN` / `TOKEN_DEAD` = 🔴 red, wajah ke saath.
- `CONNECTED` = 🟢 green, sirf jab `gcloud auth print-access-token`
  live safal ho. Token kabhi print/log nahi hota.
- `--json` app UI ke liye hai: `dot`, `state`, `account`, `session`, `wajah`.
- Session test (`--deep`) alag se mangne par hi hota hai, kyunki session
  khulne se hafta-quota ke ghante kat-te hain.

## Install ka rasta (verify kiya hua)

Termux me gcloud ka `pkg` package nahi hai. Official rasta Google ka SDK
installer hai (`sdk.cloud.google.com`), jo Python par chalta hai aur ARM
phone par bhi kaam karta hai. Script pehle `python curl openssh` lagati
hai, installer file me utaarkar chalati hai (andha pipe nahi), phir
`install.sh --override-components` se Termux wala component-fail wala
hissa pakka karti hai. Aakhir me `check` se verify — na mile to saaf
fail, jhootha "ho gaya" nahi.

## Quota hisaab ka aadhar

Ledger phone par: `~/.jini/cloud/quota.tsv` (start, end/open, note) +
`last-session` (120-din home-bachao ke liye). `quota` rolling 7 din ka
jod 50 ghante seema ke khilaf dikhata hai; 40 ghante cross par chetaavni.
Ye hamara andaza hai — Google ka asal reset uske hisaab se hota hai.

## Test

```bash
bash tests/mock-test.sh   # mock gcloud se saare dot-haal + quota, 10 check
```

## Hero ke liye bacha ek tap

Phone par ek baar: `jini-cloud install` (khud chalega), phir
`jini-cloud login` — browser me account chuno, Allow, code paste.
Uske baad token phone par rehta hai; session bina Hero ke khulega.
