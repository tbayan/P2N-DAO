#!/usr/bin/env bash
# Shared helpers for the v2 runbook. Sourced by the other scripts.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${ENV_FILE:-$HERE/.env.local}"
[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE (copy env.example)"; exit 1; }
# shellcheck disable=SC1090
source "$ENV_FILE"
A=$(cast wallet address --private-key "$PK_A"); B=$(cast wallet address --private-key "$PK_B")
C=$(cast wallet address --private-key "$PK_C"); D=$(cast wallet address --private-key "$PK_D")
LOG="${LOG:-$HERE/transactions.csv}"
[ -f "$LOG" ] || echo "session,step,label,from,tx_hash,status,gas_used" > "$LOG"
ZERO=0x0000000000000000000000000000000000000000000000000000000000000000

# send SESSION STEP LABEL PRIVATE_KEY TARGET SIGNATURE ARGS... [--value X]
# The fee is left to the node's suggestion (no fixed priority fee).
START_STEP=${START_STEP:-1}   # resume a session after a failure: START_STEP=n ./sessionX.sh
send() {
  local session=$1 step=$2 label=$3 pk=$4; shift 4
  if [ "$step" -lt "$START_STEP" ] 2>/dev/null; then printf '  %-4s %-46s skipped (before START_STEP)\n' "$step" "$label"; return; fi
  local from; from=$(cast wallet address --private-key "$pk")
  # Gas limit = node estimate + 30%. Sending with the bare estimate ran out of gas
  # in the fork rehearsal (createDeal, first deal token minted to the seller).
  # Only the gas used is charged, so the margin costs nothing.
  local est; est=$(cast estimate --from "$from" --rpc-url "$RPC_URL" "$@")
  local out; out=$(cast send --private-key "$pk" --rpc-url "$RPC_URL" --gas-limit $((est * 13 / 10)) --json "$@")
  local hash status gas
  hash=$(echo "$out" | python3 -c "import sys,json; print(json.load(sys.stdin)['transactionHash'])")
  status=$(echo "$out" | python3 -c "import sys,json; print(int(json.load(sys.stdin)['status'],16))")
  gas=$(echo "$out" | python3 -c "import sys,json; print(int(json.load(sys.stdin)['gasUsed'],16))")
  echo "$session,$step,\"${label//\"/}\",$from,$hash,$status,$gas" >> "$LOG"
  printf '  %-4s %-46s %s  gas %s\n' "$step" "$label" "$hash" "$gas"
  [ "$status" = "1" ] || { echo "transaction failed, stopping"; exit 1; }
}

# expect_revert LABEL FROM TARGET SIGNATURE ARGS...  (eth_call only, costs nothing)
expect_revert() {
  local label=$1 from=$2; shift 2
  if out=$(cast call --from "$from" --rpc-url "$RPC_URL" "$@" 2>&1); then
    echo "  UNEXPECTED SUCCESS: $label"; exit 1
  else
    echo "  reverts as intended: $label -> $(echo "$out" | grep -o 'execution reverted[^"]*' | head -1)"
  fi
}
