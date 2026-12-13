# P2N-DAO: contracts, data and analysis

Code and data for *P2N-DAO: A Pseudonymous Dual-NFT DAO Model with Conditional
Identity Disclosure for the Punishment not Reward Blockchain Architecture* by
Talgar Bayan and Richard Banach.

P2N-DAO is a DAO model for the Punishment not Reward (PnR) blockchain
architecture, in which good conduct rests on reputation and graduated sanctions
instead of token rewards. It uses two kinds of token. A soulbound ERC-721 token,
issued after identity verification, gives each verified address one vote, and
ERC-1155 tokens record the deals and disputes between members. A member's real
identity stays off-chain behind a hash commitment, and the contract accepts its
opening only after the members have voted for removal with disclosure.

This repository holds the source of the deployed contracts, the scripts that
deployed and ran them, the data of the live runs, the scripts that rebuild the
measured results and the figures, and a Foundry harness for gas measurements.

**Names.** The model was called "PnR DAO" in earlier versions. The contract on
Base carries the name it was deployed under, `PnRDAOv2`. The deployed sources are
kept exactly as they were verified, so the earlier name remains in them and in
the tag of the identity commitments. This repository was called `PnR_DAO` until
December 2026, and links to the old address lead here.

## Deployment (Base Mainnet, chain ID 8453)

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

### Standard governor for comparison

A standard OpenZeppelin 4.9.6 governor (`scalability/src/GovernorBaseline.sol`)
was deployed on Base on 12 December 2026 with `deployment/governor/run.sh` and
run with the same four accounts: four admissions (a mint and a delegation each),
one proposal, four votes and one execution, which makes 14 transactions after the
two deployments. Both contracts are verified on Sourcify
(exact match).

| Contract | Address |
|---|---|
| `GovernorBaseline` | [`0x8447b57Fe489dCB66B033a14f99554e540c4911C`](https://repo.sourcify.dev/8453/0x8447b57Fe489dCB66B033a14f99554e540c4911C) |
| `MemberVotesNFT` (ERC721Votes) | [`0x727429ce619CE4c35cBB694444a35CFeddca1F5D`](https://repo.sourcify.dev/8453/0x727429ce619CE4c35cBB694444a35CFeddca1F5D) |

### Prototype

A prototype (`contracts/PnRDAO.sol`) ran 22 transactions on Base on 22 June 2026
at [`0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD`](https://basescan.org/address/0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD#code).
It lacks the buyer's confirmation, dispute resolution, refunds and checked
disclosure of the present contract, and no result is based on it.

## Layout

```
contracts/PnRDAOv2.sol    the P2N-DAO contracts as deployed (DAO contract, AuthenticationNFT, DealRecordNFT)
contracts/PnRDAO.sol      the prototype of June 2026
deployment/v2/            scripts that deployed the contract and ran its lifecycle; transactions.csv
deployment/governor/      script that deployed and ran the standard governor; transactions.csv
data/
  base_live/              the live runs rebuilt from their receipts: gas, L2 and L1 fees, paid and
                          typical price; per-operation summaries; cost over the 2026 fee samples
  base_fees/              Base fee market and Ethereum base fee, sampled once a day, 1 Jan to 11 Dec 2026
  scalability/            gas against DAO size, governor comparison, decision cost
  eth_usd_daily.csv       daily ETH close (Coinbase Exchange, UTC)
  moonwell_votes.csv      137 votes of a production DAO on Base, 2 to 10 Dec 2026
analysis/                 Python scripts
scalability/              Foundry harness: tests of the contract's rules, replay of the live runs,
                          scaling sweep, standard-governor comparison
figures/                  created by the figure scripts (not tracked)
```

## Reproducing the results

Python 3.10 or later, `pip install -r requirements.txt`, then from `analysis/`:

| Script | Reads | Writes |
|---|---|---|
| `fetch_prices.py` | Coinbase Exchange public API | `data/eth_usd_daily.csv` |
| `base_live_costs.py [--governor \| --prototype]` | transaction hashes; receipts, blocks, fee history and L1 fee oracle on Base | `data/base_live/*_transactions_enriched.csv`, `*_cost_summary.csv`, `*_l1_projection.csv` (the same gas at the Ethereum base fee in the receipts) |
| `base_fee_history.py` | Base fee history and L1 fee oracle (about 30 minutes from scratch) | `data/base_fees/base_fee_samples.csv`, `data/base_live/pnr_cost_distribution.csv` |
| `decision_cost.py` | harness results, live run, fee samples | `data/scalability/decision_cost.csv` |
| `moonwell_votes.py [--refresh]` | `data/moonwell_votes.csv`; receipts on Base | the same file |
| `fig1_architecture.py`, `fig2_protocol.py`, `fig3_gas.py`, `fig4_fees.py`, `fig5_scalability.py` | the CSVs above | `figures/Fig1` to `Fig5`, PDF and PNG |

Each script that reads from the network saves what it read under `data/`, so the
figures and the decision costs can be rebuilt offline from the committed files.
Every transaction hash can be checked on BaseScan.

For the gas harness see [`scalability/README.md`](scalability/README.md)
(`forge test`).

## Data notes

- **Live runs.** All runs were sent from wallets controlled by the authors, and
  the identity records are synthetic. The fee "paid" includes the priority fee
  the wallet or node chose; the "typical" fee prices the same gas at the block's
  base fee plus its median priority fee.
- **One failed transaction.** In the governor run, the first attempt of
  "delegate C" ran out of gas because the RPC node estimated its gas from a block
  before the preceding mint. It was repeated. The failed attempt is kept in
  `deployment/governor/transactions.csv` (status 0) and left out of the cost tables.
- **Ethereum fees.** The fee on Ethereum Mainnet is the same gas at Ethereum's
  base fee of the same moment, as the Base fee oracle or the receipt records it,
  without a priority fee. It is a lower bound.

## Scope

The contracts are research prototypes and have not been audited.
`batchPunishMembers` and `setVerifier` are owner-only and `attest` is
verifier-only; in this deployment the owner and the verifier are the same
account.

## Licence

Released under the [MIT License](LICENSE). The ETH prices in
`data/eth_usd_daily.csv` come from the public API of Coinbase Exchange.

## Citation

For the code and data in this repository:

```bibtex
@misc{bayan2026p2ndao,
  title        = {{P2N-DAO}: contracts, data and analysis},
  author       = {Bayan, Talgar and Banach, Richard},
  year         = {2026},
  howpublished = {\url{https://github.com/tbayan/P2N-DAO}}
}
```

An earlier version of the model is described in a preprint, which keeps its
original title:

```bibtex
@article{bayan2024privacy,
  title   = {A Privacy-Preserving DAO Model Using NFT Authentication for the Punishment not Reward Blockchain Architecture},
  author  = {Bayan, Talgar and Banach, Richard},
  journal = {arXiv preprint arXiv:2405.13156},
  year    = {2024},
  doi     = {10.48550/arXiv.2405.13156}
}
```
