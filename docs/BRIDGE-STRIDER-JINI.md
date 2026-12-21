# Bridge — Strider ↔ Jini (21 Dec 2026, Hero order)

## Sachha haal (verify kiya)
- Jarvis MCP app ke ANDAR hai (67 tools, beta.11 se), Settings me on karne par chalta hai.
- Woh phone ke andar band hai. Strider ki VM bahar hai — beech me koi rasta abhi juda NAHI hai.
- Tailscale status check 21 Dec: "Not connected".
- Isliye aaj Strider Jini chats NAHI dekh sakta. Daawa karna jhooth hoga.

## Rasta: Tailscale (private, surakshit)
Phone aur Strider ek private network (tailnet) me judenge. Phir Strider
Jarvis MCP ke read-only tools chala payega:
jarvis_list_chats, jarvis_read_chat, jarvis_list_models,
jarvis_get_usage, jarvis_get_state, jarvis_get_health.
Message/execution baad me, confirmation ke saath.

## Hero ke 3 tap (ek baar)
1. Phone par Tailscale app install + apne Google se login, VPN on.
2. HEY JINI Settings me Jarvis ON karo.
3. Strider jo approval link dega use khol kar device approve karo.
Uske baad Strider phone ka tailnet address lekar MCP port par
read-only jaanch karega aur chats padh kar dikhayega — tabhi bridge
"chal gaya" kaha jayega.

## Beech me baat / kaam dikhna
- Strider → Jini: jarvis_send_to_chat (phase 2, confirmation ke saath).
- Jini → Strider: jini-work file system (docs/LINUX-STRIDER.md) +
  Git bridge; kaam file me, status wahi sach.
- Hero Strider ka kaam yahi chat + nightly digest me dekhta hai.

## Update 22 Dec 00:48 IST — phone juda, par Jarvis bahar se band hai
- Tailscale: Connected. Phone motorola-g57-power-5g network me dikha
  (Hero screenshot + status dono se verify).
- Jarvis MCP port pakda: 8767, path /jarvis (upstream pinned commit
  AndroidLocalBridgeServer.kt). Phone ke tailnet address par tunnel se
  tools/list bheja — 20s timeout, koi jawab nahi.
- Wajah code me saaf hai: server sirf 127.0.0.1 (phone ke andar) bandha
  hai — "Bind to localhost only for security". Tailscale se bahar wala
  us tak pahunch hi nahi sakta, Jarvis ON ho ya na ho. Upar se har
  request ko X-Device-Id local key bhi chahiye.
- Matlab: sirf Tailscale jodna kaafi nahi tha — ye meri galat ummeed thi.
  Asal bridge ke liye app me badlav lagega: ya server ko tailnet
  address par bhi sunne do (key ke saath), ya phone ke andar ek chhota
  forwarder jo tailnet se lekar 127.0.0.1:8767 ko de. Dono hi naye
  build ka kaam hai, Hero ke order par hoga.

## Fix beta.13 (22 Dec 2026, Hero order)
- Dusra socket sirf tailnet address (100.64.0.0/10) par bandhta hai,
  LAN/0.0.0.0 par kabhi nahi. VPN baad me on ho to 15s jaanch se judta hai.
- Bahar se sirf /jarvis path; terminal/android/browser bahar se 403.
- Device key (X-Device-Id) lazmi, bina key 401.
- Hero ka kadam: beta.13 install, Jarvis ON, Tailscale VPN on, phir
  Settings me device key copy karke Strider ko secure tareeke se do.
  Strider tailnet address par tools/list karke saboot dega.

## Test 22 Dec 01:25 IST — beta.13 ready ke baad
- Tailscale Connected, phone motorola-g57-power-5g status me hai.
- Phone tailnet address :8767/jarvis par tools/list (bina device key)
  bheja: TCP port khula mila (band port se alag, ~8s baad band),
  par HTTP jawab khaali — empty reply. /terminal par bhi wahi.
  MagicDNS naam se bhi wahi haal.
- Matlab: server tak pahunch hai, par bina X-Device-Id key ke woh
  jawab nahi deta. Chats list ka saboot abhi NAHI mila.
- Secure route ki seema: Muse ka saved credential sirf https +
  full MagicDNS naam + publicly trusted certificate par lagta hai;
  Jarvis http://tailnet-IP hai, isliye vault me key rakhne se woh
  is request me khud nahi lagegi. Chat me raw key mangna sahi nahi.
- Asal hal: beta.14 pairing — app me "Strider ko approve karo" tap,
  phir tailnet source allowlist, key transfer hi nahi. Ya Hero apni
  marzi se key ek baar transient de (uski choice, mangna nahi).

## Beta.14 pairing (22 Dec 2026)
- Settings -> Jini me ek switch: "Strider ko approve karo".
- Approve ke baad tailnet se /jarvis par pehla source pin (allowlist
  ek address); dusra source bina key band. Switch band = pin saaf.
- Key transfer khatm. Hero: beta.14 install, Jarvis ON, switch ON,
  Tailscale on. Phir Strider tools/list saboot dega.

