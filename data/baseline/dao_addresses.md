## Ethereum DAOs Mainnet:
MakerDAO Governor: 0x0a3f6849f78076aefaDf113F5BED87720274dDC0
Compound Governor: 0xc0Da02939E1441F497fd74F78cE7Decb17B66529
Uniswap Governor: 0x408ED6354d4973f66138C91495F2f2FCbd8724C3


## Polygon Mainnet:

Governance fundamentals: https://docs.polygon.technology/pos/governance/governance-fundamentals/
https://governance.polygon.technology/

## Arbitrum DAO Mainnet:
Core Governor:	0xf07DeD9dC292157749B6Fd268E37DF6EA38395B9
Treasury Governor:	0x789fC99093B09aD01C34DC7251D0C89ce743e5a4

## Base Mainnet (chain 8453), added December 2026

Addresses from each project's own documentation, checked on-chain on 7 Dec 2026
(contract code present; `name()` / `COUNTING_MODE()` / `proposalCount()` read):

- Seamless Protocol, Governor short (OpenZeppelin Governor, "SeamGovernorShort", 52 proposals):
  0x8768c789C6df8AF1a92d96dE823b4F80010Db294
  source: https://github.com/seamless-protocol/governance (README, "Base Mainnet")
- Seamless Protocol, Governor long ("SeamGovernorLong", 2 proposals):
  0x04faA2826DbB38a7A4E9a5E3dB26b9E389E761B6
  source: same
- Moonwell, Multichain Vote Collection (Base side of Moonwell's cross-chain voting):
  0xe0278B32c627FF6fFbbe7de6A18Ade145603e949
  source: https://docs.moonwell.fi/moonwell/protocol-information/contracts ("Base Contract Addresses")

Expected explorer exports (BaseScan, Transactions tab, CSV):
  data/baseline/base_seamless_short_votes.csv
  data/baseline/base_seamless_long_votes.csv   (optional; few votes)
  data/baseline/base_moonwell_votes.csv
