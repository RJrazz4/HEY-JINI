# HEY JINI Master Plan — Ek Chat, Saare Coder (Sabha)

Hero order 17 Dec 2026 19:17 IST: "ek chat window me har coder
(Antigravity, Claude Code, Codex, OpenCode) baithe, taaki chat badalne
ki token/memory tension khatm ho. Professional premium UI, multiple
value."

## Jad — problem asal me kya hai (code khol kar verify)

Chaaron coder app me PEHLE SE hain: `AgentKind` = AGY, CLAUDE,
OPENCODE, CODEX (+ DSH/DeepSeek, LOCAL). Har ek ka apna backend hai
(`AgentChatBackend` interface sab par ek jaisa hai — ye achhi baat
hai). Par har coder ki **chat, history aur context bilkul alag** hai
(upstream docs khud kehte hain: "Each agent maintains its own separate
chat history, context, and active sessions").

Isiliye token tension hoti hai:
1. Coder badlo to naya coder **khaali** hai — poori baat dobara
   samjhao, ya poori history dobara bhejo (upstream khud chetaavni
   deta hai: provider switch = "resends the entire conversation
   without cache, incurring extra costs").
2. Kaam kis coder ne kya kiya, iska **ek jagah record nahi** — user
   hi memory hai, copy-paste hi handoff hai.
3. Har chat ka context alag-alag phoolta hai; ek hi baat chaar jagah
   token khaati hai.

**Hal ka usool:** Chat user ki hai, coder mehman hain. Ek chat window
(Sabha), uske peeche ek **shared memory ledger**, aur coder badalne par
poori history nahi — sirf **chhota handoff brief** jata hai.

## Research — duniya is problem ko kaise suljha rahi hai

- **ACP (Agent Client Protocol, Zed + JetBrains):** editor aur coding
  agent ke beech ka open standard (JSON-RPC), LSP ki tarz par. Ek
  panel, agent menu se badlo, project/editor wahi. Registry me 50+
  agent (Claude Code, Codex, OpenCode, Gemini CLI...). Seekh: **ek
  interface, agent plug-in** — hamari Sabha wahi soch mobile par hai.
  ACP abhi session-per-agent rakhta hai; shared memory usme bhi nahi
  hai — wahi hamari alag value hai.
- **MCP:** agent ko tools dene ka standard; ACP se alag parat, dono
  saath chalte hain. Hamare paas MCP pehle se hai (Android tools).
- **Context compaction / handoff summary:** bade agent (Claude Code
  waghera) lambi chat ko summary me sikod kar aage badhte hain. Wahi
  technique coder-badalne par lagao: history nahi, **brief** bhejo —
  token kharcha 10-20 guna kam.
- **Boss/worker (mera-agent wali soch):** ek boss (Jini) kaam baant-ta
  hai, worker coder karte hain, boss result jodta hai. Sabha ka aakhri
  roop yahi hai.

## Design — Sabha (premium UI)

### Ek screen, teen parat
1. **Upar — Sabha patti (coder strip):** chaaron coder ke avatar-chip
   ek line me, har chip par sachha dot (hara = connect verify, laal =
   nahi — Hero ka honest-status niyam), aur chhota quota % (Antigravity
   5h/7d pehle se hai). Jo coder bol raha hai uska chip chamakta hai,
   baaki shaant. Chip tap = agla message use jayega.
2. **Beech — ek hi chat dhara:** saare message ek hi list me, har
   jawab par coder ka naam+rang ki chhoti patti (AGY neela, Claude
   narangi, OpenCode hara, Codex apna rang — upstream rang hi rakho,
   pehchan bani hui hai). User ko kabhi chat badalni hi nahi.
3. **Neeche — input + @mention:** `@claude ye fix karo`, `@codex test
   likho`, `@sab review karo` (sab ek saath, jawab side-by-side card).
   Bina mention = jo chip chuna hai use jayega. Voice me "Claude ko
   bolo..." bhi chalega (Jini voice pehle se hai).

### Premium look ke niyam
- Jini cloud pehchan: safed-neela gradient, naram gol kone, halki
  parchaai; andhere me gehra neela, safed me halka aasmaani.
- Har coder ka rang sirf uski patti/dot par — poori screen rang nahi
  badlegi (upstream ka accent-badalna hi thakane wala hai).
- Token meter input ke upar chhota sa: "is chat ka brief ~1.2k token"
  — tension khatm karne ka sabse bada saboot dikhai dene wala number
  hai. Jo dikhega woh sach hoga (estimate hai to "~" lagega).
- Handoff card: coder badle to chat me ek chhota card — "Claude ko
  brief gaya (842 token), poori history nahi bheji." Bharosa yahi se
  banta hai.

### Shared memory — Sabha ledger
- Ek file (`jini-sabha/ledger.jsonl`): har turn ka record — kisne
  kaha, kis coder ko gaya, kya faisla hua, kaunsi file badli.
- **Handoff brief** ledger + taaza messages se banta hai, budget bandha
  hua (~5,000 akshar ≈ 1.2k token): kaam kya hai, ab tak kya hua,
  kya bacha hai. Poori history kabhi nahi jati.
- Ledger user ka hai: export/share/backup (Download/HEY JINI me),
  koi coder use mita nahi sakta, safety gate (Tier 4) sab par lagega.

### Token tension khatm — teen jagah bachat
1. Coder badalna: history resend (10k-100k token) ki jagah brief
   (~1k token).
2. Offline router (Hybrid Tier 1) pehle se hai: chhota kaam bina LLM.
3. Ek chat = ek context; chaar chaton ka alag-alag phoolna band.
   Brief budget se upar jaye to purana hissa summary me sikudega.

## Phases (har phase build-verify ke saath)

- **Phase 1 — Sabha core (AAJ lag gaya, neeche dekho):** @mention
  routing chat ke darwaze par, shared ledger, handoff brief engine.
  `@claude/@codex/@agy/@opencode <kaam>` likho to us coder ki chat
  brief ke saath khulti hai — poori history nahi jati, handoff card
  jaisa toast sach batata hai.
- **Phase 2 — Ek dhara UI:** coder strip + ek hi message list, har
  jawab par naam-patti, token meter. Ye sabse bada kaam hai
  (ChatViewModel ko chaaron backend ki dhara jodni hai) — alag build
  me, purani chat tode bina, peeche ka rasta (purana picker) rakho.
- **Phase 3 — @sab (parallel review):** ek sawal, chaaron ke jawab
  side-by-side card, Jini sabka saar ek line me. Quota guard: jo
  coder connect nahi, woh card me laal dot ke saath "connect nahi"
  dikhega, chhupa nahi.
- **Phase 4 — Boss mode:** Jini khud kaam baante (design Antigravity,
  refactor Claude, test Codex, sasta kaam OpenCode/free model),
  ledger se progress, ek-tap approval card safety gate ke saath.
  Cloud Shell ke bade kaam bhi yahi se jayenge.

## Sachhi seema
- Har coder ka apna login/quota rahega — Sabha use jodti hai, muft
  nahi karti. Jo connect nahi, woh nahi chalega (laal dot sach).
- Brief summary hai, poori yaad nahi — bareek detail chahiye to user
  file/message pin karega, woh brief me hamesha jayega (Phase 2).
- Phase 1 me jawab us coder ki chat me dikhta hai (ek-dhara UI Phase
  2 hai) — ye baat chhupayi nahi jayegi, toast me saaf aayegi.

## Phase 1 — kya laga (17 Dec 2026)
Code: `branding/jini-sabha/JiniSabha.kt` → build par app ke andar
`ai/antigem/jini/sabha/JiniSabha.kt`. Overlay section 13 chat ke
darwaze (`ChatViewModel.sendNow`, Hybrid router ke saath) par:
- `@claude/@codex/@agy/@antigravity/@opencode/@deepseek <kaam>` —
  mention pehchano, current chat ka handoff brief banao (budget
  5,000 akshar), ledger me record, us coder ki nayi chat brief+kaam
  ke saath kholo. Fail ho to purana rasta, app kabhi nahi girega.
- `@sab` abhi Phase 3 hai — jhootha chalana nahi, saaf toast.
- Bina mention wala message bilkul pehle jaisa.

## Auto-switch (Hero, 17 Dec 19:21 — "automatic switch hoga", LAG GAYA)

Coder beech kaam me ruk jaye to user ko kuch nahi karna — kaam apne
aap dusre ready coder ko jayega, handoff brief ke saath.

### Kaise chalta hai (Phase 1, code me)
1. **Kaam yaad:** har bheja message (normal ya @mention) pending ban
   jata hai — agent + task + budget-bandha brief. Safal turn par
   pending saaf, coder ka cooldown bhi saaf.
2. **Wajah pehchan:** turn fail ho (user ka stop NAHI) to error text
   se wajah: quota khatm / rate limit (429) / login-key fail / model
   available nahi / network / server. Wajah samajh na aaye to switch
   NAHI — guess par aadha kaam do jagah chalana khatarnak hai.
3. **Cooldown:** fail coder kuch der bahar — quota/model 1 ghanta,
   rate 15 min, login/key 6 ghanta, network 5 min, server 10 min.
   Is beech woh dobara nahi chuna jayega (mare coder par kaam nahi).
4. **Agla coder:** kram Antigravity → Claude → Codex → OpenCode →
   DeepSeek → Local, current ke baad se ghum kar; sirf enabled +
   cooldown se bahar + is kaam par pehle try na hua. Koi ready na ho
   to sachha toast, jhootha switch nahi.
5. **Brief ke saath handoff:** naye coder ko note jata hai — pehla
   coder kyun ruka, brief, aur chetaavni ki aadha kaam ho chuka ho
   sakta hai, pehle haal jaancho, destructive kadam dobara mat chalao.
6. **Loop band:** ek kaam par zyada se zyada 2 auto-switch. Har switch
   ledger me record + toast me sach ("Claude quota khatm — Codex ko
   auto-switch, brief gaya ~X token").
Version 1.0.0-beta.7 (176). Compile verify CI build karega.

### Research — duniya auto-switch kaise karti hai (17 Dec jaanch)
- AgentBridge jaise naye tool: ek interface saare coder par,
  `--fallback codex,pi` — rate limit par agla agent kaam sambhalta
  hai, quota dashboard bhi. Hamari Sabha wahi soch phone par hai,
  farq: hamare paas shared ledger + brief hai, unke paas nahi.
- agent-connector / swrm: quota pehle padho, khatm pool ko skip karo
  reset time ke saath; runtime quota error par cooldown; review
  hamesha dusre parivar ke coder se; ek worktree ek writer.
- ACP: session resume bina history replay ke — aage chal kar coder
  ke apne session resume + hamara brief dono chal sakte hain.

## Future features — khud socha hua kram (Hero: "tum dimag lagao")
1. **Quota preflight (agla kadam):** bhejne se PEHLE quota padho
   (Antigravity/Claude quota app me pehle se hai) — 0% wale coder ko
   kaam bhejo hi mat, seedha agle ready ko, toast ke saath. Fail ka
   intezaar hi khatm.
2. **Sabha patti UI (Phase 2):** coder strip sachhe dot + quota % +
   cooldown ghadi ("Claude 42 min baad") ke saath; ek-dhara chat,
   har jawab par naam-patti, token meter, handoff card.
3. **@sab parallel review (Phase 3):** ek sawal saare ready coder
   ko, jawab side-by-side, Jini saar; review dusre parivar se
   (likhne wala ≠ jaanchne wala).
4. **Boss mode (Phase 4):** Jini kaam baante — design Antigravity,
   refactor Claude, test Codex, sasta kaam OpenCode/free; ledger se
   progress; Cloud Shell ke bade kaam yahi se.
5. **Kaam ke hisaab se routing:** chhota/sasta kaam free model ko,
   bhaari kaam bade coder ko — quota bachega, quality wahi.
6. **Pin ki hui yaad:** user file/line pin kare, woh har brief me
   hamesha jaye; ledger export/backup Download/HEY JINI me.
7. **Reset ghadi + jagana:** quota reset ka samay yaad rakho, reset
   hote hi cooldown khud saaf aur dot hara — bina app dobara khole.
8. **Ek writer niyam:** parallel kaam me ek file ek hi coder chhuye,
   dusra sirf padhe/review kare — takraav band, safety gate sab par.
