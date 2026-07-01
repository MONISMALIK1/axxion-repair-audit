"""
Run Repair Estimate Audit over the synthetic estimate batch and print:
  1. a headline — approve rate, AED leakage caught before payout approval
  2. the per-estimate ledger (decision, reason codes)
  3. the explained "why" for every non-clean estimate, with AED attribution

    python3 main.py
"""
from estimates import ESTIMATES
from estimate_audit import assess_all

TAG = {"APPROVE": "APPROVE", "REVIEW": "REVIEW ", "HOLD": "HOLD   "}


def main() -> None:
    results = assess_all(ESTIMATES)
    n = len(results)
    counts = {d: sum(r.decision == d for r in results) for d in TAG}
    at_risk = sum(r.at_risk_aed for r in results)
    total = sum(r.estimate.total_estimate_aed for r in results)

    print("=" * 86)
    print("Axxion · Repair Estimate Audit — pre-payout leakage scoring")
    print("=" * 86)
    print(f"Scored {n} estimates (AED {total:,.0f} total): "
          f"{counts['APPROVE']} APPROVE · {counts['REVIEW']} REVIEW · {counts['HOLD']} HOLD")
    print(f"AED leakage flagged BEFORE payout approval: AED {at_risk:,.0f} "
          f"({at_risk/total:.1%} of batch value)")
    print("=" * 86)

    print(f"\n{'ID':<9}{'CLAIM':<10}{'DECISION':<9}{'AMOUNT':>10}  "
          f"{'CODES':<20}WORKSHOP / DAMAGE")
    print("-" * 86)
    for r in results:
        e = r.estimate
        codes = ",".join(f.code for f in r.findings) or "-"
        print(f"{e.id:<9}{e.claim_id:<10}{TAG[r.decision]:<9}"
              f"{e.total_estimate_aed:>9,.0f}  {codes:<20}"
              f"{e.workshop_name} / {e.damage_type}")

    print("\n" + "=" * 86)
    print("WHY — every estimate that isn't a clean APPROVE, with AED attribution")
    print("(a claims handler sees the exact reason and amount, not a bare score)")
    print("=" * 86)
    order = {"HOLD": 0, "REVIEW": 1}
    for r in sorted([x for x in results if x.decision != "APPROVE"],
                    key=lambda x: order[x.decision]):
        e = r.estimate
        print(f"\n[{e.id}] {e.workshop_name} ({e.workshop_type}) / {e.damage_type} "
              f"· AED {e.total_estimate_aed:,.0f} → {r.decision}")
        for f in r.findings:
            risk = f" [AED {f.at_risk_aed:,.0f} at risk]" if f.at_risk_aed else ""
            print(f"   [{f.code}] {f.message}{risk}")

    print()


if __name__ == "__main__":
    main()
