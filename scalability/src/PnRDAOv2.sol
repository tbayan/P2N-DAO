// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts@4.9.6/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts@4.9.6/token/ERC1155/ERC1155.sol";
import "@openzeppelin/contracts@4.9.6/access/Ownable.sol";
import "@openzeppelin/contracts@4.9.6/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts@4.9.6/utils/Counters.sol";
import "@openzeppelin/contracts@4.9.6/utils/cryptography/MerkleProof.sol";

/// @title PnR DAO, version 2
/// @notice Corrects the defects found in version 1 (Base mainnet
/// 0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD). The voting and challenge
/// periods are 24 hours (7 and 3 days in version 1), so that the whole
/// lifecycle can be run on mainnet within two days; the constants occupy the
/// same bytecode, so no operation costs different gas. Everything else,
/// including the other governance parameters, is unchanged, so that cost
/// differences between the two versions come from the corrections.
///   D1  A removed address can never rejoin, and its attestation is deleted.
///   D2  A member cannot deal with itself.
///   D3  The payment is released when the buyer confirms delivery, or to the
///       seller once a challenge period has passed without a dispute.
///   D4  Disputes are resolved by a vote that refunds the buyer or pays the
///       seller; an undelivered deal is refunded after its deadline.
///   D5  Only a proposal that exists can be executed.
///   D6  Disclosure. The verifier attests each address together with the
///       identity commitment it has checked against the identity record. A
///       passed removal proposal of severity IDENTITY_REVEAL authorises
///       disclosure; an opening is accepted only if it matches the stored
///       commitment, and no identity text is written on-chain. The owner-only
///       announcement function of version 1 is removed.
///   D7  Removal is constant-time (indexed member list).
///   D8  The membership token cannot be burned by its holder.
/// Members' accounts must accept ERC-1155 tokens: deal records are minted with
/// the standard's receiver check.
contract PnRDAOv2 is Ownable, ReentrancyGuard {
    using Counters for Counters.Counter;

    Counters.Counter private _proposalIds;
    Counters.Counter private _dealIds;

    AuthenticationNFT public authNFT;
    DealRecordNFT public dealNFT;

    // Governance parameters (as in version 1, except the two periods)
    uint256 public constant QUORUM_PERCENTAGE = 50;
    uint256 public constant VOTING_PERIOD = 24 hours;   // version 1: 7 days
    uint256 public constant DISPUTE_PERIOD = 24 hours;  // version 1: 3 days
    uint256 public constant MIN_REPUTATION = 50;
    // New in version 2
    uint256 public constant OPENING_PERIOD = 14 days;
    bytes32 public constant COMMITMENT_DOMAIN = keccak256("PnR-DAO identity commitment v1");

    address public verifier;

    struct Member {
        address memberAddress;
        bytes32 identityCommitment;
        uint256 reputation;
        bool isActive;
        uint256 joinTimestamp;
        mapping(uint256 => bool) restrictedInteractions;
        uint256 warningCount;
        uint256 lastActivityTimestamp;
    }

    struct Proposal {
        uint256 proposalId;
        address proposer;
        address targetMember;
        string description;
        uint256 voteDeadline;
        uint256 yesVotes;
        uint256 noVotes;
        bool executed;
        ProposalType proposalType;
        PunishmentSeverity severity;
        mapping(address => bool) hasVoted;
        bytes32 evidenceRoot;
    }

    struct Deal {
        uint256 dealId;
        address buyer;
        address seller;
        uint256 amount;
        uint256 deadline;
        string serviceDescription;
        DealStatus status;
        address disputeInitiator;
        uint256 interactionType;
        bytes32 termsHash;
        uint256 collateralRequired;
    }

    struct DisputeRef {
        uint256 dealId;
        bool refundBuyer;
    }

    enum ProposalType { REMOVE_MEMBER, RESTRICT_INTERACTIONS, REPUTATION_PENALTY, GENERAL_GOVERNANCE, RESOLVE_DISPUTE }
    enum DealStatus { ACTIVE, DELIVERED, COMPLETED, DISPUTED, RESOLVED, REFUNDED }
    enum PunishmentSeverity { WARNING, RESTRICTION, REMOVAL, IDENTITY_REVEAL }

    mapping(address => Member) public members;
    mapping(uint256 => Proposal) public proposals;
    mapping(uint256 => Deal) public deals;
    mapping(uint256 => DisputeRef) public disputeRefs;
    mapping(uint256 => uint256) public deliveredAt;
    mapping(address => bytes32) public attestedCommitment;
    mapping(address => bool) public wasRemoved;
    mapping(address => uint256) public disclosureAuthorisedAt;
    mapping(address => bool) public identityOpened;
    mapping(address => bool) public openingOverdueReported;

    address[] public memberList;
    mapping(address => uint256) private memberIndex; // position in memberList, plus one

    event VerifierChanged(address indexed verifier);
    event Attested(address indexed user, bytes32 identityCommitment);
    event MemberJoined(address indexed member, bytes32 identityCommitment);
    event MemberRemoved(address indexed member, string reason);
    event MemberRestricted(address indexed member, uint256 interactionType, string reason);
    event ProposalCreated(uint256 indexed proposalId, address indexed proposer, address indexed target, ProposalType proposalType);
    event VoteCast(uint256 indexed proposalId, address indexed voter, bool support);
    event ProposalExecuted(uint256 indexed proposalId, bool passed);
    event DealCreated(uint256 indexed dealId, address indexed buyer, address indexed seller, uint256 interactionType);
    event DealDelivered(uint256 indexed dealId);
    event DealCompleted(uint256 indexed dealId);
    event DealRefunded(uint256 indexed dealId);
    event DisputeInitiated(uint256 indexed dealId, address indexed initiator);
    event DisputeResolved(uint256 indexed dealId, bool refundBuyer);
    event DisclosureAuthorised(address indexed member, bytes32 identityCommitment);
    event IdentityOpened(address indexed member, bytes32 identityDigest, bytes32 nonce, address submitter);
    event OpeningOverdue(address indexed member);
    event BatchPunishmentExecuted(address[] members, uint256 punishmentType);

    modifier onlyVerifier() {
        require(msg.sender == verifier, "Only verifier");
        _;
    }

    constructor() {
        verifier = msg.sender;
        authNFT = new AuthenticationNFT(address(this));
        dealNFT = new DealRecordNFT(address(this));
    }

    function setVerifier(address newVerifier) external onlyOwner {
        require(newVerifier != address(0), "Zero address");
        verifier = newVerifier;
        emit VerifierChanged(newVerifier);
    }

    // ------------------------------------------------------------ admission

    /// The verifier attests an address together with the identity commitment
    /// it has checked against the member's identity record (D1, D6).
    function attest(address user, bytes32 identityCommitment) external onlyVerifier {
        require(!wasRemoved[user], "Address was removed");
        require(!members[user].isActive, "Already a member");
        require(identityCommitment != bytes32(0), "Invalid identity commitment");
        attestedCommitment[user] = identityCommitment;
        emit Attested(user, identityCommitment);
    }

    function joinDAO(bytes32 identityCommitment) external {
        require(!members[msg.sender].isActive, "Already a member");
        require(!wasRemoved[msg.sender], "Address was removed");
        require(identityCommitment != bytes32(0) && attestedCommitment[msg.sender] == identityCommitment,
            "Commitment not attested");

        Member storage newMember = members[msg.sender];
        newMember.memberAddress = msg.sender;
        newMember.identityCommitment = identityCommitment;
        newMember.reputation = 100;
        newMember.isActive = true;
        newMember.joinTimestamp = block.timestamp;
        newMember.lastActivityTimestamp = block.timestamp;

        memberList.push(msg.sender);
        memberIndex[msg.sender] = memberList.length;
        authNFT.mintAuthenticationNFT(msg.sender);

        emit MemberJoined(msg.sender, identityCommitment);
    }

    // ------------------------------------------------------------ proposals

    function createProposal(
        address targetMember,
        string memory description,
        ProposalType proposalType,
        PunishmentSeverity severity,
        bytes32 evidenceRoot
    ) external {
        require(members[msg.sender].isActive, "Only active members can propose");
        require(members[targetMember].isActive, "Target is not active member");
        require(targetMember != msg.sender, "Cannot propose against self");
        require(members[msg.sender].reputation >= MIN_REPUTATION, "Insufficient reputation to propose");
        require(proposalType != ProposalType.RESOLVE_DISPUTE, "Use proposeDisputeResolution");
        require(severity != PunishmentSeverity.IDENTITY_REVEAL || proposalType == ProposalType.REMOVE_MEMBER,
            "Disclosure only with removal");

        uint256 proposalId = _newProposal(targetMember, description, proposalType, severity, evidenceRoot);
        emit ProposalCreated(proposalId, msg.sender, targetMember, proposalType);
    }

    /// A vote on a disputed deal: refund the buyer, or pay the seller (D4).
    function proposeDisputeResolution(uint256 dealId, bool refundBuyer, string memory description) external {
        require(members[msg.sender].isActive, "Only active members can propose");
        require(members[msg.sender].reputation >= MIN_REPUTATION, "Insufficient reputation to propose");
        Deal storage deal = deals[dealId];
        require(deal.status == DealStatus.DISPUTED, "Deal not disputed");

        address losingParty = refundBuyer ? deal.seller : deal.buyer;
        uint256 proposalId = _newProposal(losingParty, description, ProposalType.RESOLVE_DISPUTE,
            PunishmentSeverity.WARNING, bytes32(0));
        disputeRefs[proposalId] = DisputeRef(dealId, refundBuyer);
        emit ProposalCreated(proposalId, msg.sender, losingParty, ProposalType.RESOLVE_DISPUTE);
    }

    function _newProposal(
        address targetMember,
        string memory description,
        ProposalType proposalType,
        PunishmentSeverity severity,
        bytes32 evidenceRoot
    ) internal returns (uint256 proposalId) {
        _proposalIds.increment();
        proposalId = _proposalIds.current();
        Proposal storage p = proposals[proposalId];
        p.proposalId = proposalId;
        p.proposer = msg.sender;
        p.targetMember = targetMember;
        p.description = description;
        p.voteDeadline = block.timestamp + VOTING_PERIOD;
        p.proposalType = proposalType;
        p.severity = severity;
        p.evidenceRoot = evidenceRoot;
    }

    function vote(uint256 proposalId, bool support, bytes32[] calldata evidenceProof) external {
        require(members[msg.sender].isActive, "Only active members can vote");
        require(block.timestamp <= proposals[proposalId].voteDeadline, "Voting period ended");
        require(!proposals[proposalId].hasVoted[msg.sender], "Already voted");
        require(proposals[proposalId].proposer != address(0), "Proposal does not exist");

        if (evidenceProof.length > 0) {
            bytes32 leaf = keccak256(abi.encodePacked(msg.sender, support));
            require(MerkleProof.verify(evidenceProof, proposals[proposalId].evidenceRoot, leaf), "Invalid evidence proof");
        }

        proposals[proposalId].hasVoted[msg.sender] = true;
        if (support) {
            proposals[proposalId].yesVotes++;
        } else {
            proposals[proposalId].noVotes++;
        }
        members[msg.sender].lastActivityTimestamp = block.timestamp;
        emit VoteCast(proposalId, msg.sender, support);
    }

    function executeProposal(uint256 proposalId) external nonReentrant {
        Proposal storage proposal = proposals[proposalId];
        require(proposal.proposer != address(0), "Proposal does not exist");
        require(block.timestamp > proposal.voteDeadline, "Voting still active");
        require(!proposal.executed, "Proposal already executed");

        uint256 totalVotes = proposal.yesVotes + proposal.noVotes;
        uint256 requiredQuorum = (memberList.length * QUORUM_PERCENTAGE) / 100;
        proposal.executed = true;
        bool passed = totalVotes >= requiredQuorum && proposal.yesVotes > proposal.noVotes;

        if (passed) {
            if (proposal.proposalType == ProposalType.RESOLVE_DISPUTE) {
                _resolveDispute(proposalId);
            } else {
                _executePunishment(proposal.targetMember, proposal.proposalType, proposal.severity, proposal.description);
            }
        }
        emit ProposalExecuted(proposalId, passed);
    }

    function _executePunishment(
        address member,
        ProposalType proposalType,
        PunishmentSeverity severity,
        string memory reason
    ) internal {
        if (!members[member].isActive) return; // already removed by an earlier proposal

        if (proposalType == ProposalType.REMOVE_MEMBER) {
            _removeMember(member, reason);
            if (severity == PunishmentSeverity.IDENTITY_REVEAL) {
                disclosureAuthorisedAt[member] = block.timestamp;
                emit DisclosureAuthorised(member, members[member].identityCommitment);
            }
        } else if (proposalType == ProposalType.RESTRICT_INTERACTIONS) {
            _restrictMemberInteractions(member, severity, reason);
        } else if (proposalType == ProposalType.REPUTATION_PENALTY) {
            _penalizeReputation(member, severity);
        }
    }

    function _restrictMemberInteractions(address member, PunishmentSeverity severity, string memory reason) internal {
        Member storage targetMember = members[member];
        if (severity == PunishmentSeverity.WARNING) {
            targetMember.warningCount++;
        } else if (severity == PunishmentSeverity.RESTRICTION) {
            targetMember.restrictedInteractions[dealNFT.HIGH_RISK_DEALS()] = true;
            targetMember.warningCount++;
        }
        emit MemberRestricted(member, uint256(severity), reason);
    }

    function _penalizeReputation(address member, PunishmentSeverity severity) internal {
        Member storage targetMember = members[member];
        if (severity == PunishmentSeverity.WARNING) {
            targetMember.reputation = targetMember.reputation > 10 ? targetMember.reputation - 10 : 0;
        } else if (severity == PunishmentSeverity.RESTRICTION) {
            targetMember.reputation = targetMember.reputation > 25 ? targetMember.reputation - 25 : 0;
        }
    }

    function _removeMember(address member, string memory reason) internal {
        require(members[member].isActive, "Member not active");
        members[member].isActive = false;
        members[member].reputation = 0;
        wasRemoved[member] = true;            // D1
        delete attestedCommitment[member];    // D1

        authNFT.burnToken(member);
        dealNFT.burnAllTokens(member);

        uint256 index = memberIndex[member] - 1;   // D7: constant time
        uint256 last = memberList.length - 1;
        if (index != last) {
            address moved = memberList[last];
            memberList[index] = moved;
            memberIndex[moved] = index + 1;
        }
        memberList.pop();
        delete memberIndex[member];

        emit MemberRemoved(member, reason);
    }

    // ----------------------------------------------------------- disclosure

    /// Anyone holding the opening may submit it once disclosure is authorised;
    /// it is accepted only if it opens the stored commitment (D6). The digest
    /// is a salted hash of the identity record held off-chain, so publishing it
    /// does not reveal the identity; the record goes to the recipients named in
    /// the DAO's rules, who check it against the digest.
    function submitOpening(address member, bytes32 identityDigest, bytes32 nonce) external {
        require(disclosureAuthorisedAt[member] != 0, "Disclosure not authorised");
        require(!identityOpened[member], "Already opened");
        require(
            keccak256(abi.encode(COMMITMENT_DOMAIN, block.chainid, address(this), identityDigest, nonce))
                == members[member].identityCommitment,
            "Opening does not match commitment"
        );
        identityOpened[member] = true;
        emit IdentityOpened(member, identityDigest, nonce, msg.sender);
    }

    /// Records, for anyone to see, that an authorised disclosure was not
    /// carried out within the opening period.
    function reportOpeningOverdue(address member) external {
        require(disclosureAuthorisedAt[member] != 0, "Disclosure not authorised");
        require(!identityOpened[member], "Already opened");
        require(!openingOverdueReported[member], "Already reported");
        require(block.timestamp > disclosureAuthorisedAt[member] + OPENING_PERIOD, "Opening period not over");
        openingOverdueReported[member] = true;
        emit OpeningOverdue(member);
    }

    // ---------------------------------------------------------------- deals

    function createDeal(
        address seller,
        string memory serviceDescription,
        uint256 deadline,
        uint256 interactionType,
        bytes32 termsHash
    ) external payable {
        require(members[msg.sender].isActive, "Buyer must be active member");
        require(members[seller].isActive, "Seller must be active member");
        require(seller != msg.sender, "Cannot deal with self");                       // D2
        require(interactionType == dealNFT.SERVICE_DEALS() || interactionType == dealNFT.HIGH_RISK_DEALS(),
            "Invalid deal category");
        require(deadline > block.timestamp, "Deadline must be in future");
        require(msg.value > 0, "Payment required");
        require(!members[msg.sender].restrictedInteractions[interactionType], "Interaction type restricted");
        require(!members[seller].restrictedInteractions[interactionType], "Seller restricted from this interaction type");

        _dealIds.increment();
        uint256 dealId = _dealIds.current();

        uint256 collateralRequired = 0;
        if (interactionType == dealNFT.HIGH_RISK_DEALS()) {
            collateralRequired = msg.value / 10; // 10% of the payment, returned to the buyer on completion
        }

        deals[dealId] = Deal({
            dealId: dealId,
            buyer: msg.sender,
            seller: seller,
            amount: msg.value,
            deadline: deadline,
            serviceDescription: serviceDescription,
            status: DealStatus.ACTIVE,
            disputeInitiator: address(0),
            interactionType: interactionType,
            termsHash: termsHash,
            collateralRequired: collateralRequired
        });

        dealNFT.mintDealToken(msg.sender, dealId, interactionType, 1);
        dealNFT.mintDealToken(seller, dealId, interactionType, 1);

        members[msg.sender].lastActivityTimestamp = block.timestamp;
        members[seller].lastActivityTimestamp = block.timestamp;
        emit DealCreated(dealId, msg.sender, seller, interactionType);
    }

    /// The seller declares delivery; the buyer then has DISPUTE_PERIOD to confirm or dispute (D3).
    function markDelivered(uint256 dealId) external {
        Deal storage deal = deals[dealId];
        require(deal.seller == msg.sender, "Only seller");
        require(deal.status == DealStatus.ACTIVE, "Deal not active");
        require(block.timestamp <= deal.deadline, "Deal expired");
        deal.status = DealStatus.DELIVERED;
        deliveredAt[dealId] = block.timestamp;
        emit DealDelivered(dealId);
    }

    function confirmDeal(uint256 dealId) external nonReentrant {
        Deal storage deal = deals[dealId];
        require(deal.buyer == msg.sender, "Only buyer");
        require(deal.status == DealStatus.DELIVERED, "Not delivered");
        _completeDeal(deal);
    }

    function claimPayment(uint256 dealId) external nonReentrant {
        Deal storage deal = deals[dealId];
        require(deal.seller == msg.sender, "Only seller");
        require(deal.status == DealStatus.DELIVERED, "Not delivered");
        require(block.timestamp > deliveredAt[dealId] + DISPUTE_PERIOD, "Challenge period not over");
        _completeDeal(deal);
    }

    function _completeDeal(Deal storage deal) internal {
        deal.status = DealStatus.COMPLETED;
        if (members[deal.seller].isActive) members[deal.seller].reputation += 5;
        if (members[deal.buyer].isActive) members[deal.buyer].reputation += 1;
        dealNFT.mintDealToken(deal.seller, deal.dealId, dealNFT.COMPLETION_RECORDS(), 1);
        dealNFT.mintDealToken(deal.buyer, deal.dealId, dealNFT.COMPLETION_RECORDS(), 1);
        _pay(deal.seller, deal.amount - deal.collateralRequired);
        if (deal.collateralRequired > 0) {
            _pay(deal.buyer, deal.collateralRequired);
        }
        emit DealCompleted(deal.dealId);
    }

    function initiateDealDispute(uint256 dealId, string memory /* reason */) external {
        Deal storage deal = deals[dealId];
        require(deal.buyer == msg.sender || deal.seller == msg.sender, "Not party to deal");
        require(
            deal.status == DealStatus.ACTIVE
                || (deal.status == DealStatus.DELIVERED && block.timestamp <= deliveredAt[dealId] + DISPUTE_PERIOD),
            "Deal cannot be disputed"
        );
        deal.status = DealStatus.DISPUTED;
        deal.disputeInitiator = msg.sender;
        dealNFT.mintDealToken(msg.sender, dealId, dealNFT.DISPUTE_RECORDS(), 1);

        // Two points from each party, returned to the party the resolution favours.
        members[deal.buyer].reputation = members[deal.buyer].reputation > 2 ? members[deal.buyer].reputation - 2 : 0;
        members[deal.seller].reputation = members[deal.seller].reputation > 2 ? members[deal.seller].reputation - 2 : 0;
        emit DisputeInitiated(dealId, msg.sender);
    }

    /// A deal the seller never delivered is refunded to the buyer after its deadline (D4).
    function refundExpired(uint256 dealId) external nonReentrant {
        Deal storage deal = deals[dealId];
        require(deal.buyer == msg.sender, "Only buyer");
        require(deal.status == DealStatus.ACTIVE, "Deal not active");
        require(block.timestamp > deal.deadline, "Deadline not passed");
        deal.status = DealStatus.REFUNDED;
        _pay(deal.buyer, deal.amount);
        emit DealRefunded(dealId);
    }

    function _resolveDispute(uint256 proposalId) internal {
        DisputeRef memory ref = disputeRefs[proposalId];
        Deal storage deal = deals[ref.dealId];
        if (deal.status != DealStatus.DISPUTED) return; // resolved by an earlier proposal
        deal.status = DealStatus.RESOLVED;
        address winner = ref.refundBuyer ? deal.buyer : deal.seller;
        if (members[winner].isActive) {
            members[winner].reputation += 2;
        }
        // Refunding the buyer returns the whole payment; paying the seller
        // includes the collateral, which a buyer who disputed without cause forfeits.
        _pay(winner, deal.amount);
        emit DisputeResolved(ref.dealId, ref.refundBuyer);
    }

    function _pay(address to, uint256 value) internal {
        (bool ok, ) = payable(to).call{value: value}("");
        require(ok, "Payment failed");
    }

    // ---------------------------------------------------------- moderation

    /// Owner-only, as in version 1: the owner role is assumed to be held by a consortium.
    function batchPunishMembers(address[] calldata targetMembers, uint256 punishmentType, string memory reason)
        external
        onlyOwner
    {
        for (uint256 i = 0; i < targetMembers.length; i++) {
            if (punishmentType == 1) {
                _penalizeReputation(targetMembers[i], PunishmentSeverity.WARNING);
            } else if (punishmentType == 2) {
                _restrictMemberInteractions(targetMembers[i], PunishmentSeverity.RESTRICTION, reason);
            }
        }
        emit BatchPunishmentExecuted(targetMembers, punishmentType);
    }

    // --------------------------------------------------------------- views

    function getMemberInfo(address member)
        external
        view
        returns (uint256 reputation, bool isActive, uint256 warningCount, bool hasHighRiskRestriction)
    {
        Member storage m = members[member];
        return (m.reputation, m.isActive, m.warningCount, m.restrictedInteractions[dealNFT.HIGH_RISK_DEALS()]);
    }

    function getDealInfo(uint256 dealId)
        external
        view
        returns (address buyer, address seller, uint256 amount, DealStatus status, uint256 interactionType, uint256 collateralRequired)
    {
        Deal storage d = deals[dealId];
        return (d.buyer, d.seller, d.amount, d.status, d.interactionType, d.collateralRequired);
    }

    function getMemberCount() external view returns (uint256) {
        return memberList.length;
    }
}

