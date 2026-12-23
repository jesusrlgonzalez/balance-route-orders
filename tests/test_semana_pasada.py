import numpy as np
import pandas as pd
import pytest

from predix import inventory as inv
from predix import semana_pasada as sp
from predix.config import TRAIN_END
from predix.model import DemandModel


@pytest.fixture(scope="module")
def published(saved):
    catalog = pd.read_csv("data/catalogo.csv")
    train = saved[saved["fecha"] <= TRAIN_END].reset_index(drop=True)
    test = saved[saved["fecha"] > TRAIN_END].reset_index(drop=True)
    model = DemandModel().fit(train)
    best, _ = inv.tune_service_levels(train, model, catalog)
    return train, test, model, catalog, best


def _sku(days):
    return pd.DataFrame({"fecha": pd.date_range("2025-01-06", periods=days), "precio_mxn": 10.0, "costo_sobre_precio": 0.8})


def test_with_constant_demand_and_no_shortage_the_rule_works():
    sim = sp.simulate_last_week(_sku(28), np.full(28, 5), 365, 5, [5] * 7)
    assert (sim["ventas"] == 5).all()


def test_one_shortage_never_recovers():
    """Una semana mala basta: después se pide menos para siempre, aunque la demanda no cambió."""
    sim = sp.simulate_last_week(_sku(70), np.full(70, 10), 365, 10, [10, 4, 4, 4, 10, 10, 10])
    assert sim["ventas"].tail(28).mean() < 9
    assert sim["ventas"].tail(28).sum() <= sim["ventas"].iloc[14:42].sum()


def test_orders_do_not_look_ahead():
    demand = np.full(28, 6)
    changed = demand.copy()
    changed[20:] = 1
    a, b = (sp.simulate_last_week(_sku(28), d, 365, 6, [6] * 7)["pedido"].iloc[:20] for d in (demand, changed))
    assert a.equals(b)


def test_published_figures(published):
    train, test, model, catalog, best = published
    exact, weekly = sp.compare(test, train, model, catalog, best)
    cost = exact["costo_reposicion_mxn"]
    assert round(cost["Regla actual"]) == pytest.approx(42119, rel=0.005)
    assert round(cost["Propuesta"]) == pytest.approx(22826, rel=0.01)
    assert cost[sp.RULE] == pytest.approx(220489, rel=0.01)
    demand = inv.estimated_demand(test, model).sum()
    assert exact.loc[sp.RULE, "unidades_perdidas"] / demand == pytest.approx(0.248, abs=0.005)
    margins = sp.tune_margins(train, model, catalog)
    tuned, _ = sp.compare(test, train, model, catalog, best, margins)
    assert tuned.loc[sp.RULE, "costo_reposicion_mxn"] == pytest.approx(54320, rel=0.05)
    assert tuned.loc[sp.RULE, "costo_reposicion_mxn"] > cost["Regla actual"]


def test_censoring_is_not_what_saves_here(published):
    """Límite declarado en el README: con 3 % de días agotados, el modelo sin censura ahorra lo mismo o más."""
    train, test, model, catalog, best = published
    plain = DemandModel(censored=False).fit(train)
    levels, _ = inv.tune_service_levels(train, plain, catalog)
    shelf = catalog.set_index("producto")["vida_util_dias"]
    total = 0.0
    for key, sku in sp._skus(test, model, catalog):
        target = inv.dynamic_levels(pd.DatetimeIndex(sku["fecha"]), plain.predict(sku).to_numpy(), plain.alpha, levels[key])
        total += inv.evaluate(inv.simulate(sku, sku["demanda_estimada"].to_numpy(), shelf[key[1]], target,
                                           sku["inventario_inicial"].iat[0]))["costo_reposicion_mxn"]
    assert total == pytest.approx(21401, rel=0.02)
