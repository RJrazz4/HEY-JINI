# HEY JINI — Model Jaanch ka Pakka Niyam

Hero ka niyam (17 Dec 2026, 09:30 IST, Razz bot me bhi yahi bataya tha):
**jo model dikhega woh har case me chalega, nahi to nahi dikhega.**
Antigravity par jo model chal raha tha woh app me nahi dikh raha tha,
aur jo dikh raha tha woh chal nahi raha tha — dono ulta haal band.

## Jad (code me mili)

1. **Chalne wala model gayab:** Antigravity picker `enabledModels` par
   tha, aur woh purani saved enabled-list se filter hota tha. Hub par
   naya model (Carbon/Neon/Argon/Flash parivar) aaye to woh saved list
   me nahi hota, isliye chhup jata tha — chahe wohi asal me chal raha ho.
2. **Na-chalne wala model dikhta tha:** quota khatm (5h/weekly 0%) wala
   model bhi picker me available dikhta tha; run fail hone par bhi woh
   list se nahi hatta tha.
3. **OpenCode me bina-jaanch wala dikhta tha:** API key saved hone par
   model "verify nahi hua" likh kar bhi picker me tha. Key galat ho to
   model dikhta tha, chalta nahi tha (DeepSeek wala haal).

## Fix (overlay patch, branding/apply-branding.py §5b + §9)

Antigravity — dikhne se pehle jaanch:
- Hub ki list hi account-jaanch hai (signed-in hub se aayi, disabled/
  internal upstream hata deta hai).
- **Naya hub model default dikhega** — sirf woh chhupega jise Hero ne
  khud band kiya ho (known-ids yaad rehte hain; pehle kabhi na dekha
  model band maana hi nahi jayega).
- **Quota khatm = list se bahar.** 5h ya weekly remaining ~0% ho to
  model picker me nahi; quota refresh/reset par khud wapas.
- **Run fail = list se bahar** (1 ghante ke liye, phir dobara mauka).
  Fail chhupa kar "available" daava nahi hoga.

OpenCode — dikhne se pehle jaanch:
- Picker me sirf: OAuth signed-in provider (server-verified), OpenCode
  free models, ya woh provider jo **asal me chal chuka** hai.
- Sirf API key saved wala provider picker me NAHI dikhega jab tak woh
  ek baar asal me chal na jaye. Provider page par red dot + "Connect
  verify nahi hua — key check karo" sachha haal rahega.
- Fail hua provider (kabhi chala nahi) list se bahar; nayi key/login
  par dobara mauka.

## Seema, saaf

- Pehli baar API-key provider ko ek baar chalana padega (purani chat/
  default model se) tabhi woh picker me aayega — bina chalaye app
  "chalega" ka jhootha daava nahi karega. Ye Hero ke niyam ki keemat
  hai, aur wahi sahi hai.
- Antigravity me jaanch hub-list + quota + fail-yaad hai; har model ko
  pehle chala kar dikhana quota khayega, isliye woh nahi kiya. Hub ne
  diya + quota hai + fail nahi hua = chalega, yahi saboot hai.
- Compile verify taaza CI Full Build karega; overlay yahan test hota hai.
