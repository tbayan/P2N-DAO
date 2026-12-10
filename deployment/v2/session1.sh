#!/usr/bin/env bash
# Step D, day 0: admission, deals, disputes, proposals and votes (about 30 transactions).
source "$(dirname "$0")/common.sh"
# shellcheck disable=SC1091
source "$HERE/openings.local.env"
S=1; V=0.00001ether; NOW=$(date +%s)
echo "Admission (verifier attests address + commitment; member joins with the same commitment)"
send $S 1 "attest A" "$PK_A" "$DAO" "attest(address,bytes32)" "$A" "$COMMIT_A"
send $S 2 "attest B" "$PK_A" "$DAO" "attest(address,bytes32)" "$B" "$COMMIT_B"
send $S 3 "attest C" "$PK_A" "$DAO" "attest(address,bytes32)" "$C" "$COMMIT_C"
send $S 4 "attest D" "$PK_A" "$DAO" "attest(address,bytes32)" "$D" "$COMMIT_D"
send $S 5 "join A" "$PK_A" "$DAO" "joinDAO(bytes32)" "$COMMIT_A"
send $S 6 "join B" "$PK_B" "$DAO" "joinDAO(bytes32)" "$COMMIT_B"
send $S 7 "join C" "$PK_C" "$DAO" "joinDAO(bytes32)" "$COMMIT_C"
send $S 8 "join D" "$PK_D" "$DAO" "joinDAO(bytes32)" "$COMMIT_D"
echo "Deals"
send $S 9  "deal 1 A buys from B" "$PK_A" "$DAO" "createDeal(address,string,uint256,uint256,bytes32)" "$B" "logo design" $((NOW+864000)) 1 "$ZERO" --value $V
send $S 10 "deal 1 B marks delivered" "$PK_B" "$DAO" "markDelivered(uint256)" 1
send $S 11 "deal 1 A confirms (pays B)" "$PK_A" "$DAO" "confirmDeal(uint256)" 1
send $S 12 "deal 2 C buys from D (high risk)" "$PK_C" "$DAO" "createDeal(address,string,uint256,uint256,bytes32)" "$D" "security review" $((NOW+864000)) 2 "$ZERO" --value $V
send $S 13 "deal 2 D marks delivered" "$PK_D" "$DAO" "markDelivered(uint256)" 2
send $S 14 "deal 3 B buys from C" "$PK_B" "$DAO" "createDeal(address,string,uint256,uint256,bytes32)" "$C" "translation" $((NOW+864000)) 1 "$ZERO" --value $V
send $S 15 "deal 3 B disputes" "$PK_B" "$DAO" "initiateDealDispute(uint256,string)" 3 "not delivered"
send $S 16 "deal 4 D buys from A (1 h deadline)" "$PK_D" "$DAO" "createDeal(address,string,uint256,uint256,bytes32)" "$A" "copywriting" $((NOW+3600)) 1 "$ZERO" --value $V
echo "Proposals (ids 1, 2, 3)"
send $S 17 "P1 A: remove C with disclosure" "$PK_A" "$DAO" "createProposal(address,string,uint8,uint8,bytes32)" "$C" "remove and disclose" 0 3 "$ZERO"
send $S 18 "P2 B: warning penalty on D" "$PK_B" "$DAO" "createProposal(address,string,uint8,uint8,bytes32)" "$D" "warning for late delivery" 2 0 "$ZERO"
send $S 19 "P3 A: resolve deal 3 and refund B" "$PK_A" "$DAO" "proposeDisputeResolution(uint256,bool,string)" 3 true "refund the buyer"
echo "Votes"
send $S 20 "vote P1 A yes" "$PK_A" "$DAO" "vote(uint256,bool,bytes32[])" 1 true "[]"
send $S 21 "vote P1 B yes" "$PK_B" "$DAO" "vote(uint256,bool,bytes32[])" 1 true "[]"
send $S 22 "vote P1 D yes" "$PK_D" "$DAO" "vote(uint256,bool,bytes32[])" 1 true "[]"
send $S 23 "vote P1 C no" "$PK_C" "$DAO" "vote(uint256,bool,bytes32[])" 1 false "[]"
send $S 24 "vote P2 A yes" "$PK_A" "$DAO" "vote(uint256,bool,bytes32[])" 2 true "[]"
send $S 25 "vote P2 B yes" "$PK_B" "$DAO" "vote(uint256,bool,bytes32[])" 2 true "[]"
send $S 26 "vote P2 C yes" "$PK_C" "$DAO" "vote(uint256,bool,bytes32[])" 2 true "[]"
send $S 27 "vote P2 D no" "$PK_D" "$DAO" "vote(uint256,bool,bytes32[])" 2 false "[]"
send $S 28 "vote P3 A yes" "$PK_A" "$DAO" "vote(uint256,bool,bytes32[])" 3 true "[]"
send $S 29 "vote P3 B yes" "$PK_B" "$DAO" "vote(uint256,bool,bytes32[])" 3 true "[]"
send $S 30 "vote P3 D yes" "$PK_D" "$DAO" "vote(uint256,bool,bytes32[])" 3 true "[]"
send $S 31 "batch punishment (owner): warning D" "$PK_A" "$DAO" "batchPunishMembers(address[],uint256,string)" "[$D]" 1 "spam warning"
echo "Checks that the corrected defects reject (eth_call, no cost)"
expect_revert "D2 self-deal" "$A" "$DAO" "createDeal(address,string,uint256,uint256,bytes32)" "$A" "x" $((NOW+864000)) 1 "$ZERO" --value $V
expect_revert "D5 pre-execute proposal 99" "$A" "$DAO" "executeProposal(uint256)" 99
expect_revert "D6 opening before a vote" "$A" "$DAO" "submitOpening(address,bytes32,bytes32)" "$C" "$DIGEST_C" "$NONCE_C"
expect_revert "D8 member burns own token" "$B" "$(cast call "$DAO" 'authNFT()(address)' --rpc-url "$RPC_URL")" "burn(uint256)" 2
P3_END=$(cast call "$DAO" "proposals(uint256)(uint256,address,address,string,uint256,uint256,uint256,bool,uint8,uint8,bytes32)" 3 --rpc-url "$RPC_URL" 2>/dev/null | sed -n 5p | awk '{print $1}') || true
echo "Session 1 done. The voting period is 24 hours."
[ -n "${P3_END:-}" ] && echo "Run session2.sh after $(date -u -d "@$((P3_END + 60))" '+%Y-%m-%d %H:%M:%S UTC') (last proposal deadline + 1 minute)."
