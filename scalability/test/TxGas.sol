// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

interface VmTx {
    struct Gas { uint64 gasLimit; uint64 gasTotalUsed; uint64 gasMemoryUsed; int64 gasRefunded; uint64 gasRemaining; }
    function prank(address, address) external;
    function warp(uint256) external;
    function roll(uint256) external;
    function deal(address, uint256) external;
    function lastCallGas() external returns (Gas memory);
    function snapshotState() external returns (uint256);
    function revertToState(uint256) external returns (bool);
    function writeFile(string calldata, string calldata) external;
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

/// Sends each call as its own transaction (foundry.toml: isolate = true), two
/// seconds after the previous one, and returns the gas a receipt would show:
/// intrinsic and calldata cost included, storage refunds deducted. Measured
/// this way the live run is reproduced to the gas unit (Replay.t.sol).
abstract contract TxGas {
    VmTx internal constant vm = VmTx(address(uint160(uint256(keccak256("hevm cheat code")))));
    uint256 internal clock = 1_800_000_000;

    function send(address from, address to, uint256 value, bytes memory data) internal returns (uint256 gas) {
        clock += 2;
        vm.warp(clock);
        vm.prank(from, from);
        (bool ok, bytes memory ret) = to.call{value: value}(data);
        gas = vm.lastCallGas().gasTotalUsed;
        if (!ok) { assembly { revert(add(ret, 32), mload(ret)) } }
    }

    /// Account i; addresses without zero bytes, so calldata cost does not vary.
    function addr(uint256 i) internal pure returns (address) {
        return address(uint160(0x001111111111111111111111111111111111110000 + 0x0101 + (i / 255) * 256 + (i % 255)));
    }
}
