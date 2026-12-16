#!/usr/bin/env bash
# HEY JINI — jini-cloud (Cloud Shell Phase 1)
# Design: docs/CLOUD-SHELL.md. Upstream AntiGem ko chhue bina overlay tool;
# package ai.antigem se iska koi lena-dena nahi, ye Termux ke andar chalta hai.
#
# Sachha-dot niyam (17 Dec 2026): GREEN sirf tab jab gcloud maujood ho,
# active account ho, AUR token live verify ho jaye. Baaki har haal RED.
# Token kabhi print/log nahi hota.
#
# Commands:
#   check            gcloud hai ya nahi + version (exit 0 = hai)
#   install          Termux me gcloud install (idempotent; pehle se hai to kuch nahi)
#   login            ek-baar ka sign-in: link khulega, Hero approve karega
#   status [--json]  sachha dot + wajah. --deep = Cloud Shell session bhi test
#                    (session khulta hai, quota ghanta kat sakta hai — sirf mangne par)
#   quota            hafta (rolling 7 din) hisaab: use hue / bache ghante
#   quota-start      session shuru ka nishan (Phase 2 engine bulayega)
#   quota-stop       session band ka nishan
set -u

JINI_HOME="${JINI_HOME:-$HOME/.jini}"
CLOUD_DIR="$JINI_HOME/cloud"
LEDGER="$CLOUD_DIR/quota.tsv"        # start_epoch <TAB> end_epoch|open <TAB> note
LAST_SESSION="$CLOUD_DIR/last-session"
WEEK_LIMIT_H=50
WARN_H=40

mkdir -p "$CLOUD_DIR"

say() { printf '%s\n' "$*"; }
err() { printf '%s\n' "$*" >&2; }

# gcloud PATH par, ya purane SDK install ki jagah par
find_gcloud() {
  if command -v gcloud >/dev/null 2>&1; then command -v gcloud; return 0; fi
  for p in "$HOME/google-cloud-sdk/bin/gcloud" \
           "${PREFIX:-/nonexistent}/google-cloud-sdk/bin/gcloud"; do
    [ -x "$p" ] && { printf '%s\n' "$p"; return 0; }
  done
  return 1
}

is_termux() { [ -n "${TERMUX_VERSION:-}" ] || [ -d /data/data/com.termux ]; }

# ---- check ---------------------------------------------------------------
cmd_check() {
  local g
  if g="$(find_gcloud)"; then
    say "gcloud hai: $g"
    "$g" --version 2>/dev/null | head -n 1
    return 0
  fi
  say "gcloud NAHI hai. Install ke liye: jini-cloud install"
  return 1
}

# ---- install -------------------------------------------------------------
# Termux me gcloud ka pkg package nahi hai; official rasta Google ka SDK
# installer hai (python par chalta hai, ARM par bhi). Installer file me
# utaarkar chalate hain — andha pipe nahi.
cmd_install() {
  if find_gcloud >/dev/null; then
    say "gcloud pehle se hai, install chhod diya."
    cmd_check
    return 0
  fi
  if ! is_termux; then
    err "Ye Termux nahi lagta. Phone ke HEY JINI terminal me chalao."
    return 1
  fi
  say "Pehle zaroori cheezein: python, curl, openssh ..."
  pkg install -y python curl openssh || { err "pkg install fail — network check karo."; return 1; }

  local installer="$CLOUD_DIR/sdk-installer.sh"
  say "Google Cloud SDK installer utaar raha hoon ..."
  curl -fsSL https://sdk.cloud.google.com -o "$installer" \
    || { err "Installer download fail — network check karo."; return 1; }

  say "SDK install ho raha hai ($HOME/google-cloud-sdk) ..."
  # --disable-prompts: bina sawal-jawab; component wala hissa Termux par
  # aksar fail hota hai, isliye baad me --override-components se pakka karte hain.
  bash "$installer" --disable-prompts --install-dir="$HOME" || true
  if [ -x "$HOME/google-cloud-sdk/install.sh" ]; then
    "$HOME/google-cloud-sdk/install.sh" --override-components --quiet || true
  fi

  if find_gcloud >/dev/null; then
    say "Ho gaya. Ab ek-baar login: jini-cloud login"
    cmd_check
    return 0
  fi
  err "Install ke baad bhi gcloud nahi mila — upar ki galti dekho, dobara try karo."
  return 1
}

# ---- login ---------------------------------------------------------------
# Ek-baar ka kaam, Hero ke haath ka: link khulega, approve, code wapas paste.
# --no-launch-browser isliye: Termux se browser khulna bharosemand nahi;
# link saaf dikhega, termux-open-url hai to khud kholne ki koshish bhi hogi
# (gcloud link print karta hai, Hero tap karega — wahi ek tap hai).
cmd_login() {
  local g
  g="$(find_gcloud)" || { err "gcloud nahi hai. Pehle: jini-cloud install"; return 1; }
  say "Browser me Google sign-in khulega — account chuno, Allow dabao,"
  say "phir jo code mile woh yahan paste kar do. Bas ek baar ka kaam hai."
  "$g" auth login --no-launch-browser || { err "Login pura nahi hua. Dobara: jini-cloud login"; return 1; }
  say "Login ho gaya. Sachhai check:"
  cmd_status
}

