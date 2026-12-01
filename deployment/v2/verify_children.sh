#!/usr/bin/env bash
# Step B2: verify the two token contracts that the PnRDAOv2 constructor creates.
# Sourcify needs no key. For a BaseScan badge as well, set ETHERSCAN_API_KEY
# (free account at etherscan.io; its V2 key also covers Base).
source "$(dirname "$0")/common.sh"
cd "$HERE/../../scalability"
AUTH=$(cast call "$DAO" "authNFT()(address)" --rpc-url "$RPC_URL")
DEAL=$(cast call "$DAO" "dealNFT()(address)" --rpc-url "$RPC_URL")
ARGS=$(cast abi-encode "constructor(address)" "$DAO")
echo "AuthenticationNFT $AUTH"; echo "DealRecordNFT     $DEAL"
for pair in "$AUTH:AuthenticationNFT" "$DEAL:DealRecordNFT"; do
  forge verify-contract "${pair%%:*}" "src/PnRDAOv2.sol:${pair##*:}" --chain 8453 --verifier sourcify --constructor-args "$ARGS"
done
if [ -n "${ETHERSCAN_API_KEY:-}" ]; then
  forge verify-contract "$DAO" src/PnRDAOv2.sol:PnRDAOv2 --chain 8453 --verifier etherscan --etherscan-api-key "$ETHERSCAN_API_KEY" --watch
  for pair in "$AUTH:AuthenticationNFT" "$DEAL:DealRecordNFT"; do
    forge verify-contract "${pair%%:*}" "src/PnRDAOv2.sol:${pair##*:}" --chain 8453 --verifier etherscan --etherscan-api-key "$ETHERSCAN_API_KEY" --constructor-args "$ARGS" --watch
  done
fi
