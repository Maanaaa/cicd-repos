"""Indicateurs calculés sur les courses préparées."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

WEEKDAYS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
DISTANCE_BINS = [0, 1, 2, 5, 10, 20, 100]
DISTANCE_LABELS = ["< 1 mi", "1-2 mi", "2-5 mi", "5-10 mi", "10-20 mi", "> 20 mi"]


@dataclass
class Kpis:
    trips: int
    median_fare: float
    median_total: float
    median_distance: float
    median_duration_min: float
    tip_rate: float | None
    revenue: float


def load(path: Path | str) -> tuple[pd.DataFrame, str | None]:
    """Charge le parquet préparé et renvoie (DataFrame, slug du moyen de paiement)."""
    table = pq.read_table(path)
    meta = table.schema.metadata or {}
    slug = meta.get(b"payment_type", b"").decode() or None
    return enrich(table.to_pandas()), slug


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    duration = df["tpep_dropoff_datetime"] - df["tpep_pickup_datetime"]
    df["duration_min"] = duration.dt.total_seconds() / 60
    df["hour"] = df["tpep_pickup_datetime"].dt.hour
    df["weekday"] = df["tpep_pickup_datetime"].dt.day_of_week
    df["date"] = df["tpep_pickup_datetime"].dt.date
    df["speed_mph"] = df["trip_distance"] / (df["duration_min"] / 60)
    return df


def compute_kpis(df: pd.DataFrame, tips_recorded: bool = True) -> Kpis:
    if df.empty:
        return Kpis(0, 0.0, 0.0, 0.0, 0.0, None, 0.0)
    tip_rate = None
    if tips_recorded:
        fares = df.loc[df["fare_amount"] > 0]
        if not fares.empty:
            tip_rate = float((fares["tip_amount"] / fares["fare_amount"]).median())
    return Kpis(
        trips=len(df),
        median_fare=round(float(df["fare_amount"].median()), 2),
        median_total=round(float(df["total_amount"].median()), 2),
        median_distance=round(float(df["trip_distance"].median()), 2),
        median_duration_min=round(float(df["duration_min"].median()), 1),
        tip_rate=tip_rate,
        revenue=round(float(df["total_amount"].sum()), 2),
    )


def trips_by_hour(df: pd.DataFrame) -> pd.Series:
    return df.groupby("hour").size().reindex(range(24), fill_value=0)


def trips_by_weekday(df: pd.DataFrame) -> pd.Series:
    counts = df.groupby("weekday").size().reindex(range(7), fill_value=0)
    counts.index = WEEKDAYS_FR
    return counts


def trips_by_day(df: pd.DataFrame) -> pd.Series:
    return df.groupby("date").size()


def distance_distribution(df: pd.DataFrame) -> pd.Series:
    bins = pd.cut(df["trip_distance"], bins=DISTANCE_BINS, labels=DISTANCE_LABELS, right=False)
    return bins.value_counts().reindex(DISTANCE_LABELS, fill_value=0)


def top_zones(df: pd.DataFrame, column: str = "PULocationID", n: int = 10) -> pd.DataFrame:
    if column not in ("PULocationID", "DOLocationID"):
        raise ValueError(f"Colonne de zone invalide : {column}")
    grouped = df.groupby(column).agg(courses=("fare_amount", "size"), total_median=("total_amount", "median"))
    grouped = grouped.sort_values("courses", ascending=False).head(n).reset_index()
    grouped = grouped.rename(columns={column: "zone"})
    grouped["part"] = grouped["courses"] / len(df)
    return grouped


def hourly_speed(df: pd.DataFrame) -> pd.Series:
    """Vitesse moyenne par heure (mph), en ignorant les vitesses irréalistes."""
    valid = df.loc[(df["speed_mph"] > 0) & (df["speed_mph"] < 80)]
    return valid.groupby("hour")["speed_mph"].median().reindex(range(24))


def rush_hour_share(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    weekday = df["weekday"] < 5
    rush = df["hour"].between(7, 9) | df["hour"].between(16, 19)
    return float((weekday & rush).sum() / len(df))
