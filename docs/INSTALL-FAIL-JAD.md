# Install fail jad — "Something went wrong. App not installed" (17 Dec 2026)

## Pakki jaanch (khud APK khol kar)
- Har purane APK ki signing key alag thi (cert SHA-256 sabke alag verify hue).
  Android alag key wale APK ko purane par update nahi lagata.
- Manifest me `android:sharedUserId="ai.antigem"` hai. Isi shared user wale
  companion apps (Termux:API / Termux:X11 jaise) phone par alag key ke saath
  bache hon to HEY JINI uninstall ke baad bhi naya install rukega
  (INSTALL_FAILED_SHARED_USER_INCOMPATIBLE) — screen par wahi generic
  "App not installed" dikhta hai.
- Native libs arm64-v8a + armeabi-v7a, 16 KB aligned verify hue. Signing
  v2 scheme maujood hai. Size 41 MB render bundle (9.7 MB) andar jaane se hai.

## Fix jo lag gaya
- Debug keystore Actions cache me bandha (hey-jini-debug-keystore-v1) —
  aage ke saare build ek hi key, update seedha lagega.
- CI verify: aapt2 badging + apksigner verify --verbose + zipalign 16 KB +
  SHA-256 file. Key badli to expected-cert file se build FAIL.
- APK ab GitHub Release par seedha .apk milega (zip unzip wala corrupt
  download masla khatm), artifact bhi 30 din rahega.

## Phone par exact kadam (ek baar)
1. Settings > Apps me "HEY JINI", "AntiGem", "Termux:API", "Termux:X11" —
   jo bhi mile sab uninstall karo (sharedUserId takraav yahi hai).
2. Dusra user / work profile ho to wahan se bhi ai.antigem hatao.
3. Storage me kam se kam 1 GB khaali rakho.
4. Release page se seedha HEY-JINI-*.apk download karke lagao (zip wala
   purana download mat use karo).
5. Uske baad ke update bina uninstall seedha lagenge.

## Update 17 Dec 14:52 — build #21 bhi fail, asal fix
- Build #21 (Release APK) bhi install nahi hua. Jad wahi sharedUserId:
  companion apps upstream key ke hain, hamara APK debug key ka — ek bhi
  companion bacha ho to install rukta hai, aur Settings me woh kis naam se
  dikhte hain ye Hero ke liye pakadna mushkil hai.
- Fix: overlay ab manifest se `android:sharedUserId` hata deta hai
  (apply-branding.py hissa 4b), version 1.0.0-beta.2 (code 171).
  Companion hamari key se share kar hi nahi sakte the, isliye kuch
  kaam ka nahi gaya; X11/API companion shared-UID mode nahi chalega,
  built-in termux-api mode default hai.
- Ab phone par sirf purana HEY JINI/AntiGem (ai.antigem) uninstall
  chahiye agar woh laga hai; companion bache hon to bhi naya APK
  lagega. Dusra user/work profile me purana ai.antigem ho to wahan
  se bhi hatao (package takraav wahan bhi hota hai).

## Update 17 Dec 16:26 — build #22 bhi fail, package badla
- sharedUserId hatane ke baad bhi "App not installed" aaya. Bachi jad:
  phone par purana ai.antigem (alag signing key) kahin bacha hai —
  dusra user/work profile samet — aur usi package ka naya APK
  update-incompatible hokar rukta hai. Hero se uninstall karwana
  baar-baar fail hua, isliye rasta badla.
- Fix: HEY JINI ka apna package **ai.heyjini** (10 akshar, com.termux
  jitna — Termux rewriting waisi hi chalegi; upstream debug variant
  ai.antidev isi par side-by-side chalta hai). Version 1.0.0-beta.3
  (172). CI gate: package ai.heyjini na ho to build FAIL.
- Ab kuch uninstall nahi karna: naya APK purane AntiGem/HEY JINI ke
  saath alag app bankar lagega. API setup naye app me dobara hoga.
  Aage ke update ai.heyjini par seedha lagenge (key cache me bandhi).
