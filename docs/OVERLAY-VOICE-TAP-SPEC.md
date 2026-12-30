# Jini Overlay — Voice + Tap/Type Saamne Dikhaye

Hero ka pakka niyam (30 Dec 2026):

Jini jo bhi task kare, mobile par **voice me batate hue saamne kare**.
- Chal kar tap/type karne jaisa dikhaye — tap se pehle ring pulse + cursor slide exact tap jagah par, phir tap.
- Jo dekh raha hai (screen reading) woh dikhai de — eye/scan animation, status pill Hinglish me 2–6 shabd.
- Jo bol raha hai woh sunai de — voice narration har step par.
- Rang sach bataye: neela = dekh raha, hara = ho gaya, peela = ruka, laal = band. Jhootha "ho gaya" kabhi nahi.
- Ek tap = pause, long press = stop.
- OTP/banking screen par overlay chhupe, private text pill/recording me kabhi nahi.
- Floating Pages button kabhi na hate, overlay use dhake nahi.
- Idle me static rahe, battery bache.

QA gate: ring kahin aur, tap kahin aur = fail. Voice aur screen action sync na ho = fail.

## Mouse-Cursor Animation (Hero order, 30 Dec 2026)

Badi company ke agents jaisa: screen par ek **cursor** chal kar tap/type
wali jagah tak jaye, aur Jini jo **dekh** raha hai uska **scan animation**
dikhai de.

- **Cursor slide:** cursor purani jagah se nayi tap jagah tak smooth
  ease-in-out slide kare (300–500ms), seedha teleport kabhi nahi.
  Lambai ke hisaab se samay badhe, par 700ms se zyada nahi.
- **Tap ring pulse:** cursor pahunchte hi usi jagah ring pulse (2 baar
  phail kar gayab), phir asal tap. Ring aur tap ek hi point par.
- **Type caret:** typing ke samay cursor text field par ruke, har
  akshar par chhota caret blink — chal kar type karne jaisa dikhe.
- **Scan sweep:** screen padhte samay upar se neeche ek halki neeli
  scan line sweep kare (<1s), jis hisse ko padh raha hai woh halka
  highlight ho. Private/OTP screen par scan band, overlay chhupe.
- **Voice sync:** cursor chalte samay voice bole kahan ja raha hai
  ("YouTube khol raha hoon…"), pahunchne par tap. Voice pehle khatm,
  tap baad me — ulta kabhi nahi.
- **Rang:** cursor neela = ja raha/dekh raha, hara = tap ho gaya,
  peela = ruka, laal = band. Jhootha hara kabhi nahi.
- **Battery:** idle me cursor gayab/static, animation sirf kaam ke
  samay. Pages floating button ke upar cursor kabhi na ruke.

QA gate: teleport = fail, ring/tap alag jagah = fail, scan bina
padhe dikhaya = fail, voice-action sync toota = fail.
