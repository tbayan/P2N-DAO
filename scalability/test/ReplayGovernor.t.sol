// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/GovernorBaseline.sol";
import "./Replay.t.sol";

interface VmG { function roll(uint256) external; }

/// The same check as Replay.t.sol for the standard governor: replays the 14
/// transactions of its run on Base (live/governor_run.txt: label, sender, target,
/// block number, block timestamp, calldata and gas used, read from the chain)
/// against the two contracts at their live addresses, and requires the gas of
/// every one to equal its receipt.
/// Run with: forge test --match-contract ReplayGovernor
contract ReplayGovernorTest {
    VmR constant vm = VmR(address(uint160(uint256(keccak256("hevm cheat code")))));
    string constant OUT = "out/replay_governor.csv";

    function test_ReplayReproducesEveryGovernorReceipt() public {
        string[] memory lines = vm.split(vm.readFile("live/governor_run.txt"), "\n");
        vm.chainId(8453);
        address token = deployed(lines[0], address(0));
        deployed(lines[1], token);

        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "step,replay_gas,live_gas");
        uint256 mismatches;
        for (uint256 i = 2; i < lines.length; i++) {
            string[] memory f = vm.split(lines[i], ",");
            address from = vm.parseAddress(f[1]);
            at(f);
            vm.deal(from, 1 ether);
            bytes memory data = vm.parseBytes(f[5]);
            address to = vm.parseAddress(f[2]);
            vm.prank(from, from);
            (bool ok,) = to.call(data);
            uint256 gas = vm.lastCallGas().gasTotalUsed;
            require(ok, f[0]);
            if (gas != vm.parseUint(f[6])) mismatches++;
            vm.writeLine(OUT, string(abi.encodePacked(f[0], ",", vm.toString(gas), ",", f[6])));
        }
        require(mismatches == 0, "gas differs from a live receipt");
    }

    /// Deploys the token (token = 0) or the governor at its live address.
    function deployed(string memory line, address token) internal returns (address a) {
        string[] memory f = vm.split(line, ",");
        address from = vm.parseAddress(f[1]);
        vm.setNonce(from, uint64(vm.parseUint(f[2])));
        vm.deal(from, 1 ether);
        at(f);
        vm.prank(from, from);
        a = token == address(0)
            ? address(new MemberVotesNFT())
            : address(new GovernorBaseline(IVotes(token), 1500));
        require(a == vm.parseAddress(f[5]), "address differs from the live contract");
    }

    function at(string[] memory f) internal {
        VmG(address(vm)).roll(vm.parseUint(f[3]));
        vm.warp(vm.parseUint(f[4]));
    }
}
