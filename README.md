# Axxion — Repair Estimate Audit

An **explainable, pre-payout leakage scorer** for motor claim repair
estimates. It sits in front of claims payout approval and flags repair
estimates that are inconsistent with peer-workshop pricing, labor-time
benchmarks, or claim-routing rules — each flag with a named reason code
and an exact AED amount, not a black-box risk score. Built as a targeted
outreach demo for **Axxion** (Dubai, independent motor claims management).

---

## Why this project exists (the problem — researched, not assumed)

Axxion's own founder, Frederik Bisbjerg, on launch: *"Motor claims has
been under-managed for years in the UAE."* Axxion was built to address
named structural problems in the UAE motor claims market: **long cycle
times, inconsistent repair pricing, fragmented workshop standards, and
claims leakage that drives up insurer expense ratios.**

Axxion's own platform already manages the full claims lifecycle — FNOL,
inspection, estimate review, repair coordination, recovery, closure —
built "people first, AI second." Rather than duplicate that whole
operating system, this prototype targets the specific leakage point the
founders named directly: **inconsistent repair pricing across
workshops.**

That inconsistency has a known structural cause in the UAE market:
non-agency workshops legitimately compete on price against agency
(dealer) workshops, which hold a semi-monopoly on OEM parts — but that
same price gap creates room for a non-agency shop to bill *as if* it were
an agency, or to inflate labor hours or parts costs against no visible
benchmark. Without a peer-pricing check, that inflation is invisible
until an insurer's expense ratio already reflects it.

---

## How it works

Each repair estimate is checked against five signals, each producing a
named reason code with an exact AED amount where money is actually at
risk:

| Code | Check | Severity |
|---|---|---|
| `LABOR-001` | Quoted labor hours exceed a standard time-guide benchmark for that damage type by >20% | Review |
| `PARTS-001` | Parts cost exceeds the peer-workshop average (same damage type, same workshop type) by >25% | Review |
| `BAND-001` | A non-agency workshop bills parts within the *agency* price band, despite having access to cheaper equivalents | Hold (structural) |
| `TL-001` | Total estimate exceeds 65% of vehicle value — should route to total-loss review, not repair approval | Hold (structural) |
| `DUP-001` | A resubmitted estimate raises the price with no new damage on file | Hold (structural) |

Decisions: **APPROVE** (clean) / **REVIEW** (a priced inconsistency, not
necessarily fraud) / **HOLD** (a structural pattern — escalate before
payout).

The agency/non-agency split matters: a legitimate agency premium is never
mistaken for leakage, because parts pricing is always compared against
the peer average *within the same workshop type* — only a non-agency shop
billing like an agency (`BAND-001`) or either type billing above its own
peer group (`PARTS-001`) gets flagged.

```
estimate ─► 5 checks ─► APPROVE / REVIEW / HOLD ─► reason codes + AED at risk
```

---

## Run it (zero dependencies — pure Python 3.10+)

```bash
cd axxion-repair-audit
python3 main.py
```

Headline on the synthetic batch:

```
Scored 12 estimates (AED 30,177 total): 5 APPROVE · 3 REVIEW · 4 HOLD
AED leakage flagged BEFORE payout approval: AED 3,650 (12.1% of batch value)
```

A structural flag, with the exact reasoning a claims handler would see:

```
[EST-005] Deira Quick Repair (non_agency) / front_bumper_replace · AED 2,660 → HOLD
   [PARTS-001] Parts quoted at AED 2,100 vs a AED 950 peer-non_agency average
      for front_bumper_replace (121% over). [AED 1,150 at risk]
   [BAND-001] Non-agency workshop 'Deira Quick Repair' billed parts at AED 2,100
      — within agency price band (AED 2,400 agency peer average) despite
      non-agency access to cheaper equivalents.
```

Two independent signals point at the same estimate — a workshop billing
like an agency *and* overpricing against its own peer group — which is
exactly the pattern a claims handler needs to see before approving payout,
not after.

---

## Using real data instead of the sample

The sample is synthetic. The model takes a `list[RepairEstimate]` built
from fields a claims system already has — point it at a real estimate
export and nothing else changes:

```python
from estimate_audit import RepairEstimate, assess

a = assess(RepairEstimate(
    id="EST-...", claim_id="CLM-...", workshop_name="...",
    workshop_type="non_agency", vehicle_make="Toyota",
    vehicle_value_aed=80000.0, damage_type="front_bumper_replace",
    labor_hours_quoted=3.5, labor_rate_aed_per_hour=160.0,
    parts_cost_aed=2100.0, is_resubmission=False,
))
print(a.decision, [f.code for f in a.findings], a.at_risk_aed)
```

The labor-time and peer-parts benchmarks (`STANDARD_LABOR_HOURS`,
`PEER_PARTS_PRICE_AED` in `estimate_audit.py`) are the only things a real
deployment needs to replace — with a real body-shop time guide and
Axxion's own historical estimate data, refreshed periodically.

---




