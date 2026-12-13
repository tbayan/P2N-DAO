#!/usr/bin/env python3
"""Per-transaction and per-operation cost of the live runs on Base Mainnet.

Takes the transaction hashes of a run and, for each one, reads the transaction,
its receipt and its block from the Base RPC. Nothing is typed in by hand.

The fee of a transaction on Base has two parts: L2 execution
(gasUsed x effectiveGasPrice) and the L1 data fee (receipt field l1Fee).
Both are included. The fee is priced at the ETH/USD close of the day.

Two prices are reported for each transaction:
  paid     what the transaction actually paid, with the priority fee that the
           wallet or the node chose.
  typical  the same gas at the block's base fee plus the median priority fee
           of that block, plus the same L1 data fee: what an ordinary
           transaction paid at that moment.

The script also rebuilds each unsigned transaction and asks the GasPriceOracle
predeploy, at the transaction's own block, what L1 fee it would charge.
Agreement with the receipt validates the reconstruction that
base_fee_history.py relies on to price the same transactions on other days.

Usage:  python3 analysis/base_live_costs.py              (the DAO, 37 transactions)
        python3 analysis/base_live_costs.py --governor   (the standard governor, 14)
        python3 analysis/base_live_costs.py --prototype  (the prototype of June 2026, 22)
"""
import statistics as st

from common import (BASE_GAS_PRICE_ORACLE, DATA, ROOT, load_daily_prices, unsigned_eip1559,
                    read_csv, rpc, utc, write_csv)

SELECTORS = {   # first four bytes of the calldata -> function
    # the prototype
    "0xf4df269d": "simulateDKYC", "0xd91dd4ae": "joinDAO", "0xbf6a5021": "createProposal",
    "0x38e75765": "vote", "0x0d61b519": "executeProposal", "0x478030f4": "createPrivateDeal",
    "0x377a3f12": "completeDeal", "0x1da10f6a": "initiateDealDispute",
    "0x15038044": "batchPunishMembers", "0x7156e546": "emergencyIdentityReveal",
    # the deployed contract
    "0x2174a942": "attest", "0x871c88de": "joinDAO", "0x77c3df06": "createDeal",
    "0xeb826a5f": "markDelivered", "0x5cb442bb": "confirmDeal", "0xc63fdcc7": "claimPayment",
    "0x1402b17a": "refundExpired", "0xdb34e86f": "proposeDisputeResolution",
    "0x3bb7edf4": "submitOpening", "0xfada3a8a": "reportOpeningOverdue",
    # standard governor
    "0x40d097c3": "safeMint", "0x5c19a95c": "delegate", "0x7d5e81e2": "propose",
    "0x56781388": "castVote", "0x2656227d": "execute",
}
GET_L1_FEE = "0x49948e0e"  # getL1Fee(bytes)


def abi_bytes_call(selector, payload):
    """Calldata of a function that takes a single argument of type bytes."""
    n = len(payload)
    padded = payload + b"\x00" * ((32 - n % 32) % 32)
    return selector + (32).to_bytes(32, "big").hex() + n.to_bytes(32, "big").hex() + padded.hex()


SOURCES = {   # run -> (list of hashes, hash column, label column, prefix of the output files)
    "v2": (ROOT / "deployment" / "v2" / "transactions.csv", "tx_hash", "label", "v2_"),
    "governor": (ROOT / "deployment" / "governor" / "transactions.csv", "tx_hash", "label", "governor_"),
    "prototype": (DATA / "base_live" / "prototype_export.csv", "Transaction Hash", None, "prototype_"),
}


def hashes(run):
    """The DAO and the governor: the transactions.csv written by the scripts that
    sent them. The prototype: the BaseScan export."""
    path, col, label, _ = SOURCES[run]
    rows = read_csv(path)
    if run == "prototype":
        rows.sort(key=lambda r: int(r["Blockno"]))
    # A transaction that failed (status 0) stays in the list of hashes but is not a
    # cost of the operation, so it is left out of the tables.
    return [(r[col], r[label] if label else "") for r in rows if r.get("status", "1") == "1"]


