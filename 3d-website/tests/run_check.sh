#!/usr/bin/env bash
# Start the three test servers on fresh data folders, run the every-button check, then stop the servers this script started.
#   bash 3d-website/tests/run_check.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
D1="$(mktemp -d)"; D2="$(mktemp -d)"; D3="$(mktemp -d)"; D4="$(mktemp -d)"; D5="$(mktemp -d)"  # fresh databases every run
cd "$HERE"
LOANPILOT_DATA_DIR="$D1" LOANPILOT_PROVIDER=demo python3 -m uvicorn devserver:app --app-dir "$HERE" --host 127.0.0.1 --port 8910 --log-level warning & P1=$!
LOANPILOT_DATA_DIR="$D2" LOANPILOT_PROVIDER=demo python3 -m uvicorn devserver_fix:app --app-dir "$HERE" --host 127.0.0.1 --port 8911 --log-level warning & P2=$!
LOANPILOT_DATA_DIR="$D3" LOANPILOT_PROVIDER=demo LP_CAP=0.00003 LP_DELAY=0.5 python3 -m uvicorn devserver_fix:app --app-dir "$HERE" --host 127.0.0.1 --port 8912 --log-level warning & P3=$!
LOANPILOT_DATA_DIR="$D4" LOANPILOT_PROVIDER=demo LP_DELAY=0.6 python3 -m uvicorn devserver_fix:app --app-dir "$HERE" --host 127.0.0.1 --port 8913 --log-level warning & P4=$!
LOANPILOT_DATA_DIR="$D5" LOANPILOT_PROVIDER=demo LP_LEFT=2 python3 -m uvicorn devserver_limit:app --app-dir "$HERE" --host 127.0.0.1 --port 8914 --log-level warning & P5=$!
for port in 8910 8911 8912 8913 8914; do for i in $(seq 1 60); do curl -s -o /dev/null "http://127.0.0.1:$port/api/health" && break; sleep 0.5; done; done
node "$HERE/check_site.js" http://127.0.0.1:8910/ http://127.0.0.1:8911/ http://127.0.0.1:8912/ http://127.0.0.1:8913/ http://127.0.0.1:8914/
CODE=$?
kill $P1 $P2 $P3 $P4 $P5 2>/dev/null
exit $CODE
