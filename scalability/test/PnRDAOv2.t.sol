// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";

interface Vm3 {
    function prank(address) external;
    function warp(uint256) external;
    function deal(address, uint256) external;
    function cool(address) external;
    function expectRevert(bytes calldata) external;
    function writeFile(string calldata, string calldata) external;
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

/// Tests that PnRDAOv2 corrects defects D1-D8 of version 1, and measures the
/// gas of every v2 operation the way test_GovernorBaseline measures v1 and the
/// OpenZeppelin governor: cold storage, intrinsic and calldata cost included.
/// Run with: forge test --match-contract PnRDAOv2Test
contract PnRDAOv2Test {
    Vm3 constant vm = Vm3(address(uint160(uint256(keccak256("hevm cheat code")))));
    string constant OUT = "out/v2_gas.csv";
    uint256 constant N = 10;
    bytes32[] private noProof;

    PnRDAOv2 dao;
    address auth;
    address dnft;

    // --------------------------------------------------------------- helpers
    function addr(uint256 i) internal pure returns (address) {
        return address(uint160(0x30000 + i));
    }

    function digest(uint256 i) internal pure returns (bytes32) {
        return keccak256(abi.encodePacked("synthetic test identity ", i, " | salt"));
    }

    function nonce(uint256 i) internal pure returns (bytes32) {
        return keccak256(abi.encodePacked("nonce", i));
    }

    // Computed locally (no external call, so it cannot consume a pending prank);
    // test_D6 checks that the contract uses the same domain tag.
    bytes32 constant DOMAIN = keccak256("PnR-DAO identity commitment v1");

    function commitment(uint256 i) internal view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN, block.chainid, address(dao), digest(i), nonce(i)));
    }

    function cool() internal {
        vm.cool(address(dao));
        vm.cool(auth);
        vm.cool(dnft);
    }

    function calldataGas(bytes memory data) internal pure returns (uint256 g) {
        for (uint256 i = 0; i < data.length; i++) g += data[i] == 0 ? 4 : 16;
    }

    function record(string memory op, string memory state, uint256 execGas, bytes memory data) internal {
        vm.writeLine(OUT, string(abi.encodePacked(op, ",", state, ",", vm.toString(execGas + 21000 + calldataGas(data)), ",",
            vm.toString(execGas), ",", vm.toString(data.length))));
    }

    function freshDAO(uint256 n) internal {
        dao = new PnRDAOv2();
        auth = address(dao.authNFT());
        dnft = address(dao.dealNFT());
        for (uint256 i = 0; i < n; i++) {
            dao.attest(addr(i), commitment(i));
            vm.prank(addr(i));
            dao.joinDAO(commitment(i));
            vm.deal(addr(i), 100 ether);
        }
    }

    function passProposal(uint256 pid, uint256 yes) internal {
        for (uint256 i = 0; i < yes; i++) {
            vm.prank(addr(i));
            dao.vote(pid, true, noProof);
        }
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(pid);
    }

    function check(bool ok, string memory what) internal pure {
        require(ok, what);
    }

    // ------------------------------------------------------------ the fixes

    function test_D1_RemovedMemberCannotRejoin() public {
        freshDAO(N);
        vm.prank(addr(0));
        dao.createProposal(addr(9), "remove", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.REMOVAL, bytes32(0));
        passProposal(1, 6);
        check(dao.wasRemoved(addr(9)), "not removed");
        check(dao.attestedCommitment(addr(9)) == bytes32(0), "attestation kept");
        vm.expectRevert(bytes("Address was removed"));
        dao.attest(addr(9), commitment(9));
        vm.prank(addr(9));
        vm.expectRevert(bytes("Address was removed"));
        dao.joinDAO(commitment(9));
    }

    function test_D1_JoinNeedsTheAttestedCommitment() public {
        freshDAO(1);
        dao.attest(addr(1), commitment(1));
        vm.prank(addr(1));
        vm.expectRevert(bytes("Commitment not attested"));
        dao.joinDAO(commitment(2));
    }

    function test_D2_NoSelfDeal() public {
        freshDAO(N);
        vm.prank(addr(0));
        vm.expectRevert(bytes("Cannot deal with self"));
        dao.createDeal{value: 1 ether}(addr(0), "self", block.timestamp + 1 days, 1, bytes32(0));
    }

    function test_D3_PaymentNeedsBuyerOrChallengePeriod() public {
        freshDAO(N);
        vm.prank(addr(0));
        dao.createDeal{value: 1 ether}(addr(1), "service", block.timestamp + 10 days, 1, bytes32(0));
        vm.prank(addr(1));
        vm.expectRevert(bytes("Not delivered"));
        dao.claimPayment(1);
        vm.prank(addr(1));
        dao.markDelivered(1);
        vm.prank(addr(1));
        vm.expectRevert(bytes("Challenge period not over"));
        dao.claimPayment(1);
        uint256 before = addr(1).balance;
        vm.prank(addr(0));
        dao.confirmDeal(1);
        check(addr(1).balance == before + 1 ether, "seller not paid");
        (uint256 repSeller,,,) = dao.getMemberInfo(addr(1));
        check(repSeller == 105, "seller reputation");

        // A silent buyer: the seller is paid after the challenge period.
        vm.prank(addr(2));
        dao.createDeal{value: 1 ether}(addr(3), "service", block.timestamp + 10 days, 1, bytes32(0));
        vm.prank(addr(3));
        dao.markDelivered(2);
        vm.warp(block.timestamp + dao.DISPUTE_PERIOD() + 1);
        vm.prank(addr(3));
        dao.claimPayment(2);
    }

    function test_D4_DisputeResolvedByVoteAndExpiryRefund() public {
        freshDAO(N);
        vm.prank(addr(0));
        dao.createDeal{value: 1 ether}(addr(1), "service", block.timestamp + 10 days, 2, bytes32(0));
        vm.prank(addr(0));
        dao.initiateDealDispute(1, "not delivered");
        vm.prank(addr(2));
        dao.proposeDisputeResolution(1, true, "refund the buyer");
        uint256 before = addr(0).balance;
        passProposal(1, 6);
        check(addr(0).balance == before + 1 ether, "buyer not refunded");
        (,,, PnRDAOv2.DealStatus st,,) = dao.getDealInfo(1);
        check(st == PnRDAOv2.DealStatus.RESOLVED, "not resolved");
        (uint256 repBuyer,,,) = dao.getMemberInfo(addr(0));
        check(repBuyer == 100, "buyer's dispute points not restored");

        // An undelivered deal is refunded after its deadline.
        vm.prank(addr(4));
        dao.createDeal{value: 1 ether}(addr(5), "service", block.timestamp + 1 hours, 1, bytes32(0));
        vm.warp(block.timestamp + 2 hours);
        before = addr(4).balance;
        vm.prank(addr(4));
        dao.refundExpired(2);
        check(addr(4).balance == before + 1 ether, "no expiry refund");
    }

    function test_D5_CannotPreExecute() public {
        freshDAO(N);
        vm.expectRevert(bytes("Proposal does not exist"));
        dao.executeProposal(1);
    }

    function test_D6_DisclosureNeedsVoteAndValidOpening() public {
        freshDAO(N);
        check(dao.COMMITMENT_DOMAIN() == DOMAIN, "domain tag");
        vm.prank(addr(0));
        vm.expectRevert(bytes("Disclosure only with removal"));
        dao.createProposal(addr(9), "x", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));

        vm.expectRevert(bytes("Disclosure not authorised"));
        dao.submitOpening(addr(9), digest(9), nonce(9));

        vm.prank(addr(0));
        dao.createProposal(addr(9), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
        passProposal(1, 6);
        check(dao.disclosureAuthorisedAt(addr(9)) != 0, "not authorised");

        vm.expectRevert(bytes("Opening does not match commitment"));
        dao.submitOpening(addr(9), digest(9), nonce(8));
        dao.submitOpening(addr(9), digest(9), nonce(9));
        check(dao.identityOpened(addr(9)), "not opened");
        vm.expectRevert(bytes("Already opened"));
        dao.submitOpening(addr(9), digest(9), nonce(9));
    }

    function test_D6_OverdueOpeningIsRecorded() public {
        freshDAO(N);
        vm.prank(addr(0));
        dao.createProposal(addr(8), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
        passProposal(1, 6);
        vm.expectRevert(bytes("Opening period not over"));
        dao.reportOpeningOverdue(addr(8));
        vm.warp(block.timestamp + dao.OPENING_PERIOD() + 1);
        dao.reportOpeningOverdue(addr(8));
        check(dao.openingOverdueReported(addr(8)), "not reported");
    }

    function test_D7_RemovalCostDoesNotGrow() public {
        uint256[2] memory sizes = [uint256(10), 300];
        uint256[2] memory gasUsed;
        for (uint256 k = 0; k < 2; k++) {
            freshDAO(sizes[k]);
            vm.prank(addr(1));
            dao.createProposal(addr(0), "remove", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.REMOVAL, bytes32(0));
            for (uint256 i = 1; i <= sizes[k] / 2; i++) {
                vm.prank(addr(i));
                dao.vote(1, true, noProof);
            }
            vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
            cool();
            uint256 g = gasleft();
            dao.executeProposal(1);
            gasUsed[k] = g - gasleft();
        }
        check(gasUsed[0] == gasUsed[1], "removal gas grows with membership");
    }

    function test_D8_MemberCannotBurnOwnToken() public {
        freshDAO(N);
        vm.prank(addr(0));
        (bool ok, ) = auth.call(abi.encodeWithSignature("burn(uint256)", 1));
        check(!ok, "member could burn its token");
    }

    // ------------------------------------------------------------ gas table
    function test_V2Gas() public {
        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "operation,state,tx_gas,execution_gas,calldata_bytes");
        dao = new PnRDAOv2();
        auth = address(dao.authNFT());
        dnft = address(dao.dealNFT());
        bytes memory data;
        uint256 g;

        for (uint256 i = 0; i < N; i++) {
            data = abi.encodeCall(PnRDAOv2.attest, (addr(i), commitment(i)));
            cool(); g = gasleft();
            dao.attest(addr(i), commitment(i));
            if (i == N - 1) record("attest (verify identity)", "member 10", g - gasleft(), data);
            data = abi.encodeCall(PnRDAOv2.joinDAO, (commitment(i)));
            vm.prank(addr(i));
            cool(); g = gasleft();
            dao.joinDAO(commitment(i));
            if (i == 0) record("join", "first member", g - gasleft(), data);
            if (i == N - 1) record("join", "member 10", g - gasleft(), data);
            vm.deal(addr(i), 100 ether);
        }

        // Proposals: a removal with disclosure against member 9, and a penalty.
        data = abi.encodeCall(PnRDAOv2.createProposal, (addr(9), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0)));
        vm.prank(addr(0));
        cool(); g = gasleft();
        dao.createProposal(addr(9), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
        record("propose", "removal with disclosure", g - gasleft(), data);
        for (uint256 i = 0; i < 6; i++) {
            data = abi.encodeCall(PnRDAOv2.vote, (1, true, noProof));
            vm.prank(addr(i));
            cool(); g = gasleft();
            dao.vote(1, true, noProof);
            if (i == 0) record("vote", "first vote for", g - gasleft(), data);
            if (i == 1) record("vote", "later vote for", g - gasleft(), data);
        }

        // Deals: one confirmed, one claimed after silence, one disputed, one expired.
        data = abi.encodeCall(PnRDAOv2.createDeal, (addr(1), "service", block.timestamp + 10 days, 1, bytes32(0)));
        vm.prank(addr(0));
        cool(); g = gasleft();
        dao.createDeal{value: 1 ether}(addr(1), "service", block.timestamp + 10 days, 1, bytes32(0));
        record("create deal", "first deal", g - gasleft(), data);
        vm.prank(addr(2));
        dao.createDeal{value: 1 ether}(addr(3), "service", block.timestamp + 10 days, 1, bytes32(0));
        vm.prank(addr(4));
        dao.createDeal{value: 1 ether}(addr(5), "service", block.timestamp + 10 days, 2, bytes32(0));
        vm.prank(addr(6));
        dao.createDeal{value: 1 ether}(addr(7), "service", block.timestamp + 1 hours, 1, bytes32(0));

        data = abi.encodeCall(PnRDAOv2.markDelivered, (1));
        vm.prank(addr(1));
        cool(); g = gasleft();
        dao.markDelivered(1);
        record("mark delivered", "", g - gasleft(), data);
        data = abi.encodeCall(PnRDAOv2.confirmDeal, (1));
        vm.prank(addr(0));
        cool(); g = gasleft();
        dao.confirmDeal(1);
        record("confirm deal (buyer)", "", g - gasleft(), data);

        vm.prank(addr(3));
        dao.markDelivered(2);

        data = abi.encodeCall(PnRDAOv2.initiateDealDispute, (3, "late delivery"));
        vm.prank(addr(4));
        cool(); g = gasleft();
        dao.initiateDealDispute(3, "late delivery");
        record("initiate dispute", "", g - gasleft(), data);
        data = abi.encodeCall(PnRDAOv2.proposeDisputeResolution, (3, true, "refund the buyer"));
        vm.prank(addr(2));
        cool(); g = gasleft();
        dao.proposeDisputeResolution(3, true, "refund the buyer");
        record("propose dispute resolution", "", g - gasleft(), data);
        for (uint256 i = 0; i < 6; i++) {
            vm.prank(addr(i));
            dao.vote(2, true, noProof);
        }

        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);

        data = abi.encodeCall(PnRDAOv2.claimPayment, (2));
        vm.prank(addr(3));
        cool(); g = gasleft();
        dao.claimPayment(2);
        record("claim payment (seller, buyer silent)", "", g - gasleft(), data);

        data = abi.encodeCall(PnRDAOv2.refundExpired, (4));
        vm.prank(addr(6));
        cool(); g = gasleft();
        dao.refundExpired(4);
        record("refund expired deal", "", g - gasleft(), data);

        data = abi.encodeCall(PnRDAOv2.executeProposal, (1));
        cool(); g = gasleft();
        dao.executeProposal(1);
        record("execute", "removal with disclosure", g - gasleft(), data);

        data = abi.encodeCall(PnRDAOv2.executeProposal, (2));
        cool(); g = gasleft();
        dao.executeProposal(2);
        record("execute", "dispute resolution (refund)", g - gasleft(), data);

        data = abi.encodeCall(PnRDAOv2.submitOpening, (addr(9), digest(9), nonce(9)));
        cool(); g = gasleft();
        dao.submitOpening(addr(9), digest(9), nonce(9));
        record("submit opening", "", g - gasleft(), data);
    }
}
