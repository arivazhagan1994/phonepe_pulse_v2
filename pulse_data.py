import json
from functools import lru_cache
from pathlib import Path


DATA_ROOT = Path(__file__).resolve().parent / "pulse" / "data"

METRICS = {
    "transaction_value": {
        "label": "Transaction value",
        "unit": "rupees",
        "summary": "Total payment value",
        "state_key": "amount",
    },
    "transaction_volume": {
        "label": "Transaction volume",
        "unit": "count",
        "summary": "Total transactions",
        "state_key": "count",
    },
    "registered_users": {
        "label": "Registered users",
        "unit": "count",
        "summary": "Registered users",
        "state_key": "registeredCount",
    },
    "registered_merchants": {
        "label": "Registered merchants",
        "unit": "count",
        "summary": "Registered merchants",
        "state_key": "registeredCount",
    },
}

MAP_STATE_NAMES = {
    "Andaman & Nicobar Islands": "Andaman & Nicobar",
    "Dadra & Nagar Haveli & Daman & Diu": (
        "Dadra and Nagar Haveli and Daman and Diu"
    ),
}

def _quarter_path(section, category, year, quarter):
    return (
        DATA_ROOT
        / section
        / category
        / "country"
        / "india"
        / str(year)
        / f"{quarter}.json"
    )


@lru_cache(maxsize=256)
def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_if_present(path):
    if not path.is_file():
        return None
    return _read_json(str(path))


@lru_cache(maxsize=1)
def available_periods():
    root = DATA_ROOT / "aggregated" / "transaction" / "country" / "india"
    if not root.is_dir():
        return ()

    periods = []
    for year_dir in root.iterdir():
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        for quarter_file in year_dir.glob("*.json"):
            if quarter_file.stem.isdigit() and 1 <= int(quarter_file.stem) <= 4:
                periods.append((int(year_dir.name), int(quarter_file.stem)))
    return tuple(sorted(periods))


def _registered_states(section, year, quarter):
    data = _read_if_present(
        DATA_ROOT
        / "map"
        / section
        / "hover"
        / "country"
        / "india"
        / str(year)
        / f"{quarter}.json"
    )
    if not data:
        return []

    hover = data.get("data", {}).get("hoverData", {})
    return [
        {"name": name.title(), "value": int(record.get("registeredCount", 0))}
        for name, record in hover.items()
        if record.get("registeredCount") is not None
    ]


def _transaction_states(year, quarter):
    data = _read_if_present(
        DATA_ROOT
        / "map"
        / "transaction"
        / "hover"
        / "country"
        / "india"
        / str(year)
        / f"{quarter}.json"
    )
    if not data:
        return []

    records = []
    for item in data.get("data", {}).get("hoverDataList", []):
        metrics = item.get("metric", [])
        if not metrics:
            continue
        metric = metrics[0]
        records.append(
            {
                "name": item["name"].title(),
                "amount": float(metric.get("amount", 0) or 0),
                "count": int(metric.get("count", 0) or 0),
            }
        )
    return records


def _country_registered_count(category, year, quarter):
    data = _read_if_present(_quarter_path("aggregated", category, year, quarter))
    if not data:
        return None
    return int(data.get("data", {}).get("aggregated", {}).get("registeredCount", 0))


def _transaction_categories(year, quarter):
    data = _read_if_present(
        _quarter_path("aggregated", "transaction", year, quarter)
    )
    if not data:
        return []
    categories = []
    for item in data.get("data", {}).get("transactionData", []):
        instruments = item.get("paymentInstruments", [])
        count = sum(int(instrument.get("count", 0) or 0) for instrument in instruments)
        if count:
            categories.append({"name": item["name"], "value": count})
    return categories


@lru_cache(maxsize=128)
def transaction_category_state_flows(year, quarter):
    if (year, quarter) not in available_periods():
        raise ValueError(f"No Pulse transaction data available for {year} Q{quarter}")

    state_root = (
        DATA_ROOT
        / "aggregated"
        / "transaction"
        / "country"
        / "india"
        / "state"
    )
    if not state_root.is_dir():
        return []

    flows = []
    for state_dir in state_root.iterdir():
        data = _read_if_present(state_dir / str(year) / f"{quarter}.json")
        if not data:
            continue

        state_name = state_dir.name.replace("-", " ").title()
        state_name = MAP_STATE_NAMES.get(state_name, state_name)
        categories = data.get("data", {}).get("transactionData", [])
        for category in categories:
            instruments = category.get("paymentInstruments", [])
            total = next(
                (instrument for instrument in instruments if instrument.get("type") == "TOTAL"),
                None,
            )
            value = (
                int(total.get("count", 0) or 0)
                if total
                else sum(int(instrument.get("count", 0) or 0) for instrument in instruments)
            )
            if value:
                flows.append(
                    {
                        "source": category["name"],
                        "target": state_name,
                        "value": value,
                    }
                )
    return flows


