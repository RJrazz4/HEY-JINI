# HEY JINI — Phase 1 Conflict Audit (16 Dec 2026)

Dono repo asal me khol kar check kiye — antigem GitHub par live (commit a804599),
mera-agent/Andee ki local copy (Build 15, 0.15.0-m15). Plan ki teen baatein galat nikli,
aur ek asli bada conflict mila jo plan me tha hi nahi.

## Plan ki galtiyaan (saboot ke saath)

1. **`:jini-tools` module exist hi nahi karta.** mera-agent me `tools/` Android module
   nahi hai — woh Python/JS scripts ka folder hai (pet_anim.py, boss.py waghera).
   Asli modules sirf teen hain: `:app`, `:core`, `:desktop`. Phone-control wala code
   `:app` ke andar hai, alag module me nahi. Matlab "core + tools migrate karo"
   wala step chalega hi nahi — brain `:core` se aayega, haath `:app` se kaat kar
   nikalne padenge. Ye plan se zyada kaam hai, par yahi sahi raasta hai.

2. **Package `com.heyjini.os` nahi chalega.** antigem ka package `ai.antigem` hai
   (settings.gradle.kts me termux-am "built for ai.antigem" likha hai) — Termux
   packages naam ki lambai par byte-for-byte badalte hain. Branding upar ki parat
   me: naam HEY JINI, cloud logo, rang, Hinglish default. Andar package waisa hi.

3. **GPL-3.0 open-source daava galat hai.** Andee ka licence Apache 2.0 + Part A
   shartein hai — pehli shart hi "No white-labelling" hai: derivative end users ko
   doge to KUAFUAI ki permission chahiye. Isliye naya repo **private** banega.
   Khud ke use ke liye sab theek hai; public distribution permission ke baad hi.

## Asli bada conflict — toolchain ka faasla

| Cheez | antigem (base) | mera-agent (brain) |
|---|---|---|
| Android Gradle Plugin | 9.5.1 | 8.3.1 |
| Kotlin | 2.3.20 | 2.1.21 |
| Compose | BOM 2026.11.01 | Compose 1.9.3 (Kotlin 2.1 bandha hua) |
| compileSdk | naya (AGP 9 line) | 34 |
| Modules | :app, :termux-terminal-emulator, :termux-am | :app, :core, :desktop |
| Submodules | termux-app + TermuxAm | koi nahi |

Matlab `:core` ko antigem ke andar daalte hi uski saari dependencies naye
toolchain par uthani padengi — ye "copy karke naam badal do" wala kaam nahi hai,
ek proper upgrade step hai. Isi liye phase-wise kram lazmi hai, ek saath merge
build tod dega.

## Ek aur rukawat

GitHub par `RJrazz4/mera-agent` mere connector ko 404 deta hai — repo private hai
aur Muse GitHub App ki selected list me nahi hai. Local copy poori hai (Build 15),
to audit aur taiyaari yahin se hogi; naya private repo banate waqt use bhi
select karna pad sakta hai.

## Sahi kram (audit ke baad)

- **Phase 1:** Private `HEY-JINI` repo = antigem base (submodules ke saath) +
  `branding/` layer alag folder me (logo taiyaar hai:
  `branding/hey-jini-logo-transparent.png`) + Hinglish/Hindi/English language
  option ka design. Build verify.
- **Phase 2:** `:core` ko `:core-jini` bana kar naye toolchain par uthana,
  phir compile verify. `:app` se phone-control hisse kaat kar `:jini-tools`.
- **Phase 3:** `:jini-ipc` bridge + Ask-First gate (sirf delete/push/paisa par
  1-tap approval, baaki auto + log + undo).
- **Phase 4:** CI APK build + 16 KB alignment verify.

## Faisla jo Hero ka hai

Private HEY-JINI repo banana (bahar ka kadam hai, isliye tumhara go chahiye).
Go milte hi Phase 1 shuru — repo, branding layer, pehla build verify, report
usi din.