## Test 22 Dec 02:29 IST — beta.14 approve ke baad
- Hero ne approve kar diya. Tailscale Connected, phone
  motorola-g57-power-5g status me hai.
- Sahi tareeka CONNECT tunnel (--proxytunnel) se /jarvis par
  initialize + tools/list bheja: tunnel "Connection Established"
  deta hai, phir ~8s baad connection reset, HTTP jawab nahi.
  MagicDNS naam se bhi wahi. Band port par bhi waisa hi reset —
  matlab phone/app taraf se server jawab nahi de raha (app
  background/killed, Jarvis server band, ya phone Tailscale
  asal me offline), pairing auth tak baat pahunchi hi nahi.
- Chats list / 2AM plan chat ka saboot abhi NAHI mila.
- Agla kadam: Hero HEY JINI app foreground me khula rakhe,
  Jarvis ON + "Strider ko approve karo" ON dikhaye (screenshot),
  Tailscale VPN on rakhe; phir turant tools/list dobara chalega.

## Test 22 Dec 02:33 IST — screenshot pakka, phir bhi empty reply
- Hero screenshot: Turn on Jini ON, "Strider ko approve karo" ON,
  app foreground. Phir bhi /jarvis initialize + tools/list par
  ~8s baad empty reply (IP aur MagicDNS dono). Chats saboot NAHI mila.
- Jad ke ummeedvaar: (1) Tailscale VPN asal me gira hua (status me
  naam dikhna online ka saboot nahi), (2) bridge server background
  me mara hua. Dono ka ilaaj beta.15 me hai.

## Beta.15 permanent fix (22 Dec 2026, Hero: "VPN alag on na karna pade")
- Foreground service (StriderBridgeService): approve ON ho to bridge
  server hamesha chalu, app background me mare to bhi zinda.
- Tailnet address na dikhe to app Tailscale ko uske documented
  CONNECT_VPN broadcast (com.tailscale.ipn.IPNReceiver) se KHUD
  jagata hai. Har 30s jaanch; VPN gira to phir jagao.
- Switch ON = ensure, OFF = service band + pin saaf.
- Hero ka ek-baari kaam sirf itna bacha: Tailscale me ek baar login
  + VPN permission (ho chuka hai). Uske baad alag VPN on nahi karna.
- Seema saaf: ye Tailscale app ko jagata hai, usey khatm nahi karta.

## Agla phase — embedded tailnet (asal permanent)
- App ke andar tsnet node (Go, gomobile AAR): HEY JINI khud tailnet
  ka member bane "hey-jini" naam se, userspace WireGuard, koi system
  VPN slot nahi, Tailscale app hi nahi lagega.
- Login: app me ek tap -> auth URL khule, Hero approve kare; node
  identity app ke private storage me rahe.
- Go listener sirf /jarvis ko 127.0.0.1:8767 par forward kare,
  source WhoIs se pin wala Strider hi allow.
- Keemat: APK ~20MB bada, CI me Go AAR build step, ek phase ka kaam.
  Beta.15 ke baad yahi hoga — tab "VPN" shabd hi khatm.

## Beta.16 full access (22 Dec 2026, Hero order)
Hero: "sirf chat padhna nahi, full access — har option click, har
setting, saara kaam Strider kar sake. Safety gate ke saath."
- Paired Strider ko saare MCP endpoint khule: /jarvis (chat padhna/
  bhejna, task start/stop, model, setting get/set, screen/settings
  kholna, IDE project/file, GitHub), /android (click/tap/type —
  Tier 4 gate andar: OTP kabhi nahi, banking/destructive bina
  Hero ki haan band), /terminal, /browser, /notes.
- Safety gate: delete chat, permission resolve, permission mode,
  team delete, repo create, stop-all — confirm=true bina band.
  Strider pehle Hero se chat me poochhega, phir confirm bhejega.
- Audit log: har bahar wali call files/strider-audit.log me
  (time, source, path, tool — body/secret kabhi nahi).
- Switch band = sab band, pin saaf. Bina approve/pin ke bahar
  wala kuch nahi kar sakta.

## Beta.17 ek tap, baar baar allow band (22 Dec 2026, Hero naraz)
Hero: "baar baar allow nahi. Ek single shot me sab approve/full
access, warna chhod do."
- Switch ab "Strider ko full access do (ek baar)": ek tap par
  pairing + permissionPolicy=auto_all + taskApprovals=jarvis +
  allowSettingChanges=true + bridge/VPN ensure. Koi dusra card nahi.
- Confirm=true wala gate hataya — ek tap hi Hero ka confirm hai.
- Switch band = sab wapas ask_each, pin saaf, service band.
- Ek hi sakht rok bachi, jaan-boojh kar: OTP/password typing aur
  banking/UPI Tier 4 gate me hamesha band hai. Ye full access se
  bhi nahi khulta — paisa/OTP Hero ke haath me hi rahega.
- Audit log barkarar: kya hua, kab hua, sab likha jayega.
