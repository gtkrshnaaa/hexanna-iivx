"""Deterministic mixed CSV/Parquet dataset generation and independent oracle."""

import csv
import hashlib
import json
import os
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Tuple

import pyarrow as pa
import pyarrow.parquet as pq

DEFAULT_SEED = 20261221
DEFAULT_CUSTOMERS = 6000
DEFAULT_ORDERS = 120000
DEFAULT_ITEMS_PER_ORDER = 4

SEGMENTS = ("consumer", "smb", "enterprise")
REGIONS = ("north", "south", "east", "west")
STATUSES = ("paid", "pending", "cancelled", "refunded")
CATEGORIES = ("electronics", "home", "books", "apparel")
BASE_ORDER_DATE = date(2024, 1, 1)
FILTER_START = date(2024, 3, 1)
FILTER_END = date(2024, 7, 1)

WORKLOAD_IDS = (
    "csv_aggregation",
    "parquet_aggregation",
    "three_table_mixed_join",
    "filtered_mixed_aggregation",
)

MONEY_COLUMNS = {
    "csv_aggregation": {"total_amount"},
    "parquet_aggregation": {"gross_value"},
    "three_table_mixed_join": {"revenue"},
    "filtered_mixed_aggregation": {"revenue"},
}


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _order_date(order_index: int, seed: int) -> date:
    return BASE_ORDER_DATE + timedelta(days=(order_index * 13 + seed) % 366)


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def generate_mixed_dataset(
    target_dir: str,
    seed: int = DEFAULT_SEED,
    customers: int = DEFAULT_CUSTOMERS,
    orders: int = DEFAULT_ORDERS,
    items_per_order: int = DEFAULT_ITEMS_PER_ORDER,
) -> Dict[str, Any]:
    os.makedirs(target_dir, exist_ok=True)
    customers_path = os.path.join(target_dir, "customers.csv")
    orders_path = os.path.join(target_dir, "orders.csv")
    items_path = os.path.join(target_dir, "line_items.parquet")

    with open(customers_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["customer_id", "segment", "region", "signup_date"])
        for index in range(customers):
            customer_id = index + 1
            segment = SEGMENTS[(index * 5 + seed) % len(SEGMENTS)]
            region = REGIONS[(index * 11 + seed) % len(REGIONS)]
            signup_date = date(2023, 1, 1) + timedelta(days=(index * 3 + seed) % 365)
            writer.writerow([customer_id, segment, region, signup_date.isoformat()])

    order_dates: List[date] = []
    with open(orders_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["order_id", "customer_id", "order_date", "status", "amount"])
        for index in range(orders):
            order_id = index + 1
            customer_id = 1 + ((index * 37 + seed) % customers)
            order_date = _order_date(index, seed)
            order_dates.append(order_date)
            status = STATUSES[(index * 7 + seed) % len(STATUSES)]
            amount = Decimal(5 + ((index * 17 + seed) % 99500)) / Decimal(100)
            writer.writerow(
                [order_id, customer_id, order_date.isoformat(), status, f"{_money(amount):.2f}"]
            )

    item_ids: List[int] = []
    order_ids: List[int] = []
    categories: List[str] = []
    quantities: List[int] = []
    unit_prices: List[float] = []
    ship_dates: List[date] = []
    for item_index in range(orders * items_per_order):
        order_id = 1 + (item_index // items_per_order)
        item_ids.append(item_index + 1)
        order_ids.append(order_id)
        categories.append(CATEGORIES[(item_index * 7 + seed) % len(CATEGORIES)])
        quantities.append(1 + ((item_index * 19 + seed) % 5))
        price = Decimal(5 + ((item_index * 23 + seed) % 49500)) / Decimal(100)
        unit_prices.append(float(_money(price)))
        ship_dates.append(order_dates[order_id - 1] + timedelta(days=item_index % 5))

    table = pa.table(
        {
            "item_id": pa.array(item_ids, type=pa.int64()),
            "order_id": pa.array(order_ids, type=pa.int64()),
            "product_category": pa.array(categories, type=pa.string()),
            "quantity": pa.array(quantities, type=pa.int32()),
            "unit_price": pa.array(unit_prices, type=pa.float64()),
            "ship_date": pa.array(ship_dates, type=pa.date32()),
        }
    )
    pq.write_table(table, items_path, compression="zstd")

    files = []
    for path, file_format, row_count in (
        (customers_path, "csv", customers),
        (orders_path, "csv", orders),
        (items_path, "parquet", orders * items_per_order),
    ):
        files.append(
            {
                "name": os.path.basename(path),
                "path": path,
                "format": file_format,
                "rows": row_count,
                "size_bytes": os.path.getsize(path),
                "size_mb": round(os.path.getsize(path) / (1024 * 1024), 3),
                "sha256": _sha256(path),
            }
        )
    return {
        "seed": seed,
        "customers_rows": customers,
        "orders_rows": orders,
        "line_items_rows": orders * items_per_order,
        "items_per_order": items_per_order,
        "files": files,
        "total_bytes": sum(item["size_bytes"] for item in files),
        "total_size_mb": round(sum(item["size_bytes"] for item in files) / (1024 * 1024), 3),
        "order_dates": order_dates,
    }


def dataset_manifest(dataset_info: Dict[str, Any]) -> Dict[str, Any]:
    manifest = {key: value for key, value in dataset_info.items() if key not in ("order_dates", "files")}
    manifest["files"] = [
        {key: value for key, value in item.items() if key != "path"}
        for item in dataset_info["files"]
    ]
    return manifest


def build_queries(data_dir: str) -> Dict[str, str]:
    customers = os.path.join(data_dir, "customers.csv").replace("'", "''")
    orders = os.path.join(data_dir, "orders.csv").replace("'", "''")
    items = os.path.join(data_dir, "line_items.parquet").replace("'", "''")
    return {
        "csv_aggregation": (
            f"SELECT status, COUNT(*) AS order_count, "
            f"ROUND(SUM(CAST(amount AS DECIMAL(12,2))), 2) AS total_amount "
            f"FROM read_csv_auto('{orders}', header=true) "
            f"GROUP BY status ORDER BY status"
        ),
        "parquet_aggregation": (
            f"SELECT product_category, COUNT(*) AS item_count, "
            f"SUM(quantity) AS total_quantity, "
            f"ROUND(SUM(quantity * CAST(unit_price AS DECIMAL(12,2))), 2) AS gross_value "
            f"FROM read_parquet('{items}') "
            f"GROUP BY product_category ORDER BY product_category"
        ),
        "three_table_mixed_join": (
            f"SELECT c.segment, COUNT(*) AS line_count, "
            f"ROUND(SUM(l.quantity * CAST(l.unit_price AS DECIMAL(12,2))), 2) AS revenue "
            f"FROM read_csv_auto('{orders}', header=true) o "
            f"JOIN read_parquet('{items}') l ON l.order_id = o.order_id "
            f"JOIN read_csv_auto('{customers}', header=true) c ON c.customer_id = o.customer_id "
            f"GROUP BY c.segment ORDER BY c.segment"
        ),
        "filtered_mixed_aggregation": (
            f"SELECT c.region, l.product_category, COUNT(*) AS line_count, "
            f"SUM(l.quantity) AS total_units, "
            f"ROUND(SUM(l.quantity * CAST(l.unit_price AS DECIMAL(12,2))), 2) AS revenue "
            f"FROM read_csv_auto('{orders}', header=true) o "
            f"JOIN read_parquet('{items}') l ON l.order_id = o.order_id "
            f"JOIN read_csv_auto('{customers}', header=true) c ON c.customer_id = o.customer_id "
            f"WHERE o.status = 'paid' AND o.order_date >= DATE '{FILTER_START.isoformat()}' "
            f"AND o.order_date < DATE '{FILTER_END.isoformat()}' "
            f"GROUP BY c.region, l.product_category ORDER BY c.region, l.product_category"
        ),
    }


def normalize_rows(workload_id: str, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    money_columns = MONEY_COLUMNS[workload_id]
    normalized = []
    for row in rows:
        item: Dict[str, Any] = {}
        for key in sorted(row.keys()):
            value = row[key]
            if key in money_columns:
                item[key] = f"{_money(Decimal(str(value))):.2f}"
            elif isinstance(value, bool):
                item[key] = value
            elif isinstance(value, int):
                item[key] = value
            elif isinstance(value, float):
                item[key] = int(value) if value.is_integer() else float(value)
            elif isinstance(value, Decimal):
                item[key] = int(value) if value == value.to_integral_value() else float(value)
            else:
                item[key] = str(value)
        normalized.append(item)
    return normalized


def rows_digest(rows: List[Dict[str, Any]]) -> str:
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def compute_expected_outputs(dataset_info: Dict[str, Any], data_dir: str) -> Dict[str, Any]:
    customers: Dict[int, Tuple[str, str]] = {}
    with open(os.path.join(data_dir, "customers.csv"), "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            customers[int(row["customer_id"])] = (row["segment"], row["region"])

    w1: Dict[str, List[Any]] = defaultdict(lambda: [0, Decimal("0")])
    order_meta: Dict[int, Tuple[int, str, str]] = {}
    with open(os.path.join(data_dir, "orders.csv"), "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            order_id = int(row["order_id"])
            customer_id = int(row["customer_id"])
            status = row["status"]
            order_date = row["order_date"]
            amount = Decimal(row["amount"])
            bucket = w1[status]
            bucket[0] += 1
            bucket[1] += amount
            order_meta[order_id] = (customer_id, status, order_date)

    w1_rows = [
        {"status": status, "order_count": values[0], "total_amount": _money(values[1])}
        for status, values in sorted(w1.items())
    ]

    w2: Dict[str, List[Any]] = defaultdict(lambda: [0, 0, Decimal("0")])
    w3: Dict[str, List[Any]] = defaultdict(lambda: [0, Decimal("0")])
    w4: Dict[Tuple[str, str], List[Any]] = defaultdict(lambda: [0, 0, Decimal("0")])
    parquet_file = pq.ParquetFile(os.path.join(data_dir, "line_items.parquet"))
    for batch in parquet_file.iter_batches(batch_size=50000):
        records = batch.to_pylist()
        for record in records:
            order_id = int(record["order_id"])
            category = record["product_category"]
            quantity = int(record["quantity"])
            price = Decimal(f"{float(record['unit_price']):.2f}")
            line_value = Decimal(quantity) * price
            bucket = w2[category]
            bucket[0] += 1
            bucket[1] += quantity
            bucket[2] += line_value
            customer_id, status, order_date = order_meta[order_id]
            segment, region = customers[customer_id]
            join_bucket = w3[segment]
            join_bucket[0] += 1
            join_bucket[1] += line_value
            if status == "paid" and FILTER_START.isoformat() <= order_date < FILTER_END.isoformat():
                filtered_bucket = w4[(region, category)]
                filtered_bucket[0] += 1
                filtered_bucket[1] += quantity
                filtered_bucket[2] += line_value

    w2_rows = [
        {
            "product_category": category,
            "item_count": values[0],
            "total_quantity": values[1],
            "gross_value": _money(values[2]),
        }
        for category, values in sorted(w2.items())
    ]
    w3_rows = [
        {"segment": segment, "line_count": values[0], "revenue": _money(values[1])}
        for segment, values in sorted(w3.items())
    ]
    w4_rows = [
        {
            "region": region,
            "product_category": category,
            "line_count": values[0],
            "total_units": values[1],
            "revenue": _money(values[2]),
        }
        for (region, category), values in sorted(w4.items())
    ]

    workload_rows = {
        "csv_aggregation": normalize_rows("csv_aggregation", w1_rows),
        "parquet_aggregation": normalize_rows("parquet_aggregation", w2_rows),
        "three_table_mixed_join": normalize_rows("three_table_mixed_join", w3_rows),
        "filtered_mixed_aggregation": normalize_rows("filtered_mixed_aggregation", w4_rows),
    }
    expected = {
        "dataset": dataset_manifest(dataset_info),
        "workloads": {
            workload_id: {
                "rows": workload_rows[workload_id],
                "row_count": len(workload_rows[workload_id]),
                "digest": rows_digest(workload_rows[workload_id]),
            }
            for workload_id in WORKLOAD_IDS
        },
    }
    return expected


def write_expected_outputs(expected: Dict[str, Any], output_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    temp_path = output_path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as handle:
        json.dump(expected, handle, indent=2)
        handle.write("\n")
    os.replace(temp_path, output_path)
