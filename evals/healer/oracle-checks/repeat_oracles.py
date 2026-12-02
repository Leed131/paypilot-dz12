#!/usr/bin/env python3
"""Repeat L14's pinned pure engine computations; no service or model calls."""
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
manifest = json.loads((ROOT / "source-manifest.json").read_text())
for entry in manifest["files"]:
    raw = (SOURCE / entry["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"], entry["path"]

sys.path.insert(0, str(SOURCE))
from app.engines import disputes, fx, limits, policy
from app import seed

AS_OF = date(2026, 9, 15)
customers = {row[0]: row for row in seed.CUSTOMERS}
accounts = {row[0]: row for row in seed.ACCOUNTS}
transactions = {row[0]: row for row in seed.TRANSACTIONS}
results = []

def repeat_dispute(build_id, case_id, transaction_id, reason_code):
    transaction = transactions[transaction_id]
    account = accounts[transaction[1]]
    customer = customers[account[1]]
    tx_date = date.fromisoformat(transaction[2])
    hold = bool(customer[4])
    result = disputes.check(reason_code=reason_code, tx_date=tx_date,
                            tx_status=transaction[8], as_of=AS_OF,
                            compliance_hold=hold)
    results.append({
        "build_id": build_id, "case_id": case_id,
        "function": "app.engines.disputes.check",
        "input": {"reason_code": reason_code, "tx_date": tx_date.isoformat(),
                  "tx_status": transaction[8], "as_of": AS_OF.isoformat(),
                  "compliance_hold": hold},
        "seed_identity": {"customer_id": customer[0], "account_id": account[0],
                          "transaction_id": transaction_id},
        "result": result.as_dict(),
    })

repeat_dispute("B1", "DIS-006", "TX-0402", "duplicate_charge")
repeat_dispute("B2", "DIS-007", "TX-0601", "goods_not_received")
repeat_dispute("B2", "JNT-026", "TX-0601", "goods_not_received")

customer = customers["CUS-0002"]
quote = fx.quote(3000, "EUR", "USD", customer[3], allowance_used_eur=customer[5])
results.append({
    "build_id": "B3", "case_id": "FX-002", "function": "app.engines.fx.quote",
    "input": {"amount": 3000, "from_currency": "EUR", "to_currency": "USD",
              "tier": customer[3], "allowance_used_eur": customer[5]},
    "seed_identity": {"customer_id": customer[0]},
    "result": quote.as_dict(),
    "money_rounded_to_cents": round(quote.final_amount, 2),
})

customer = customers["CUS-0010"]
selected = [row for row in seed.TRANSACTIONS
            if accounts[row[1]][1] == customer[0]
            and row[6] == "out" and row[8] == "settled"]
outgoing = [{"date": date.fromisoformat(row[2]),
             "amount_eur": policy.to_eur(row[3], row[4])} for row in selected]
status = limits.status(customer[3], AS_OF, outgoing)
results.append({
    "build_id": "B4", "case_id": "LIM-003",
    "function": "app.engines.limits.status",
    "input": {"tier": customer[3], "as_of": AS_OF.isoformat(),
              "outgoing_transfers": [{"date": row["date"].isoformat(),
                                      "amount_eur": row["amount_eur"]}
                                     for row in outgoing]},
    "seed_identity": {"customer_id": customer[0],
                      "transactions": [{"transaction_id": row[0], "account_id": row[1],
                                        "date": row[2], "amount": row[3],
                                        "currency": row[4], "direction": row[6],
                                        "status": row[8]} for row in selected]},
    "selection_contract": "app/agent/tools.py:check_limits selects outgoing settled transfers for this customer's accounts and converts each via policy.to_eur",
    "result": status.as_dict(),
})

output = {
    "schema": "l14-repeated-pure-engine-oracles-v1",
    "recorded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "stand_commit": manifest["stand_commit"],
    "source_manifest_sha256": hashlib.sha256((ROOT / "source-manifest.json").read_bytes()).hexdigest(),
    "probe_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "python": sys.version.split()[0], "engine_as_of": AS_OF.isoformat(),
    "execution_scope": "Direct local execution of unchanged pinned pure engine functions on the exact pinned seed; not a native stand/API invocation",
    "defect_overrides_used": False, "model_calls": 0, "native_docker_calls": 0,
    "github_writes": 0, "direct_engine_invocations": len(results),
    "labels_or_correct_actions_written": False, "results": results,
}
(ROOT / "repeat-run.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(output, ensure_ascii=False, indent=2))
