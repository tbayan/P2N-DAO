# PnR DAO: contracts, data and analysis

Research artefact for *A Privacy-Preserving DAO Model Using NFT Authentication
for the Punishment not Reward Blockchain Architecture* (Bayan and Banach; journal
preprint arXiv:2405.13156).

The PnR DAO is a governance design in which cooperation rests on reputation and
graduated sanctions rather than token rewards. A soulbound ERC-721 token, issued
after identity verification, gives each verified address one vote; ERC-1155
tokens record deals between members; and each member's identity is represented
on-chain by a commitment that governance can vote to disclose.

This repository holds the deployed contract source, the on-chain data, the
scripts that rebuild every table and figure in the paper from the chain, and a
Foundry harness for gas measurements.

## Live deployments (Base mainnet, chain ID 8453)

Version 1, deployed 22 June 2026:

| Contract | Address |
|---|---|
| `PnRDAO` (governance) | [`0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD`](https://basescan.org/address/0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD#code) |
| `AuthenticationNFT` (soulbound ERC-721) | [`0x6148F08e317Ee06a2Fac8dAc4232b6f715Df273f`](https://basescan.org/address/0x6148F08e317Ee06a2Fac8dAc4232b6f715Df273f) |
| `PrivateInteractionNFT` (ERC-1155 deal records) | [`0x5D67a6F56c86a11fE83265bD5a94835551202262`](https://basescan.org/address/0x5D67a6F56c86a11fE83265bD5a94835551202262) |

Version 2 (`contracts/PnRDAOv2.sol`), which corrects the defects listed below,
was deployed on 10 December 2026 with the scripts in `deployment/v2/` and is
verified on Sourcify (exact match). Its voting and challenge periods are 24
hours (7 and 3 days in version 1), so that its lifecycle runs in two sessions
one day apart; every other parameter is as in version 1.

| Contract | Address |
|---|---|
| `PnRDAOv2` (governance) | [`0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3`](https://repo.sourcify.dev/8453/0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3) |
| `AuthenticationNFT` (soulbound ERC-721) | [`0x52BBC8831fD2D90AaBc67144AAa392FcBE5FD132`](https://repo.sourcify.dev/8453/0x52BBC8831fD2D90AaBc67144AAa392FcBE5FD132) |
| `DealRecordNFT` (ERC-1155 deal records) | [`0x1366a553C161eFeB49b4dB71B3954D88757B580a`](https://repo.sourcify.dev/8453/0x1366a553C161eFeB49b4dB71B3954D88757B580a) |

Session 1 (31 transactions) ran on 10 December 2026; session 2 runs on 11
December. Every transaction is in `deployment/v2/transactions.csv`.

The version-1 source is verified on BaseScan and on
[Sourcify](https://repo.sourcify.dev/8453/0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD)
(exact match of runtime and creation bytecode) and is byte-identical to
[`contracts/PnRDAO.sol`](contracts/PnRDAO.sol). Compiler: Solidity 0.8.19,
optimiser on (200 runs), OpenZeppelin 4.9.6. The two token contracts are created
by the `PnRDAO` constructor.

Despite its name, `PrivateInteractionNFT` does not hide deal data: parties,
amounts, descriptions and states are in public storage. What the design keeps
off-chain is a member's real identity.

## Layout

```
contracts/PnRDAO.sol          version 1, deployed and verified (PnRDAO, AuthenticationNFT, PrivateInteractionNFT)
contracts/PnRDAOv2.sol        version 2, correcting D1-D8 below (24-hour periods); deployed and verified on Base
deployment/v1/                v1 addresses; script and log reproducing D1-D8 on a fork of Base;
                              receipts of the two v1 proposals executed in December 2026
deployment/v2/                runbook and scripts to deploy v2 and run its lifecycle on Base
data/
  baseline/                   100 governance votes of MakerDAO, Compound, Uniswap (Ethereum)
                              and Arbitrum DAO (Arbitrum One): explorer exports, records rebuilt
                              from receipts, per-DAO statistics; one Polygon block kept for provenance
  base_live/                  the 22 PnR DAO transactions on Base, rebuilt from receipts
                              (gas, L2 and L1 fees, paid and typical price), per-operation summary
  base_fees/                  Base fee market sampled every second day, 14 Mar 2024 to 30 Nov 2026
  prices/                     daily ETH and POL prices (Etherscan export; Coinbase Exchange candles)
  scalability/                gas against DAO size, governor comparison, decision cost
analysis/                     Python scripts (matplotlib, numpy; everything else is standard library)
figures/                      every figure, as generated
scalability/                  Foundry harness: scaling sweep and standard-governor comparison
```

## Reproducing the results

Python 3.10 or later, `pip install -r requirements.txt`, then from `analysis/`:

| Script | Reads | Writes |
|---|---|---|
| `fetch_prices.py` | Coinbase Exchange public API | `data/prices/*_coinbase.csv` |
| `baseline_costs.py [--refresh]` | explorer exports; receipts and blocks from public RPC | `data/baseline/baseline_transactions_enriched.csv`, `summary_statistics.csv`, `figures/figure1_cost_comparison.png` |
| `base_live_costs.py` | 22 hashes; receipts, blocks, fee history, L1 fee oracle on Base | `data/base_live/base_live_transactions_enriched.csv`, `base_live_cost_summary.csv` |
| `base_fee_history.py` | Base fee history and L1 fee oracle (about 20 minutes) | `data/base_fees/base_fee_samples.csv`, `data/base_live/pnr_cost_distribution.csv` |
| `decision_cost.py` | harness output, fee samples | `data/scalability/decision_cost.csv` |
| `plot_base_costs.py`, `plot_fee_history.py`, `plot_scalability.py`, `architecture_figure.py` | the CSVs above | `figures/` |

Each script that touches the network writes what it read under `data/`, so the
tables and figures can be rebuilt offline from the committed files. Every
transaction hash can be checked on Etherscan, Arbiscan or BaseScan.

For the gas harness see [`scalability/README.md`](scalability/README.md)
(`forge test --match-test test_GasScaling`,
`forge test --match-test test_GovernorBaseline`, and
`forge test --match-contract PnRDAOv2Test` for version 2).

## Data notes

- **Baseline dates and prices (corrected December 2026).** An earlier version
  of the baseline script dated the Ethereum votes from the explorer's relative
  "Age" column against a fixed reference date (15 March 2024) and converted
  Polygon fees at a fixed 1 USD per POL. The votes were in fact cast between
  June 2024 and September 2025. The current script takes every date from the
  block timestamp and prices every fee at the ETH or POL price of its own day;
  all 150 fees agree with the explorer exports.
- **Polygon.** `polygon_block_77712841_txs.csv` holds 50 general transactions
  from a single Polygon PoS block. They are not governance votes and are not
  used in the comparison.
- **Live run.** The 22 transactions were sent on 22 June 2026 from three
  wallets controlled by the authors. The fee "paid" includes a priority fee set
  by the wallet; the "typical" fee prices the same gas at the block's base fee
  plus its median priority fee. In that run the identity and privacy
  commitments passed to `joinDAO` were placeholder values (each member's
  address), not commitments to real identities.

## Known issues in the deployed contract

The contract is a research prototype and has not been audited. The following
behaviours were reproduced against a local fork of Base mainnet (block
64,633,276) and are described in the paper:

1. Removal does not clear an address's verified status, so a removed member
   can rejoin from the same address.
2. A member can create a deal with itself and, by completing it, raise its own
   reputation.
3. The seller completes a deal and receives the payment without the buyer's
   confirmation.
4. There is no dispute resolution, refund or expiry function: the payment of a
   disputed or abandoned deal stays locked.
5. `executeProposal` does not check that a proposal exists, so a future
   proposal identifier can be executed in advance and then never executed.
6. The vote-triggered disclosure emits an event but receives and checks no
   commitment opening; the owner-only `emergencyIdentityReveal` publishes a
   string of the owner's choosing for any inactive address, without a vote.
7. `_removeMember` scans the member list; since Base adopted the EIP-7825
   per-transaction gas cap (16,777,216 gas, 28 May 2026), removing a member at
   the end of the list cannot be executed once the DAO has more than 6,522
   members.
8. The membership token inherits a public `burn` function. A member who burns
   its own token stays an active member, and every removal proposal against it
   then reverts.

`deployment/v1/fork_checks.sh` reproduces all eight. Version 2
(`contracts/PnRDAOv2.sol`) corrects them; its test suite is
`scalability/test/PnRDAOv2.t.sol`.

`simulateDKYC`, `batchPunishMembers` and `emergencyIdentityReveal` are
owner-only, and votes are recorded in the clear.

## Citation

```bibtex
@article{bayan2024privacy,
  title   = {A Privacy-Preserving DAO Model Using NFT Authentication for the Punishment not Reward Blockchain Architecture},
  author  = {Bayan, Talgar and Banach, Richard},
  journal = {arXiv preprint arXiv:2405.13156},
  year    = {2024},
  doi     = {10.48550/arXiv.2405.13156}
}
```
