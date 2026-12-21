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
