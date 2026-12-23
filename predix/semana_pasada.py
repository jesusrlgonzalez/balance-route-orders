"""¿Y si solo pido lo que vendí la semana pasada? Esa regla, simulada con sus propias ventas.

El detalle que importa: si un producto se agota, la venta registrada es menor que la demanda, y la semana
siguiente se pide menos. La regla se alimenta de sus propios faltantes.
"""
import numpy as np
import pandas as pd

from .config import REVIEW_DAYS
from .generate import simulate_inventory
from .inventory import dynamic_levels, estimated_demand, evaluate, owner_levels, simulate

MARGINS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
RULE = "Lo de la semana pasada"


def coverage(day):
    """Días que cubre el pedido: el del lunes, tres; el del jueves, cuatro."""
    return 3 if day.dayofweek == REVIEW_DAYS[0] else 4


def simulate_last_week(sku, demand, shelf_life, initial, previous, margin=0.0):
    """Nivel objetivo = lo vendido en esos mismos días de la semana anterior × (1 + margen).

    previous: ventas de los 7 días anteriores al periodo.
    """
    dates = pd.DatetimeIndex(sku["fecha"])
    sales = [int(v) for v in previous]
    if len(sales) != 7:
        raise ValueError("previous debe traer 7 días")

    def target(i, _closing):
        last_week = sales[i + 1:i + 1 + coverage(dates[i])]    # sales[i + 7] es hoy
        return np.ceil(round(sum(last_week) * (1 + margin), 6))

    sim = simulate_inventory(dates, demand, shelf_life, target, int(initial), sales)
    sim["demanda"] = demand
    sim["precio"] = sku["precio_mxn"].to_numpy()
    sim["costo"] = sim["precio"] * sku["costo_sobre_precio"].to_numpy()
    return sim


def _skus(df, model, catalog):
    df = df.merge(catalog[["producto", "costo_sobre_precio"]], on="producto")
    df["demanda_estimada"] = estimated_demand(df, model)
    return df.sort_values("fecha").groupby(["tienda", "producto"])


def last_week_days(df, before, model, catalog, margin=0.0):
    """Simulación diaria de la regla. `margin`: número o diccionario por (tienda, producto)."""
    shelf = catalog.set_index("producto")["vida_util_dias"]
    history = before.sort_values("fecha").groupby(["tienda", "producto"])["ventas"]
    out = {}
    for key, sku in _skus(df, model, catalog):
        m = margin[key] if isinstance(margin, dict) else margin
        out[key] = simulate_last_week(sku, sku["demanda_estimada"].to_numpy(), shelf[key[1]],
                                      sku["inventario_inicial"].iat[0], history.get_group(key).tail(7), m)
    return out


def tune_margins(train, model, catalog, margins=MARGINS):
    """El margen de seguridad más rentable por tienda y producto, elegido solo con el periodo de entrenamiento."""
    start = train["fecha"].min() + pd.Timedelta(days=7)
    before, rest = train[train["fecha"] < start], train[train["fecha"] >= start].reset_index(drop=True)
    profit = pd.DataFrame({m: {k: evaluate(s)["utilidad_mxn"]
                               for k, s in last_week_days(rest, before, model, catalog, m).items()} for m in margins})
    return profit.idxmax(axis=1).to_dict()


def compare(df, before, model, catalog, service_by_sku, margin=0.0):
    """Las tres reglas con la misma demanda: totales por regla y unidades por semana."""
    shelf = catalog.set_index("producto")["vida_util_dias"]
    owner = owner_levels(df)
    sims = {RULE: last_week_days(df, before, model, catalog, margin), "Regla actual": {}, "Propuesta": {}}
    for key, sku in _skus(df, model, catalog):
        demand, initial = sku["demanda_estimada"].to_numpy(), sku["inventario_inicial"].iat[0]
        levels = dynamic_levels(pd.DatetimeIndex(sku["fecha"]), model.predict(sku).to_numpy(), model.alpha,
                                service_by_sku[key])
        sims["Regla actual"][key] = simulate(sku, demand, shelf[key[1]], owner[key], initial)
        sims["Propuesta"][key] = simulate(sku, demand, shelf[key[1]], levels, initial)
    totals = pd.DataFrame({rule: pd.DataFrame([evaluate(s) for s in by.values()]).sum() for rule, by in sims.items()}).T
    weekly = {rule: pd.concat(by.values())["ventas"].groupby(level=0).sum() for rule, by in sims.items()}
    weekly["Demanda"] = pd.concat(sims[RULE].values())["demanda"].groupby(level=0).sum()
    weekly = pd.DataFrame(weekly)
    weeks = weekly.groupby(weekly.index.to_period("W"))
    weekly = weeks.sum()[weeks.size() == 7]                     # solo semanas completas
    weekly.index = weekly.index.start_time
    return totals, weekly
