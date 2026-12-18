I built a Supply Chain Control Tower from scratch — joining my three earlier logistics projects into one working system.

The problem: stock counts, warehouse slotting, and order flow usually live in separate tools, so nobody sees the whole operation until something goes wrong.

What the Control Tower does, over 14 simulated days for 60 SKUs:
• Daily demand forecast per SKU, with safety stock and reorder points
• Inbound receiving and putaway, with replenishment orders raised automatically at the reorder point
• Customer orders, picking and dispatch — short orders are flagged, not hidden
• Alerts for reorder points, short orders, inbound shortages and count mismatches
• A KPI dashboard in Excel with live formulas

How it joins my earlier projects:
• Inventory Reconciliation Dashboard → stock accuracy and exception feed
• Warehouse Slotting Optimizer → ABC zones and picking-travel view
• Mini-WMS in Python & SQL → the database and order engine, extended with forecast, reorder and alerts tables

Tested results (simulated data, seed 42 — reproducible):
• Forecast 5,508 units vs actual 5,548 — weighted forecast error 25.9%
• 1,792 orders, 99.2% dispatched complete, 15 short order lines
• 115 inbound purchase orders received, 6,645 units
• Day-14 cycle count: 42/60 SKUs matched — 70.0% stock accuracy
• Picking travel 68,930 m → 49,990 m after ABC slotting — 27.5% less walking in the simulated layout

All data is simulated and anonymised — no real company data. Tools: Excel, SQL, Python. It is a conceptual learning model of how a warehouse system works, built to show the method end to end.

Watch the video to see how it works.

Code and dashboard: https://github.com/novachandunadendla/supply-chain-control-tower
Portfolio: https://novachandunadendla.github.io/

I'm a Master's student in Technical Logistics at Universität Duisburg-Essen, seeking Working Student / internship roles in Germany and full-time English-speaking roles in Germany and the Netherlands. If you have a vacancy that fits, please let me know — it would be really helpful.

#SupplyChain #Logistics #InventoryManagement #WarehouseManagement #DemandPlanning #Excel #SQL #Python #WorkingStudent
