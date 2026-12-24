#!/usr/bin/env bash
# A person's own page and the demo without a login (check_own_account.js), on a fresh database. Stops the server it started.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; D="$(mktemp -d)"
LOANPILOT_DATA_DIR="$D" LOANPILOT_PROVIDER=demo python3 -m uvicorn devserver_accounts:app --app-dir "$HERE" --host 127.0.0.1 --port 8915 --log-level warning & P=$!
for i in $(seq 1 60); do curl -s -o /dev/null http://127.0.0.1:8915/api/health && break; sleep 0.5; done
# one demo case, as the hosted site has: the tour shows it to a visitor who may not start one
curl -s -o /dev/null -X POST http://127.0.0.1:8915/api/events -H 'Authorization: Bearer test-user-team' -H 'Content-Type: application/json' -d '{"event_type":"new_offer","borrower_id":"B0001","loan_id":"LN00001","detail":{"offer_id":"any"}}'
node "$HERE/check_own_account.js" http://127.0.0.1:8915/; CODE=$?
kill $P 2>/dev/null
exit $CODE
