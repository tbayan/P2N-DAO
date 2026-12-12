#!/usr/bin/env bash
# Deploys the standard OpenZeppelin governor of scalability/src/GovernorBaseline.sol
# on Base Mainnet and runs one full lifecycle with the same four accounts as the
# DAO contract: mint and self-delegate four membership tokens, one proposal,
# four votes (three for, one against), one execution. 16 transactions, about
# ten minutes, of which five are the voting period.
#
#   cd deployment/governor && ./run.sh
#
# If it stops half way, run it again with START_STEP=n, where n is the step that
# failed; the deployment is not repeated.
#
# Uses the keys and the RPC address in ../v2/.env.local (git-ignored).
# Writes deployment.json and transactions.csv (public information only).
GOV_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LOG="${LOG:-$GOV_DIR/transactions.csv}"
RECORD="${DEPLOY_RECORD:-$GOV_DIR/deployment.json}"
VOTING_BLOCKS="${VOTING_BLOCKS:-1500}"        # 5 minutes at five blocks per second
# shellcheck disable=SC1091
source "$GOV_DIR/../v2/common.sh"

state() { cast call "$GOV" "state(uint256)(uint8)" "$PID" --rpc-url "$RPC_URL"; }

if [ ! -f "$RECORD" ]; then
  cd "$GOV_DIR/../../scalability"
  EXTRA=(); [ "${VERIFY:-1}" = "1" ] && EXTRA=(--verify --verifier sourcify)
  deploy() {   # deploy NAME [constructor arguments] -> sets ADDR and TX
    local name=$1; shift
    local args=(); [ $# -gt 0 ] && args=(--constructor-args "$@")
    local out
    out=$(forge create "src/GovernorBaseline.sol:$name" --rpc-url "$RPC_URL" --private-key "$PK_A" --broadcast "${EXTRA[@]}" "${args[@]}" 2>&1) || true
    ADDR=$(echo "$out" | grep -o 'Deployed to: 0x[0-9a-fA-F]\{40\}' | awk '{print $3}' || true)
    TX=$(echo "$out" | grep -o 'Transaction hash: 0x[0-9a-fA-F]\{64\}' | awk '{print $3}' || true)
    [ -n "$ADDR" ] && [ -n "$TX" ] || { echo "$out"; echo "deployment of $name failed"; exit 1; }
    echo "$out" | grep -qi "successfully verified" || [ "${VERIFY:-1}" != "1" ] || echo "  note: $name is deployed but not yet verified; this can be repeated later"
    echo "  $name at $ADDR"
  }
  echo "Deployment (account A)"
  deploy MemberVotesNFT; TOKEN=$ADDR; TX_TOKEN=$TX
  deploy GovernorBaseline "$TOKEN" "$VOTING_BLOCKS"; GOV=$ADDR; TX_GOV=$TX
  python3 - "$RECORD" "$TOKEN" "$TX_TOKEN" "$GOV" "$TX_GOV" "$A" "$(cast chain-id --rpc-url "$RPC_URL")" "$VOTING_BLOCKS" <<'PY'
import json, sys, datetime
rec, token, tx_token, gov, tx_gov, deployer, chain, blocks = sys.argv[1:9]
json.dump({"chain_id": int(chain), "governor": gov, "governor_tx": tx_gov, "token": token, "token_tx": tx_token,
           "deployer": deployer, "voting_period_blocks": int(blocks), "quorum_percent": 50,
           "recorded_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
           "compiler": "solc 0.8.19, optimizer on (200 runs), EVM version paris", "openzeppelin": "4.9.6",
           "source": "scalability/src/GovernorBaseline.sol"}, open(rec, "w"), indent=2)
PY
else
  echo "Using the deployment recorded in $RECORD"
fi
TOKEN=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['token'])" "$RECORD")
GOV=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['governor'])" "$RECORD")

NOOP=$(cast calldata "name()")                 # the arbitrary call the proposal executes
DESC="penalty"; DESC_HASH=$(cast keccak "$DESC")
PID=$(cast call "$GOV" "hashProposal(address[],uint256[],bytes[],bytes32)(uint256)" "[$TOKEN]" "[0]" "[$NOOP]" "$DESC_HASH" --rpc-url "$RPC_URL" | awk '{print $1}')

echo "Admission (mint the token, self-delegate its vote)"
send 1 1 "mint A" "$PK_A" "$TOKEN" "safeMint(address)" "$A"
send 1 2 "delegate A" "$PK_A" "$TOKEN" "delegate(address)" "$A"
send 1 3 "mint B" "$PK_A" "$TOKEN" "safeMint(address)" "$B"
send 1 4 "delegate B" "$PK_B" "$TOKEN" "delegate(address)" "$B"
send 1 5 "mint C" "$PK_A" "$TOKEN" "safeMint(address)" "$C"
send 1 6 "delegate C" "$PK_C" "$TOKEN" "delegate(address)" "$C"
send 1 7 "mint D" "$PK_A" "$TOKEN" "safeMint(address)" "$D"
send 1 8 "delegate D" "$PK_D" "$TOKEN" "delegate(address)" "$D"
echo "Proposal and votes"
send 1 9 "propose A" "$PK_A" "$GOV" "propose(address[],uint256[],bytes[],string)" "[$TOKEN]" "[0]" "[$NOOP]" "$DESC"
if [ "$START_STEP" -le 13 ]; then until [ "$(state 2>/dev/null || true)" = "1" ]; do sleep 1; done; fi
send 1 10 "vote A for" "$PK_A" "$GOV" "castVote(uint256,uint8)" "$PID" 1
send 1 11 "vote B for" "$PK_B" "$GOV" "castVote(uint256,uint8)" "$PID" 1
send 1 12 "vote D for" "$PK_D" "$GOV" "castVote(uint256,uint8)" "$PID" 1
send 1 13 "vote C against" "$PK_C" "$GOV" "castVote(uint256,uint8)" "$PID" 0
echo "Waiting for the voting period to end (about five minutes)"
ST=""
until [ "$ST" = "3" ] || [ "$ST" = "4" ]; do sleep 5; ST=$(state 2>/dev/null || true); done   # 3 defeated, 4 succeeded
[ "$ST" = "4" ] || { echo "the proposal did not pass"; exit 1; }
send 1 14 "execute A" "$PK_A" "$GOV" "execute(address[],uint256[],bytes[],bytes32)" "[$TOKEN]" "[0]" "[$NOOP]" "$DESC_HASH"
echo "Done. All transactions are in $LOG"
