"""Préparation des données pour une variante d'image.

Lit le fichier brut de la TLC, ne garde que les courses d'un moyen de paiement,
nettoie les lignes aberrantes, réduit les colonnes et réécrit un parquet compressé
(ZSTD niveau élevé). Utilisé à l'étage "data" du Dockerfile :

    python -m tripdata.prepare --payment-type carte \
        --input data/yellow_tripdata_2025-07.parquet --output /data/trips.parquet
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from tripdata.payment import PaymentType

KEPT_COLUMNS = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "PULocationID",
    "DOLocationID",
    "fare_amount",
    "tip_amount",
    "tolls_amount",
    "total_amount",
]

MAX_DISTANCE_MILES = 100
MIN_DURATION_S = 60
MAX_DURATION_S = 5 * 3600
ZSTD_LEVEL = 19


def month_bounds(path: Path) -> tuple[datetime, datetime] | None:
    """Déduit le mois couvert à partir du nom TLC (yellow_tripdata_AAAA-MM.parquet)."""
    stem = path.stem
    try:
        year, month = stem.rsplit("_", 1)[1].split("-")
        start = datetime(int(year), int(month), 1)
    except (IndexError, ValueError):
        return None
    end = datetime(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return start, end


def build_filter(payment: PaymentType, bounds: tuple[datetime, datetime] | None) -> ds.Expression:
    expr = ds.field("payment_type") == payment.code
    expr &= ds.field("trip_distance") > 0
    expr &= ds.field("trip_distance") <= MAX_DISTANCE_MILES
    if bounds:
        start, end = bounds
        expr &= (ds.field("tpep_pickup_datetime") >= pa.scalar(start, pa.timestamp("us")))
        expr &= (ds.field("tpep_pickup_datetime") < pa.scalar(end, pa.timestamp("us")))
    return expr


def clean(table: pa.Table) -> pa.Table:
    """Supprime les courses de durée aberrante et réduit les types."""
    duration = pc.divide(
        pc.cast(pc.subtract(table["tpep_dropoff_datetime"], table["tpep_pickup_datetime"]), pa.int64()),
        1_000_000,
    )
    mask = pc.and_(pc.greater_equal(duration, MIN_DURATION_S), pc.less_equal(duration, MAX_DURATION_S))
    table = table.filter(mask)

    # types plus compacts : les montants tiennent sur un float32, les IDs de zone sur un int16
    casts = {
        "passenger_count": pa.int8(),
        "trip_distance": pa.float32(),
        "PULocationID": pa.int16(),
        "DOLocationID": pa.int16(),
        "fare_amount": pa.float32(),
        "tip_amount": pa.float32(),
        "tolls_amount": pa.float32(),
        "total_amount": pa.float32(),
    }
    for name, typ in casts.items():
        idx = table.schema.get_field_index(name)
        table = table.set_column(idx, name, pc.cast(table[name], typ, safe=False))
    return table.sort_by("tpep_pickup_datetime")


def prepare(input_path: Path, output_path: Path, payment: PaymentType) -> dict:
    dataset = ds.dataset(input_path, format="parquet")
    table = dataset.to_table(columns=KEPT_COLUMNS, filter=build_filter(payment, month_bounds(input_path)))
    rows_filtered = table.num_rows
    table = clean(table)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        b"payment_type": payment.slug.encode(),
        b"source": input_path.name.encode(),
    }
    table = table.replace_schema_metadata({**(table.schema.metadata or {}), **meta})
    pq.write_table(table, output_path, compression="zstd", compression_level=ZSTD_LEVEL)

    return {
        "payment": payment.slug,
        "rows_in_payment": rows_filtered,
        "rows_kept": table.num_rows,
        "input_mb": round(input_path.stat().st_size / 1e6, 1),
        "output_mb": round(output_path.stat().st_size / 1e6, 1),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--payment-type", required=True, help="slug : carte, especes, flex, gratuit, litige...")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        payment = PaymentType.from_slug(args.payment_type)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not args.input.exists():
        print(f"Fichier introuvable : {args.input}", file=sys.stderr)
        return 2

    report = prepare(args.input, args.output, payment)
    print(
        f"[{report['payment']}] {report['rows_kept']:,} courses gardées "
        f"(sur {report['rows_in_payment']:,}) : {report['input_mb']} Mo -> {report['output_mb']} Mo"
    )
    if report["rows_kept"] == 0:
        print("Aucune course pour ce moyen de paiement", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
