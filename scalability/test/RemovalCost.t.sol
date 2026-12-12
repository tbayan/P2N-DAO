// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";
import "./TxGas.sol";

/// What a removal with disclosure costs besides the fixed part: burning the
/// removed member's deal tokens, and moving the last member into its place.
/// With both, the gas equals the receipt of the live run (160,355).
/// Run with: forge test --match-contract RemovalCostTest
contract RemovalCostTest is TxGas {
    address constant OWNER = address(0x1111111111111111111111111111111111119999);
    bytes32[] private none;

    function removal(bool holdsTokens, bool isLast) internal returns (uint256 gas) {
        uint256 snap = vm.snapshotState();
        vm.deal(OWNER, 1 ether);
        vm.prank(OWNER, OWNER);
        PnRDAOv2 dao = new PnRDAOv2();
        address d = address(dao);
        for (uint256 i = 0; i < 4; i++) {
            vm.deal(addr(i), 1 ether);
            send(OWNER, d, 0, abi.encodeCall(dao.attest, (addr(i), bytes32(i + 1))));
            send(addr(i), d, 0, abi.encodeCall(dao.joinDAO, (bytes32(i + 1))));
        }
        uint256 t = isLast ? 3 : 2;
        if (holdsTokens) {   // one deal of each category
            send(addr(t), d, 1, abi.encodeCall(dao.createDeal, (addr(0), "x", clock + 1 days, 2, bytes32(0))));
            send(addr(1), d, 1, abi.encodeCall(dao.createDeal, (addr(t), "x", clock + 1 days, 1, bytes32(0))));
        }
        send(addr(0), d, 0, abi.encodeCall(dao.createProposal, (addr(t), "remove and disclose",
            PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0))));
        send(addr(0), d, 0, abi.encodeCall(dao.vote, (1, true, none)));
        send(addr(1), d, 0, abi.encodeCall(dao.vote, (1, true, none)));
        clock += dao.VOTING_PERIOD() + 1;
        gas = send(addr(0), d, 0, abi.encodeCall(dao.executeProposal, (1)));
        vm.revertToState(snap);
    }

    function test_RemovalCostDrivers() public {
        require(removal(false, true) == 141_471, "no tokens, last in the list");
        require(removal(false, false) == 150_073, "no tokens, not last");
        require(removal(true, true) == 151_752, "two token types, last");
        require(removal(true, false) == 160_355, "two token types, not last: the live receipt");
    }
}
