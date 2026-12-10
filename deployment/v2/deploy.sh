#!/usr/bin/env bash
# Step B: deploy PnRDAOv2 from account A, verify its source on Sourcify, write
# the address into DAO= of the env file, and record the deployment in
# deployment.json (public information only: addresses, hash, settings).
source "$(dirname "$0")/common.sh"
[ -z "${DAO:-}" ] || { echo "DAO is already set to $DAO in $ENV_FILE; refusing to deploy a second time"; exit 1; }
RECORD="${DEPLOY_RECORD:-$HERE/deployment.json}"
cd "$HERE/../../scalability"
cmp -s src/PnRDAOv2.sol ../contracts/PnRDAOv2.sol || { echo "scalability/src/PnRDAOv2.sol differs from contracts/"; exit 1; }
EXTRA=(); [ "${VERIFY:-1}" = "1" ] && EXTRA=(--verify --verifier sourcify)
OUT=$(forge create src/PnRDAOv2.sol:PnRDAOv2 --rpc-url "$RPC_URL" --private-key "$PK_A" --broadcast "${EXTRA[@]}" 2>&1) || { echo "$OUT"; exit 1; }
echo "$OUT"
ADDR=$(echo "$OUT" | grep -o 'Deployed to: 0x[0-9a-fA-F]\{40\}' | awk '{print $3}')
TX=$(echo "$OUT" | grep -o 'Transaction hash: 0x[0-9a-fA-F]\{64\}' | awk '{print $3}')
[ -n "$ADDR" ] || { echo "could not read the deployed address"; exit 1; }
sed -i "s/^DAO=.*/DAO=$ADDR/" "$ENV_FILE"
RC=$(cast receipt "$TX" --rpc-url "$RPC_URL" --json)
AUTH=$(cast call "$ADDR" "authNFT()(address)" --rpc-url "$RPC_URL")
DEAL=$(cast call "$ADDR" "dealNFT()(address)" --rpc-url "$RPC_URL")
python3 - "$RECORD" "$ADDR" "$TX" "$AUTH" "$DEAL" "$A" "$(cast chain-id --rpc-url "$RPC_URL")" "$RC" <<'PY'
import json, sys, datetime
rec, addr, tx, auth, deal, deployer, chain, rc = sys.argv[1:9]
rc = json.loads(rc)
json.dump({
    "contract": "PnRDAOv2", "chain_id": int(chain), "address": addr,
    "authentication_nft": auth, "deal_record_nft": deal, "deployer": deployer,
    "tx_hash": tx, "block": int(rc["blockNumber"], 16), "gas_used": int(rc["gasUsed"], 16),
    "deployed_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    "compiler": "solc 0.8.19+commit.7dd6d404, optimizer on (200 runs), EVM version paris",
    "openzeppelin": "4.9.6", "source": "contracts/PnRDAOv2.sol",
}, open(rec, "w"), indent=2)
PY
echo
echo "Deployed PnRDAOv2 at $ADDR (written to DAO= in $ENV_FILE and to $RECORD)"
echo "Next: ./verify_children.sh, then ./make_commitments.sh"
