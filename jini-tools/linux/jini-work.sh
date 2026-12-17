#!/usr/bin/env bash
# HEY JINI — jini-work (Linux ke andar kaam ki pakki jagah)
# Design: docs/LINUX-STRIDER.md. Hero andar jo kaam bataye woh file banta
# hai; andar ka agent, Cloud Shell, ya bahar ka Strider — jo uthaye wahi
# file me status + result likhega. Kaam file hai, chat nahi.
#
# Sachha-dot niyam: green sirf tab jab heartbeat pichhle 5 minute me likha
# gaya ho. Heartbeat purana = red + wajah. Atka kaam "chal raha" nahi dikhega.
#
# Commands:
#   init                     ~/jini-work dhacha + AGENTS.md (idempotent)
#   new "<title>" [kisne]    naya kaam inbox me (kisne: hero|antigravity|strider)
#   list                     inbox/doing/done ki sachhi list
#   status                   status.json + sachha dot har chalte kaam par
#   claim <id> <agent>       kaam uthao (inbox -> doing, atomic)
#   heartbeat <id>           chal rahe kaam ka nishan taaza karo
#   finish <id> "<result>"   result likh kar done me
#   fail <id> "<wajah>"      wajah likh kar wapas inbox me (chup nahi)
set -u

WORK="${JINI_WORK:-$HOME/jini-work}"
HEARTBEAT_MAX_AGE=300

say() { printf '%s\n' "$*"; }
now() { date +%s; }
stamp() { date '+%Y-%m-%d %H:%M:%S'; }

ensure_dirs() { mkdir -p "$WORK/inbox" "$WORK/doing" "$WORK/done" "$WORK/log"; }

write_status() {
  ensure_dirs
  local tmp="$WORK/.status.tmp" first=1 d f id agent hb age
  {
    printf '{\n  "updated": "%s",\n  "tasks": [' "$(stamp)"
    for d in inbox doing done; do
      for f in "$WORK/$d"/TASK-*.md; do
        [ -e "$f" ] || continue
        id="$(basename "$f" .md)"; id="${id#TASK-}"
        agent="$(sed -n 's/^agent: //p' "$f" | head -1)"
        hb="$(sed -n 's/^heartbeat: //p' "$f" | head -1)"
        age="null"; [ -n "$hb" ] && age=$(( $(now) - hb ))
        [ $first -eq 1 ] && first=0 || printf ','
        printf '\n    {"id": "%s", "state": "%s", "agent": "%s", "heartbeat_age_sec": %s}' \
          "$id" "$d" "${agent:-}" "$age"
      done
    done
    printf '\n  ]\n}\n'
  } > "$tmp" && mv "$tmp" "$WORK/status.json"
}

cmd_init() {
  ensure_dirs
  if [ ! -f "$WORK/AGENTS.md" ]; then
    cat > "$WORK/AGENTS.md" <<'EOF'
# jini-work — andar ke har agent ke niyam (HEY JINI)
Kaam file hai, chat nahi. Naya kaam inbox/TASK-<id>.md me aata hai.
Uthana = file ko doing/ me le jana (jini-work claim). Chal raha hai to
har kuch minute me heartbeat (jini-work heartbeat). Khatm = result file
me likh kar done/ me (jini-work finish). Fail = wajah likh kar wapas
inbox/ me (jini-work fail) — chup kabhi nahi.
Auto: padhna/khojna/code/build/test/draft. Ek-tap (Hero): delete, bahar
git push, paisa, message, system change. Jo model dikhe wahi chalega —
na chalne wala model use mat karo, wajah likho.
EOF
  fi
  write_status
  say "jini-work taiyaar: $WORK (inbox/doing/done + status.json)"
}

cmd_new() {
  ensure_dirs
  local title="${1:?title chahiye}" kisne="${2:-hero}" id
  id="$(date +%Y%m%d%H%M%S)-$$"
  cat > "$WORK/inbox/TASK-$id.md" <<EOF
id: $id
title: $title
bola-kisne: $kisne
agent:
heartbeat:
bana: $(stamp)

## Kya karna hai
$title

## Rok (kya NAHI karna)
Delete / bahar push / paisa / message — Hero ke ek-tap bina nahi.

## Safalta (kaise pata chalega)
Result neeche likha ho aur saboot (file/link/log) saath ho.

## Result
EOF
  write_status
  say "kaam inbox me gaya: TASK-$id — $title"
}

