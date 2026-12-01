#!/usr/bin/env bash
# Step B: deploy PnRDAOv2 from account A and verify its source on Sourcify.
source "$(dirname "$0")/common.sh"
cd "$HERE/../../scalability"
cmp -s src/PnRDAOv2.sol ../contracts/PnRDAOv2.sol || { echo "scalability/src/PnRDAOv2.sol differs from contracts/"; exit 1; }
EXTRA=(); [ "${VERIFY:-1}" = "1" ] && EXTRA=(--verify --verifier sourcify)
forge create src/PnRDAOv2.sol:PnRDAOv2 --rpc-url "$RPC_URL" --private-key "$PK_A" --broadcast "${EXTRA[@]}"
echo
echo "Copy the 'Deployed to' address into DAO= in $ENV_FILE, then run make_commitments.sh"
