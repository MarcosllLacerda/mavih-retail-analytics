"""Independent synthetic production and inventory scenarios."""

from datetime import date, timedelta
from random import Random

import numpy as np

from mavih.sources import SEED

PRODUCTS = [
    ("CAN", "Caneca personalizada", "Presentes", "Cerâmica", 49.9, 18.2, 4.8, 400.0),
    ("CAM", "Camiseta estampada", "Vestuário", "Malha", 79.9, 32.0, 7.5, 600.0),
    ("BOL", "Ecobag impressa", "Acessórios", "Algodão", 42.9, 14.7, 4.1, 300.0),
    ("CAD", "Caderno sob medida", "Papelaria", "Papel", 64.9, 24.0, 6.2, 400.0),
    ("KIT", "Kit corporativo", "Presentes", "Embalagem", 129.9, 48.0, 12.7, 800.0),
    ("TAG", "Tag personalizada", "Papelaria", "Cartão", 12.9, 3.4, 1.2, 150.0),
]


def build_operations(db):
    rng = Random(SEED + 1)
    db.execute("""CREATE TABLE simulation.fact_production_costs (
        sku VARCHAR PRIMARY KEY, product VARCHAR, category VARCHAR, material VARCHAR,
        price DOUBLE, unit_cost DOUBLE, variable_expense DOUBLE, fixed_cost DOUBLE,
        capacity INTEGER, lead_time INTEGER, material_per_unit INTEGER)""")
    costs = [(*product, rng.randint(450, 900), rng.randint(4, 12), rng.randint(1, 3)) for product in PRODUCTS]
    db.executemany(
        "INSERT INTO simulation.fact_production_costs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", costs
    )
    db.execute("""CREATE TABLE simulation.fact_inventory (
        sku VARCHAR, day DATE, units_sold INTEGER, opening_stock INTEGER, received INTEGER,
        closing_stock INTEGER, PRIMARY KEY(sku, day))""")
    rows = []
    for sku, *rest in costs:
        stock = rng.randint(85, 235)
        for offset in range(90):
            demand = rng.randint(1, 24)
            received = rng.randint(65, 155) if offset % rng.choice([8, 10, 12]) == 0 else 0
            sold = min(stock + received, demand)
            closing = stock + received - sold
            rows.append((sku, date(2025, 1, 1) + timedelta(days=offset), sold, stock, received, closing))
            stock = closing
    db.executemany("INSERT INTO simulation.fact_inventory VALUES (?, ?, ?, ?, ?, ?)", rows)

    db.execute("""CREATE VIEW simulation.product_performance AS
        WITH volumes AS (SELECT sku, sum(units_sold) AS volume FROM simulation.fact_inventory GROUP BY 1)
        SELECT c.*, v.volume,
               round(v.volume * price, 2) AS revenue,
               round(v.volume * unit_cost, 2) AS production_cost,
               round(v.volume * (price - unit_cost), 2) AS gross_profit,
               round(v.volume * (price - unit_cost - variable_expense), 2) AS contribution,
               round(v.volume * (price - unit_cost - variable_expense) - fixed_cost, 2) AS operating_result
        FROM simulation.fact_production_costs c JOIN volumes v USING(sku)""")


def inventory(db):
    records = db.execute("""
        SELECT c.sku, c.product, c.category, c.material, c.lead_time, c.capacity,
               c.material_per_unit, sum(i.units_sold), avg(i.units_sold),
               coalesce(stddev_pop(i.units_sold), 0), avg((i.opening_stock+i.closing_stock)/2.0),
               arg_max(i.closing_stock, i.day)
        FROM simulation.fact_production_costs c JOIN simulation.fact_inventory i USING(sku)
        GROUP BY ALL ORDER BY c.sku
    """).fetchall()
    result = []
    for (
        sku,
        product,
        category,
        material,
        lead,
        capacity,
        bill,
        units,
        daily,
        deviation,
        avg_stock,
        stock,
    ) in records:
        safety = int(np.ceil(1.645 * deviation * np.sqrt(lead)))
        reorder = int(np.ceil(daily * lead)) + safety
        result.append(
            dict(
                sku=sku,
                product=product,
                category=category,
                material=material,
                lead_time=lead,
                capacity=capacity,
                material_units=units * bill,
                stock=stock,
                safety_stock=safety,
                reorder_point=reorder,
                turnover=round(units / avg_stock, 2) if avg_stock else None,
                coverage=round(stock / daily, 1) if daily else None,
                at_risk=stock <= reorder,
                reorder_units=max(0, reorder + int(np.ceil(daily * 7)) - stock) if stock <= reorder else 0,
            )
        )
    return result


def financial(price, unit_cost, variable_expense, fixed_cost, volume, discount):
    net_price = price * (1 - discount / 100)
    revenue = net_price * volume
    gross_profit = revenue - unit_cost * volume
    unit_contribution = net_price - unit_cost - variable_expense
    contribution = unit_contribution * volume
    return dict(
        revenue=round(revenue, 2),
        production_cost=round(unit_cost * volume, 2),
        gross_profit=round(gross_profit, 2),
        gross_margin=round(100 * gross_profit / revenue, 2) if revenue else None,
        contribution=round(contribution, 2),
        contribution_margin=round(100 * contribution / revenue, 2) if revenue else None,
        operating_result=round(contribution - fixed_cost, 2),
        break_even=int(np.ceil(fixed_cost / unit_contribution))
        if unit_contribution > 0
        else (0 if fixed_cost == 0 and unit_contribution == 0 else None),
    )