cmd_list() {
  ensure_dirs
  local d f
  for d in inbox doing done; do
    say "== $d =="
    for f in "$WORK/$d"/TASK-*.md; do
      [ -e "$f" ] || { say "  (khaali)"; continue; }
      say "  $(basename "$f" .md) — $(sed -n 's/^title: //p' "$f" | head -1)"
    done
  done
}

cmd_status() {
  write_status
  local f id hb age
  local any=0
  for f in "$WORK/doing"/TASK-*.md; do
    [ -e "$f" ] || continue
    any=1; id="$(basename "$f" .md)"
    hb="$(sed -n 's/^heartbeat: //p' "$f" | head -1)"
    if [ -n "$hb" ]; then age=$(( $(now) - hb )); else age=999999; fi
    if [ "$age" -le "$HEARTBEAT_MAX_AGE" ]; then
      say "🟢 $id chal raha hai ($(sed -n 's/^agent: //p' "$f" | head -1), heartbeat ${age}s pehle)"
    else
      say "🔴 $id atka hai — heartbeat purana (${age}s), chal raha NAHI maana jayega"
    fi
  done
  [ $any -eq 0 ] && say "koi kaam chal nahi raha (doing khaali hai)"
  say "status: $WORK/status.json"
}

find_task() { # id -> path (inbox/doing/done me jahan ho)
  local d
  for d in inbox doing done; do
    [ -f "$WORK/$d/TASK-$1.md" ] && { printf '%s' "$WORK/$d/TASK-$1.md"; return 0; }
  done
  return 1
}

set_field() { # file field value
  local tmp="$1.tmp"
  sed "s|^$2:.*|$2: $3|" "$1" > "$tmp" && mv "$tmp" "$1"
}

cmd_claim() {
  ensure_dirs
  local id="${1:?id chahiye}" agent="${2:?agent naam chahiye}"
  [ -f "$WORK/inbox/TASK-$id.md" ] || { say "🔴 TASK-$id inbox me nahi hai (shayad koi aur utha chuka)"; exit 1; }
  mv "$WORK/inbox/TASK-$id.md" "$WORK/doing/TASK-$id.md"   # atomic: do agent ek kaam nahi uthayenge
  set_field "$WORK/doing/TASK-$id.md" agent "$agent"
  set_field "$WORK/doing/TASK-$id.md" heartbeat "$(now)"
  write_status
  say "🟢 TASK-$id uthaya: $agent"
}

cmd_heartbeat() {
  local id="${1:?id chahiye}"
  [ -f "$WORK/doing/TASK-$id.md" ] || { say "🔴 TASK-$id doing me nahi hai"; exit 1; }
  set_field "$WORK/doing/TASK-$id.md" heartbeat "$(now)"
  write_status
  say "heartbeat taaza: TASK-$id"
}

cmd_finish() {
  local id="${1:?id chahiye}" result="${2:?result chahiye}"
  [ -f "$WORK/doing/TASK-$id.md" ] || { say "🔴 TASK-$id doing me nahi hai"; exit 1; }
  printf '\n%s — %s\n' "$(stamp)" "$result" >> "$WORK/doing/TASK-$id.md"
  mv "$WORK/doing/TASK-$id.md" "$WORK/done/TASK-$id.md"
  write_status
  say "✅ TASK-$id khatm, result done me likha hai"
}

cmd_fail() {
  local id="${1:?id chahiye}" wajah="${2:?wajah chahiye}"
  [ -f "$WORK/doing/TASK-$id.md" ] || { say "🔴 TASK-$id doing me nahi hai"; exit 1; }
  printf '\n%s — FAIL: %s\n' "$(stamp)" "$wajah" >> "$WORK/doing/TASK-$id.md"
  set_field "$WORK/doing/TASK-$id.md" agent ""
  mv "$WORK/doing/TASK-$id.md" "$WORK/inbox/TASK-$id.md"
  write_status
  say "🔴 TASK-$id fail, wajah ke saath wapas inbox me: $wajah"
}

case "${1:-}" in
  init) cmd_init ;;
  new) shift; cmd_new "$@" ;;
  list) cmd_list ;;
  status) cmd_status ;;
  claim) shift; cmd_claim "$@" ;;
  heartbeat) shift; cmd_heartbeat "$@" ;;
  finish) shift; cmd_finish "$@" ;;
  fail) shift; cmd_fail "$@" ;;
  *) say "usage: jini-work init|new \"<title>\" [kisne]|list|status|claim <id> <agent>|heartbeat <id>|finish <id> \"<result>\"|fail <id> \"<wajah>\""; exit 2 ;;
esac
