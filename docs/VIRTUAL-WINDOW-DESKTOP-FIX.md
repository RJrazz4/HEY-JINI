# Virtual Window / Mini Desktop — jad aur fix (22 Dec 2026, Hero order)

Hero: "virtual window / mini desktop OS screen — window khulta hai
par kaam nahi kar pata."

## Do alag cheezein hain, dono ki jaanch

### 1. X11 Desktop (Linux desktop window) — jad pakki
- Upstream design: Termux:X11 ka apna build, package `ai.antigem.x11`,
  `sharedUserId="ai.antigem"` se main app ke UID/process me judta hai.
  Isi liye X server, TMPDIR socket aur desktop session ek jaan hain
  (X11DesktopManager.kt ki apni tippani).
- HEY JINI me package `ai.heyjini` hai aur `sharedUserId` hataya hua
  hai (17 Dec install-fail fix: companion apps alag signing key ke
  the, install hi nahi hota tha).
- Nateeja: X11 app hamare UID me jud hi nahi sakta, `sameProcess`
  kabhi true nahi, `appOk` hamesha false. Window khul bhi jaye to
  desktop session/socket share nahi hota — "khulta hai, kaam nahi
  karta" ki yahi jad hai. Ye Hero ki galti nahi, package badalne ki
  keemat hai jo pehle saaf nahi batayi gayi thi.

### 2. Virtual Screen (VScreen, Android apps wali dusri screen)
- In-app hai, package se nahi tootta. Touch preview se jata hai,
  type row + Apps sheet + Back/Enter hai.
- Shart: shell access (ADB / Shizuku / root) bina display banta hi
  nahi; type karne ke liye accessibility service chahiye.
- Agar Hero wala window ye hai, to rukawat shell/accessibility hai,
  aur screen par wajah angrezi me chhoti si aati hai — Hinglish me
  saaf kadam dikhana fix ka hissa hai.

## Fix ke raaste (keemat ke saath)

**Raasta A — apna X11 build (asal permanent, sifarish)**
- antigem/termux-x11 fork ko HEY JINI ke liye build karo: package
  `ai.heyjini.x11`, `sharedUserId="ai.heyjini"`, hamari stable
  signing key se sign (CI cache wali key ab pakki hai).
- Main app me `sharedUserId="ai.heyjini"` wapas lagao — ab saare
  companion hamari key ke honge, 17 Dec wala takraav nahi hoga.
  Shart: purane ai.antigem companion phone se hate hon, warna
  install takraav phir aayega; pehle jaanch, phir kadam.
- X11DesktopManager me X11_PACKAGE -> ai.heyjini.x11 patch.
- Keemat: ek alag CI build (X11 fork), release me dusra APK,
  Hero ko ek baar woh install karna hoga.

**Raasta B — embedded X server app ke andar**
- X server ko main app ke process me chalao (chroot route me
  upstream aisa karta bhi hai: "app starts the X server itself").
- Dusra APK hi nahi, sharedUserId ki zaroorat nahi.
- Keemat: bada kaam, native code app me, APK bhari, jaanch lambi.

**Raasta C — VScreen ko hi mini desktop banao (turant kaam ka)**
- Virtual Screen ko aage rakho: ek tap start, shell/accessibility
  ki shart Hinglish me kadam-dar-kadam, Apps sheet pehle khule.
- Linux desktop nahi milega, Android apps dusri screen par chalenge.
- Keemat: chhota UI kaam, aaj ke build me aa sakta hai.

## Faisla
- Turant: Raasta C ki saaf Hinglish haalat + X11 screen par imaandaar
  note ("desktop abhi package wajah se band hai, fix ban raha hai")
  taaki khula window jhoothi ummeed na de.
- Permanent: Raasta A (apna X11 build, hamari key, sharedUserId
  wapas) — embedded tsnet bridge ke saath ek hi "andar sab kuch"
  phase me.
- Hero se ek sawaal baki: window Linux desktop (XFCE) wala hai ya
  Android apps wali virtual screen? Screenshot se pakka hoga,
  andaze se build nahi badlenge.
