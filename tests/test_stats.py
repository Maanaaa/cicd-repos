import pytest

from tripdata.payment import PaymentType
from tripdata.prepare import prepare
from tripdata.stats import (
    compute_kpis,
    distance_distribution,
    load,
    rush_hour_share,
    top_zones,
    trips_by_hour,
    trips_by_weekday,
)


@pytest.fixture
def card_df(raw_parquet, tmp_path):
    out = tmp_path / "trips.parquet"
    prepare(raw_parquet, out, PaymentType.CARTE)
    df, slug = load(out)
    assert slug == "carte"
    return df


def test_enrich_columns(card_df):
    assert {"duration_min", "hour", "weekday", "speed_mph"} <= set(card_df.columns)
    assert card_df["duration_min"].tolist() == [15.0, 30.0, 10.0]


def test_kpis(card_df):
    k = compute_kpis(card_df)
    assert k.trips == 3
    assert k.median_distance == 3.0
    assert k.median_duration_min == 15.0
    assert k.tip_rate == pytest.approx(0.2)


def test_kpis_without_tips(card_df):
    assert compute_kpis(card_df, tips_recorded=False).tip_rate is None


def test_kpis_empty(card_df):
    assert compute_kpis(card_df.iloc[0:0]).trips == 0


def test_trips_by_hour_and_weekday(card_df):
    hours = trips_by_hour(card_df)
    assert len(hours) == 24
    assert hours[8] == 2 and hours[18] == 1
    days = trips_by_weekday(card_df)
    assert days["Lundi"] == 2 and days["Samedi"] == 1


def test_distance_distribution(card_df):
    dist = distance_distribution(card_df)
    assert dist["1-2 mi"] == 1 and dist["2-5 mi"] == 1 and dist["10-20 mi"] == 1


def test_top_zones(card_df):
    zones = top_zones(card_df, n=1)
    assert zones.loc[0, "zone"] == 132
    assert zones.loc[0, "courses"] == 2


def test_top_zones_invalid_column(card_df):
    with pytest.raises(ValueError):
        top_zones(card_df, "fare_amount")


def test_rush_hour_share(card_df):
    # lundi 8 h et lundi 18 h sont en pointe, samedi 8 h non
    assert rush_hour_share(card_df) == pytest.approx(2 / 3)