/// Soulbound membership token. Unlike version 1 it does not inherit
/// ERC721Burnable, so only the DAO can burn it (D8).
contract AuthenticationNFT is ERC721, Ownable {
    using Counters for Counters.Counter;
    Counters.Counter private _tokenIds;

    address public daoContract;
    mapping(address => uint256) public memberTokens;

    constructor(address _daoContract) ERC721("PnR Authentication", "AUTH") {
        daoContract = _daoContract;
    }

    modifier onlyDAO() {
        require(msg.sender == daoContract, "Only DAO can call");
        _;
    }

    function mintAuthenticationNFT(address to) external onlyDAO {
        require(memberTokens[to] == 0, "Member already has token");
        _tokenIds.increment();
        uint256 tokenId = _tokenIds.current();
        // _mint rather than _safeMint: the token can never be transferred, so the
        // receiver check protects nothing, and it would reject members whose
        // account carries code (an EIP-7702 smart-account delegation).
        _mint(to, tokenId);
        memberTokens[to] = tokenId;
    }

    function burnToken(address member) external onlyDAO {
        uint256 tokenId = memberTokens[member];
        require(tokenId != 0, "No token to burn");
        _burn(tokenId);
        memberTokens[member] = 0;
    }

    function transferFrom(address, address, uint256) public pure override {
        revert("Soulbound: Transfer not allowed");
    }

    function safeTransferFrom(address, address, uint256) public pure override {
        revert("Soulbound: Transfer not allowed");
    }

    function safeTransferFrom(address, address, uint256, bytes memory) public pure override {
        revert("Soulbound: Transfer not allowed");
    }

    function approve(address, uint256) public pure override {
        revert("Soulbound: Approval not allowed");
    }

    function setApprovalForAll(address, bool) public pure override {
        revert("Soulbound: Approval not allowed");
    }
}

