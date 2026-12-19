# Timeline Studio MCP + Providers login + Bridge + Model sync (19 Dec 2026, beta.11)

## Task 1 — Timeline Studio MCP
- Native bridge endpoint `/timeline`, server naam `timeline_studio_mcp`,
  tools: `timeline_create_episode`, `timeline_render_episode`,
  `timeline_run_qa`, `timeline_list_episodes` (TimelineMcp.kt).
- Quick presets me "Timeline Studio" card: Claude Code, Antigravity,
  OpenCode, Codex, DSH — sab screens par. Card tap = add dialog, wahan
  se default user-scope registration (upstream ka apna rasta).
- Stdio server bhi hai: `branding/jini-timeline/mcp_server.py`
  (timeline-studio repo wala, test pass: initialize/tools/list/list/qa 6/6).
  Phone par episodes `projects/timeline-studio/episodes/` me rehte hain.
- Seema saaf: phone par studio pipeline (Remotion/FFmpeg) installed na ho
  to render `setup-needed` status deta hai, jhootha rendered nahi.
  Render asal pipeline se hota hai jahan studio installed hai.

## Task 2 — Providers login (official docs verify, 19 Dec)
Ginti (9 bade provider): pakka direct account login 4, conditional 1,
sirf API key 4.
- account·key: OpenRouter (OAuth PKCE), Hugging Face (OAuth PKCE/device),
  OpenAI/ChatGPT (Sign in with ChatGPT, OSS/local pakka), GitHub Copilot
  (OAuth, backend/secret shart).
- conditional/unverified: xAI/SuperGrok (device-code chalta hai, official
  third-party registration verify nahi).
- key + browser shortcut: Google/Gemini, OpenCode (Zen/Go), Anthropic/Claude
  (subscription OAuth third-party ke liye band, official), DeepSeek.
- UI: OpenCode 341 list badge sachha (account·key / account / key asal
  methods se), DSH built-in card par wahi badge, key dialog me dual-option
  note + browser se key lane ka button (key_url, pehle se tha).
- Subscription quota aur API quota alag hain — UI me saaf likha hai.
- Unified auth seema: dono stores ke secrets app ko wapas nahi milte
  (DSH keys_set naam-only, OpenCode credentials secret-stripped), isliye
  ek screen ka login dusri me khud nahi ghusta. Sync bridge-level ka
  agla phase hai; is build me jhootha sync daawa nahi hai.

## Bridge (Strider -> Jini, read-only pehle)
Jarvis MCP upstream code me asal hai (67 tools verified, pinned commit):
read-only pehle — `jarvis_list_chats`, `jarvis_read_chat`,
`jarvis_list_models`, `jarvis_get_usage`, `jarvis_get_state`,
`jarvis_get_health`. Message/execution tools (`jarvis_send_to_chat`,
`jarvis_set_model`, `jarvis_resolve_permission`) baad ke phase me,
confirmation ke saath. Tools tab chalte hain jab Settings me Jarvis on ho.
Koi secret bypass nahi — sanctioned interface hi rasta hai.

## Model sync / Argon
Antigravity list hub-driven hai. Sort-list ke bahar ke models bhi aate
hain (section 5c) aur naya hub model purani enabled-list se nahi chhupta
(section 9). "Gemini 4 Argon" naam code me quota-group pehchan ke roop me
hai, hardcode model nahi banaya gaya: hub GetAvailableModels me Argon
aayega tabhi picker me dikhega — jo dikhega woh chalega.