@lru_cache(maxsize=4)
def _annual_series(metric_key):
    periods_by_year = {}
    for year, quarter in available_periods():
        periods_by_year.setdefault(year, []).append(quarter)

    series = []
    for year, quarters in sorted(periods_by_year.items()):
        if metric_key in ("transaction_value", "transaction_volume"):
            state_key = METRICS[metric_key]["state_key"]
            total = 0
            found = False
            for quarter in quarters:
                states = _transaction_states(year, quarter)
                if states:
                    found = True
                    total += sum(state[state_key] for state in states)
            if found:
                series.append({"year": str(year), "value": total})
        else:
            category = "user" if metric_key == "registered_users" else "merchant"
            for quarter in reversed(quarters):
                total = _country_registered_count(category, year, quarter)
                if total is not None:
                    series.append({"year": str(year), "value": total})
                    break
    return series


@lru_cache(maxsize=64)
def dashboard_data(metric_key, year, quarter):
    if metric_key not in METRICS:
        raise ValueError(f"Unknown metric: {metric_key}")
    if (year, quarter) not in available_periods():
        raise ValueError(f"No Pulse transaction data available for {year} Q{quarter}")

    if metric_key in ("transaction_value", "transaction_volume"):
        states = _transaction_states(year, quarter)
        metric_field = METRICS[metric_key]["state_key"]
        total = sum(state[metric_field] for state in states)
        top_states = states
    else:
        section = "user" if metric_key == "registered_users" else "merchant"
        category = section
        states = _registered_states(section, year, quarter)
        total = _country_registered_count(category, year, quarter)
        if total is None:
            total = sum(state["value"] for state in states)
        top_states = states
        metric_field = "value"

    ranked_states = sorted(
        (
            {"name": state["name"], "value": state[metric_field]}
            for state in top_states
        ),
        key=lambda state: state["value"],
        reverse=True,
    )[:10]
    map_states = [
        {
            "name": MAP_STATE_NAMES.get(state["name"], state["name"]),
            "value": state[metric_field],
        }
        for state in top_states
    ]

    categories = (
        _transaction_categories(year, quarter)
        if metric_key.startswith("transaction_")
        else ranked_states[:8]
    )
    quarters_by_year = {}
    for period_year, period_quarter in available_periods():
        quarters_by_year.setdefault(period_year, []).append(period_quarter)

    return {
        "metric": METRICS[metric_key],
        "year": year,
        "quarter": quarter,
        "partial_years": [
            str(period_year)
            for period_year, quarters in sorted(quarters_by_year.items())
            if len(quarters) < 4
        ],
        "total": total,
        "top_state": ranked_states[0] if ranked_states else None,
        "states": ranked_states,
        "map_states": map_states,
        "categories": categories,
        "annual": _annual_series(metric_key),
    }


@lru_cache(maxsize=256)
def _state_district_entities(category, year, quarter):
    root = DATA_ROOT / "top" / category / "country" / "india" / "state"
    if not root.is_dir():
        return []

    entities = []
    for state_dir in root.iterdir():
        data = _read_if_present(state_dir / str(year) / f"{quarter}.json")
        if not data:
            continue

        state_name = state_dir.name.replace("-", " ").title()
        state_name = MAP_STATE_NAMES.get(state_name, state_name)
        for item in data.get("data", {}).get("districts") or []:
            metric = item.get("metric") or {}
            value = metric.get(
                "count",
                item.get("registeredUsers", item.get("registeredCount", 0)),
            )
            name = item.get("entityName", item.get("name"))
            if name and value is not None:
                entities.append(
                    {
                        "name": name.title(),
                        "state": state_name,
                        "value": int(value),
                    }
                )
    return entities


@lru_cache(maxsize=1)
def geometric_history():
    history = []
    for year, quarter in available_periods():
        transactions = dashboard_data("transaction_volume", year, quarter)
        payment_value = dashboard_data("transaction_value", year, quarter)
        users = dashboard_data("registered_users", year, quarter)
        merchants = dashboard_data("registered_merchants", year, quarter)
        transaction_districts = _state_district_entities(
            "transaction", year, quarter
        )
        user_districts = _state_district_entities("user", year, quarter)
        merchant_districts = _state_district_entities("merchant", year, quarter)
        state_amounts = {
            state["name"]: state["value"] for state in payment_value["map_states"]
        }
        transaction_states = [
            {
                "name": state["name"],
                "count": state["value"],
                "amount": state_amounts.get(state["name"], 0),
            }
            for state in transactions["map_states"]
        ]

        period_data = {
            "year": year,
            "quarter": quarter,
            "transactions": {
                "label": "Transactions",
                "unit": "count",
                "total": transactions["total"],
                "states": transactions["map_states"],
                "leaders": transactions["states"],
                "districts": transaction_districts,
                "categories": transactions["categories"],
                "total_amount": payment_value["total"],
                "average_amount": (
                    payment_value["total"] / transactions["total"]
                    if transactions["total"]
                    else 0
                ),
                "state_transactions": transaction_states,
            },
            "users": {
                "label": "Registered users",
                "unit": "count",
                "total": users["total"],
                "states": users["map_states"],
                "leaders": users["states"],
                "districts": user_districts,
            },
            "merchants": {
                "label": "Registered merchants",
                "unit": "count",
                "total": merchants["total"],
                "states": merchants["map_states"],
                "leaders": merchants["states"],
                "districts": merchant_districts,
            },
        }
        history.append(period_data)
    return history


def clear_data_cache():
    _read_json.cache_clear()
    available_periods.cache_clear()
    _annual_series.cache_clear()
    dashboard_data.cache_clear()
    transaction_category_state_flows.cache_clear()
    _state_district_entities.cache_clear()
    geometric_history.cache_clear()
