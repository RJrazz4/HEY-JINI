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

## Natural tone (Hero, 17 Dec 2026 19:57, beta.9)

> "Hindi bolte rahata hai aur achanak se English word chale aata hai
> tab hichki jata hai aur thoda natural tone tum dena, speed ka bhi
> dhyaan rakhna."

### Jad
1. `JarvisVoice.clean()` sirf code/link/markdown hatata tha — `$ % @`
   jaise symbol aur Hindi dhara me English shabd waise ke waise voice
   model tak jate the. Model agla audio token predict karta hai;
   symbol/English par confusion badhta hai, wahi hichki aur "sorry"
   wala human pattern hai.
2. ElevenLabs branch speed setting (`ttsRate`) padhta hi nahi tha —
   baaki teeno engine padhte the, iski speed hamesha 1.0 thi.
3. Ek tukda 2500 akshar tak ka tha, tukdon ke beech context nahi
   jata tha — lambi dhara bhatakti thi.
4. Device awaaz ki bhasha khaali thi, Hinglish English dhwani me
   padhti thi.

### Ilaaj (overlay section 16)
- **Saaf text** (`branding/jini-voice/JiniVoiceText.kt`, har engine se
  pehle): symbol shabd me (`$500` → 500 dolar, `50%` → 50 parsent,
  `₹500` → 500 rupaye), English shabd Hinglish dhwani me (update →
  apdet, download → daunlod, settings → setings, account → akaunt),
  text Devanagari ho to wahi shabd Devanagari dhwani me (अपडेट,
  डाउनलोड) taaki script bhi ek rahe. Short form akshar se (API → e
  pee aai). Markdown/emoji/link/table saaf, colon/dash comma-pause,
  aakhir me full stop.
- **Chhote tukde + context:** online engine 320 akshar ke vaakya-
  tukde; ElevenLabs ko pehle/agla tukda `previous_text`/`next_text`
  me jata hai, awaaz har tukde par nayi shuru nahi hoti.
- **Speed:** default 0.95 (thodi dheemi, natural) aur ab ElevenLabs
  tak bhi jati hai (`voice_settings.speed`, 0.7–1.2 seema, sirf
  v2/flash/turbo model par). Settings se badli speed sab engine par
  lagegi.
- **Tone:** stability 0.45, similarity 0.8, style 0.1 — saans aur
  utar-chadhav natural, asthirta nahi.
- **Device bhasha** default `hi-IN` — free awaaz bhi Hinglish Hindi
  dhwani me padhegi.
- Model ko bhi nirdesh mila: bolne wala text Hinglish dhwani me
  likhe, symbol na likhe, comma pause rakhe.

### Seema
- Default speed/bhasha sirf naye setup par; pehle se stored setting
  settings me ek baar dekh lena (speed 0.95 ke aas-paas rakho).
- Asli awaaz ka test key daalne ke baad phone par hoga; yahan saaf
  text ke udaharan aur overlay test pass hai, compile CI karega.
