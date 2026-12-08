from datetime import datetime, timedelta

import pyarrow as pa
import pyarrow.parquet as pq
import pytest


def _trip(pickup, minutes, distance, payment, fare, tip=0.0, pu=132, do=236, passengers=1):
    return {
        "VendorID": 2,
        "tpep_pickup_datetime": pickup,
        "tpep_dropoff_datetime": pickup + timedelta(minutes=minutes),
        "passenger_count": passengers,
        "trip_distance": distance,
        "RatecodeID": 1,
        "store_and_fwd_flag": "N",
        "PULocationID": pu,
        "DOLocationID": do,
        "payment_type": payment,
        "fare_amount": fare,
        "extra": 0.0,
        "mta_tax": 0.5,
        "tip_amount": tip,
        "tolls_amount": 0.0,
        "improvement_surcharge": 1.0,
        "total_amount": fare + tip + 1.5,
        "congestion_surcharge": 0.0,
        "Airport_fee": 0.0,
        "cbd_congestion_fee": 0.0,
    }


@pytest.fixture
def raw_rows():
    base = datetime(2025, 7, 7, 8, 0)  # un lundi
    return [
        _trip(base, 15, 3.0, 1, 20.0, tip=4.0),
        _trip(base + timedelta(hours=10), 30, 12.0, 1, 50.0, tip=10.0, pu=138),
        _trip(base + timedelta(days=5), 10, 1.5, 1, 10.0, tip=2.0),
        _trip(base, 12, 2.0, 2, 15.0),  # espèces
        _trip(base, 20, 0.0, 1, 12.0),  # distance nulle -> écartée
        _trip(base, 0.5, 1.0, 1, 5.0),  # 30 s -> écartée
        _trip(base, 15, 150.0, 1, 300.0),  # 150 miles -> écartée
        _trip(datetime(2009, 1, 1, 8, 0), 15, 3.0, 1, 20.0),  # hors du mois -> écartée
    ]


@pytest.fixture
def raw_parquet(tmp_path, raw_rows):
    path = tmp_path / "yellow_tripdata_2025-07.parquet"
    pq.write_table(pa.Table.from_pylist(raw_rows), path)
    return path
