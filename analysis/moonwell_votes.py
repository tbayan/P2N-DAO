#!/usr/bin/env python3
"""Gas of the votes cast in Moonwell's vote-collection contract on Base
(0xe0278b32c627ff6ffbbe7de6a18ade145603e949) between 2 and 10 December 2026, the
production DAO with which the paper compares the gas of a vote.

data/moonwell_votes.csv holds one row per successful vote. The hashes come from
the BaseScan export of the contract; block, time and gas come from the receipts.

Usage:  python3 analysis/moonwell_votes.py [--refresh]   (--refresh reads the receipts again)
"""
import statistics as st
import sys

from common import DATA, read_csv, rpc, utc, write_csv

FILE = DATA / "moonwell_votes.csv"
rows = read_csv(FILE)
if "--refresh" in sys.argv:
    for r in rows:
        rc = rpc("base", "eth_getTransactionReceipt", [r["hash"]])
        block = rpc("base", "eth_getBlockByNumber", [rc["blockNumber"], False])
        assert rc["status"] == "0x1", r["hash"]
        r.update(block=int(rc["blockNumber"], 16), gas_used=int(rc["gasUsed"], 16),
                 timestamp_utc=utc(int(block["timestamp"], 16)).strftime("%Y-%m-%d %H:%M:%S"))
    write_csv(FILE, rows)
gas = [int(r["gas_used"]) for r in rows]
print(f"{len(rows)} votes, {rows[0]['timestamp_utc']} to {rows[-1]['timestamp_utc']} UTC; "
      f"gas median {st.median(gas):,.0f}, {min(gas):,} to {max(gas):,}")
