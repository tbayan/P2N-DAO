# PnR DAO: contracts, data and analysis

Research artefact for *A Privacy-Preserving DAO Model Using NFT Authentication
for the Punishment not Reward Blockchain Architecture* (preprint
arXiv:2405.13156).

The PnR DAO is a governance design in which cooperation rests on reputation and
graduated sanctions rather than token rewards. A soulbound ERC-721 token, issued
after identity verification, gives each verified address one vote; ERC-1155
tokens record deals between members; and each member's identity is represented
on-chain by a commitment that governance can vote to disclose.

This repository holds the deployed contract source, the on-chain data, the
scripts that rebuild every table and figure in the paper from the chain, and a
Foundry harness for gas measurements.

## Deployment (Base mainnet, chain ID 8453)

The contract in `contracts/PnRDAOv2.sol` was deployed on 10 December 2026 with
the scripts in `deployment/v2/` and is verified on Sourcify (exact match).
Compiler: Solidity 0.8.19, optimiser on (200 runs), OpenZeppelin 4.9.6. The two
token contracts are created by the DAO contract's constructor.

| Contract | Address |
|---|---|
| DAO contract (`PnRDAOv2`) | [`0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3`](https://repo.sourcify.dev/8453/0x369e77E8C6dB4b6152ec38Ee6a60E54482E155B3) |
| `AuthenticationNFT` (soulbound ERC-721) | [`0x52BBC8831fD2D90AaBc67144AAa392FcBE5FD132`](https://repo.sourcify.dev/8453/0x52BBC8831fD2D90AaBc67144AAa392FcBE5FD132) |
| `DealRecordNFT` (ERC-1155 deal records) | [`0x1366a553C161eFeB49b4dB71B3954D88757B580a`](https://repo.sourcify.dev/8453/0x1366a553C161eFeB49b4dB71B3954D88757B580a) |

The voting period and the challenge period are 24 hours, so the whole lifecycle
runs in two sessions one day apart: admission with identity commitments, deals
(confirmed, claimed after silence, disputed and resolved by vote, refunded after
the deadline), punishment, and a removal by vote followed by an opening that the
contract checks against the stored commitment. Session 1 (31 transactions) ran
on 10 December 2026 and session 2 on 11 December; every transaction is in
`deployment/v2/transactions.csv`. The identities are synthetic test records.

Deal records are not confidential: parties, amounts, descriptions and states are
in public storage, and votes are recorded in the clear. What the design keeps
off-chain is a member's real identity.

### Earlier deployment

An earlier contract (`contracts/PnRDAO.sol`) was deployed on 22 June 2026 and
used for 22 transactions that day; it is verified on BaseScan and Sourcify:

| Contract | Address |
|---|---|
| `PnRDAO` | [`0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD`](https://basescan.org/address/0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD#code) |
| `AuthenticationNFT` | [`0x6148F08e317Ee06a2Fac8dAc4232b6f715Df273f`](https://basescan.org/address/0x6148F08e317Ee06a2Fac8dAc4232b6f715Df273f) |
| `PrivateInteractionNFT` | [`0x5D67a6F56c86a11fE83265bD5a94835551202262`](https://basescan.org/address/0x5D67a6F56c86a11fE83265bD5a94835551202262) |

It implements an earlier form of the model, without the buyer's confirmation,
dispute resolution, refunds or checked disclosure of the current contract, and
its transactions are used only to compare costs. `deployment/v1/` holds its
addresses, a script that records its behaviour on a fork of Base, and the
receipts of its two proposals, executed in December 2026.

## Layout

```
contracts/PnRDAOv2.sol        the deployed contract (DAO contract, AuthenticationNFT, DealRecordNFT)
contracts/PnRDAO.sol          the earlier contract (22 June 2026)
deployment/v2/                scripts that deployed the contract and ran its lifecycle; transactions.csv
deployment/v1/                the earlier deployment: addresses, fork script and log, two receipts
data/
  baseline/                   100 governance votes of MakerDAO, Compound, Uniswap (Ethereum)
                              and Arbitrum DAO (Arbitrum One): explorer exports, records rebuilt
                              from receipts, per-DAO statistics; one Polygon block kept for provenance
  base_live/                  PnR DAO transactions on Base, rebuilt from receipts (gas, L2 and
                              L1 fees, paid and typical price), per-operation summaries
  base_fees/                  Base fee market sampled every second day, 14 Mar 2024 to 30 Nov 2026
  prices/                     daily ETH and POL prices (Etherscan export; Coinbase Exchange candles)
  scalability/                gas against DAO size, governor comparison, decision cost
analysis/                     Python scripts (matplotlib, numpy; everything else is standard library)
figures/                      created when the plotting scripts run (not tracked)
scalability/                  Foundry harness: tests of the contract's rules, scaling sweep,
                              standard-governor comparison
```

## Reproducing the results

Python 3.10 or later, `pip install -r requirements.txt`, then from `analysis/`:

| Script | Reads | Writes |
|---|---|---|
| `fetch_prices.py` | Coinbase Exchange public API | `data/prices/*_coinbase.csv` |
| `baseline_costs.py [--refresh]` | explorer exports; receipts and blocks from public RPC | `data/baseline/baseline_transactions_enriched.csv`, `summary_statistics.csv`, `figures/fig2_vote_costs.pdf` |
| `base_live_costs.py [--v2]` | transaction hashes; receipts, blocks, fee history, L1 fee oracle on Base | `data/base_live/*_transactions_enriched.csv`, `*_cost_summary.csv` |
| `base_fee_history.py` | Base fee history and L1 fee oracle (about 20 minutes) | `data/base_fees/base_fee_samples.csv`, `data/base_live/pnr_cost_distribution.csv` |
| `decision_cost.py` | harness output, fee samples | `data/scalability/decision_cost.csv` |
| `plot_base_costs.py`, `plot_fee_history.py`, `plot_scalability.py`, `architecture_figure.py` | the CSVs above | `figures/` |

Each script that touches the network writes what it read under `data/`, so the
tables and figures can be rebuilt offline from the committed files. Every
transaction hash can be checked on Etherscan, Arbiscan or BaseScan.

For the gas harness see [`scalability/README.md`](scalability/README.md)
(`forge test`).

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
- **Live runs.** Both runs were sent from wallets controlled by the authors.
  The fee "paid" includes the priority fee the wallet or node chose; the
  "typical" fee prices the same gas at the block's base fee plus its median
  priority fee. In the earlier run the commitments passed to `joinDAO` were
  placeholder values (each member's address).

## Scope

The contracts are research prototypes and have not been audited.
`batchPunishMembers` and `setVerifier` are owner-only and `attest` is
verifier-only; in this deployment the owner and the verifier are the same
account.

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
