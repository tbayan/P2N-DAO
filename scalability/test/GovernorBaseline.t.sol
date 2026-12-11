// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";
import "../src/GovernorBaseline.sol";

interface Vm2 {
    function prank(address) external;
    function cool(address) external;
    function warp(uint256) external;
    function roll(uint256) external;
    function writeFile(string calldata, string calldata) external;
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

/// Like-for-like gas comparison of the PnR DAO and a standard OpenZeppelin
/// governor, under identical conditions: same compiler, optimiser and EVM
/// target (foundry.toml), same membership (10), the same storage state for
/// each pair of operations (a first vote on a proposal against a later one),
/// and cold storage at the start of every measurement (vm.cool, EIP-2929).
///
/// Each figure is the gas a transaction would be charged: execution gas
/// measured with gasleft(), plus the 21,000 intrinsic cost, plus the calldata
/// cost of the exact encoded call (16 gas per non-zero byte, 4 per zero byte,
/// EIP-2028). Run with: forge test --match-test test_GovernorBaseline
contract GovernorBaselineTest {
    Vm2 constant vm = Vm2(address(uint160(uint256(keccak256("hevm cheat code")))));
    string constant OUT = "out/governor_baseline_gas.csv";
    uint256 constant N = 10;
    bytes32[] private noProof;

    function addr(uint256 i) internal pure returns (address) {
        return address(uint160(0x20000 + i));
    }

    function calldataGas(bytes memory data) internal pure returns (uint256 g) {
        for (uint256 i = 0; i < data.length; i++) {
            g += data[i] == 0 ? 4 : 16;
        }
    }

    function record(string memory system, string memory op, string memory state, uint256 execGas, bytes memory data) internal {
        uint256 total = execGas + 21000 + calldataGas(data);
        vm.writeLine(OUT, string(abi.encodePacked(system, ",", op, ",", state, ",", vm.toString(total), ",", vm.toString(execGas), ",", vm.toString(data.length))));
    }

    function test_GovernorBaseline() public {
        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "system,operation,state,tx_gas,execution_gas,calldata_bytes");
        measurePnR();
        measureGovernor();
    }

