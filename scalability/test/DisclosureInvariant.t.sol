// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "../src/PnRDAOv2.sol";

interface VmI {
    function prank(address) external;
    function warp(uint256) external;
}

/// Handler for an invariant (stateful fuzz) test of the disclosure life cycle.
/// Events of the abstract model: attest, join, propose, vote, tick, execute,
/// open, overdue, batch. The handler deploys the DAO, so it is owner and
/// verifier. Ghost variables record what the abstract model needs.
contract Handler {
    VmI constant vm = VmI(address(uint160(uint256(keccak256("hevm cheat code")))));
    bytes32 constant DOMAIN = keccak256("PnR-DAO identity commitment v1");
    uint256 constant P = 8;                       // pool of actors
    bytes32[] private noProof;

    PnRDAOv2 public dao;
    uint256 public proposals;                     // ids created so far

    // ghost state
    mapping(address => bytes32) public ghostJoinCommitment;   // C_m at join
    mapping(address => bytes32) public ghostOpenedDigest;
    mapping(address => bytes32) public ghostOpenedNonce;
    mapping(address => uint256) public ghostOverdueAt;
    mapping(address => uint256) public ghostOpenedAt;
    uint256 public nAuthorised;
    uint256 public nOpened;
    uint256 public nOverdue;
    uint256 public nLateOpen;
    uint256 public nRejectedOpen;
    uint256 public nRemoved;

    constructor() {
        dao = new PnRDAOv2();
        // initial state: actors 0..5 admitted with their true commitments;
        // actors 6 and 7 start outside
        for (uint256 i = 0; i < 6; i++) {
            address u = actor(i);
            bytes32 c = com(digest(u), nonce(u));
            dao.attest(u, c);
            vm.prank(u);
            dao.joinDAO(c);
            ghostJoinCommitment[u] = c;
        }
    }

    function actor(uint256 i) public pure returns (address) { return address(uint160(0x50000 + (i % P))); }
    function digest(address a) public pure returns (bytes32) {
        return keccak256(abi.encodePacked("SYNTHETIC RECORD ", a, keccak256(abi.encode("salt", a))));
    }
    function nonce(address a) public pure returns (bytes32) { return keccak256(abi.encode("nonce", a)); }
    function com(bytes32 h, bytes32 r) public view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN, block.chainid, address(dao), h, r));
    }

    // event attest: the verifier records (address, commitment); a third of
    // the time it attests someone else's commitment or an arbitrary value.
    function attest(uint256 a, uint256 mode, bytes32 junk) external {
        address u = actor(a);
        bytes32 c = com(digest(u), nonce(u));
        if (mode % 3 == 1) c = com(digest(actor(a + 1)), nonce(actor(a + 1)));
        if (mode % 3 == 2) c = junk;
        try dao.attest(u, c) {} catch {}
    }

    // event join
    function join(uint256 a, bool honest, bytes32 junk) external {
        address u = actor(a);
        bytes32 c = honest ? dao.attestedCommitment(u) : junk;
        vm.prank(u);
        try dao.joinDAO(c) { ghostJoinCommitment[u] = c; } catch {}
    }

    // event propose
    function propose(uint256 by, uint256 target, uint256 kind) external {
        if (proposals >= 6) return;               // keep votes concentrated
        PnRDAOv2.ProposalType t = PnRDAOv2.ProposalType.REMOVE_MEMBER;
        PnRDAOv2.PunishmentSeverity s = PnRDAOv2.PunishmentSeverity.IDENTITY_REVEAL;
        if (kind % 4 == 1) s = PnRDAOv2.PunishmentSeverity.REMOVAL;
        if (kind % 4 == 2) { t = PnRDAOv2.ProposalType.REPUTATION_PENALTY; s = PnRDAOv2.PunishmentSeverity.RESTRICTION; }
        if (kind % 4 == 3) { t = PnRDAOv2.ProposalType.RESTRICT_INTERACTIONS; s = PnRDAOv2.PunishmentSeverity.RESTRICTION; }
        address p = actor(by);
        address tg = actor(target);
        vm.prank(p);
        try dao.createProposal(tg, "p", t, s, bytes32(0)) { proposals++; } catch {}
    }

    // event vote
    function vote(uint256 by, uint256 pid, bool support) external {
        if (proposals == 0) return;
        // bias towards recent proposals and towards "yes", so that removals happen
        uint256 id = proposals - (pid % (proposals < 3 ? proposals : 3));
        if (pid % 4 != 0) support = true;
        address v = actor(by);
        vm.prank(v);
        try dao.vote(id, support, noProof) {} catch {}
    }

    // event tick: time passes (up to 20 days)
    function tick(uint256 dt) external {
        vm.warp(block.timestamp + (dt % 20 days));
    }

    // event execute
    function execute(uint256 pid) external {
        if (proposals == 0) return;
        uint256 id = 1 + (pid % proposals);
        try dao.executeProposal(id) {} catch {}
        _countRemovals();
    }

    // event open: the holder submits the true opening, or anyone submits a guess
    function open(uint256 a, bool trueOpening, bytes32 h, bytes32 r) external {
        address m = actor(a);
        if (trueOpening) { h = digest(m); r = nonce(m); }
        bool before = dao.openingOverdueReported(m);
        try dao.submitOpening(m, h, r) {
            ghostOpenedDigest[m] = h;
            ghostOpenedNonce[m] = r;
            ghostOpenedAt[m] = block.timestamp;
            nOpened++;
            if (before) nLateOpen++;
        } catch { nRejectedOpen++; }
    }

    // event overdue
    function overdue(uint256 a) external {
        address m = actor(a);
        try dao.reportOpeningOverdue(m) { ghostOverdueAt[m] = block.timestamp; nOverdue++; } catch {}
    }

    // event batch: the owner punishes without a vote
    function batch(uint256 a, uint256 kind) external {
        address[] memory ms = new address[](1);
        ms[0] = actor(a);
        try dao.batchPunishMembers(ms, 1 + (kind % 2), "b") {} catch {}
    }

    function _countRemovals() internal {
        uint256 r; uint256 au;
        for (uint256 i = 0; i < P; i++) {
            if (dao.wasRemoved(actor(i))) r++;
            if (dao.disclosureAuthorisedAt(actor(i)) != 0) au++;
        }
        nRemoved = r; nAuthorised = au;
    }
}

