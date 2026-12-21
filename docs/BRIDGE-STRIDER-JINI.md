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
