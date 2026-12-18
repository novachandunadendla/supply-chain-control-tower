"""
Supply Chain Control Tower
By Nova Chandu Nadendla

One integrated, simulated supply-chain operation joining three earlier
projects:
  1. Inventory Reconciliation Dashboard -> stock accuracy + exceptions
  2. Warehouse Slotting & Layout Optimizer -> ABC zones + picking travel
  3. Mini-WMS in Python & SQL -> database + receiving/putaway/picking/dispatch

New in the Tower: daily demand forecast per SKU, safety stock, reorder
points, replenishment purchase orders, and an alerts list.

All data is SIMULATED and anonymised. No real company data.
This is a conceptual WMS learning model, not an enterprise WMS.
Tools: Python (standard library + openpyxl), SQL (SQLite), Excel.

Run the demo:
  python3 demo.py
"""
import math
import random
import sqlite3
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SEED = 42
DAYS = 14
ZONES = {"Near": 5, "Mid": 15, "Far": 30}          # metres from dispatch
WALK_SPEED_M_PER_S = 1.2

CATALOGUE = [
    ("Electronics Accessories", "Phone Case"), ("Electronics Accessories", "USB Cable"),
    ("Electronics Accessories", "Wireless Earbuds"), ("Electronics Accessories", "Power Bank"),
    ("Home Goods", "Storage Box"), ("Home Goods", "LED Lamp"),
    ("Home Goods", "Kitchen Organiser"), ("Apparel", "T-Shirt"),
    ("Apparel", "Hoodie"), ("Apparel", "Socks Pack"),
    ("Toys", "Building Blocks"), ("Toys", "Plush Toy"),
    ("Toys", "Puzzle Set"), ("Beauty", "Lip Balm"),
    ("Beauty", "Face Cream"),
]
ROOT_CAUSES = [
    "Damaged item not booked out", "Wrong storage location",
    "Counting error at receiving", "Return not processed",
    "Picking error", "Moved without system update",
    "Duplicate scan", "Supplier short shipment",
]


def build_catalogue(rng):
    """60 simulated SKUs, Pareto-like demand: a few fast movers, many slow."""
    skus = []
    for i in range(60):
        category, product = CATALOGUE[i % len(CATALOGUE)]
        # Average units/day falls away across the catalogue.
        avg_daily = max(0.4, 26 * (0.93 ** i) + rng.uniform(0, 1.5))
        skus.append({
            "sku": f"SKU-{3001 + i}",
            "name": f"{product} {i // len(CATALOGUE) + 1}",
            "category": category,
            "avg_daily": round(avg_daily, 2),
            "lead_time": rng.choice([2, 2, 3, 3, 4]),
            # Scattered "before" zone, as in the slotting project.
            "before_zone": rng.choice(["Near", "Mid", "Mid", "Far", "Far", "Far"]),
        })
    ranked = sorted(skus, key=lambda s: s["avg_daily"], reverse=True)
    for idx, s in enumerate(ranked):
        s["abc"] = "A" if idx < 12 else ("B" if idx < 30 else "C")  # top 20% / next 30%
        s["zone"] = {"A": "Near", "B": "Mid", "C": "Far"}[s["abc"]]
        s["location"] = {"Near": "A01", "Mid": "B01", "Far": "C01"}[s["zone"]]
        # Safety stock covers roughly half the lead-time demand, rounded up.
        s["safety_stock"] = math.ceil(s["avg_daily"] * s["lead_time"] * 0.35)
        s["reorder_point"] = math.ceil(s["avg_daily"] * s["lead_time"]) + s["safety_stock"]
    return skus


def forecast_for(sku, day):
    """Daily forecast: average demand with a weekly pattern. Simulated."""
    weekday_factor = [1.15, 1.10, 1.00, 1.00, 1.05, 0.75, 0.60][(day - 1) % 7]
    return max(0, round(sku["avg_daily"] * weekday_factor))


def create_db(db_path):
    path = Path(db_path)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    return conn


