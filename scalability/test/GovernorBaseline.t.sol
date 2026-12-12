// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";
import "../src/GovernorBaseline.sol";
import "./TxGas.sol";

/// Like-for-like gas comparison of the PnR DAO and a standard OpenZeppelin
/// governor: same compiler, optimiser and EVM target, same membership (10),
/// the same storage state for each pair of operations (a first vote on a
/// proposal against a later one), and the gas of whole transactions, as a
/// receipt would show it. Run with: forge test --match-test test_GovernorBaseline
contract GovernorBaselineTest is TxGas {
    string constant OUT = "out/governor_baseline_gas.csv";
    uint256 constant N = 10;
    address constant OWNER = address(0x1111111111111111111111111111111111119999);
    bytes32[] private none;

    function record(string memory system, string memory op, string memory state, uint256 gas) internal {
        vm.writeLine(OUT, string(abi.encodePacked(system, ",", op, ",", state, ",", vm.toString(gas))));
    }

    function test_GovernorBaseline() public {
        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "system,operation,state,tx_gas");
        vm.deal(OWNER, 1 ether);
        for (uint256 i = 0; i < N; i++) vm.deal(addr(i), 1 ether);
        measurePnR();
        measureGovernor();
    }

    function measurePnR() internal {
        vm.prank(OWNER, OWNER);
        PnRDAOv2 dao = new PnRDAOv2();
        address d = address(dao);
        for (uint256 i = 0; i < N; i++) {
            bytes32 c = keccak256(abi.encode("commitment", i));
            uint256 g = send(OWNER, d, 0, abi.encodeCall(dao.attest, (addr(i), c)));
            if (i == N - 1) record("PnR DAO", "verify identity", "member 10", g);
            g = send(addr(i), d, 0, abi.encodeCall(dao.joinDAO, (c)));
            if (i == 0) record("PnR DAO", "join", "first member", g);
            if (i == N - 1) record("PnR DAO", "join", "member 10", g);
        }
        record("PnR DAO", "propose", "first proposal", send(addr(0), d, 0, abi.encodeCall(dao.createProposal,
            (addr(N - 1), "penalty", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0)))));
        for (uint256 i = 0; i < 7; i++) {
            uint256 g = send(addr(i), d, 0, abi.encodeCall(dao.vote, (1, i < 6, none)));
            if (i == 0) record("PnR DAO", "vote", "first vote for", g);
            if (i == 1) record("PnR DAO", "vote", "later vote for", g);
            if (i == 6) record("PnR DAO", "vote", "first vote against", g);
        }
        clock += dao.VOTING_PERIOD() + 1;
        record("PnR DAO", "execute", "passed (reputation penalty)", send(addr(0), d, 0, abi.encodeCall(dao.executeProposal, (1))));
    }

    function measureGovernor() internal {
        vm.prank(OWNER, OWNER);
        MemberVotesNFT token = new MemberVotesNFT();
        vm.prank(OWNER, OWNER);
        GovernorBaseline gov = new GovernorBaseline(IVotes(address(token)), 302400);
        uint256 blk = block.number;
        for (uint256 i = 0; i < N; i++) {
            vm.roll(++blk);
            uint256 g = send(OWNER, address(token), 0, abi.encodeCall(MemberVotesNFT.safeMint, (addr(i))));
            if (i == 0) record("OZ Governor", "join (mint)", "first member", g);
            if (i == N - 1) record("OZ Governor", "join (mint)", "member 10", g);
            vm.roll(++blk);
            g = send(addr(i), address(token), 0, abi.encodeWithSignature("delegate(address)", addr(i)));
            if (i == 0) record("OZ Governor", "join (self-delegate)", "first member", g);
            if (i == N - 1) record("OZ Governor", "join (self-delegate)", "member 10", g);
        }
        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calls = new bytes[](1);
        targets[0] = address(token);
        calls[0] = abi.encodeWithSignature("name()");
        vm.roll(++blk);
        record("OZ Governor", "propose", "first proposal",
            send(addr(0), address(gov), 0, abi.encodeWithSignature("propose(address[],uint256[],bytes[],string)", targets, values, calls, "penalty")));
        uint256 pid = gov.hashProposal(targets, values, calls, keccak256("penalty"));
        for (uint256 i = 0; i < 7; i++) {
            vm.roll(++blk);
            uint256 g = send(addr(i), address(gov), 0, abi.encodeWithSignature("castVote(uint256,uint8)", pid, i < 6 ? 1 : 0));
            if (i == 0) record("OZ Governor", "vote", "first vote for", g);
            if (i == 1) record("OZ Governor", "vote", "later vote for", g);
            if (i == 6) record("OZ Governor", "vote", "first vote against", g);
        }
        vm.roll(blk + gov.votingPeriod() + 1);
        record("OZ Governor", "execute", "passed (no-op call)",
            send(addr(0), address(gov), 0, abi.encodeWithSignature("execute(address[],uint256[],bytes[],bytes32)", targets, values, calls, keccak256("penalty"))));
    }
}
