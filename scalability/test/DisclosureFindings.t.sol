// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";

interface VmF {
    function prank(address) external;
    function warp(uint256) external;
    function deal(address, uint256) external;
    function expectRevert(bytes calldata) external;
    function assume(bool) external;
}

/// Scenario and property tests of the disclosure life cycle and the voting
/// rule of the deployed contract. Each test states one behaviour that any
/// description of the contract must respect.
contract DisclosureFindingsTest {
    VmF constant vm = VmF(address(uint160(uint256(keccak256("hevm cheat code")))));
    bytes32 constant DOMAIN = keccak256("PnR-DAO identity commitment v1");
    bytes32[] private noProof;
    PnRDAOv2 dao;

    function addr(uint256 i) internal pure returns (address) { return address(uint160(0x40000 + i)); }
    function digest(uint256 i) internal pure returns (bytes32) {
        // h_i = keccak256(record || salt), with a synthetic record and a fixed test salt
        return keccak256(abi.encodePacked("SYNTHETIC RECORD ", i, bytes32(uint256(keccak256(abi.encode("salt", i))))));
    }
    function nonce(uint256 i) internal pure returns (bytes32) { return keccak256(abi.encode("nonce", i)); }
    function com(PnRDAOv2 d, bytes32 h, bytes32 r) internal view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN, block.chainid, address(d), h, r));
    }
    function commitment(uint256 i) internal view returns (bytes32) { return com(dao, digest(i), nonce(i)); }

    function admit(uint256 i) internal {
        dao.attest(addr(i), commitment(i));
        vm.prank(addr(i));
        dao.joinDAO(commitment(i));
    }

    function fresh(uint256 n) internal {
        dao = new PnRDAOv2();
        for (uint256 i = 0; i < n; i++) admit(i);
    }

    function voteAs(uint256 i, uint256 pid, bool s) internal {
        vm.prank(addr(i));
        dao.vote(pid, s, noProof);
    }

    function proposeRevealAs(uint256 by, uint256 target) internal {
        vm.prank(addr(by));
        dao.createProposal(addr(target), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER,
            PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
    }

    function proposeRemoveAs(uint256 by, uint256 target) internal {
        vm.prank(addr(by));
        dao.createProposal(addr(target), "remove", PnRDAOv2.ProposalType.REMOVE_MEMBER,
            PnRDAOv2.PunishmentSeverity.REMOVAL, bytes32(0));
    }

    // F1. A group smaller than the quorum can still decide a vote when fewer
    // members vote against it: 4 colluders in a 10-member DAO (quorum 5) pass a
    // removal with disclosure when only one vote, the target's, is cast against.
    function test_F1_MinorityPassesWhenAnHonestNoCompletesTheQuorum() public {
        fresh(10);
        proposeRevealAs(0, 9);
        for (uint256 i = 0; i < 4; i++) voteAs(i, 1, true);   // colluders 0..3
        voteAs(9, 1, false);                                  // the target votes against
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        require(dao.wasRemoved(addr(9)) && dao.disclosureAuthorisedAt(addr(9)) != 0, "expected pass");
    }

    function test_F1_control_SameMinorityFailsIfNobodyElseVotes() public {
        fresh(10);
        proposeRevealAs(0, 9);
        for (uint256 i = 0; i < 4; i++) voteAs(i, 1, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        require(!dao.wasRemoved(addr(9)), "expected fail");
    }

    // F2. A plain removal executed first pre-empts a passed disclosure
    // proposal: the second execution reports passed = true but authorises
    // nothing, and no later disclosure proposal can target the address.
    function test_F2_PlainRemovalPreemptsDisclosure() public {
        fresh(10);
        proposeRevealAs(0, 9);    // id 1
        proposeRemoveAs(1, 9);    // id 2
        for (uint256 i = 0; i < 6; i++) { voteAs(i, 1, true); voteAs(i, 2, true); }
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(2);
        dao.executeProposal(1);
        require(dao.wasRemoved(addr(9)), "not removed");
        require(dao.disclosureAuthorisedAt(addr(9)) == 0, "disclosure was authorised");
        vm.prank(addr(0));
        vm.expectRevert(bytes("Target is not active member"));
        dao.createProposal(addr(9), "disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER,
            PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
    }

    // F3. An opening is still accepted after the overdue report.
    function test_F3_LateOpeningAcceptedAfterOverdueReport() public {
        fresh(10);
        proposeRevealAs(0, 9);
        for (uint256 i = 0; i < 6; i++) voteAs(i, 1, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        vm.warp(block.timestamp + dao.OPENING_PERIOD() + 1);
        dao.reportOpeningOverdue(addr(9));
        dao.submitOpening(addr(9), digest(9), nonce(9));
        require(dao.openingOverdueReported(addr(9)) && dao.identityOpened(addr(9)), "late opening refused");
    }

    // F4. The contract does not require commitments to be distinct: the same
    // commitment can be attested for, and joined by, two addresses.
    function test_F4_SameCommitmentTwoAddresses() public {
        fresh(2);
        bytes32 c = commitment(0);
        dao.attest(addr(5), c);
        vm.prank(addr(5));
        dao.joinDAO(c);
        (, bytes32 c5,, bool a5,,,) = dao.members(addr(5));
        require(a5 && c5 == c, "second address did not join");
    }

    // F5. There is no snapshot of the electorate: an address admitted after a
    // proposal was created can vote on it. A verifier that admits accounts it
    // controls during the voting period can therefore swing the vote.
    function test_F5_LateAdmissionSwingsAnOpenVote() public {
        fresh(4);
        proposeRevealAs(0, 3);
        voteAs(0, 1, true);
        voteAs(1, 1, false);
        voteAs(2, 1, false);
        admit(10);                // verifier (this contract) admits two new accounts
        admit(11);
        voteAs(10, 1, true);
        voteAs(11, 1, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        require(dao.disclosureAuthorisedAt(addr(3)) != 0, "late voters did not count");
    }

    // F6. The votes of a member removed after voting still count: here the
    // removed member's vote decides the outcome.
    function test_F6_VoteOfLaterRemovedMemberStillCounts() public {
        fresh(10);                        // quorum 5
        proposeRevealAs(0, 9);            // id 1
        proposeRemoveAs(0, 8);            // id 2
        for (uint256 i = 0; i < 3; i++) voteAs(i, 1, true);
        voteAs(8, 1, true);               // 4 yes, including member 8
        for (uint256 i = 5; i < 8; i++) voteAs(i, 1, false);   // 3 no
        for (uint256 i = 0; i < 5; i++) voteAs(i, 2, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(2);           // member 8 removed
        dao.executeProposal(1);           // 4 yes (one from a removed member) > 3 no
        require(dao.disclosureAuthorisedAt(addr(9)) != 0, "did not pass");
    }

    // F6b. Cleaner form: 4 yes votes, quorum 5 at the deadline; after two
    // removals the quorum is 4 and the same 4 votes pass the proposal.
    function test_F6b_ShortOfQuorumAtDeadlinePassesLater() public {
        fresh(10);
        proposeRevealAs(0, 9);            // id 1
        proposeRemoveAs(0, 8);            // id 2
        proposeRemoveAs(0, 7);            // id 3
        for (uint256 i = 0; i < 4; i++) voteAs(i, 1, true);
        for (uint256 i = 0; i < 5; i++) { voteAs(i, 2, true); voteAs(i, 3, true); }
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(2);
        dao.executeProposal(3);
        dao.executeProposal(1);           // 4 >= floor(8/2): passes
        require(dao.disclosureAuthorisedAt(addr(9)) != 0, "did not pass");
    }

    // F7. Domain separation: the opening of a commitment computed for another
    // DAO address is rejected here, even after an authorised disclosure.
    function test_F7_CommitmentForAnotherDAOCannotBeOpenedHere() public {
        PnRDAOv2 other = new PnRDAOv2();
        fresh(10);
        bytes32 foreign = com(other, digest(20), nonce(20));
        dao.attest(addr(20), foreign);
        vm.prank(addr(20));
        dao.joinDAO(foreign);
        proposeRevealAs(0, 20);
        for (uint256 i = 0; i < 6; i++) voteAs(i, 1, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        vm.expectRevert(bytes("Opening does not match commitment"));
        dao.submitOpening(addr(20), digest(20), nonce(20));
    }

    // F8. Severity and type are independent: REMOVE_MEMBER with severity
    // WARNING removes the member; REPUTATION_PENALTY with severity REMOVAL
    // changes nothing.
    function test_F8_TypeDecidesTheEffect() public {
        fresh(10);
        vm.prank(addr(0));
        dao.createProposal(addr(9), "x", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0));
        vm.prank(addr(0));
        dao.createProposal(addr(8), "y", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.REMOVAL, bytes32(0));
        for (uint256 i = 0; i < 6; i++) { voteAs(i, 1, true); voteAs(i, 2, true); }
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        dao.executeProposal(2);
        (uint256 rep8, bool active8,,) = dao.getMemberInfo(addr(8));
        require(dao.wasRemoved(addr(9)) && active8 && rep8 == 100, "unexpected");
    }

    // P1. Fuzz: after authorisation, any (h, r) other than the committed pair
    // is rejected (a counterexample would be a Keccak-256 collision).
    function testFuzz_P1_OnlyTheCommittedOpeningIsAccepted(bytes32 h, bytes32 r) public {
        vm.assume(h != digest(9) || r != nonce(9));
        fresh(10);
        proposeRevealAs(0, 9);
        for (uint256 i = 0; i < 6; i++) voteAs(i, 1, true);
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        dao.executeProposal(1);
        vm.expectRevert(bytes("Opening does not match commitment"));
        dao.submitOpening(addr(9), h, r);
    }

    // P2. Fuzz: no (h, r) is accepted for a member whose disclosure was not
    // authorised, including the correct one.
    function testFuzz_P2_NoOpeningWithoutAuthorisation(bytes32 h, bytes32 r, bool correct) public {
        fresh(10);
        if (correct) { h = digest(9); r = nonce(9); }
        vm.expectRevert(bytes("Disclosure not authorised"));
        dao.submitOpening(addr(9), h, r);
    }
}
