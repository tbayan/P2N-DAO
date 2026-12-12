// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";
import "./TxGas.sol";

/// Gas of every operation of the PnR DAO contract as the membership grows, of
/// batch punishment as the batch grows, and of proposing and voting as open
/// proposals accumulate. Every figure is the gas of a whole transaction.
/// Run with: forge test --match-test test_GasScaling
contract ScalabilityTest is TxGas {
    string constant OUT = "out/scalability_gas.csv";
    bytes32 constant DOMAIN = keccak256("PnR-DAO identity commitment v1");
    uint256 constant LAST = 5000;   // the member whose admission brings the DAO to n
    address constant OWNER = address(0x1111111111111111111111111111111111119999);
    bytes32[] private none;
    PnRDAOv2 private dao;

    function test_GasScaling() public {
        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "experiment,dao_size,param,operation,gas");
        vm.deal(OWNER, 1 ether);
        uint256[6] memory sizes = [uint256(10), 50, 100, 250, 500, 1000];
        for (uint256 s = 0; s < sizes.length; s++) {
            uint256 snap = vm.snapshotState();   // each DAO is deployed at the same address and time
            sizePoint(sizes[s]);
            vm.revertToState(snap);
        }
        uint256 snap2 = vm.snapshotState();
        batchSweep(1000);
        vm.revertToState(snap2);
        concurrencySweep(1000);
    }

    // ---------------------------------------------------------------- helpers

    function digest(uint256 i) internal pure returns (bytes32) { return keccak256(abi.encode("record and salt", i)); }
    function nonce(uint256 i) internal pure returns (bytes32) { return keccak256(abi.encode("nonce", i)); }
    function commitment(uint256 i) internal view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN, block.chainid, address(dao), digest(i), nonce(i)));
    }

    function tx_(address from, bytes memory data) internal returns (uint256) { return send(from, address(dao), 0, data); }

    function record(string memory experiment, uint256 n, uint256 param, string memory op, uint256 gas) internal {
        vm.writeLine(OUT, string(abi.encodePacked(
            experiment, ",", vm.toString(n), ",", vm.toString(param), ",", op, ",", vm.toString(gas))));
    }

    function fresh(uint256 members) internal {
        vm.prank(OWNER, OWNER);
        dao = new PnRDAOv2();
        for (uint256 i = 0; i < members; i++) admit(i);
    }

    function admit(uint256 i) internal returns (uint256 attestGas, uint256 joinGas) {
        vm.deal(addr(i), 100 ether);
        bytes32 c = commitment(i);
        attestGas = tx_(OWNER, abi.encodeCall(dao.attest, (addr(i), c)));
        joinGas = tx_(addr(i), abi.encodeCall(dao.joinDAO, (c)));
    }

    function newDeal(uint256 buyer, uint256 seller, uint256 period) internal returns (uint256) {
        return send(addr(buyer), address(dao), 1 ether,
            abi.encodeCall(dao.createDeal, (addr(seller), "service", clock + period, 1, bytes32(0))));
    }

    function propose(address target, string memory text, PnRDAOv2.ProposalType t, PnRDAOv2.PunishmentSeverity s)
        internal returns (uint256)
    {
        return tx_(addr(0), abi.encodeCall(dao.createProposal, (target, text, t, s, bytes32(0))));
    }

    function voteYes(uint256 pid, uint256 from, uint256 to) internal {
        for (uint256 i = from; i < to; i++) tx_(addr(i), abi.encodeCall(dao.vote, (pid, true, none)));
    }

    // ------------------------------------------------------- size experiment

    function sizePoint(uint256 n) internal {
        fresh(n - 1);
        (uint256 g, uint256 j) = admit(LAST);
        record("size", n, 0, "attest", g);
        record("size", n, 0, "joinDAO", j);

        // Deals 1 to 4: confirmed, claimed after silence, disputed, expired.
        record("size", n, 0, "createDeal", newDeal(0, 1, 30 days));
        newDeal(0, 1, 30 days);
        newDeal(0, 1, 30 days);
        newDeal(0, 1, 1 hours);
        record("size", n, 0, "markDelivered", tx_(addr(1), abi.encodeCall(dao.markDelivered, (1))));
        record("size", n, 0, "confirmDeal", tx_(addr(0), abi.encodeCall(dao.confirmDeal, (1))));
        tx_(addr(1), abi.encodeCall(dao.markDelivered, (2)));
        record("size", n, 0, "initiateDealDispute", tx_(addr(0), abi.encodeCall(dao.initiateDealDispute, (3, "not delivered"))));

        // Proposals 1 to 5.
        record("size", n, 0, "createProposal", propose(addr(LAST), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL));
        propose(addr(2), "remove", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.REMOVAL);
        propose(addr(4), "penalty", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING);
        record("size", n, 0, "proposeDisputeResolution", tx_(addr(0), abi.encodeCall(dao.proposeDisputeResolution, (3, true, "refund the buyer"))));
        propose(addr(3), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER, PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL);

        record("size", n, 0, "vote", tx_(addr(0), abi.encodeCall(dao.vote, (1, true, none))));
        voteYes(1, 1, n / 2);
        for (uint256 pid = 2; pid <= 5; pid++) voteYes(pid, 0, n / 2);

        address[] memory one = new address[](1);
        one[0] = addr(5);
        record("size", n, 0, "batchPunishMembers", tx_(OWNER, abi.encodeCall(dao.batchPunishMembers, (one, 1, "warning"))));

        clock += dao.VOTING_PERIOD() + 1;
        record("size", n, 0, "executeProposal_removal_reveal", tx_(addr(0), abi.encodeCall(dao.executeProposal, (1))));
        record("size", n, 0, "submitOpening", tx_(OWNER, abi.encodeCall(dao.submitOpening, (addr(LAST), digest(LAST), nonce(LAST)))));
        record("size", n, 0, "executeProposal_removal", tx_(addr(0), abi.encodeCall(dao.executeProposal, (2))));
        record("size", n, 0, "executeProposal_penalty", tx_(addr(0), abi.encodeCall(dao.executeProposal, (3))));
        record("size", n, 0, "executeProposal_resolution", tx_(addr(0), abi.encodeCall(dao.executeProposal, (4))));
        record("size", n, 0, "claimPayment", tx_(addr(1), abi.encodeCall(dao.claimPayment, (2))));
        record("size", n, 0, "refundExpired", tx_(addr(0), abi.encodeCall(dao.refundExpired, (4))));
        tx_(addr(0), abi.encodeCall(dao.executeProposal, (5)));
        clock += dao.OPENING_PERIOD() + 1;
        record("size", n, 0, "reportOpeningOverdue", tx_(addr(0), abi.encodeCall(dao.reportOpeningOverdue, (addr(3)))));
        require(address(dao).balance == 0, "escrow left");
    }

    // ------------------------------------------- concurrent-proposal experiment

    function concurrencySweep(uint256 n) internal {
        fresh(n);
        uint256[4] memory open = [uint256(1), 10, 50, 200];
        uint256 created = 0;
        for (uint256 k = 0; k < open.length; k++) {
            while (created < open[k]) {
                created++;
                propose(addr(created), "proposal", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING);
            }
            // one more proposal, and a first vote on it, while open[k] are already open
            record("concurrent", n, open[k], "createProposal",
                propose(addr(900), "measured", PnRDAOv2.ProposalType.REPUTATION_PENALTY, PnRDAOv2.PunishmentSeverity.WARNING));
            created++;
            for (uint256 i = 1; i < created; i++) tx_(addr(500 + k), abi.encodeCall(dao.vote, (i, true, none)));
            record("concurrent", n, open[k], "vote", tx_(addr(500 + k), abi.encodeCall(dao.vote, (created, true, none))));
        }
    }

    // ------------------------------------------------------ batch experiment

    function batchSweep(uint256 n) internal {
        fresh(n);
        uint256[7] memory batches = [uint256(1), 2, 5, 10, 25, 50, 100];
        uint256 cursor = 10; // disjoint member ranges so no score saturates
        for (uint256 t = 1; t <= 2; t++) {   // 1 = reputation penalty, 2 = interaction restriction
            for (uint256 b = 0; b < batches.length; b++) {
                address[] memory targets = new address[](batches[b]);
                for (uint256 i = 0; i < targets.length; i++) targets[i] = addr(cursor + i);
                cursor += targets.length;
                record(t == 1 ? "batch_penalty" : "batch_restriction", n, targets.length, "batchPunishMembers",
                    tx_(OWNER, abi.encodeCall(dao.batchPunishMembers, (targets, t, "rule violation"))));
            }
        }
    }
}
