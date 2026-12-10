# PnR DAO v2 on Base mainnet: runbook

`contracts/PnRDAOv2.sol` corrects the defects D1–D8 of the version-1 contract
(see the main README). This folder holds everything needed to deploy it on Base
mainnet and run its full lifecycle as real transactions: admission, deals
(confirmed, claimed after silence, disputed and resolved by vote, refunded after
expiry), punishment, and a removal with verified identity disclosure.

The voting period and the challenge period of version 2 are both 24 hours
(version 1: 7 and 3 days), so the whole lifecycle runs in two sessions one day
apart. The two constants occupy the same bytes of code as in version 1, and no
operation costs a different amount of gas because of them.

The scripts use [Foundry](https://getfoundry.sh) (`forge`, `cast`). They were
rehearsed end to end on a local fork of Base mainnet before any real use: the
deployment plus 37 transactions, about 11.7 million gas in all, which is about
0.0001 ETH at the Base base fee of 10 December 2026, before the small L1 data
fee.

## A. Accounts and funds

1. Use four **plain** accounts on Base. Do not upgrade any of them to a
   "smart account" (EIP-7702 delegation): deal records are ERC-1155 tokens,
   minted with the standard's receiver check, which an upgraded account may
   reject.
   - A: deployer, owner, verifier, custodian of openings, and a member
   - B, C: members (C is removed with disclosure in session 2)
   - D: member (a new account is fine)
2. In your wallet, select the **Base** network (chain ID 8453).
3. From A, send about 0.0005 ETH to each of B, C and D **on Base**. Keep the
   rest on A, which pays for the deployment.
4. Copy `env.example` to `.env.local` and fill in the four private keys.
   `.env.local` is git-ignored. Never share it, paste it anywhere, or commit it.

## B. Deploy

```
cd deployment/v2
./deploy.sh              # deploys from A and verifies the source on Sourcify
```

The script writes the new address into `DAO=` in `.env.local` itself and records
the deployment (addresses, transaction hash, compiler settings) in
`deployment.json`. It refuses to run a second time once `DAO=` is set. Then:

```
./verify_children.sh     # verifies the two token contracts the constructor creates
```

Set `ETHERSCAN_API_KEY` first if you also want the BaseScan "verified" badge.

## C. Commitments

```
./make_commitments.sh
```

This creates a **synthetic** identity record for each account (never a real
person's data), a salted digest, a random nonce, and the commitment that
`attest` and `joinDAO` use. The openings go to `openings.local.env`, which is
git-ignored. Keep it private until a disclosure vote passes.

## D. Session 1, day 0 (31 transactions, about ten minutes)

```
./session1.sh
```

It attests and admits A–D, runs four deals, opens three proposals, casts eleven
votes and one batch punishment, and then checks without sending anything
(`eth_call`) that a self-deal, an early execution, an unauthorised opening and
a member burning its own token are all rejected. Every transaction is appended
to `transactions.csv`.

If a step fails, the script stops. Fix the cause, then resume at that step:
`START_STEP=20 ./session1.sh`.

Each transaction is sent with a gas limit 30% above the node's estimate. Only
the gas used is charged, so the margin costs nothing and does not change the gas
recorded. Without it, step 14 can run out of gas: `createDeal` writes each
party's last-activity time, and the write costs 2,800 gas less when the slot
already holds the current block's timestamp, as it does when the estimate is
taken in the same second as the party's previous transaction. For the same
reason step 14 may use 284,102 or 286,902 gas.

The rehearsal on a Base fork (10 December 2026, real accounts, fresh
commitments) ran both sessions to the end. Session 2 started 23 hours after
session 1 stops at the gas estimate ("Voting still active") without sending a
transaction. At the end, session 1 prints the earliest time to start session 2.

## E. Session 2, 24 hours or more after session 1

```
./session2.sh
```

It executes the three proposals (C removed and its disclosure authorised; a
penalty on D; the dispute on deal 3 resolved with a refund to B), submits the
opening of C's commitment, lets D claim payment on a deal the buyer never
answered, and refunds the deal whose deadline passed. It then checks that C can
neither rejoin nor be attested again, and that the disclosed record matches its
digest.

## F. Afterwards

`transactions.csv` holds every hash. Copy it to
`data/base_live/pnr_v2_transactions.csv`, then run
`python3 analysis/base_live_costs.py --v2` to rebuild the cost table from the
receipts.
