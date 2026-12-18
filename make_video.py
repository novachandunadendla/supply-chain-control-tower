"""
Make how-it-works.mp4 (1280x720, silent, captioned slides + real charts).
By Nova Chandu Nadendla. All data SIMULATED and anonymised.
Run: python3 make_video.py   (needs ffmpeg on PATH)
"""
import subprocess
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import image as mpimg

from control_tower import run_simulation

HERE = Path(__file__).parent
NAVY, TEAL, LIGHT = "#0F2A44", "#0E7C7B", "#EAF2F8"
result = run_simulation()
k = result["kpis"]
frames = HERE / ".video_frames"
frames.mkdir(exist_ok=True)


def slide(index, title, lines, seconds=7):
    fig, ax = plt.subplots(figsize=(12.8, 7.2))
    fig.patch.set_facecolor(NAVY)
    ax.set_facecolor(NAVY)
    ax.axis("off")
    ax.text(0.06, 0.88, title, color="white", fontsize=34, fontweight="bold",
            transform=ax.transAxes, va="top")
    y = 0.72
    for line in lines:
        for wrapped in textwrap.wrap(line, 58) or [""]:
            ax.text(0.06, y, wrapped, color=LIGHT, fontsize=21,
                    transform=ax.transAxes, va="top")
            y -= 0.075
        y -= 0.03
    ax.text(0.06, 0.05, "SIMULATED DATA — no real company data",
            color="#9FD8D7", fontsize=15, transform=ax.transAxes)
    path = frames / f"frame_{index:02d}.png"
    fig.savefig(path, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path, seconds


def chart_slide(index, chart_name, caption, seconds=9):
    fig, ax = plt.subplots(figsize=(12.8, 7.2))
    fig.patch.set_facecolor("white")
    ax.axis("off")
    ax.imshow(mpimg.imread(HERE / "charts" / chart_name))
    ax.set_title(caption, fontsize=20, fontweight="bold", color=NAVY, pad=14)
    path = frames / f"frame_{index:02d}.png"
    fig.savefig(path, dpi=100, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path, seconds


parts = [
    slide(1, "Supply Chain Control Tower", [
        "Built from scratch by Nova Chandu Nadendla",
        "One system joining three earlier projects:",
        "inventory reconciliation, warehouse slotting,",
        "and a mini warehouse system in Python & SQL.",
        "60 SKUs, 14 simulated days, seed 42.",
    ]),
    slide(2, "How it works", [
        "1. Forecast demand per SKU, every day.",
        "2. Safety stock + reorder point per SKU.",
        "3. Inbound receiving and putaway.",
        "4. Customer orders, picking, dispatch.",
        "5. Alerts: reorder, short order, count mismatch.",
        "6. KPI dashboard in Excel with live formulas.",
    ]),
    chart_slide(3, "forecast_vs_demand.png",
                "Forecast vs actual demand vs dispatch (simulated)"),
    slide(4, "Tested results", [
        f"Forecast {k['forecast_units']:,} units, actual {k['actual_units']:,} units.",
        f"Weighted forecast error {k['forecast_error_pct']:.1f}%.",
        f"Service level {k['service_level_pct']:.1f}% of units,",
        f"{k['order_service_pct']:.1f}% of {k['orders']:,} orders dispatched complete.",
        f"Short order lines: {k['short_lines']}. Exceptions logged: {k['exceptions_total']}.",
    ]),
    chart_slide(5, "kpi_dashboard.png",
                "KPIs, picking travel and alerts (simulated)"),
    slide(6, "Stock accuracy + slotting", [
        f"Day-14 cycle count: {k['count_matched']}/60 SKUs matched.",
        f"Stock accuracy {k['stock_accuracy_pct']:.1f}%.",
        f"Picking travel {k['travel_before_m']:,} m -> {k['travel_after_m']:,} m.",
        f"That is {k['travel_saved_pct']:.1f}% less walking in the simulated layout.",
        "Walking time only. The before layout is deliberately scattered.",
    ]),
    chart_slide(7, "cycle_count_accuracy.png",
                "Cycle count: system vs physical (simulated)"),
    slide(8, "Tools + honest limits", [
        "Excel, SQL, Python. Power BI is part of my wider toolkit.",
        "Conceptual warehouse-system learning model only.",
        "All data simulated and anonymised.",
        "With real data, the method stays the same:",
        "real sales history, real lead times, real service level.",
        "GitHub: novachandunadendla / supply-chain-control-tower",
    ]),
]

concat = frames / "concat.txt"
with concat.open("w") as fh:
    for path, seconds in parts:
        fh.write(f"file '{path}'\nduration {seconds}\n")
    fh.write(f"file '{parts[-1][0]}'\n")

out = HERE / "how-it-works.mp4"
subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
    "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,"
           "pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
    "-c:v", "libx264", "-movflags", "+faststart", str(out),
], check=True, capture_output=True, text=True)
print("Video:", out)
