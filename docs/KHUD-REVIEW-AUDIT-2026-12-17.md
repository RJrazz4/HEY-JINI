# HEY JINI — Khud-Review Audit (17 Dec 2026)

Hero: "Tum khud problem nahi dekh pa rahe ho." Poora app khud audit kiya —
taaza upstream copy par overlay lagakar har kone me dekha. Jo mila:

## Khud mili problem, fix ho gayi (overlay section 8)
1. **Splash screen par ANTIGEM wordmark + prism gem** — app khulte hi purani
   pehchan. Ab Jini icon, wordmark band.
2. **Notification icon prism tha** — ab Jini badal glyph.
3. **"AntiTerm" label, Teams me core ka naam "AntiGem", onboarding naam** —
   sab HEY JINI / Jini Terminal.
4. **Downloads/AntiGem folder** — string aur asal folder dono HEY JINI
   (purani files purane folder me rahengi).
5. **Share text me upstream GitHub link** — private repo ki taraf.
6. **Version naam 2.0.9-beta.7 dikhta tha** — ab 1.0.0 (code waisa hi).
7. **Hinglish default tha hi nahi** — sirf English ship hoti thi, jini
   strings kahin use hi nahi hoti thi. Ab Hinglish pack (63 aam shabd)
   APK me hai aur pehli baar default hai; jo key pack me nahi wahan
   English dikhega — aadha pack hai, poora anuvaad ka daava nahi.
8. **jini-cloud.sh APK se bahar thi** — sirf repo me padi thi, phone par
   pahunchti hi nahi. Ab assets/jini/ me hai.

## Jaach me saaf nikla
- Telemetry/analytics nahi hai (upstream ne hata diya tha, verify kiya).
- Accounts ke dot asal ready-state se aate hain, nakli green nahi.
- Package ai.antigem + Jini icon har size me — locked, sahi hai.

## Seema, saaf (Hero ke faisle / agla phase)
- **Content stores upstream se:** plugins, pets, mini-apps, community
  languages ke default repo upstream ke hain — woh todne se store khaali
  ho jayega. Rootfs jaisa hi faisla: public rehne do / private mirror.
- **Rootfs (382 MiB)** public download — faisla bacha hai.
- **Ask-First gate** skeleton module me hai, full app me wired nahi —
  Phase 3. App ke apne Teams approvals/UserConfirm chalte hain.
- **Signing debug key** — permanent keystore Hero ka ek-baar kadam.
- **Mini-app SDK ke andar `AntiGem` naam** (JS API) — woh code ka naam hai,
  badalne se mini-apps tootenge; dikhta nahi.
- **Cloud Shell** script taiyaar, par app ke andar button/flow nahi —
  Hero ko phone par ek baar install+login karna hai, tab tak dot red.
