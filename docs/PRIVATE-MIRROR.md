# Private mirror jaanch — rootfs + render bundle (17 Dec 2026)

Sawal: Linux rootfs zip aur render bundle abhi upstream
(antigem/antigem) se download hote hain. Hero ka niyam: sab private,
upstream ko kuch na jaye. Kya ye dono apne private repo
(RJrazz4/HEY-JINI) se aa sakte hain?

## Asal haal (code + live saboot)

| File | Size | Kahan se aati hai abhi | SHA pin kahan hai |
|---|---|---|---|
| `bootrapz_2026-11-19.zip` (arm64 rootfs) | 400,054,861 B (~382 MiB) | github.com/antigem/antigem release `rootfs-v2`, ya HF mirror `santoshkurmi/rootfs-v2` (wahi file) | `LocalEnvironmentManager.kt` — `HARDCODED_ROOTFS_SHA256` |
| `bootrapz_x86_64_2026-11-20.zip` (x86_64 rootfs) | 419,473,812 B (~400 MiB) | sirf GitHub `rootfs-v2` (HF par nahi) | wahi |
| `antigem-render-bundle-v1.zip` | 9,736,582 B (~9.3 MiB) | github.com/antigem/antigem release `render-v1` | `RenderBundle.kt` — `BUNDLE_SHA256` + `BUNDLE_SIZE` |

- 17 Dec ko GitHub se live check: dono release ke size aur SHA-256
  digest code ke pin se **exact match** hue. Download par app SHA
  mila kar hi file leta hai; alag file aaye to refuse kar deta hai.
- Download plain HTTPS hai, koi token/header me pehchan nahi jati —
  sirf IP aur User-Agent dikhta hai. UA me purana naam
  (`GeminiApp-LocalTerminal/...`) ja raha tha; overlay patch se ab
  `HEY-JINI/...` jayega (5 jagah, test pass — neeche dekho).
- **Kuch upload nahi hota.** App sirf public file leta hai; Hero ka
  code, data ya pehchan upstream ko nahi jati.
- Chroot wala prebuilt Ubuntu (`chroot-ubuntu-v1`) abhi band hai —
  `ChrootInstaller.kt` me `PREBUILT_SHA256` khaali hai, isliye woh
  option app me dikhta hi nahi. Ubuntu official seedha
  cdimage.ubuntu.com se aata hai. Inka mirror sawal abhi hai hi nahi.

## Jad: private release asset bina token nahi khulta

GitHub ka niyam pakka hai:

- Private repo ke release asset ka seedha download link
  (`.../releases/download/<tag>/<file>`) bina login/token ke kaam
  **nahi** karta. App ke paas koi GitHub login nahi hai.
- Private asset sirf API se milta hai:
  `GET /repos/RJrazz4/HEY-JINI/releases/assets/<asset_id>` +
  `Authorization: Bearer <token>` + `Accept: application/octet-stream`.
  Matlab token chahiye hi chahiye.
- Size seema dikkat nahi hai: ek release asset **2 GiB se chhota**
  hona chahiye, ek release me 1,000 asset tak, total size/bandwidth
  par koi limit nahi (GitHub docs). 400 MB rootfs aaram se chadh
  jayega. Upload CI se ho sakta hai (workflow upstream se le,
  SHA verify kare, apne private release me chadhaye). **Atkaav
  upload nahi, download hai.**

### Token app me rakhna surakshit hai kya? — Nahi

- Token APK ke andar daala to APK kholne wala koi bhi use nikaal
  lega (strings/decompile, 2 minute ka kaam). Obfuscation sirf
  deri hai, suraksha nahi.
