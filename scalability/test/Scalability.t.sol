// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";

/// Minimal cheatcode interface so the harness needs no forge-std checkout.
interface Vm {
    function prank(address) external;
    function cool(address) external;
    function warp(uint256) external;
    function deal(address, uint256) external;
    function writeFile(string calldata, string calldata) external;
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

/// Measures the gas of every PnR DAO operation as the membership grows, to
/// separate operations whose cost is independent of DAO size from those that
/// scale with it. The contract is the one deployed on Base mainnet at
/// 0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3. Gas is execution gas
/// (gasleft); add 21,000 for a transaction. Run with:
///   forge test --match-test test_GasScaling
contract ScalabilityTest {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    string constant OUT = "out/scalability_gas.csv";
    bytes32 constant DOMAIN = keccak256("PnR-DAO identity commitment v1");

    bytes32[] private noProof;
    uint256 private warm; // sink for the balance reads that warm the deal parties
    PnRDAOv2 private cur;
    address private curAuth;
    address private curDeal;

    /// Marks the three contracts cold, so a measurement starts from the same
    /// access-list state a real transaction would: EIP-2929 charges 2,100 for
    /// the first read of a storage slot and 2,600 for the first touch of an
    /// account. Without this a Foundry test, which runs as a single
    /// transaction, would price every repeat access at the warm rate.
    function cool() internal {
        vm.cool(address(cur));
        vm.cool(curAuth);
        vm.cool(curDeal);
    }

    function test_GasScaling() public {
        vm.writeFile(OUT, "");
        vm.writeLine(OUT, "experiment,dao_size,param,operation,gas");

        uint256[6] memory sizes = [uint256(10), 50, 100, 250, 500, 1000];
        for (uint256 s = 0; s < sizes.length; s++) {
            sizePoint(sizes[s]);
        }
        batchSweep(1000);
        concurrencySweep(1000);
    }

    // ---------------------------------------------------------------- helpers

    function addr(uint256 i) internal pure returns (address) {
        return address(uint160(0x10000 + i));
    }

    function digest(uint256 i) internal pure returns (bytes32) {
        return keccak256(abi.encodePacked("synthetic test identity ", i, " | salt"));
    }

    function nonce(uint256 i) internal pure returns (bytes32) {
        return keccak256(abi.encodePacked("nonce", i));
    }

    function commitment(PnRDAOv2 dao, uint256 i) internal view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN, block.chainid, address(dao), digest(i), nonce(i)));
    }

    function fresh() internal returns (PnRDAOv2 dao) {
        dao = new PnRDAOv2();
        cur = dao;
        curAuth = address(dao.authNFT());
        curDeal = address(dao.dealNFT());
    }

    function record(string memory experiment, uint256 n, uint256 param, string memory op, uint256 gas) internal {
        vm.writeLine(OUT, string(abi.encodePacked(
            experiment, ",", vm.toString(n), ",", vm.toString(param), ",", op, ",", vm.toString(gas))));
    }

    /// Attests and admits `count` members starting at index `from`.
    function onboard(PnRDAOv2 dao, uint256 from, uint256 count) internal {
        for (uint256 i = from; i < from + count; i++) {
            bytes32 c = commitment(dao, i);
            dao.attest(addr(i), c);
            vm.prank(addr(i));
            dao.joinDAO(c);
        }
    }

    /// Casts yes votes on `pid` from members [from, to).
    function voteYes(PnRDAOv2 dao, uint256 pid, uint256 from, uint256 to) internal {
        for (uint256 i = from; i < to; i++) {
            vm.prank(addr(i));
            dao.vote(pid, true, noProof);
        }
    }

    // ------------------------------------------------------- size experiment

    function sizePoint(uint256 n) internal {
        PnRDAOv2 dao = fresh();

        // Grow to n-1 members, then measure the attestation and the join that
        // bring the DAO to n.
        onboard(dao, 0, n - 1);
        address joiner = addr(n - 1);
        bytes32 c = commitment(dao, n - 1);
        cool();
        uint256 g = gasleft();
        dao.attest(joiner, c);
        record("size", n, 0, "attest", g - gasleft());

        vm.prank(joiner);
        cool();
        g = gasleft();
        dao.joinDAO(c);
        record("size", n, 0, "joinDAO", g - gasleft());

        address buyer = addr(0);
        address seller = addr(1);
        vm.deal(buyer, 100 ether);
        vm.deal(seller, 1 wei); // the payee must exist, as on a live chain

        // Two deals: one delivered and confirmed, one disputed.
        vm.prank(buyer);
        cool();
        g = gasleft();
        dao.createDeal{value: 1 ether}(seller, "service", block.timestamp + 30 days, 1, bytes32(0));
        record("size", n, 0, "createDeal", g - gasleft());

        vm.prank(buyer);
        dao.createDeal{value: 1 ether}(seller, "service", block.timestamp + 30 days, 1, bytes32(0));

        vm.prank(seller);
        cool();
        g = gasleft();
        dao.markDelivered(1);
        record("size", n, 0, "markDelivered", g - gasleft());

        warm = seller.balance + buyer.balance; // both parties warm, as in a real tx
        vm.prank(buyer);
        cool();
        g = gasleft();
        dao.confirmDeal(1);
        record("size", n, 0, "confirmDeal", g - gasleft());

        warm = seller.balance + buyer.balance;
        vm.prank(buyer);
        cool();
        g = gasleft();
        dao.initiateDealDispute(2, "not delivered");
        record("size", n, 0, "initiateDealDispute", g - gasleft());

        // Governance: a removal with disclosure of the last member, and a vote.
        vm.prank(addr(0));
        cool();
        g = gasleft();
        dao.createProposal(addr(n - 1), "remove and disclose", PnRDAOv2.ProposalType.REMOVE_MEMBER,
            PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL, bytes32(0));
        record("size", n, 0, "createProposal", g - gasleft());

        vm.prank(addr(0));
        cool();
        g = gasleft();
        dao.vote(1, true, noProof);
        record("size", n, 0, "vote", g - gasleft());

        address[] memory one = new address[](1);
        one[0] = addr(3);
        cool();
        g = gasleft();
        dao.batchPunishMembers(one, 1, "warning");
        record("size", n, 0, "batchPunishMembers", g - gasleft());

        // Further proposals to price executeProposal:
        //   1 (above): removal with disclosure of the member at the END of the list
        //   2:         removal of the member at index 2
        //   3:         reputation penalty
        vm.prank(addr(0));
        dao.createProposal(addr(2), "remove", PnRDAOv2.ProposalType.REMOVE_MEMBER,
            PnRDAOv2.PunishmentSeverity.REMOVAL, bytes32(0));
        vm.prank(addr(0));
        dao.createProposal(addr(4), "penalty", PnRDAOv2.ProposalType.REPUTATION_PENALTY,
            PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0));

        uint256 quorum = n / 2 + 1;
        voteYes(dao, 1, 1, quorum); // member 0 already voted on proposal 1
        voteYes(dao, 2, 0, quorum);
        voteYes(dao, 3, 0, quorum);

        vm.warp(block.timestamp + dao.VOTING_PERIOD() + 1);

        cool();
        g = gasleft();
        dao.executeProposal(1);
        record("size", n, n, "executeProposal_removal_reveal", g - gasleft());

        cool();
        g = gasleft();
        dao.submitOpening(addr(n - 1), digest(n - 1), nonce(n - 1));
        record("size", n, 0, "submitOpening", g - gasleft());

        cool();
        g = gasleft();
        dao.executeProposal(2);
        record("size", n, 3, "executeProposal_removal", g - gasleft());

        cool();
        g = gasleft();
        dao.executeProposal(3);
        record("size", n, 0, "executeProposal_penalty", g - gasleft());
    }

    // ------------------------------------------- concurrent-proposal experiment

    /// Governance load: does an open proposal get more expensive when many
    /// other proposals are open at the same time? Each proposal keeps its own
    /// storage, so the operations should not contend.
    function concurrencySweep(uint256 n) internal {
        PnRDAOv2 dao = fresh();
        onboard(dao, 0, n);

        uint256[4] memory open = [uint256(1), 10, 50, 200];
        uint256 created = 0;

        for (uint256 k = 0; k < open.length; k++) {
            while (created < open[k]) {
                created++;
                vm.prank(addr(0));
                dao.createProposal(addr(created + 1), "proposal", PnRDAOv2.ProposalType.REPUTATION_PENALTY,
                    PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0));
            }

            // one more proposal, measured while `open[k]` are already live
            vm.prank(addr(0));
            cool();
            uint256 g = gasleft();
            dao.createProposal(addr(900), "measured", PnRDAOv2.ProposalType.REPUTATION_PENALTY,
                PnRDAOv2.PunishmentSeverity.WARNING, bytes32(0));
            record("concurrent", n, open[k], "createProposal", g - gasleft());
            created++;

            // a vote on the freshly created proposal, cast by a member who has
            // already voted on every other open proposal
            for (uint256 i = 1; i < created; i++) {
                vm.prank(addr(500 + k));
                dao.vote(i, true, noProof);
            }
            vm.prank(addr(500 + k));
            cool();
            g = gasleft();
            dao.vote(created, true, noProof);
            record("concurrent", n, open[k], "vote", g - gasleft());
        }
    }

    // ------------------------------------------------------ batch experiment

    function batchSweep(uint256 n) internal {
        PnRDAOv2 dao = fresh();
        onboard(dao, 0, n);

        uint256[7] memory batches = [uint256(1), 2, 5, 10, 25, 50, 100];
        uint256 cursor = 10; // disjoint member ranges so no score saturates

        // punishmentType 1 = reputation penalty, 2 = interaction restriction
        for (uint256 t = 1; t <= 2; t++) {
            for (uint256 b = 0; b < batches.length; b++) {
                uint256 size = batches[b];
                address[] memory targets = new address[](size);
                for (uint256 i = 0; i < size; i++) {
                    targets[i] = addr(cursor + i);
                }
                cursor += size;

                cool();
                uint256 g = gasleft();
                dao.batchPunishMembers(targets, t, "rule violation");
                record(t == 1 ? "batch_penalty" : "batch_restriction", n, size, "batchPunishMembers", g - gasleft());
            }
        }
    }
}
