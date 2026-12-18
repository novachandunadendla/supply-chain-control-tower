-- Supply Chain Control Tower database schema (SQLite)
-- By Nova Chandu Nadendla
-- All data is SIMULATED and anonymised. No real company data.
-- This extends the Mini-WMS schema (products, locations, inventory,
-- purchase_orders, orders, order_lines, exceptions) with planning tables:
-- demand_forecast, reorder_rules and alerts.
-- This is a conceptual WMS learning model. It is not an enterprise WMS.

CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    abc_class TEXT NOT NULL CHECK (abc_class IN ('A', 'B', 'C'))
);

CREATE TABLE IF NOT EXISTS locations (
    code TEXT PRIMARY KEY,
    zone TEXT NOT NULL CHECK (zone IN ('Near', 'Mid', 'Far')),
    distance_m INTEGER NOT NULL,
    capacity INTEGER NOT NULL
);

-- Stock is always (SKU, location, quantity).
CREATE TABLE IF NOT EXISTS inventory (
    sku TEXT NOT NULL,
    location TEXT NOT NULL,
    qty INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (sku, location),
    FOREIGN KEY (sku) REFERENCES products (sku),
    FOREIGN KEY (location) REFERENCES locations (code)
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id TEXT PRIMARY KEY,
    supplier TEXT NOT NULL,
    order_day INTEGER NOT NULL,
    expected_day INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ordered'
);

CREATE TABLE IF NOT EXISTS po_lines (
    po_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    qty_ordered INTEGER NOT NULL,
    qty_received INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (po_id, sku),
    FOREIGN KEY (po_id) REFERENCES purchase_orders (id),
    FOREIGN KEY (sku) REFERENCES products (sku)
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer TEXT NOT NULL,
    order_day INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'created'
);

CREATE TABLE IF NOT EXISTS order_lines (
    order_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    qty_ordered INTEGER NOT NULL,
    qty_picked INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (order_id, sku),
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (sku) REFERENCES products (sku)
);

CREATE TABLE IF NOT EXISTS exceptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day INTEGER NOT NULL,
    type TEXT NOT NULL,
    sku TEXT,
    qty INTEGER,
    description TEXT,
    root_cause TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    resolution TEXT
);

-- NEW in the Control Tower: one forecast row per SKU per simulated day.
CREATE TABLE IF NOT EXISTS demand_forecast (
    sku TEXT NOT NULL,
    day INTEGER NOT NULL,
    forecast_qty INTEGER NOT NULL,
    actual_qty INTEGER,
    PRIMARY KEY (sku, day),
    FOREIGN KEY (sku) REFERENCES products (sku)
);

-- NEW: planning parameters per SKU.
-- reorder_point = avg daily forecast x lead time + safety stock.
CREATE TABLE IF NOT EXISTS reorder_rules (
    sku TEXT PRIMARY KEY,
    avg_daily_forecast REAL NOT NULL,
    lead_time_days INTEGER NOT NULL,
    safety_stock INTEGER NOT NULL,
    reorder_point INTEGER NOT NULL,
    FOREIGN KEY (sku) REFERENCES products (sku)
);

-- NEW: what needs a person. Run-out risk, shortage, count mismatch.
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day INTEGER NOT NULL,
    sku TEXT,
    order_id TEXT,
    type TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
);
