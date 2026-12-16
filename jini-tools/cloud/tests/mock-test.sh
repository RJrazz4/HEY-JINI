#!/usr/bin/env bash
# jini-cloud ka mock test — asli gcloud/login bina, sachha-dot ke saare haal.
# Chalao: bash tests/mock-test.sh   (exit 0 = sab pass)
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
TOOL="$HERE/jini-cloud.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home" JINI_HOME="$TMP/home/.jini"
mkdir -p "$HOME" "$TMP/bin"
fail=0
expect() { # naam, ummeed-substring, asal-output
  case "$3" in *"$2"*) echo "PASS: $1" ;; *) echo "FAIL: $1 — ummeed '$2', mila: $3"; fail=1 ;; esac
}

# 1) gcloud nahi -> RED NOT_INSTALLED
out="$(PATH="$TMP/bin:/usr/bin:/bin" bash "$TOOL" status --json || true)"
expect "bina gcloud red" '"dot":"red","state":"NOT_INSTALLED"' "$out"

# mock gcloud: haal MOCK_STATE se badalta hai
cat > "$TMP/bin/gcloud" <<'MOCK'
#!/usr/bin/env bash
case "$*" in
  "--version") echo "Google Cloud SDK 999.0.0" ;;
  "config get-value account")
    [ "${MOCK_STATE:-}" = nologin ] && echo "(unset)" || echo "hero@example.com" ;;
  "auth print-access-token")
    [ "${MOCK_STATE:-}" = dead ] && exit 1; echo "ya29.fake-token-kabhi-print-na-ho" ;;
  "cloud-shell ssh --authorize-session --command=echo jini-ok") echo "jini-ok" ;;
  *) echo "mock: unknown $*" >&2; exit 1 ;;
esac
MOCK
chmod +x "$TMP/bin/gcloud"
export PATH="$TMP/bin:/usr/bin:/bin"

# 2) login nahi -> RED NO_LOGIN
out="$(MOCK_STATE=nologin bash "$TOOL" status --json || true)"
expect "bina login red" '"dot":"red","state":"NO_LOGIN"' "$out"

# 3) token mara -> RED TOKEN_DEAD, aur token kahin print nahi
out="$(MOCK_STATE=dead bash "$TOOL" status --json || true)"
expect "mara token red" '"dot":"red","state":"TOKEN_DEAD"' "$out"
case "$out" in *ya29*) echo "FAIL: token leak ho gaya"; fail=1 ;; *) echo "PASS: token leak nahi" ;; esac

# 4) sab theek -> GREEN CONNECTED, token phir bhi print nahi
out="$(MOCK_STATE=ok bash "$TOOL" status --json)"
expect "verify par green" '"dot":"green","state":"CONNECTED"' "$out"
case "$out" in *ya29*) echo "FAIL: token leak (green)"; fail=1 ;; *) echo "PASS: token leak nahi (green)" ;; esac

# 5) --deep session test -> session ok
out="$(MOCK_STATE=ok bash "$TOOL" status --json --deep)"
expect "deep session ok" '"session":"ok"' "$out"

# 6) quota: 2 ghante purana band session + khula session
mkdir -p "$JINI_HOME/cloud"
now="$(date +%s)"
printf '%s\t%s\ttest\n' "$((now-7200))" "$((now-3600))" > "$JINI_HOME/cloud/quota.tsv"
bash "$TOOL" quota-start test >/dev/null
out="$(bash "$TOOL" quota)"
expect "quota hisaab 1.0 ghanta" "1.0 ghante use" "$out"
bash "$TOOL" quota-stop >/dev/null
out="$(bash "$TOOL" quota)"
expect "quota-stop ke baad bhi hisaab" "ghante bache" "$out"

# 7) install idempotent: gcloud hai to dobara install nahi
out="$(bash "$TOOL" install)"
expect "install idempotent" "pehle se hai" "$out"

[ "$fail" = 0 ] && echo "SAB PASS" || echo "KUCH FAIL"
exit "$fail"
