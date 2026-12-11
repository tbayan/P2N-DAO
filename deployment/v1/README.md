# Earlier deployment (22 June 2026)

The earlier contract (`contracts/PnRDAO.sol`) was deployed from Remix on 22 June
2026 and verified on BaseScan and Sourcify (exact match):

| Contract | Address |
|---|---|
| `PnRDAO` | `0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD` |
| `AuthenticationNFT` | `0x6148F08e317Ee06a2Fac8dAc4232b6f715Df273f` |
| `PrivateInteractionNFT` | `0x5D67a6F56c86a11fE83265bD5a94835551202262` |

Its 22 transactions are in `data/base_live/pnr_base_transactions.csv`.
The two proposals they left open (a warning and a restriction) were executed on
10 December 2026 with `execute_open_proposals.sh`; the two receipts are in
`transactions.csv` (47,853 and 57,912 gas).

`fork_checks.sh` runs, against a local fork of Base mainnet at block 64,633,276
with the live contract and its state, the behaviours of this contract that the
current one changes; nothing is sent to the real chain. `fork_checks.log` is its
output. `execute_open_proposals.sh` uses the helpers and key file of
`deployment/v2`.
