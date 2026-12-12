// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

// A standard OpenZeppelin governor, built from the same library version as the
// PnR DAO (4.9.6), as a like-for-like baseline: one membership NFT per member,
// one vote per NFT, quorum of half the membership, no proposal threshold and
// no timelock. It has none of
// the PnR mechanisms: no identity verification, no soulbound restriction, no
// reputation and no punishment.

import "@openzeppelin/contracts@4.9.6/governance/Governor.sol";
import "@openzeppelin/contracts@4.9.6/governance/extensions/GovernorSettings.sol";
import "@openzeppelin/contracts@4.9.6/governance/extensions/GovernorCountingSimple.sol";
import "@openzeppelin/contracts@4.9.6/governance/extensions/GovernorVotes.sol";
import "@openzeppelin/contracts@4.9.6/governance/extensions/GovernorVotesQuorumFraction.sol";
import "@openzeppelin/contracts@4.9.6/token/ERC721/extensions/ERC721Votes.sol";
import "@openzeppelin/contracts@4.9.6/access/Ownable.sol";
import "@openzeppelin/contracts@4.9.6/utils/cryptography/EIP712.sol";

/// Membership NFT with vote checkpoints (OpenZeppelin Wizard pattern, 4.9).
contract MemberVotesNFT is ERC721, Ownable, EIP712, ERC721Votes {
    uint256 private nextId;

    constructor() ERC721("Member", "MBR") EIP712("Member", "1") {}

    function safeMint(address to) external onlyOwner {
        _safeMint(to, ++nextId);
    }

    function _afterTokenTransfer(address from, address to, uint256 firstTokenId, uint256 batchSize)
        internal
        override(ERC721, ERC721Votes)
    {
        super._afterTokenTransfer(from, to, firstTokenId, batchSize);
    }
}

/// OpenZeppelin Governor (Wizard pattern, 4.9). The voting period is in blocks
/// because ERC721Votes uses the block-number clock; its length does not change
/// the gas of any operation measured here.
contract GovernorBaseline is Governor, GovernorSettings, GovernorCountingSimple, GovernorVotes, GovernorVotesQuorumFraction {
    /// The voting period is counted in blocks. It is a stored setting, so its
    /// value does not change the gas of any operation.
    constructor(IVotes token, uint256 votingPeriodBlocks)
        Governor("GovernorBaseline")
        GovernorSettings(0, votingPeriodBlocks, 0)
        GovernorVotes(token)
        GovernorVotesQuorumFraction(50)
    {}

    function votingDelay() public view override(IGovernor, GovernorSettings) returns (uint256) {
        return super.votingDelay();
    }

    function votingPeriod() public view override(IGovernor, GovernorSettings) returns (uint256) {
        return super.votingPeriod();
    }

    function quorum(uint256 blockNumber) public view override(IGovernor, GovernorVotesQuorumFraction) returns (uint256) {
        return super.quorum(blockNumber);
    }

    function proposalThreshold() public view override(Governor, GovernorSettings) returns (uint256) {
        return super.proposalThreshold();
    }
}
