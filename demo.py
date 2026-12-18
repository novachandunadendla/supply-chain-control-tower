"""
Supply Chain Control Tower — end-to-end demo (about 2 minutes to read).
By Nova Chandu Nadendla. All data SIMULATED and anonymised.

Run:  python3 demo.py
It runs 14 simulated days, rebuilds the Excel dashboard and charts,
and prints the final KPIs. Deterministic: seed 42 every run.
"""
from build_dashboard import build_charts, build_workbook
from control_tower import run_simulation

print("=" * 72)
print("SUPPLY CHAIN CONTROL TOWER — simulated operation, seed 42")
print("60 SKUs | 14 days | forecast -> inbound -> picking -> dispatch")
print("All data simulated. No real company data.")
print("=" * 72)
print("\nStage 1-4, day by day: forecast, orders, inbound, reorder alerts\n")

result = run_simulation(verbose=True)
k = result["kpis"]

print("\nStage 5: day-14 cycle count (system vs physical)")
print(f"  Matched {k['count_matched']}/60 SKUs | shortage "
      f"{k['count_shortage_skus']} SKUs ({k['count_shortage_units']} units) | "
      f"overage {k['count_overage_skus']} SKUs ({k['count_overage_units']} units)")
print(f"  Stock accuracy: {k['stock_accuracy_pct']:.1f}%")

print("\nStage 6: picking travel, scattered zones vs ABC slotting")
print(f"  Before {k['travel_before_m']:,} m | after {k['travel_after_m']:,} m | "
      f"saved {k['travel_saved_m']:,} m ({k['travel_saved_pct']:.1f}%, "
      f"{k['travel_saved_min']} walking minutes)")
print(f"  SKUs to relocate into ABC zones: {k['skus_to_relocate']} of 60")

print("\nFINAL KPIs (simulated, seed 42)")
print(f"  Forecast {k['forecast_units']:,} units vs actual {k['actual_units']:,} "
      f"(weighted forecast error {k['forecast_error_pct']:.1f}%)")
print(f"  Service level: {k['service_level_pct']:.1f}% of units, "
      f"{k['order_service_pct']:.1f}% of {k['orders']:,} orders dispatched complete")
print(f"  Short order lines: {k['short_lines']} | exceptions logged: "
      f"{k['exceptions_total']} ({k['exception_rate_pct']:.1f}% of orders)")
print(f"  Inbound: {k['received_pos']} purchase orders received, "
      f"{k['received_units']:,} units | replenishment POs raised: {k['pos_raised']}")
print(f"  Alerts raised: {k['alerts_total']} "
      f"(reorder {k['reorder_alerts']}, plus short orders / inbound / count)")
print(f"  Closing stock: {k['closing_stock_units']:,} units")

workbook = build_workbook(result)
charts = build_charts(result)
print(f"\nDashboard rebuilt: {workbook.name}")
for chart in charts:
    print(f"Chart rebuilt: charts/{chart.name}")
print("Open the workbook: KPI_Dashboard first, then Alerts, then "
      "SKU_Forecast_Reorder.")