/// ERC-1155 records of deals (version 1 called this PrivateInteractionNFT; the
/// records are public). Dispute and completion records are soulbound.
contract DealRecordNFT is ERC1155, Ownable {
    address public daoContract;

    uint256 public constant SERVICE_DEALS = 1;
    uint256 public constant HIGH_RISK_DEALS = 2;
    uint256 public constant DISPUTE_RECORDS = 3;
    uint256 public constant COMPLETION_RECORDS = 4;
    uint256 public constant REPUTATION_TOKENS = 5;

    mapping(uint256 => bool) public soulboundTokens;
    mapping(uint256 => mapping(address => uint256)) public dealTokens;

    constructor(address _daoContract) ERC1155("") {
        daoContract = _daoContract;
        soulboundTokens[DISPUTE_RECORDS] = true;
        soulboundTokens[COMPLETION_RECORDS] = true;
    }

    modifier onlyDAO() {
        require(msg.sender == daoContract, "Only DAO can call");
        _;
    }

    function mintDealToken(address to, uint256 dealId, uint256 tokenType, uint256 amount) external onlyDAO {
        _mint(to, tokenType, amount, "");
        dealTokens[tokenType][to] = dealId;
    }

    function burnAllTokens(address member) external onlyDAO {
        for (uint256 tokenType = 1; tokenType <= 5; tokenType++) {
            uint256 balance = balanceOf(member, tokenType);
            if (balance > 0) {
                _burn(member, tokenType, balance);
            }
        }
    }

    function safeTransferFrom(address from, address to, uint256 id, uint256 amount, bytes memory data) public override {
        require(!soulboundTokens[id], "Soulbound: Transfer not allowed");
        super.safeTransferFrom(from, to, id, amount, data);
    }

    function safeBatchTransferFrom(
        address from,
        address to,
        uint256[] memory ids,
        uint256[] memory amounts,
        bytes memory data
    ) public override {
        for (uint256 i = 0; i < ids.length; i++) {
            require(!soulboundTokens[ids[i]], "Soulbound: Transfer not allowed");
        }
        super.safeBatchTransferFrom(from, to, ids, amounts, data);
    }
}