def run_simulation(seed=SEED, days=DAYS, db_path=None, verbose=False):
    """Run the whole simulated operation. Returns a results dict."""
    rng = random.Random(seed)
    skus = build_catalogue(rng)
    by_sku = {s["sku"]: s for s in skus}
    conn = create_db(db_path or (HERE / "control_tower.db"))

    conn.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?)",
        [(s["sku"], s["name"], s["category"], s["abc"]) for s in skus])
    conn.executemany(
        "INSERT INTO locations VALUES (?, ?, ?, ?)",
        [("A01", "Near", 5, 100000), ("B01", "Mid", 15, 100000),
         ("C01", "Far", 30, 100000), ("RCV", "Near", 5, 100000)])
    conn.executemany(
        "INSERT INTO reorder_rules VALUES (?, ?, ?, ?, ?)",
        [(s["sku"], s["avg_daily"], s["lead_time"], s["safety_stock"],
          s["reorder_point"]) for s in skus])

    stock = {}
    for s in skus:  # opening stock: a little above the reorder point
        qty = max(1, round(s["reorder_point"] * rng.uniform(0.7, 1.3)))
        stock[s["sku"]] = qty
        conn.execute("INSERT INTO inventory VALUES (?, ?, ?)",
                     (s["sku"], s["location"], qty))

    def save_stock(sku):
        conn.execute("UPDATE inventory SET qty = ? WHERE sku = ?",
                     (stock[sku], sku))

    def alert(day, sku, order_id, kind, message):
        conn.execute(
            "INSERT INTO alerts (day, sku, order_id, type, message) VALUES (?, ?, ?, ?, ?)",
            (day, sku, order_id, kind, message))

    def exception(day, kind, sku, qty, description, root_cause):
        conn.execute(
            "INSERT INTO exceptions (day, type, sku, qty, description, root_cause) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (day, kind, sku, qty, description, root_cause))

    inbound = []        # (arrival_day, po_id, sku, qty)
    mape_total = mape_count = 0
    daily = []
    totals = defaultdict(int)
    po_no = order_no = 0
    open_po_skus = set()

    for day in range(1, days + 1):
        # --- Inbound: receive purchase orders due today, put away same day ---
        received_units = received_pos = 0
        for arrival, po_id, sku, qty in [x for x in inbound if x[0] == day]:
            received = qty
            # Occasional simulated receiving variance.
            roll = rng.random()
            if roll < 0.06 and qty > 5:
                received = qty - rng.randint(1, 4)
                exception(day, "Shortage", sku, qty - received,
                          f"{po_id}: received {received} of {qty} ordered",
                          "Supplier short shipment")
                alert(day, sku, None, "Inbound shortage",
                      f"{sku}: {po_id} arrived {qty - received} units short")
            elif roll > 0.96:
                received = qty + rng.randint(1, 3)
                exception(day, "Overage", sku, received - qty,
                          f"{po_id}: received {received} of {qty} ordered",
                          "Return not processed")
            stock[sku] += received
            save_stock(sku)
            open_po_skus.discard(sku)
            conn.execute("UPDATE purchase_orders SET status = 'received' WHERE id = ?",
                         (po_id,))
            conn.execute("UPDATE po_lines SET qty_received = ? WHERE po_id = ? AND sku = ?",
                         (received, po_id, sku))
            received_units += received
            received_pos += 1
        inbound = [x for x in inbound if x[0] > day]

        # --- Demand: forecast vs actual, customer orders, picking, dispatch ---
        forecast_units = actual_units = ordered_units = picked_units = 0
        orders_today = dispatched_orders = short_lines = 0
        travel_after = travel_before = 0
        for s in skus:
            forecast = forecast_for(s, day)
            actual = max(0, round(rng.gauss(forecast, max(0.6, forecast * 0.3))))
            if rng.random() < 0.04:  # simulated demand spike
                actual = round(actual * 1.6)
            conn.execute("INSERT INTO demand_forecast VALUES (?, ?, ?, ?)",
                         (s["sku"], day, forecast, actual))
            forecast_units += forecast
            actual_units += actual
            if forecast > 0:
                mape_total += abs(actual - forecast)
                mape_count += forecast
            # Split daily demand into small customer orders (2-6 units),
            # so fast movers generate more pick visits, as in real life.
            remaining = actual
            while remaining > 0:
                chunk = min(remaining, rng.randint(2, 6))
                remaining -= chunk
                order_no += 1
                orders_today += 1
                order_id = f"ORD-{6000 + order_no}"
                picked = min(chunk, stock[s["sku"]])
                stock[s["sku"]] -= picked
                save_stock(s["sku"])
                conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?)",
                             (order_id, "Customer (simulated)", day,
                              "dispatched" if picked == chunk else "short"))
                conn.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)",
                             (order_id, s["sku"], chunk, picked))
                ordered_units += chunk
                picked_units += picked
                if picked == chunk:
                    dispatched_orders += 1
                else:
                    short_lines += 1
                    exception(day, "Shortage", s["sku"], chunk - picked,
                              f"{order_id}: {chunk - picked} units short at picking",
                              "Stock below reorder point")
                    alert(day, s["sku"], order_id, "Order short",
                          f"{order_id}: {s['sku']} short by {chunk - picked} units")
                if picked > 0:  # one pick visit per order, go and return
                    travel_after += 2 * ZONES[s["zone"]]
                    travel_before += 2 * ZONES[s["before_zone"]]

        # --- Reorder check: alert + replenishment PO below reorder point ---
        reorder_alerts = pos_raised = 0
        for s in skus:
            if stock[s["sku"]] <= s["reorder_point"] \
                    and s["sku"] not in open_po_skus:
                reorder_alerts += 1
                alert(day, s["sku"], None, "Reorder point reached",
                      f"{s['sku']}: stock {stock[s['sku']]} <= reorder point "
                      f"{s['reorder_point']} (safety stock {s['safety_stock']})")
                if True:
                    po_no += 1
                    po_id = f"PO-{2000 + po_no}"
                    qty = math.ceil(s["avg_daily"] * 7) + s["safety_stock"]
                    arrival = day + s["lead_time"]
                    conn.execute("INSERT INTO purchase_orders VALUES (?, ?, ?, ?, 'ordered')",
                                 (po_id, "Supplier (simulated)", day, arrival))
                    conn.execute("INSERT INTO po_lines VALUES (?, ?, ?, 0)",
                                 (po_id, s["sku"], qty))
                    inbound.append((arrival, po_id, s["sku"], qty))
                    open_po_skus.add(s["sku"])
                    pos_raised += 1

        row = {
            "day": day, "forecast_units": forecast_units, "actual_units": actual_units,
            "ordered_units": ordered_units, "picked_units": picked_units,
            "orders": orders_today, "dispatched_orders": dispatched_orders,
            "short_lines": short_lines, "received_pos": received_pos,
            "received_units": received_units, "pos_raised": pos_raised,
            "reorder_alerts": reorder_alerts,
            "travel_after_m": travel_after, "travel_before_m": travel_before,
            "closing_stock_units": sum(stock.values()),
        }
        daily.append(row)
        for key, value in row.items():
            if key != "day":
                totals[key] += value
        if verbose:
            print(f"Day {day:2d}: forecast {forecast_units:4d} | ordered {ordered_units:4d} | "
                  f"picked {picked_units:4d} | orders dispatched "
                  f"{dispatched_orders}/{orders_today} | inbound {received_units:4d} units "
                  f"({received_pos} POs) | reorder alerts {reorder_alerts} | "
                  f"stock {row['closing_stock_units']:,}")

    # --- Cycle count on the final day: system vs physical (reconciliation) ---
    count_rows = []
    matched = shortage_skus = overage_skus = shortage_units = overage_units = 0
    for s in skus:
        system_qty = stock[s["sku"]]
        physical = system_qty
        roll = rng.random()
        if roll < 0.17 and system_qty > 3:
            physical = system_qty - rng.randint(1, min(6, system_qty))
        elif roll > 0.90:
            physical = system_qty + rng.randint(1, 4)
        variance = physical - system_qty
        if variance == 0:
            matched += 1
            kind, cause = "Match", ""
        elif variance < 0:
            shortage_skus += 1
            shortage_units += -variance
            kind, cause = "Shortage", rng.choice(ROOT_CAUSES[:6])
            exception(days, "Count discrepancy", s["sku"], -variance,
                      f"Cycle count: system {system_qty}, physical {physical}", cause)
            alert(days, s["sku"], None, "Count mismatch",
                  f"{s['sku']}: system {system_qty}, physical {physical}")
        else:
            overage_skus += 1
            overage_units += variance
            kind, cause = "Overage", rng.choice(ROOT_CAUSES[2:])
            exception(days, "Count discrepancy", s["sku"], variance,
                      f"Cycle count: system {system_qty}, physical {physical}", cause)
            alert(days, s["sku"], None, "Count mismatch",
                  f"{s['sku']}: system {system_qty}, physical {physical}")
        count_rows.append({**s, "system_qty": system_qty, "physical_qty": physical,
                           "variance": variance, "result": kind, "root_cause": cause,
                           "closing_stock": system_qty})

    conn.commit()
    alerts = [dict(r) for r in conn.execute(
        "SELECT day, sku, order_id, type, message, status FROM alerts ORDER BY day, id")]
    exceptions = [dict(r) for r in conn.execute(
        "SELECT day, type, sku, qty, description, root_cause, status "
        "FROM exceptions ORDER BY day, id")]
    conn.close()

    service_level = totals["picked_units"] / totals["ordered_units"] * 100
    order_service = totals["dispatched_orders"] / totals["orders"] * 100
    forecast_error = mape_total / mape_count * 100  # weighted MAPE
    travel_saved = totals["travel_before_m"] - totals["travel_after_m"]
    kpis = {
        "seed": seed, "days": days, "skus": len(skus),
        "forecast_units": totals["forecast_units"],
        "actual_units": totals["actual_units"],
        "forecast_error_pct": round(forecast_error, 1),
        "ordered_units": totals["ordered_units"],
        "picked_units": totals["picked_units"],
        "service_level_pct": round(service_level, 1),
        "orders": totals["orders"],
        "dispatched_orders": totals["dispatched_orders"],
        "order_service_pct": round(order_service, 1),
        "short_lines": totals["short_lines"],
        "received_pos": totals["received_pos"],
        "received_units": totals["received_units"],
        "pos_raised": totals["pos_raised"],
        "reorder_alerts": totals["reorder_alerts"],
        "alerts_total": len(alerts),
        "exceptions_total": len(exceptions),
        "exception_rate_pct": round(len(exceptions) / totals["orders"] * 100, 1),
        "count_matched": matched, "count_shortage_skus": shortage_skus,
        "count_overage_skus": overage_skus,
        "count_shortage_units": shortage_units, "count_overage_units": overage_units,
        "stock_accuracy_pct": round(matched / len(skus) * 100, 1),
        "travel_before_m": totals["travel_before_m"],
        "travel_after_m": totals["travel_after_m"],
        "travel_saved_m": travel_saved,
        "travel_saved_pct": round(travel_saved / totals["travel_before_m"] * 100, 1),
        "travel_saved_min": round(travel_saved / WALK_SPEED_M_PER_S / 60, 1),
        "closing_stock_units": sum(stock.values()),
        "skus_to_relocate": sum(1 for s in skus if s["before_zone"] != s["zone"]),
    }
    return {"kpis": kpis, "skus": count_rows, "daily": daily,
            "alerts": alerts, "exceptions": exceptions}


if __name__ == "__main__":
    result = run_simulation(verbose=True)
    print(result["kpis"])
