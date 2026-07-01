"""
Axxion — Repair Estimate Audit: an explainable leakage-detection scorer for
motor repair estimates, sitting in front of claims payout approval.

THE PROBLEM (per Axxion's own launch statement)
"Motor claims has been under-managed for years in the UAE." Structural
issues named by the founders: long cycle times, inconsistent repair
pricing, fragmented workshop standards, and claims leakage that drives up
insurer expense ratios.

WHY RULES, NOT A BLACK BOX
An insurer's expense-ratio complaint isn't "give me a number" — it's
"prove to me why this estimate was flagged." Every check below produces a
named reason code and the exact AED amount attributed to it, so a claims
handler can see precisely what's inconsistent and why, and an insurer can
audit the decision after the fact. This is the same reason-code pattern
used in my Klaim (denial-risk) and Keyper (tenant-risk) prototypes.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --- Benchmarks (illustrative — production version would be sourced from
# a real body-shop time guide (e.g. Audatex/Mitchell-style) and Axxion's own
# historical estimate data, refreshed periodically) ---

STANDARD_LABOR_HOURS = {
    "front_bumper_replace": 3.5,
    "rear_bumper_replace": 3.0,
    "door_panel_repair": 4.0,
    "fender_replace": 3.0,
    "quarter_panel_repair": 6.0,
    "headlamp_replace": 1.0,
    "hood_replace": 2.5,
    "windshield_replace": 1.5,
}

# Peer-average parts price per (damage_type, workshop_type) — agency legitimately
# runs higher (OEM parts); the peer average is compared WITHIN the same
# workshop_type so a legitimate agency premium is never mistaken for leakage.
PEER_PARTS_PRICE_AED = {
    ("front_bumper_replace", "agency"): 2400.0,
    ("front_bumper_replace", "non_agency"): 950.0,
    ("rear_bumper_replace", "agency"): 2100.0,
    ("rear_bumper_replace", "non_agency"): 850.0,
    ("door_panel_repair", "agency"): 1800.0,
    ("door_panel_repair", "non_agency"): 700.0,
    ("fender_replace", "agency"): 1500.0,
    ("fender_replace", "non_agency"): 600.0,
    ("quarter_panel_repair", "agency"): 3200.0,
    ("quarter_panel_repair", "non_agency"): 1400.0,
    ("headlamp_replace", "agency"): 1600.0,
    ("headlamp_replace", "non_agency"): 500.0,
    ("hood_replace", "agency"): 2600.0,
    ("hood_replace", "non_agency"): 1100.0,
    ("windshield_replace", "agency"): 1900.0,
    ("windshield_replace", "non_agency"): 900.0,
}

LABOR_OVERAGE_THRESHOLD_PCT = 0.20   # >20% over standard time guide
PARTS_OVERAGE_THRESHOLD_PCT = 0.25   # >25% over peer-workshop average
TOTAL_LOSS_THRESHOLD_PCT = 0.65      # repair cost > 65% of vehicle value
AGENCY_BAND_FLOOR_PCT = 0.85         # non-agency billing within 85% of agency
                                      # peer price is a price-band mismatch


@dataclass
class RepairEstimate:
    id: str
    claim_id: str
    workshop_name: str
    workshop_type: str            # "agency" | "non_agency"
    vehicle_make: str
    vehicle_value_aed: float
    damage_type: str
    labor_hours_quoted: float
    labor_rate_aed_per_hour: float
    parts_cost_aed: float
    is_resubmission: bool
    original_estimate_aed: float | None = None  # set if is_resubmission

    @property
    def labor_cost_aed(self) -> float:
        return self.labor_hours_quoted * self.labor_rate_aed_per_hour

    @property
    def total_estimate_aed(self) -> float:
        return self.labor_cost_aed + self.parts_cost_aed

    @property
    def standard_labor_hours(self) -> float | None:
        return STANDARD_LABOR_HOURS.get(self.damage_type)

    @property
    def peer_parts_price_aed(self) -> float | None:
        return PEER_PARTS_PRICE_AED.get((self.damage_type, self.workshop_type))

    @property
    def agency_peer_parts_price_aed(self) -> float | None:
        return PEER_PARTS_PRICE_AED.get((self.damage_type, "agency"))


@dataclass
class Finding:
    code: str
    severity: str     # "hold" | "review" | "info"
    message: str
    at_risk_aed: float = 0.0


@dataclass
class Assessment:
    estimate: RepairEstimate
    decision: str = "APPROVE"
    findings: list[Finding] = field(default_factory=list)

    @property
    def at_risk_aed(self) -> float:
        return sum(f.at_risk_aed for f in self.findings)


def _check_labor_hours(e: RepairEstimate) -> Finding | None:
    std = e.standard_labor_hours
    if std is None:
        return None
    overage_pct = (e.labor_hours_quoted - std) / std
    if overage_pct <= LABOR_OVERAGE_THRESHOLD_PCT:
        return None
    overage_hours = e.labor_hours_quoted - std
    at_risk = overage_hours * e.labor_rate_aed_per_hour
    return Finding(
        code="LABOR-001", severity="review",
        message=(f"Quoted {e.labor_hours_quoted:.1f}h vs a {std:.1f}h standard "
                  f"time-guide hours for {e.damage_type} ({overage_pct:.0%} over) — "
                  f"AED {at_risk:,.0f} at risk on labor alone."),
        at_risk_aed=at_risk,
    )


def _check_parts_pricing(e: RepairEstimate) -> Finding | None:
    peer = e.peer_parts_price_aed
    if peer is None:
        return None
    overage_pct = (e.parts_cost_aed - peer) / peer
    if overage_pct <= PARTS_OVERAGE_THRESHOLD_PCT:
        return None
    at_risk = e.parts_cost_aed - peer
    return Finding(
        code="PARTS-001", severity="review",
        message=(f"Parts quoted at AED {e.parts_cost_aed:,.0f} vs a "
                  f"AED {peer:,.0f} peer-{e.workshop_type} average for "
                  f"{e.damage_type} ({overage_pct:.0%} over)."),
        at_risk_aed=at_risk,
    )


def _check_price_band_mismatch(e: RepairEstimate) -> Finding | None:
    """A non-agency workshop billing near/above agency rates is a structural
    leakage signal — the agency premium is legitimate, but paying it to a
    non-agency shop with cheaper OEM-equivalent access is not. No AED amount
    is attributed here: whenever this fires, the same parts cost also trips
    PARTS-001 against the non-agency peer average, which already sizes the
    leakage in AED — this check exists to flag the *pattern*, not re-count it."""
    if e.workshop_type != "non_agency":
        return None
    agency_peer = e.agency_peer_parts_price_aed
    if agency_peer is None:
        return None
    if e.parts_cost_aed < agency_peer * AGENCY_BAND_FLOOR_PCT:
        return None
    return Finding(
        code="BAND-001", severity="hold",
        message=(f"Non-agency workshop '{e.workshop_name}' billed parts at "
                  f"AED {e.parts_cost_aed:,.0f} — within agency price band "
                  f"(AED {agency_peer:,.0f} agency peer average) despite "
                  f"non-agency access to cheaper equivalents."),
    )


def _check_total_loss_threshold(e: RepairEstimate) -> Finding | None:
    ratio = e.total_estimate_aed / e.vehicle_value_aed
    if ratio <= TOTAL_LOSS_THRESHOLD_PCT:
        return None
    return Finding(
        code="TL-001", severity="hold",
        message=(f"Total estimate AED {e.total_estimate_aed:,.0f} is "
                  f"{ratio:.0%} of vehicle value (AED {e.vehicle_value_aed:,.0f}) "
                  f"— exceeds the {TOTAL_LOSS_THRESHOLD_PCT:.0%} total-loss "
                  f"threshold; route to total-loss review, not repair approval."),
    )


def _check_duplicate_resubmission(e: RepairEstimate) -> Finding | None:
    if not e.is_resubmission or e.original_estimate_aed is None:
        return None
    increase = e.total_estimate_aed - e.original_estimate_aed
    if increase <= 0:
        return None
    return Finding(
        code="DUP-001", severity="hold",
        message=(f"Resubmission of {e.claim_id} raised the estimate by "
                  f"AED {increase:,.0f} (from AED {e.original_estimate_aed:,.0f} "
                  f"to AED {e.total_estimate_aed:,.0f}) with no new damage on file."),
        at_risk_aed=increase,
    )


_CHECKS = [
    _check_labor_hours,
    _check_parts_pricing,
    _check_price_band_mismatch,
    _check_total_loss_threshold,
    _check_duplicate_resubmission,
]


def _decide(findings: list[Finding]) -> str:
    if any(f.severity == "hold" for f in findings):
        return "HOLD"
    if any(f.severity == "review" for f in findings):
        return "REVIEW"
    return "APPROVE"


def assess(estimate: RepairEstimate) -> Assessment:
    findings = [f for check in _CHECKS if (f := check(estimate)) is not None]
    return Assessment(estimate=estimate, decision=_decide(findings), findings=findings)


def assess_all(estimates: list[RepairEstimate]) -> list[Assessment]:
    return [assess(e) for e in estimates]