def main(run="v2"):
    """Read every transaction of one run from the chain, price it and write the three tables."""
    eth = load_daily_prices()
    rows = []
    for h, label in hashes(run):
        tx = rpc("base", "eth_getTransactionByHash", [h])
        rc = rpc("base", "eth_getTransactionReceipt", [h])
        bn = int(rc["blockNumber"], 16)
        blk = rpc("base", "eth_getBlockByNumber", [hex(bn), False])
        fh = rpc("base", "eth_feeHistory", ["0x1", hex(bn), [50]])
        base_fee = int(blk["baseFeePerGas"], 16)
        tip50 = int(fh["reward"][0][0], 16)
        gas, paid_price = int(rc["gasUsed"], 16), int(rc["effectiveGasPrice"], 16)
        l1 = int(rc.get("l1Fee", "0x0"), 16)
        eth_base_fee = int(rc.get("l1GasPrice", "0x0"), 16)     # Ethereum's base fee at that moment
        raw = unsigned_eip1559(tx)
        l1_pred = int(rpc("base", "eth_call", [{"to": BASE_GAS_PRICE_ORACLE,
                                                "data": abi_bytes_call(GET_L1_FEE, raw)}, hex(bn)]), 16)
        day = utc(int(blk["timestamp"], 16)).strftime("%Y-%m-%d")
        px = eth.get(day)            # None until the day's close is published
        paid = gas * paid_price + l1
        typical = gas * (base_fee + tip50) + l1
        rows.append({
            "hash": h, "block": bn, "timestamp_utc": utc(int(blk["timestamp"], 16)).strftime("%Y-%m-%d %H:%M:%S"),
            "operation": SELECTORS.get(tx["input"][:10], tx["input"][:10]), "label": label, "from": tx["from"],
            "calldata_bytes": (len(tx["input"]) - 2) // 2, "unsigned_tx_bytes": len(raw),
            "gas_used": gas, "paid_gas_price_gwei": f"{paid_price / 1e9:.6f}",
            "block_base_fee_gwei": f"{base_fee / 1e9:.6f}", "block_median_tip_gwei": f"{tip50 / 1e9:.6f}",
            "l2_fee_eth": f"{gas * paid_price / 1e18:.12f}", "l1_fee_eth": f"{l1 / 1e18:.12f}",
            "l1_fee_predicted_eth": f"{l1_pred / 1e18:.12f}", "l1_share_of_paid": f"{l1 / paid:.5f}",
            "paid_fee_eth": f"{paid / 1e18:.12f}", "eth_usd": px if px else "",
            "paid_fee_usd": f"{paid / 1e18 * px:.6f}" if px else "",
            "typical_fee_usd": f"{typical / 1e18 * px:.6f}" if px else "",
            "l1_base_fee_gwei": f"{eth_base_fee / 1e9:.6f}",
            "l1_mainnet_fee_usd": f"{gas * eth_base_fee / 1e18 * px:.6f}" if px else "",
        })
    prefix = SOURCES[run][3]
    write_csv(DATA / "base_live" / f"{prefix}transactions_enriched.csv", rows)
    if run == "prototype":
        return

    ops = {}
    for r in rows:
        ops.setdefault(r["operation"], []).append(r)
    summary = []
    for op, g in sorted(ops.items(), key=lambda kv: st.median(int(r["gas_used"]) for r in kv[1])):
        gas = [int(r["gas_used"]) for r in g]
        paid = [float(r["paid_fee_usd"]) for r in g if r["paid_fee_usd"]] or [float("nan")]
        typ = [float(r["typical_fee_usd"]) for r in g if r["typical_fee_usd"]] or [float("nan")]
        summary.append({"operation": op, "n": len(g), "gas_min": min(gas), "gas_median": int(st.median(gas)),
                        "gas_max": max(gas), "paid_usd_min": f"{min(paid):.4f}", "paid_usd_max": f"{max(paid):.4f}",
                        "paid_usd_mean": f"{st.mean(paid):.4f}", "typical_usd_median": f"{st.median(typ):.4f}"})
    write_csv(DATA / "base_live" / f"{prefix}cost_summary.csv", summary)

    missing = sorted({r["timestamp_utc"][:10] for r in rows if not r["paid_fee_usd"]})
    if missing:
        print("no ETH close yet for", ", ".join(missing), "- USD left blank for those rows; rerun once fetch_prices.py has the day")
    tot_paid = sum(float(r["paid_fee_usd"]) for r in rows if r["paid_fee_usd"])
    tot_typ = sum(float(r["typical_fee_usd"]) for r in rows if r["typical_fee_usd"])
    l1_err = max(abs(float(r["l1_fee_predicted_eth"]) - float(r["l1_fee_eth"])) / float(r["l1_fee_eth"]) for r in rows)
    print(f"{'operation':<22}{'n':>3}{'gas min':>9}{'median':>9}{'max':>9}{'paid $ min-max':>20}{'typical $':>11}")
    for s in summary:
        print(f"{s['operation']:<22}{s['n']:>3}{s['gas_min']:>9,}{s['gas_median']:>9,}{s['gas_max']:>9,}"
              f"{s['paid_usd_min']:>11}-{s['paid_usd_max']:<8}{s['typical_usd_median']:>11}")
    print(f"total of {len(rows)} transactions: paid ${tot_paid:.4f}, at typical price ${tot_typ:.4f}")
    print(f"L1 data fee share of paid fee: {min(float(r['l1_share_of_paid']) for r in rows):.4%} to "
          f"{max(float(r['l1_share_of_paid']) for r in rows):.4%}; max deviation of predicted L1 fee from receipt: {l1_err:.3%}")
    l1_projection(rows, prefix)