interface VmW {
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

/// The invariants of the disclosure life cycle, checked after every event of
/// every random sequence. Run with:
///   forge test --match-contract DisclosureInvariantTest
contract DisclosureInvariantTest {
    Handler h;
    PnRDAOv2 dao;
    uint256 constant P = 8;

    function setUp() public {
        h = new Handler();
        dao = h.dao();
    }

    function targetContracts() public view returns (address[] memory t) {
        t = new address[](1);
        t[0] = address(h);
    }

    function _m(address a) internal view returns (bytes32 c, bool active) {
        (, c,, active,,,) = dao.members(a);
    }

    // INV1  identityOpened(m) => disclosureAuthorisedAt(m) != 0
    //        and the accepted opening reproduces C_m
    function invariant_INV1_OpenedOnlyIfAuthorisedAndMatching() public view {
        for (uint256 i = 0; i < P; i++) {
            address a = h.actor(i);
            if (!dao.identityOpened(a)) continue;
            (bytes32 c,) = _m(a);
            require(dao.disclosureAuthorisedAt(a) != 0, "opened without authorisation");
            require(h.com(h.ghostOpenedDigest(a), h.ghostOpenedNonce(a)) == c, "opening does not match C_m");
            require(h.ghostOpenedAt(a) >= dao.disclosureAuthorisedAt(a), "opened before authorisation");
        }
    }

    // INV2  disclosureAuthorisedAt(m) != 0 => wasRemoved(m)
    function invariant_INV2_AuthorisedOnlyWithRemoval() public view {
        for (uint256 i = 0; i < P; i++) {
            address a = h.actor(i);
            if (dao.disclosureAuthorisedAt(a) != 0) require(dao.wasRemoved(a), "authorised but not removed");
        }
    }

    // INV3  wasRemoved(m) => not isActive(m), no attestation, no token
    function invariant_INV3_RemovedIsFinal() public view {
        AuthenticationNFT auth = dao.authNFT();
        for (uint256 i = 0; i < P; i++) {
            address a = h.actor(i);
            if (!dao.wasRemoved(a)) continue;
            (, bool active) = _m(a);
            require(!active, "removed but active");
            require(dao.attestedCommitment(a) == bytes32(0), "removed but attested");
            require(auth.memberTokens(a) == 0, "removed but holds token");
        }
    }

    // INV4  isActive(m) => C_m = attestedCommitment(m) != 0, and C_m never
    //        changes after join (also after removal)
    function invariant_INV4_CommitmentFixedAtJoin() public view {
        for (uint256 i = 0; i < P; i++) {
            address a = h.actor(i);
            (bytes32 c, bool active) = _m(a);
            if (active) require(c != bytes32(0) && c == dao.attestedCommitment(a), "active without its attested C");
            if (h.ghostJoinCommitment(a) != bytes32(0)) require(c == h.ghostJoinCommitment(a), "C_m changed");
        }
    }

    // INV5  openingOverdueReported(m) => authorised, and reported only after
    //        the opening period
    function invariant_INV5_OverdueOnlyAfterPeriod() public view {
        for (uint256 i = 0; i < P; i++) {
            address a = h.actor(i);
            if (!dao.openingOverdueReported(a)) continue;
            uint256 t = dao.disclosureAuthorisedAt(a);
            require(t != 0 && h.ghostOverdueAt(a) > t + dao.OPENING_PERIOD(), "early overdue report");
        }
    }

    // INV6  the member count equals the number of active members
    function invariant_INV6_MemberCount() public view {
        uint256 n;
        for (uint256 i = 0; i < P; i++) { (, bool active) = _m(h.actor(i)); if (active) n++; }
        require(dao.getMemberCount() == n, "member count");
    }

    // Reachability of the interesting states (reported, not asserted)
    function invariant_zz_Coverage() public view {}

    function afterInvariant() public {
        VmW w = VmW(address(uint160(uint256(keccak256("hevm cheat code")))));
        string memory line = string(abi.encodePacked(
            "proposals=", w.toString(h.proposals()),
            " removed=", w.toString(h.nRemoved()),
            " authorised=", w.toString(h.nAuthorised()),
            " opened=", w.toString(h.nOpened()),
            " rejectedOpen=", w.toString(h.nRejectedOpen()),
            " overdue=", w.toString(h.nOverdue()),
            " lateOpen=", w.toString(h.nLateOpen())));
        w.writeLine("./out/inv_coverage.txt", line);
    }
}
