#!/usr/bin/env bash
# Step C: create a SYNTHETIC test identity for each account (never a real person's
# data), a salted digest of it, a random nonce, and the commitment
#   C = keccak256(abi.encode(DOMAIN, chainid, DAO, digest, nonce)),
# exactly as PnRDAOv2.submitOpening checks it. The openings are written to
# openings.local.env (git-ignored): keep them private until a disclosure vote.
source "$(dirname "$0")/common.sh"
[ -n "${DAO:-}" ] || { echo "Set DAO in $ENV_FILE first"; exit 1; }
OUT="$HERE/openings.local.env"; [ -f "$OUT" ] && { echo "$OUT exists; not overwriting"; exit 1; }
DOMAIN=$(cast keccak "PnR-DAO identity commitment v1")
CHAIN=$(cast chain-id --rpc-url "$RPC_URL")
for M in A B C D; do
  RECORD="SYNTHETIC TEST IDENTITY $M - not a real person - PnR DAO v2 demonstration"
  SALT=0x$(openssl rand -hex 32)
  DIGEST=$(cast keccak "$(cast concat-hex "$(cast from-utf8 "$RECORD")" "$SALT")")
  NONCE=0x$(openssl rand -hex 32)
  COMMIT=$(cast keccak "$(cast abi-encode 'f(bytes32,uint256,address,bytes32,bytes32)' "$DOMAIN" "$CHAIN" "$DAO" "$DIGEST" "$NONCE")")
  { echo "RECORD_$M=\"$RECORD\""; echo "SALT_$M=$SALT"; echo "DIGEST_$M=$DIGEST"; echo "NONCE_$M=$NONCE"; echo "COMMIT_$M=$COMMIT"; } >> "$OUT"
  echo "  $M commitment $COMMIT"
done
chmod 600 "$OUT"; echo "wrote $OUT"
