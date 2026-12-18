"""
Build the Supply Chain Control Tower Excel dashboard + chart images.
By Nova Chandu Nadendla. All data SIMULATED and anonymised.

Run:  python3 build_dashboard.py
Creates: supply_chain_control_tower.xlsx and charts/*.png
"""
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from control_tower import run_simulation

HERE = Path(__file__).parent
NAVY, TEAL, AMBER, RED = "0F2A44", "0E7C7B", "E8A13A", "C0392B"
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
TITLE_FONT = Font(name="Calibri", bold=True, color=NAVY, size=15)
SUB_FONT = Font(name="Calibri", color="3D556B", size=10)
BOLD = Font(name="Calibri", bold=True, size=11)
THIN = Side(style="thin", color="D3DDE5")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def title_block(ws, title, subtitle):
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A2"] = subtitle + "  |  SIMULATED DATA — not real company data"
    ws["A2"].font = SUB_FONT


def header_row(ws, row, headers, widths):
    for col, (head, width) in enumerate(zip(headers, widths), start=1):
        cell = ws.cell(row=row, column=col, value=head)
        cell.font, cell.fill, cell.border = HEADER_FONT, HEADER_FILL, BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[row].height = 34
    ws.freeze_panes = ws.cell(row=row + 1, column=1).coordinate


