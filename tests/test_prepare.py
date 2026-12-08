from datetime import datetime

import pyarrow as pa
import pyarrow.parquet as pq

from tripdata.prepare import main, month_bounds, prepare
from tripdata.payment import PaymentType


def test_month_bounds(tmp_path):
    assert month_bounds(tmp_path / "yellow_tripdata_2025-07.parquet") == (datetime(2025, 7, 1), datetime(2025, 8, 1))
    assert month_bounds(tmp_path / "yellow_tripdata_2025-12.parquet")[1] == datetime(2026, 1, 1)
    assert month_bounds(tmp_path / "donnees.parquet") is None


def test_prepare_filters_payment_and_cleans(raw_parquet, tmp_path):
    out = tmp_path / "out" / "trips.parquet"
    report = prepare(raw_parquet, out, PaymentType.CARTE)

    table = pq.read_table(out)
    assert report["rows_kept"] == 3
    assert table.num_rows == 3
    assert table.schema.metadata[b"payment_type"] == b"carte"
    assert "payment_type" not in table.column_names
    assert table.schema.field("PULocationID").type == pa.int16()
    assert table.schema.field("fare_amount").type == pa.float32()
    pickups = table["tpep_pickup_datetime"].to_pylist()
    assert pickups == sorted(pickups)


def test_prepare_is_zstd_compressed(raw_parquet, tmp_path):
    out = tmp_path / "trips.parquet"
    prepare(raw_parquet, out, PaymentType.ESPECES)
    assert pq.ParquetFile(out).metadata.row_group(0).column(0).compression == "ZSTD"


def test_cli(raw_parquet, tmp_path, capsys):
    out = tmp_path / "trips.parquet"
    assert main(["--payment-type", "especes", "--input", str(raw_parquet), "--output", str(out)]) == 0
    assert "[especes] 1 courses" in capsys.readouterr().out


def test_cli_errors(raw_parquet, tmp_path):
    out = tmp_path / "trips.parquet"
    assert main(["--payment-type", "bitcoin", "--input", str(raw_parquet), "--output", str(out)]) == 2
    assert main(["--payment-type", "carte", "--input", str(tmp_path / "absent.parquet"), "--output", str(out)]) == 2
    assert main(["--payment-type", "litige", "--input", str(raw_parquet), "--output", str(out)]) == 1
