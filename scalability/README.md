# Gas harness

Foundry tests for the PnR DAO contract deployed on Base mainnet at
[`0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3`](https://repo.sourcify.dev/8453/0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3).
`src/PnRDAOv2.sol` is a copy of `../contracts/PnRDAOv2.sol`; the deployment
script refuses to run if the two differ.

## Running it

```
npm install                 # OpenZeppelin 4.9.6, the version the contract uses
forge test
```

Requires [Foundry](https://getfoundry.sh). `foundry.toml` pins solc 0.8.19 and
optimizer runs 200. Solidity 0.8.19 compiles for the Paris EVM at most, which is
the target recorded in the verified deployment; the tests themselves run on a
Cancun EVM.

## What it contains

**`test/PnRDAOv2.t.sol`** checks the rules of the contract: admission only with
the commitment the verifier attested; no rejoining or re-attestation after
removal; no deal with oneself; payment only on the buyer's confirmation, after
an unanswered challenge period, or by a resolution vote; refund of an
undelivered deal after its deadline; execution only of an existing proposal;
disclosure only after a passed vote and only with an opening that matches the
commitment, and an overdue opening recorded; removal at the same cost at 300
members as at 10; and a membership token that only the DAO can burn.

**`test/DisclosureFindings.t.sol`** states, as scenario and fuzz tests, behaviours
of the voting rule and the disclosure path that a description of the contract
must respect: the quorum counts votes against as well as for; accounts admitted
during a vote can take part in it; a removal without disclosure executed first
leaves nothing to disclose; a late opening is still accepted; one commitment can
be attested for two addresses; an opening made for another deployment is
rejected; and only the committed opening, after authorisation, is accepted.

**`test/DisclosureInvariant.t.sol`** (`forge test --match-contract DisclosureInvariant`)
is a stateful property test: random sequences of admissions, proposals, votes,
executions, openings and overdue reports, checked against six invariants of the
disclosure life cycle (an identity is marked as opened only after authorisation
and only with the stored commitment's opening; authorisation only with removal;
removal is final; a member's commitment never changes after joining; an overdue
report only after the opening period; the member count matches the active set).

**`test/Scalability.t.sol`** (`forge test --match-test test_GasScaling`) runs
three experiments and writes `out/scalability_gas.csv` (copied to
`../data/scalability/`), plotted by `../analysis/plot_scalability.py` as
`../figures/fig5_scalability.png`:

1. **Size sweep.** Builds a DAO of 10, 50, 100, 250, 500 and 1000 members and
   measures every operation at each size, including the removal of the member
   at the end of the list with disclosure, the removal of an early member, and
   the opening of a commitment.
2. **Batch sweep.** `batchPunishMembers` over 1 to 100 members, for both
   punishment types, against the cost of the same punishments as separate
   transactions.
3. **Concurrency sweep.** Proposal creation and voting with 1, 10, 50 and 200
   proposals open at once.

**`test/GovernorBaseline.t.sol`** (`forge test --match-test test_GovernorBaseline`)
compares the PnR DAO with `src/GovernorBaseline.sol`, an OpenZeppelin 4.9.6
governor built from the Wizard pattern (GovernorSettings, GovernorCountingSimple,
GovernorVotes, GovernorVotesQuorumFraction at 50%, no timelock) with an
ERC721Votes membership token, so that each member has one vote. It has no
identity verification, soulbound restriction, reputation or punishment. Both
systems run through the same lifecycle on a 10-member DAO. The test writes
`out/governor_baseline_gas.csv` (copied to `../data/scalability/`).

## Two things to know about the numbers

**Cold state.** A Foundry test runs as a single transaction, so storage that a
real transaction would touch for the first time would be priced at the warm
rate. Every measurement therefore calls `vm.cool` on the three contracts first,
so each one starts from the access-list state a real transaction starts from
(EIP-2929: 2,100 for a first storage read, 2,600 for a first account touch).

**Execution gas.** In the scaling sweep, `gasleft()` measures execution only;
add the 21,000 intrinsic cost of a transaction to compare against a receipt.
The governor comparison records the gas a transaction would be charged:
execution gas plus the 21,000 intrinsic cost plus the calldata cost of the
exact encoded call (EIP-2028).