def l1_projection(rows, prefix):
    """The same gas priced at the Ethereum base fee of the same moment. Every Base
    receipt records the Ethereum base fee its L1 data fee was computed from
    (field l1GasPrice), so no other data source is needed. No priority fee is
    added, which makes this a lower bound on what Ethereum would have charged."""
    ops = {}
    for r in rows:
        if r["l1_mainnet_fee_usd"] != "":
            ops.setdefault(r["operation"], []).append((int(r["gas_used"]), float(r["l1_mainnet_fee_usd"]), float(r["paid_fee_usd"])))
    out = []
    for op, g in sorted(ops.items(), key=lambda kv: st.median(x[0] for x in kv[1])):
        usd = [x[1] for x in g]
        out.append({"operation": op, "n": len(g), "gas_median": int(st.median(x[0] for x in g)),
                    "min_usd": f"{min(usd):.4f}", "median_usd": f"{st.median(usd):.4f}", "max_usd": f"{max(usd):.4f}"})
    every = [x for g in ops.values() for x in g]
    out.append({"operation": "all transactions", "n": len(every), "gas_median": sum(x[0] for x in every),
                "min_usd": "", "median_usd": f"{sum(x[1] for x in every):.4f}", "max_usd": ""})
    write_csv(DATA / "base_live" / f"{prefix}l1_projection.csv", out)
    fees = [float(r["l1_base_fee_gwei"]) for r in rows]
    print(f"Ethereum base fee during the run: {min(fees):.3f} to {max(fees):.3f} gwei, median {st.median(fees):.3f}")
    for o in out:
        print(f"  on Ethereum Mainnet: {o['operation']:<25} n {o['n']:>2} gas {o['gas_median']:>9,}  ${o['min_usd']} ${o['median_usd']} ${o['max_usd']}")


if __name__ == "__main__":
    import sys
    main("governor" if "--governor" in sys.argv else "prototype" if "--prototype" in sys.argv else "v2")