- Sabse chhota token bhi (fine-grained, sirf HEY-JINI repo,
  Contents read-only) leak hote hi poora private code + saare
  release padh lega. Ye repo ke niyam 7 ("secrets kabhi repo/app
  me nahi") ke seedha khilaf hai.
- Ek hi surakshit token-rasta hai: **Hero khud token app me paste
  kare** (Private Space / secure storage me rahe, APK me na ho).
  Kaam karega, par har reinstall par token dobara, token expiry
  par dobara, aur iske liye app me naya patch (token field + API
  asset lookup + Authorization header) banana padega.

## Kya kar diya hai (bina app tode)

1. **Render bundle ab APK ke andar se chalega** — 9.7 MB hai, APK
   abhi ~31 MB hai, ~41 MB ho jayega, chalega.
   - Overlay patch (`branding/apply-branding.py` hissa 7):
     `RenderBundle.install()` pehle `assets/render/` me zip dhoondhta
     hai; mile to wahin se, na mile to purana download rasta.
     SHA pin dono par ek jaisa. Asset na ho tab bhi app nahi tootega.
   - CI step (`docs/workflows/full-build.yml`): build ke time public
     bundle leke SHA verify karke `assets/render/` me rakhta hai.
     Matlab app runtime par upstream ko chhoota hi nahi; sirf CI
     build-time par public file leta hai.
2. **Rootfs download UA** se purana naam hataya (`HEY-JINI/...`).
3. **Test:** poora overlay upstream ki copy par chalaya — saare
   patch assert ke saath lage, `BRANDING OVERLAY DONE`, brace
   balance 0. **Compile verify abhi baki hai** — woh CI full build
   hi karega (phase gate). Is machine par Android build nahi chala,
   isliye "build pass" ka dawa nahi hai.
4. Dhyaan: `docs/workflows/full-build.yml` abhi `.github/workflows/`
   me nahi hai (purana 403 wala masla, `docs/RELEASE.md`). Jab woh
   file asal jagah jayegi, render-bundle step usi ke saath jayega.
   Tab tak haath se bane APK me bundle asset nahi hoga aur app
   purane download raste par chalega — tootta nahi, bas upstream
   se lega.

## Rootfs (400 MB) — seema aur Hero ka ek-tap faisla

Rootfs APK me nahi ja sakta (APK ~431 MB, har update 431 MB,
install dheema — bakwaas rasta). Private release me chadh sakta
hai par bina token app use le nahi payega (upar wali jad).
Teen asal raste hain:

- **A — Salah (sabse saaf):** rootfs SHA-pinned public download
  rehne do. Kuch leak nahi hota: file public hai, SHA pin hai,
  kuch upload nahi hota, UA ab HEY-JINI hai. Upstream ko sirf ye
  dikhega ki kisi IP ne public file li — jaise 39,433 download
  pehle hi ho chuke hain. Render bundle APK-andar ho gaya, to
  bacha sirf ye ek download, woh bhi sirf pehli Linux setup par.
- **B — Poora private, mehnat ke saath:** rootfs apne private
  release me mirror karo (CI upload), app me token-paste wala
  patch banao, Hero apna fine-grained read-only token app me
  daale. Har reinstall/expiry par token dobara. Token kabhi APK
  me nahi jayega.
- **C — Alag public mirror repo:** sirf in 2 public files ke liye
  ek alag public repo (koi Hero code nahi), app wahan se bina
  token le. Chalega, par ek public cheez Hero ke naam par dikhegi
  — "sab private" ke khilaf hai, aur upstream ki file dobara
  baantna licence (GPL-3.0) ki sharton ke saath aayega.

**Ek-tap faisla: A, B, ya C?** A chuna to kuch aur karna nahi hai
(patch taiyaar hai, CI build verify baki). B chuna to token-paste
patch + mirror-upload workflow banega. C chuna to alag repo banana
Hero ka ek-tap hoga.

## Baaki upstream chhoona (jaankari ke liye, is hisse ke bahar)

- Termux bootstrap fallback: termux/termux-packages release se
  (sirf jab rootfs rasta fail ho).
- X11 / termux-api link settings me abhi upstream ki taraf hai
  (`SettingsDialog.kt` — `github.com/antigem/termux-api/releases`).
- Plugins/pets store: user ke chune repo se, default upstream
  plugin repo juda hai. Ye sab alag hisse me band hoga.
