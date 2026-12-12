// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";

interface VmR {
    struct Gas { uint64 gasLimit; uint64 gasTotalUsed; uint64 gasMemoryUsed; int64 gasRefunded; uint64 gasRemaining; }
    function prank(address, address) external;
    function warp(uint256) external;
    function chainId(uint256) external;
    function deal(address, uint256) external;
    function setNonce(address, uint64) external;
    function lastCallGas() external returns (Gas memory);
    function readFile(string calldata) external returns (string memory);
    function split(string calldata, string calldata) external pure returns (string[] memory);
    function parseUint(string calldata) external pure returns (uint256);
    function parseAddress(string calldata) external pure returns (address);
    function parseBytes(string calldata) external pure returns (bytes memory);
    function toString(uint256) external pure returns (string memory);
    function writeFile(string calldata, string calldata) external;
    function writeLine(string calldata, string calldata) external;
}

/// Replays the 37 transactions of the live run on Base (live/run.txt: sender,
/// value, block timestamp, calldata and gas used, read from the chain) against
/// the contract deployed at its real address, each as a separate transaction
/// (foundry.toml: isolate = true), and requires the gas of every one to equal
/// its receipt. This is the check on which the harness measurements rest.
/// Run with: forge test --match-contract ReplayTest
contract ReplayTest {
    VmR constant vm = VmR(address(uint160(uint256(keccak256("hevm cheat code")))));
    string constant OUT = "out/replay.csv";

    function test_ReplayReproducesEveryReceipt() public {
        string[] memory lines = vm.split(vm.readFile("live/run.txt"), "\n");
        vm.chainId(8453);
        string[] memory f = vm.split(lines[0], ",");
        address deployer = vm.parseAddress(f[1]);
        vm.setNonce(deployer, uint64(vm.parseUint(f[2])));
        vm.deal(deployer, 1 ether);
        vm.warp(vm.parseUint(f[3]));
        vm.prank(deployer, deployer);
        PnRDAOv2 dao = new PnRDAOv2();
        require(address(dao) == vm.parseAddress(f[4]), "address differs from the live contract");

        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "step,replay_gas,live_gas");
        uint256 mismatches;
        for (uint256 i = 1; i < lines.length; i++) {
            f = vm.split(lines[i], ",");
            address from = vm.parseAddress(f[1]);
            if (from.balance < 0.5 ether) vm.deal(from, 1 ether);
            vm.warp(vm.parseUint(f[3]));
            bytes memory data = vm.parseBytes(f[4]);
            uint256 value = vm.parseUint(f[2]);
            vm.prank(from, from);
            (bool ok,) = address(dao).call{value: value}(data);
            uint256 gas = vm.lastCallGas().gasTotalUsed;
            require(ok, f[0]);
            if (gas != vm.parseUint(f[5])) mismatches++;
            vm.writeLine(OUT, string(abi.encodePacked(f[0], ",", vm.toString(gas), ",", f[5])));
        }
        require(mismatches == 0, "gas differs from a live receipt");
        require(address(dao).balance == 0, "escrow left");
    }
}