def build_workbook(result):
    k, daily, skus = result["kpis"], result["daily"], result["skus"]
    wb = Workbook()

    # --- Inbound / outbound tracker (daily) ---
    ws = wb.active
    ws.title = "Inbound_Outbound"
    title_block(ws, "Inbound / Outbound Tracker",
                f"14 simulated days, seed {k['seed']}")
    headers = ["Day", "Forecast units", "Ordered units", "Picked units",
               "Orders", "Dispatched orders", "Short lines",
               "Inbound POs received", "Inbound units", "POs raised",
               "Reorder alerts", "Closing stock units"]
    header_row(ws, 4, headers, [8, 15, 14, 13, 10, 17, 12, 19, 14, 11, 14, 19])
    for r, d in enumerate(daily, start=5):
        values = [d["day"], d["forecast_units"], d["ordered_units"], d["picked_units"],
                  d["orders"], d["dispatched_orders"], d["short_lines"],
                  d["received_pos"], d["received_units"], d["pos_raised"],
                  d["reorder_alerts"], d["closing_stock_units"]]
        for c, v in enumerate(values, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center")
    last = 4 + len(daily)
    ws.cell(row=last + 1, column=1, value="TOTAL").font = BOLD
    for c in range(2, 13):
        if c == 12:
            continue
        letter = get_column_letter(c)
        cell = ws.cell(row=last + 1, column=c,
                       value=f"=SUM({letter}5:{letter}{last})")
        cell.font, cell.border = BOLD, BORDER
        cell.alignment = Alignment(horizontal="center")
    total_row = last + 1

    # --- SKU forecast / reorder sheet with live planning formulas ---
    ws = wb.create_sheet("SKU_Forecast_Reorder")
    title_block(ws, "SKU Forecast, Safety Stock & Reorder Points",
                "Reorder point = avg daily forecast x lead time + safety stock")
    headers = ["SKU", "Product", "Category", "ABC", "Zone (after slotting)",
               "Avg daily forecast", "Lead time (days)", "Safety stock",
               "Reorder point (formula)", "Closing stock", "Days of cover (formula)",
               "Status (formula)", "System qty", "Physical qty",
               "Variance (formula)", "Count result"]
    header_row(ws, 4, headers, [12, 24, 24, 7, 19, 17, 16, 13, 20, 13, 20, 16, 12, 13, 17, 13])
    for r, s in enumerate(skus, start=5):
        values = [s["sku"], s["name"], s["category"], s["abc"], s["zone"],
                  s["avg_daily"], s["lead_time"], s["safety_stock"],
                  f"=ROUND(F{r}*G{r},0)+H{r}", s["closing_stock"],
                  f'=IF(F{r}=0,"-",ROUND(J{r}/F{r},1))',
                  f'=IF(J{r}<=I{r},"REORDER","OK")',
                  s["system_qty"], s["physical_qty"], f"=N{r}-M{r}", s["result"]]
        for c, v in enumerate(values, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center" if c not in (2, 3) else "left")
    sku_last = 4 + len(skus)
    ws.auto_filter.ref = f"A4:P{sku_last}"
    ws.conditional_formatting.add(
        f"L5:L{sku_last}",
        CellIsRule(operator="equal", formula=['"REORDER"'],
                   fill=PatternFill("solid", fgColor="FCE4E4"),
                   font=Font(color=RED, bold=True)))
    ws.conditional_formatting.add(
        f"O5:O{sku_last}",
        CellIsRule(operator="notEqual", formula=["0"],
                   fill=PatternFill("solid", fgColor="FDF3E0"),
                   font=Font(color="7A4A00", bold=True)))

    # --- Alerts ---
    ws = wb.create_sheet("Alerts")
    title_block(ws, "Alerts — what needs a person",
                "Reorder points, short orders, inbound shortages, count mismatches")
    header_row(ws, 4, ["Day", "Type", "SKU", "Order", "Message", "Status"],
               [8, 24, 12, 13, 78, 11])
    for r, a in enumerate(result["alerts"], start=5):
        for c, v in enumerate([a["day"], a["type"], a["sku"], a["order_id"],
                               a["message"], a["status"]], start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BORDER
    alerts_last = 4 + len(result["alerts"])
    ws.auto_filter.ref = f"A4:F{alerts_last}"

    # --- Exceptions ---
    ws = wb.create_sheet("Exceptions")
    title_block(ws, "Exceptions Log", "Shortages, overages and count discrepancies with root cause")
    header_row(ws, 4, ["Day", "Type", "SKU", "Qty", "Description", "Root cause", "Status"],
               [8, 19, 12, 8, 52, 32, 11])
    for r, e in enumerate(result["exceptions"], start=5):
        for c, v in enumerate([e["day"], e["type"], e["sku"], e["qty"],
                               e["description"], e["root_cause"], e["status"]], start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BORDER
    ws.auto_filter.ref = f"A4:G{4 + len(result['exceptions'])}"

    # --- KPI dashboard (live formulas into the sheets above) ---
    ws = wb.create_sheet("KPI_Dashboard", 0)
    title_block(ws, "Supply Chain Control Tower — KPI Dashboard",
                f"Nova Chandu Nadendla | 60 SKUs, 14 simulated days, seed {k['seed']}")
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 58
    io = "Inbound_Outbound"
    rows = [
        ("Service level (units picked / ordered)",
         f"={io}!D{total_row}/{io}!C{total_row}", "0.0%",
         "Share of ordered units actually picked and dispatched"),
        ("Order service (orders dispatched complete)",
         f"={io}!F{total_row}/{io}!E{total_row}", "0.0%",
         "Orders dispatched in full / all orders"),
        ("Stock accuracy (cycle count, day 14)",
         f'=COUNTIF(SKU_Forecast_Reorder!P5:P{sku_last},"Match")/60', "0.0%",
         "SKUs where system qty = physical qty"),
        ("Exception rate (exceptions / orders)",
         f"=COUNTA(Exceptions!A5:A{4 + len(result['exceptions'])})/{io}!E{total_row}",
         "0.0%", "Logged shortages, overages and count discrepancies per order"),
        ("Forecast error (weighted MAPE)", k["forecast_error_pct"] / 100, "0.0%",
         "Sum |actual - forecast| / sum forecast, per SKU-day"),
        ("Alerts open", f"=COUNTA(Alerts!A5:A{alerts_last})", "0",
         "Reorder, short-order, inbound and count alerts raised"),
        ("SKUs at/below reorder point now",
         f'=COUNTIF(SKU_Forecast_Reorder!L5:L{sku_last},"REORDER")', "0",
         "Live formula on the SKU sheet — change a stock qty and watch it move"),
        ("Picking travel BEFORE slotting (m, 14 days)", k["travel_before_m"], "#,##0",
         "Scattered zones, one pick visit per order, go and return"),
        ("Picking travel AFTER ABC slotting (m, 14 days)", k["travel_after_m"], "#,##0",
         "A -> Near 5 m, B -> Mid 15 m, C -> Far 30 m"),
        ("Picking travel saved", k["travel_saved_pct"] / 100, "0.0%",
         f"{k['travel_saved_m']:,} m = {k['travel_saved_min']} walking minutes "
         f"at 1.2 m/s (walking only)"),
        ("Closing stock (units)", k["closing_stock_units"], "#,##0",
         "All 60 SKUs at end of day 14"),
    ]
    header_row(ws, 4, ["KPI", "Value", "What it means"], [42, 20, 58])
    for r, (name, value, fmt, note) in enumerate(rows, start=5):
        ws.cell(row=r, column=1, value=name).border = BORDER
        cell = ws.cell(row=r, column=2, value=value)
        cell.number_format = fmt
        cell.font, cell.border = BOLD, BORDER
        cell.alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=3, value=note).border = BORDER

    chart = LineChart()
    chart.title = "Forecast vs ordered units per day (simulated)"
    chart.y_axis.title = "Units"
    chart.x_axis.title = "Simulated day"
    data = Reference(wb[io], min_col=2, max_col=3, min_row=4, max_row=last)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(Reference(wb[io], min_col=1, min_row=5, max_row=last))
    chart.height, chart.width = 7.5, 14
    ws.add_chart(chart, f"A{5 + len(rows) + 1}")

    bar = BarChart()
    bar.title = "Picking travel before vs after ABC slotting (m, simulated)"
    bar_data = Reference(ws, min_col=2, min_row=12, max_row=13)
    bar.add_data(bar_data, titles_from_data=False)
    bar.set_categories(Reference(ws, min_col=1, min_row=12, max_row=13))
    bar.height, bar.width = 7.5, 14
    ws.add_chart(bar, f"A{5 + len(rows) + 17}")

    path = HERE / "supply_chain_control_tower.xlsx"
    wb.save(path)
    return path


def build_charts(result):
    k, daily = result["kpis"], result["daily"]
    out = HERE / "charts"
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titlesize": 15,
                         "axes.labelsize": 11})
    navy, teal, amber, red = "#0F2A44", "#0E7C7B", "#E8A13A", "#C0392B"
    paths = []

    fig, ax = plt.subplots(figsize=(10, 5.6))
    days = [d["day"] for d in daily]
    ax.plot(days, [d["forecast_units"] for d in daily], marker="o",
            color=navy, label="Forecast units")
    ax.plot(days, [d["ordered_units"] for d in daily], marker="s",
            color=teal, label="Ordered units (actual demand)")
    ax.plot(days, [d["picked_units"] for d in daily], marker="^",
            color=amber, label="Picked / dispatched units")
    ax.set_title("Supply Chain Control Tower — forecast vs demand vs dispatch\n"
                 f"60 SKUs, 14 simulated days, seed {k['seed']}  |  SIMULATED DATA")
    ax.set_xlabel("Simulated day"); ax.set_ylabel("Units")
    ax.set_xticks(days); ax.grid(alpha=.25); ax.legend()
    fig.tight_layout()
    p = out / "forecast_vs_demand.png"; fig.savefig(p, dpi=160); plt.close(fig)
    paths.append(p)

    fig, axes = plt.subplots(1, 3, figsize=(11, 5.6))
    axes[0].bar(["Service\nlevel", "Order\nservice", "Stock\naccuracy"],
                [k["service_level_pct"], k["order_service_pct"], k["stock_accuracy_pct"]],
                color=[teal, navy, amber])
    axes[0].set_ylim(0, 118); axes[0].set_ylabel("%")
    axes[0].set_title("Headline KPIs (%)")
    for i, v in enumerate([k["service_level_pct"], k["order_service_pct"],
                           k["stock_accuracy_pct"]]):
        axes[0].text(i, v + 2, f"{v:.1f}%", ha="center", fontweight="bold")
    axes[1].bar(["Before\n(scattered)", "After\nABC slotting"],
                [k["travel_before_m"], k["travel_after_m"]], color=[red, teal])
    axes[1].set_ylabel("Metres walked, 14 days")
    axes[1].set_title(f"Picking travel\n-{k['travel_saved_pct']:.1f}% walking")
    for i, v in enumerate([k["travel_before_m"], k["travel_after_m"]]):
        axes[1].text(i, v + 1500, f"{v:,}", ha="center", fontweight="bold")
    counts = Counter(a["type"] for a in result["alerts"])
    labels = list(counts)
    axes[2].barh(labels, [counts[x] for x in labels], color=navy)
    axes[2].set_xlabel("Alerts raised")
    axes[2].set_title(f"Alerts by type\n({k['alerts_total']} total)")
    for i, lab in enumerate(labels):
        axes[2].text(counts[lab] + 2, i, str(counts[lab]), va="center",
                     fontweight="bold")
    fig.suptitle("Supply Chain Control Tower — tested results  |  SIMULATED DATA",
                 fontsize=15, fontweight="bold", color=navy)
    fig.tight_layout()
    p = out / "kpi_dashboard.png"; fig.savefig(p, dpi=160); plt.close(fig)
    paths.append(p)

    fig, ax = plt.subplots(figsize=(10, 5.6))
    cats = ["Match", "Shortage", "Overage"]
    vals = [k["count_matched"], k["count_shortage_skus"], k["count_overage_skus"]]
    ax.bar(cats, vals, color=[teal, red, amber])
    ax.set_ylabel("SKUs (of 60)")
    ax.set_title("Day-14 cycle count: system vs physical\n"
                 f"Stock accuracy {k['stock_accuracy_pct']:.1f}%  |  SIMULATED DATA")
    for i, v in enumerate(vals):
        ax.text(i, v + .7, str(v), ha="center", fontweight="bold")
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    p = out / "cycle_count_accuracy.png"; fig.savefig(p, dpi=160); plt.close(fig)
    paths.append(p)
    return paths


if __name__ == "__main__":
    result = run_simulation()
    print("Workbook:", build_workbook(result))
    for path in build_charts(result):
        print("Chart:", path)
    print(result["kpis"])
