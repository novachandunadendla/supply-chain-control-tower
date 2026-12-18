# Supply Chain Control Tower

**By Nova Chandu Nadendla** — MSc Technical Logistics, Universität Duisburg-Essen

> **All data in this project is SIMULATED and anonymised.** No real company
> data is used anywhere: not in the database, the Excel workbook, the
> charts, or the video. Every number below comes from one deterministic
> simulation run, seed 42, so anyone can reproduce it exactly.

## The problem

Three separate tools each show one part of a supply-chain operation:
stock counts show accuracy, slotting shows walking distance, and a
warehouse system shows orders moving. Nobody sees the whole picture
until something goes wrong — a SKU runs out, an order is short, or a
count does not match the system.

The Control Tower joins those three views into one operation a manager
can watch: forecast says what will run out, stock says what is actually
there, orders say what must go out, and alerts say what needs a person.

## What it does

Over 14 simulated days, for a 60-SKU e-commerce-style catalogue
(electronics accessories, home goods, apparel, toys, beauty):

1. **Demand forecast** per SKU per day, with a weekly pattern.
2. **Safety stock and reorder point** per SKU:
   `reorder point = avg daily forecast x lead time + safety stock`.
3. **Inbound** — replenishment purchase orders are raised automatically
   at the reorder point, received after the SKU's lead time, and put
   away into ABC zones. Occasional receiving shortages/overages are
   logged as exceptions with a root cause.
4. **Outbound** — daily demand is split into small customer orders
   (2–6 units), picked from stock, and dispatched complete or flagged
   short. Short orders raise an alert and an exception.
5. **Alerts** — reorder point reached, order short, inbound shortage,
   count mismatch.
6. **Cycle count** on day 14 — system quantity vs physical quantity
   per SKU, Match / Shortage / Overage with root causes.
7. **KPI dashboard in Excel** with live formulas: service level, order
   service, stock accuracy, exception rate, forecast error, alerts,
   picking travel before vs after ABC slotting.

## How the three earlier projects feed in

| Earlier project | What it contributes here |
|---|---|
| Inventory Reconciliation Dashboard | 60-SKU catalogue shape, system-vs-physical count, Match/Shortage/Overage flags, root-cause log, stock-accuracy KPI |
| Warehouse Slotting & Layout Optimizer | ABC classes (A = top 20%, B = next 30%, C = rest), Near 5 m / Mid 15 m / Far 30 m zones, picking-travel model at 1.2 m/s walking speed |
| Mini-WMS in Python & SQL | Database design (products, locations, inventory, purchase orders, orders, order lines, exceptions) and the receiving → putaway → picking → dispatch flow, extended with `demand_forecast`, `reorder_rules`, and `alerts` tables |

Nothing was rebuilt from scratch for its own sake, and the original
three project folders are unchanged.

## Architecture

- `schema.sql` — SQLite schema: the Mini-WMS tables plus the three new
  planning tables (`demand_forecast`, `reorder_rules`, `alerts`).
- `control_tower.py` — the simulation engine. Python standard library
  only. `run_simulation(seed=42)` returns KPIs, daily rows, SKU rows,
  alerts, and exceptions, and writes `control_tower.db`.
- `build_dashboard.py` — builds the Excel workbook (openpyxl, live
  formulas, conditional formatting, charts) and the PNG chart images
  (matplotlib).
- `demo.py` — runs the whole operation end to end, prints each stage,
  rebuilds the dashboard and charts.
- `make_video.py` — builds `how-it-works.mp4` from captioned slides and
  the real chart images (needs ffmpeg).

Tools: **Excel, SQL, Python**. Power BI is part of my wider toolkit;
this workbook is Excel so the formulas can be inspected directly.
This is a **conceptual warehouse-system learning model** — it shows how
such a system works underneath. It is not an enterprise WMS, and no
claim is made about any specific enterprise system.

## Tested results (seed 42, 14 days, 60 SKUs)

From `python3 demo.py`, reproduced exactly on every run:

- Forecast **5,508 units** vs actual demand **5,548 units** —
  weighted forecast error **25.9%**
- **1,792 customer orders**; service level **99.2% of units** and
  **99.2% of orders** dispatched complete; **15 short order lines**
- Inbound: **115 purchase orders received, 6,645 units**;
  **122 replenishment POs raised** at reorder points
- **159 alerts** raised (122 reorder, 15 order-short, 4 inbound
  shortage, 18 count mismatch) and **40 exceptions** logged
  (**2.2%** of orders)
- Day-14 cycle count: **42/60 SKUs matched — 70.0% stock accuracy**;
  12 shortage SKUs (49 units), 6 overage SKUs (15 units)
- Picking travel over 14 days: **68,930 m before** ABC slotting
  (scattered zones) → **49,990 m after** — **18,940 m saved, 27.5%
  less walking, 263.1 walking minutes** at 1.2 m/s. Walking time only;
  picking, scanning, and packing time is unchanged.
- **31 of 60 SKUs** would relocate into their ABC zone.
- Closing stock: **2,753 units**

## How to run it (2-minute demo)

```bash
cd supply-chain-control-tower
python3 demo.py
```

That prints the 14 days stage by stage, the cycle count, the travel
comparison, and the final KPIs, then rebuilds:

- `supply_chain_control_tower.xlsx` — open **KPI_Dashboard** first,
  then **Alerts**, then **SKU_Forecast_Reorder**. Change a closing-stock
  quantity on the SKU sheet and the REORDER status and the KPI count
  update — those are live Excel formulas.
- `charts/forecast_vs_demand.png`, `charts/kpi_dashboard.png`,
  `charts/cycle_count_accuracy.png`

Optional: `python3 make_video.py` rebuilds `how-it-works.mp4`
(69 seconds, 1280×720, silent with captions).

Requirements: Python 3 with `openpyxl` and `matplotlib` for the
dashboard/charts; the engine itself is standard library only.

## Honest limits

- **Simulated data.** Demand, lead times, receiving variances, and
  count discrepancies are generated, not measured. The 27.5% travel
  saving reflects a deliberately scattered "before" layout, as in the
  slotting project — a real warehouse would usually save less. The
  point is the method and that the model shows its working.
- The forecast is a simple average-with-weekly-pattern model, not a
  statistical forecasting package. Its 25.9% weighted error is reported,
  not hidden.
- One primary location per SKU, same-day putaway, no carrier or
  supplier feeds, no real-time integration.
- Safety stock uses a simple rule (about a third of lead-time demand),
  not a service-level z-score calculation.

## What I would do with real data

Replace simulated demand with real sales history, set safety stock from
real lead-time variability, validate the forecast against real service
level, and count the fastest movers more often. The method stays the
same — only the inputs get real.

## Skills demonstrated

Supply chain planning, demand forecasting (basic), safety stock and
reorder points, inventory management and reconciliation, ABC slotting,
exception handling and root-cause analysis, KPI reporting,
Excel, SQL, Python.
