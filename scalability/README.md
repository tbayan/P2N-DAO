# Gas scaling harness

Measures how the gas cost of each PnR DAO governance operation behaves as the
membership grows. The contracts under test are byte-identical to the ones
deployed and source-verified on Base mainnet at
[`0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD`](https://basescan.org/address/0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD#code).

The live deployment gives real fees but only for the sizes a mainnet run can
reach. This harness answers the complementary question: does any operation get
more expensive as the DAO grows?

## Running it

```
npm install                 # OpenZeppelin 4.9.6, the version the live contract uses
forge test --match-test test_GasScaling
```

Results are written to `out/scalability_gas.csv` and plotted by
`../Analysis/plot_scalability.py`, which writes
`../paper/figure6_scalability.png`.

Requires [Foundry](https://getfoundry.sh). `foundry.toml` pins solc 0.8.19,
optimizer runs 200 and the Cancun EVM, matching the deployment.

## What it measures

Three experiments, all in `test/Scalability.t.sol`:

1. **Size sweep.** Builds a DAO of 10, 50, 100, 250, 500 and 1000 members and
   times every operation at each size, including `executeProposal` for a
   removal whose target sits at the tail of `memberList` (the worst case for
   the scan in `_removeMember`) and at a fixed early index (the best case).
2. **Batch sweep.** `batchPunishMembers` over 1 to 100 members, for both
   punishment types, against the cost of the same punishments as separate
   transactions.
3. **Concurrency sweep.** Proposal creation and voting with 1, 10, 50 and 200
   proposals open at once.

## Two things to know about the numbers

**Cold state.** A Foundry test runs as a single transaction, so storage that a
real transaction would touch for the first time would be priced at the warm
rate. Every measurement therefore calls `vm.cool` on the three contracts first,
so each one starts from the access-list state a real transaction starts from
(EIP-2929: 2,100 for a first storage read, 2,600 for a first account touch).

**Execution gas.** `gasleft()` measures execution only. Add the 21,000 intrinsic
cost of a transaction to compare against a receipt. On that basis the harness
reproduces the eight operation costs measured on Base to a mean absolute
deviation of 5.6% — `simulateDKYC` lands at 46,323 against 46,212 on-chain. The
residual is calldata content: the harness passes its own argument strings.