    // --------------------------------------------------------------- PnR DAO
    function measurePnR() internal {
        PnRDAOv2 dao = new PnRDAOv2();
        address a = address(dao.authNFT());
        address p = address(dao.dealNFT());
        bytes memory data;
        uint256 g;
        for (uint256 i = 0; i < N; i++) {
            address m = addr(i);
            bytes32 c = commitment(address(dao), i);
            data = abi.encodeCall(PnRDAOv2.attest, (m, c));
            vm.cool(address(dao)); vm.cool(a); vm.cool(p);
            g = gasleft();
            dao.attest(m, c);
            if (i == N - 1) record("PnR DAO", "verify identity", "member 10", g - gasleft(), data);
            data = abi.encodeCall(PnRDAOv2.joinDAO, (c));
            vm.prank(m);
            vm.cool(address(dao)); vm.cool(a); vm.cool(p);
            g = gasleft();
            dao.joinDAO(c);
            if (i == 0) record("PnR DAO", "join", "first member", g - gasleft(), data);
            if (i == N - 1) record("PnR DAO", "join", "member 10", g - gasleft(), data);
        }
        data = abi.encodeCall(PnRDAOv2.createProposal, (addr(N - 1), "penalty", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0)));
        vm.prank(addr(0));
        vm.cool(address(dao)); vm.cool(a); vm.cool(p);
        g = gasleft();
        dao.createProposal(addr(N - 1), "penalty", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0));
        record("PnR DAO", "propose", "first proposal", g - gasleft(), data);
        for (uint256 i = 0; i < 7; i++) {
            bool support = i < 6;
            data = abi.encodeCall(PnRDAOv2.vote, (1, support, noProof));
            vm.prank(addr(i));
            vm.cool(address(dao)); vm.cool(a); vm.cool(p);
            g = gasleft();
            dao.vote(1, support, noProof);
            if (i == 0) record("PnR DAO", "vote", "first vote for", g - gasleft(), data);
            if (i == 1) record("PnR DAO", "vote", "later vote for", g - gasleft(), data);
            if (i == 6) record("PnR DAO", "vote", "first vote against", g - gasleft(), data);
        }
        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);
        data = abi.encodeCall(PnRDAOv2.executeProposal, (1));
        vm.cool(address(dao)); vm.cool(a); vm.cool(p);
        g = gasleft();
        dao.executeProposal(1);
        record("PnR DAO", "execute", "passed (reputation penalty)", g - gasleft(), data);
    }

    function commitment(address dao, uint256 i) internal view returns (bytes32) {
        bytes32 digest = keccak256(abi.encodePacked("synthetic test identity ", i, " | salt"));
        bytes32 nonce = keccak256(abi.encodePacked("nonce", i));
        return keccak256(abi.encode(keccak256("PnR-DAO identity commitment v1"), block.chainid, dao, digest, nonce));
    }

    // ------------------------------------------------- OpenZeppelin Governor
    function measureGovernor() internal {
        MemberVotesNFT token = new MemberVotesNFT();
        GovernorBaseline gov = new GovernorBaseline(IVotes(address(token)));
        bytes memory data;
        uint256 g;

        for (uint256 i = 0; i < N; i++) {
            address m = addr(100 + i);
            data = abi.encodeCall(MemberVotesNFT.safeMint, (m));
            vm.cool(address(token)); vm.cool(address(gov));
            g = gasleft();
            token.safeMint(m);
            if (i == 0) record("OZ Governor", "join (mint)", "first member", g - gasleft(), data);
            if (i == N - 1) record("OZ Governor", "join (mint)", "member 10", g - gasleft(), data);

            data = abi.encodeCall(Votes.delegate, (m));
            vm.prank(m);
            vm.cool(address(token)); vm.cool(address(gov));
            g = gasleft();
            token.delegate(m);
            if (i == 0) record("OZ Governor", "join (self-delegate)", "first member", g - gasleft(), data);
            if (i == N - 1) record("OZ Governor", "join (self-delegate)", "member 10", g - gasleft(), data);
        }
        vm.roll(block.number + 1);

        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calls = new bytes[](1);
        targets[0] = address(token);
        calls[0] = abi.encodeWithSignature("name()");
        string memory desc = "penalty";

        data = abi.encodeCall(Governor.propose, (targets, values, calls, desc));
        vm.prank(addr(100));
        vm.cool(address(token)); vm.cool(address(gov));
        g = gasleft();
        uint256 pid = gov.propose(targets, values, calls, desc);
        record("OZ Governor", "propose", "first proposal", g - gasleft(), data);
        vm.roll(block.number + 1);

        for (uint256 i = 0; i < 7; i++) {
            uint8 support = i < 6 ? 1 : 0;
            data = abi.encodeCall(Governor.castVote, (pid, support));
            vm.prank(addr(100 + i));
            vm.cool(address(token)); vm.cool(address(gov));
            g = gasleft();
            gov.castVote(pid, support);
            if (i == 0) record("OZ Governor", "vote", "first vote for", g - gasleft(), data);
            if (i == 1) record("OZ Governor", "vote", "later vote for", g - gasleft(), data);
            if (i == 6) record("OZ Governor", "vote", "first vote against", g - gasleft(), data);
        }

        vm.roll(block.number + 302400 + 1);
        data = abi.encodeCall(Governor.execute, (targets, values, calls, keccak256(bytes(desc))));
        vm.cool(address(token)); vm.cool(address(gov));
        g = gasleft();
        gov.execute(targets, values, calls, keccak256(bytes(desc)));
        record("OZ Governor", "execute", "passed (no-op call)", g - gasleft(), data);
    }
}