# ---- status (sachha dot) ---------------------------------------------------
# Haal: NOT_INSTALLED / NO_LOGIN / TOKEN_DEAD / CONNECTED — sab RED,
# sirf CONNECTED GREEN, woh bhi token live verify ke baad.
status_state() {
  local g account
  g="$(find_gcloud)" || { printf 'NOT_INSTALLED\n'; return; }
  account="$("$g" config get-value account 2>/dev/null | tr -d '[:space:]')"
  if [ -z "$account" ] || [ "$account" = "(unset)" ]; then
    printf 'NO_LOGIN\n'; return
  fi
  # Token sirf verify hota hai, kahin print nahi hota.
  if "$g" auth print-access-token >/dev/null 2>&1; then
    printf 'CONNECTED %s\n' "$account"
  else
    printf 'TOKEN_DEAD %s\n' "$account"
  fi
}

cmd_status() {
  local json=0 deep=0 a
  for a in "$@"; do
    case "$a" in
      --json) json=1 ;;
      --deep) deep=1 ;;
      *) err "status: unknown option $a"; return 2 ;;
    esac
  done
  local line state account dot wajah session="untested"
  line="$(status_state)"
  state="${line%% *}"
  account=""
  [ "$line" != "$state" ] && account="${line#* }"
  case "$state" in
    CONNECTED)     dot="green"; wajah="Login verify ho gaya" ;;
    NOT_INSTALLED) dot="red";   wajah="gcloud install nahi hai — jini-cloud install" ;;
    NO_LOGIN)      dot="red";   wajah="Login nahi hai — jini-cloud login (ek tap)" ;;
    TOKEN_DEAD)    dot="red";   wajah="Token expire/revoke — dobara jini-cloud login" ;;
    *)             dot="red";   wajah="Haal pata nahi — red hi sach hai" ;;
  esac
  if [ "$deep" = 1 ] && [ "$state" = CONNECTED ]; then
    local g
    g="$(find_gcloud)"
    say "Cloud Shell session test ho raha hai (quota ghanta kat sakta hai) ..."
    if "$g" cloud-shell ssh --authorize-session --command="echo jini-ok" 2>/dev/null | grep -q jini-ok; then
      session="ok"; date +%s > "$LAST_SESSION"
    else
      session="fail"; dot="red"; wajah="Login theek, par Cloud Shell session nahi khula"
    fi
  fi
  if [ "$json" = 1 ]; then
    printf '{"dot":"%s","state":"%s","account":"%s","session":"%s","wajah":"%s"}\n' \
      "$dot" "$state" "$account" "$session" "$wajah"
  else
    if [ "$dot" = green ]; then say "🟢 Cloud taiyaar hai ($account) — $wajah"
    else say "🔴 Cloud band hai — $wajah"; fi
    [ "$session" = ok ] && say "   Cloud Shell session bhi khul gaya, jawab mila."
  fi
  [ "$dot" = green ]
}

# ---- quota hisaab ----------------------------------------------------------
# Ledger phone par: har session start/stop. Rolling 7 din ka jod hi
# Google ke 50 ghante/hafta ke khilaf hamara andaza hai (Google ka asal
# reset uske hisaab se; ye hifazat ke liye hai, daava nahi).
cmd_quota_start() {
  printf '%s\topen\t%s\n' "$(date +%s)" "${1:-session}" >> "$LEDGER"
  date +%s > "$LAST_SESSION"
  say "Session shuru likh liya."
}

cmd_quota_stop() {
  [ -f "$LEDGER" ] || { say "Koi session likha hi nahi hai."; return 0; }
  local now tmp
  now="$(date +%s)"; tmp="$LEDGER.tmp"
  awk -F'\t' -v now="$now" 'BEGIN{OFS="\t"} $2=="open"{$2=now} {print}' \
    "$LEDGER" > "$tmp" && mv "$tmp" "$LEDGER"
  say "Session band likh liya."
  cmd_quota
}

cmd_quota() {
  local now week_ago used_s=0
  now="$(date +%s)"; week_ago=$((now - 7*24*3600))
  if [ -f "$LEDGER" ]; then
    used_s="$(awk -F'\t' -v from="$week_ago" -v now="$now" '
      { s=$1; e=($2=="open"?now:$2); if (e<from) next; if (s<from) s=from;
        if (e>s) total+=e-s } END { print total+0 }' "$LEDGER")"
  fi
  local used_h left_h
  used_h="$(awk -v s="$used_s" 'BEGIN{printf "%.1f", s/3600}')"
  left_h="$(awk -v s="$used_s" -v lim="$WEEK_LIMIT_H" 'BEGIN{printf "%.1f", lim - s/3600}')"
  say "Is hafte (pichhle 7 din) Cloud Shell: ${used_h} ghante use, ~${left_h} ghante bache (seema ${WEEK_LIMIT_H})."
  if awk -v s="$used_s" -v w="$WARN_H" 'BEGIN{exit !(s/3600>=w)}'; then
    say "⚠️ ${WARN_H} ghante cross — bada kaam phone par ya agle reset ke baad, Hero ko batao."
  fi
  if [ -f "$LAST_SESSION" ]; then
    local last days
    last="$(cat "$LAST_SESSION")"; days=$(( (now - last) / 86400 ))
    say "Aakhri session: ${days} din pehle (120 din bina session = home delete)."
  else
    say "Abhi tak koi session nahi khula."
  fi
}

case "${1:-status}" in
  check)       shift; cmd_check "$@" ;;
  install)     shift; cmd_install "$@" ;;
  login)       shift; cmd_login "$@" ;;
  status)      shift; cmd_status "$@" ;;
  quota)       shift; cmd_quota "$@" ;;
  quota-start) shift; cmd_quota_start "$@" ;;
  quota-stop)  shift; cmd_quota_stop "$@" ;;
  *) err "Istemaal: jini-cloud {check|install|login|status [--json] [--deep]|quota|quota-start|quota-stop}"; exit 2 ;;
esac
