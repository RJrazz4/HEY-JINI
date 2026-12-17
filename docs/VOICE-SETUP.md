# HEY JINI Voice Setup (Hero, 17 Dec 2026 19:40)

> "Pehla setup voice Hey Jini wala ho, ElevenLabs API key se voice
> nikle, 2-3 account par setup ho, free TTS model bhi rahe. Har
> feature khud ready karo."

## Jad (code khol kar verify)

- Upstream voice engine teen the: device TTS (free), Google Cloud,
  OpenAI-compatible. **ElevenLabs tha hi nahi.**
- Wake phrase default `"hey jarvis"` bacha tha — branding rename sirf
  capital `Jarvis` pakadta hai, chhota `jarvis` reh gaya tha.
- Hotword default button tha, phrase nahi.
- Achi baat: online voice fail ho to device awaaz apne aap chalti hai
  (`JarvisVoice.playOne`) — free fallback ka dhancha pehle se tha.

## System (overlay section 15, version 1.0.0-beta.8)

### 1. Wake — "Hey Jini" pehla setup
- Default wake phrase: `hey jini, ok jini, hey jarvis` (purani aadat
  alias barkarar, dikhne wala naam Jini).
- Galat-suna naam bhi jaagega: genie / jeanie / jenee / jinni / gini.
- Trigger default: wake phrase (button bhi settings me hai).
- Shart saaf: wake tabhi sunega jab Jini voice assistant + hands-free
  ON ho aur mic permission mili ho — ye phone par ek baar ka setup hai,
  app khud permission nahi le sakta.

### 2. ElevenLabs — 2-3 account rotation
- Settings → Jini → Voice output → **ElevenLabs** chip (default yahi).
- API key field me **2-3 account ki key comma se alag** karke daalo
  (zyada se zyada 5). Key app ke andar hi rehti hai, repo/log me kabhi
  nahi.
- Bolne se pehle har account ka bacha quota
  (`GET /v1/user/subscription`, 10 min cache) jaancha jata hai —
  sabse zyada bacha account pehle chalta hai.
- Quota khatm / key fail (401/403) / rate limit (429) / server fail
  par wahi awaaz apne aap dusre account se aati hai. Fail account
  cooldown me: quota 12 ghante, key 6 ghante, rate 1 ghanta,
  server 10 min — mare account par baar-baar try nahi hoga.
- Voice ID khaali = **Adam** (`pNInz6obpgDQGcFmaJgB`, Hero ki locked
  awaaz). Model khaali = `eleven_multilingual_v2` (Hindi/Hinglish).
  Sasta chahiye to model field me `eleven_flash_v2_5` (aadhe credits).
- Free plan par audio format band ho to halka format usi key se
  dobara try hota hai, account bekaar nahi badalta.

### 3. Free TTS — hamesha rahega
- Key na ho, ya saare ElevenLabs account fail hon, to **device TTS**
  (phone ki apni awaaz, muft, offline) apne aap bolta hai.
- Settings me "This device" chip se seedha free awaaz bhi chun sakte
  ho. Google Cloud / OpenAI-compatible purane option bhi barkarar.
- Sachha haal: fail ki wajah settings screen par dikhegi
  (account number + wajah, key kabhi nahi).

## Hero ko ek baar ka setup (phone par)

1. Naya APK update lagao (seedha lagega, uninstall nahi).
2. Settings → Jini ON karo, voice assistant + hands-free ON, mic
   permission do. "Hey Jini" bol kar test karo.
3. Voice output me ElevenLabs chuno, 2-3 account ki key comma se
   alag karke daalo, **Test voice** dabao.
4. Key na daalo to bhi awaaz free device wali chalegi.

## Seema

- Default sirf khaali/naye setup par lagta hai; pehle se stored
  setting (wake phrase/engine) update se nahi badlegi — settings me
  ek baar dekh lena.
- Compile verify CI build karega; overlay upstream copy par test
  pass hai. Asli ElevenLabs awaaz key daalne ke baad hi verify hogi.
- ElevenLabs free account ke credits seemit hote hain — rotation
  unhe jodta hai, muft unlimited nahi karta.
