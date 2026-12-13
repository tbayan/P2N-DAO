# Gas harness

Foundry tests for the P2N-DAO contract (`PnRDAOv2`) deployed on Base Mainnet at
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

**`test/Replay.t.sol`** (`forge test --match-contract ReplayTest`) replays the 37
transactions of the live run (`live/run.txt`: sender, value, block timestamp,
calldata and gas, read from Base) against the contract at its live address, and
fails unless the gas of every one equals its receipt. It is the check on which
the measurements below rest. `test/ReplayGovernor.t.sol` does the same for the 14
transactions of the standard governor (`live/governor_run.txt`).

**`test/Scalability.t.sol`** (`forge test --match-test test_GasScaling`) runs
three experiments and writes `out/scalability_gas.csv` (copied to
`../data/scalability/`), plotted by `../analysis/fig5_scalability.py`:

1. **Size sweep.** Eighteen operations in a DAO of 10, 50, 100, 250, 500 and
   1000 members. Each costs the same at every size, to the gas unit.
2. **Batch sweep.** `batchPunishMembers` over 1 to 100 members, for both
   punishment types, against the same punishments as separate transactions.
3. **Concurrency sweep.** Proposal creation and voting with 1, 10, 50 and 200
   proposals open at once.

**`test/RemovalCost.t.sol`** shows what a removal costs besides its fixed part:
burning the member's deal tokens and moving the last member into its place.

**`test/GovernorBaseline.t.sol`** (`forge test --match-test test_GovernorBaseline`)
compares, in a local test, P2N-DAO with `src/GovernorBaseline.sol`, an OpenZeppelin
4.9.6 governor with one ERC721Votes membership token per member, a quorum of half the
membership and no timelock, over the same lifecycle on a 10-member DAO. It
writes `out/governor_baseline_gas.csv` (copied to `../data/scalability/`). Its
values equal those of the live runs except for the first proposal of P2N-DAO,
which depends on its text, the first mint, and the execution in the governor,
which costs 681 gas more with ten members than with four.

## How gas is measured

`foundry.toml` sets `isolate = true`, so every call from a test runs as its own
transaction. Its gas then includes the 21,000 intrinsic cost, the calldata cost
and the storage refunds, and starts from cold storage, as in a receipt
(`test/TxGas.sol`).
