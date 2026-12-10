#!/usr/bin/env bash
# Step E, 24 hours or more after session 1: execute the proposals, open C's
# commitment, settle the remaining deals, and show that C cannot return.
source "$(dirname "$0")/common.sh"
# shellcheck disable=SC1091
source "$HERE/openings.local.env"
S=2
send $S 1 "execute P1: remove C and authorise disclosure" "$PK_A" "$DAO" "executeProposal(uint256)" 1
send $S 2 "submit opening of C (custodian A)" "$PK_A" "$DAO" "submitOpening(address,bytes32,bytes32)" "$C" "$DIGEST_C" "$NONCE_C"
send $S 3 "execute P2: penalty on D" "$PK_B" "$DAO" "executeProposal(uint256)" 2
send $S 4 "execute P3: resolve deal 3 and refund B" "$PK_B" "$DAO" "executeProposal(uint256)" 3
send $S 5 "deal 2 D claims payment (buyer silent)" "$PK_D" "$DAO" "claimPayment(uint256)" 2
send $S 6 "deal 4 D refunded after deadline" "$PK_D" "$DAO" "refundExpired(uint256)" 4
echo "Checks (eth_call, no cost)"
expect_revert "D1 removed C rejoins" "$C" "$DAO" "joinDAO(bytes32)" "$COMMIT_C"
expect_revert "D1 verifier re-attests C" "$A" "$DAO" "attest(address,bytes32)" "$C" "$COMMIT_C"
expect_revert "D6 second opening" "$A" "$DAO" "submitOpening(address,bytes32,bytes32)" "$C" "$DIGEST_C" "$NONCE_C"
echo "Recipients can check the disclosed record: keccak256(record || salt) must equal DIGEST_C"
echo "  $(cast keccak "$(cast concat-hex "$(cast from-utf8 "$RECORD_C")" "$SALT_C")")  vs  $DIGEST_C"
echo "Session 2 done. Send transactions.csv for analysis."
