"""
Synthetic repair estimates for the Repair Estimate Audit demo, covering the
structural leakage patterns Axxion's founders named at launch: inconsistent
repair pricing, fragmented workshop standards, and claims leakage — plus
clean estimates so the model is shown NOT over-flagging honest workshops.

The model takes a list[RepairEstimate]; point it at a real claims-system
export and nothing else changes.
"""
from estimate_audit import RepairEstimate

ESTIMATES = [
    # 1. Clean agency front-bumper replace, well within labor/parts benchmarks -> APPROVE.
    RepairEstimate("EST-001", "CLM-9001", "Al Futtaim Toyota Body Shop", "agency",
                    "Toyota", 120000.0, "front_bumper_replace",
                    labor_hours_quoted=3.6, labor_rate_aed_per_hour=180.0,
                    parts_cost_aed=2450.0, is_resubmission=False),

    # 2. Clean non-agency door panel repair -> APPROVE.
    RepairEstimate("EST-002", "CLM-9002", "Gulf Auto Care", "non_agency",
                    "Nissan", 60000.0, "door_panel_repair",
                    labor_hours_quoted=4.2, labor_rate_aed_per_hour=140.0,
                    parts_cost_aed=720.0, is_resubmission=False),

    # 3. Labor hours 50% over the standard time guide -> REVIEW (LABOR-001).
    RepairEstimate("EST-003", "CLM-9003", "Speedy Fix Garage", "agency",
                    "Honda", 90000.0, "fender_replace",
                    labor_hours_quoted=4.5, labor_rate_aed_per_hour=170.0,
                    parts_cost_aed=1520.0, is_resubmission=False),

    # 4. Parts billed 50% over the non-agency peer average -> REVIEW (PARTS-001).
    RepairEstimate("EST-004", "CLM-9004", "Al Quoz Motors", "non_agency",
                    "Kia", 55000.0, "headlamp_replace",
                    labor_hours_quoted=1.0, labor_rate_aed_per_hour=130.0,
                    parts_cost_aed=750.0, is_resubmission=False),

    # 5. Non-agency workshop billing parts near the agency price band -> HOLD
    #    (BAND-001 structural + PARTS-001, same underlying AED).
    RepairEstimate("EST-005", "CLM-9005", "Deira Quick Repair", "non_agency",
                    "Toyota", 80000.0, "front_bumper_replace",
                    labor_hours_quoted=3.5, labor_rate_aed_per_hour=160.0,
                    parts_cost_aed=2100.0, is_resubmission=False),

    # 6. Repair estimate at 75% of a low vehicle value -> HOLD (TL-001, route
    #    to total-loss review instead of repair approval).
    RepairEstimate("EST-006", "CLM-9006", "Al Futtaim Toyota Body Shop", "agency",
                    "Toyota", 6000.0, "quarter_panel_repair",
                    labor_hours_quoted=6.5, labor_rate_aed_per_hour=200.0,
                    parts_cost_aed=3200.0, is_resubmission=False),

    # 7. Resubmission of the same claim at a higher price, no new damage on
    #    file -> HOLD (DUP-001).
    RepairEstimate("EST-007", "CLM-9002", "Gulf Auto Care", "non_agency",
                    "Nissan", 45000.0, "door_panel_repair",
                    labor_hours_quoted=4.0, labor_rate_aed_per_hour=140.0,
                    parts_cost_aed=800.0, is_resubmission=True,
                    original_estimate_aed=1200.0),

    # 8. Clean agency windshield replace -> APPROVE.
    RepairEstimate("EST-008", "CLM-9008", "Al Futtaim Toyota Body Shop", "agency",
                    "Toyota", 100000.0, "windshield_replace",
                    labor_hours_quoted=1.6, labor_rate_aed_per_hour=150.0,
                    parts_cost_aed=1950.0, is_resubmission=False),

    # 9. Both labor and parts moderately over benchmark, no structural
    #    breach -> REVIEW (LABOR-001 + PARTS-001).
    RepairEstimate("EST-009", "CLM-9009", "Premium Auto Bodyworks", "agency",
                    "Land Rover", 95000.0, "hood_replace",
                    labor_hours_quoted=4.0, labor_rate_aed_per_hour=190.0,
                    parts_cost_aed=3400.0, is_resubmission=False),

    # 10. Clean non-agency rear bumper replace -> APPROVE.
    RepairEstimate("EST-010", "CLM-9010", "Gulf Auto Care", "non_agency",
                    "Nissan", 50000.0, "rear_bumper_replace",
                    labor_hours_quoted=3.1, labor_rate_aed_per_hour=130.0,
                    parts_cost_aed=880.0, is_resubmission=False),

    # 11. Non-agency fender repair, both band mismatch and parts overage -> HOLD.
    RepairEstimate("EST-011", "CLM-9011", "Deira Quick Repair", "non_agency",
                    "Mazda", 70000.0, "fender_replace",
                    labor_hours_quoted=3.2, labor_rate_aed_per_hour=150.0,
                    parts_cost_aed=1350.0, is_resubmission=False),

    # 12. Clean agency quarter-panel repair on a higher-value vehicle -> APPROVE.
    RepairEstimate("EST-012", "CLM-9012", "Premium Auto Bodyworks", "agency",
                    "Land Rover", 140000.0, "quarter_panel_repair",
                    labor_hours_quoted=6.3, labor_rate_aed_per_hour=210.0,
                    parts_cost_aed=3300.0, is_resubmission=False),
]
