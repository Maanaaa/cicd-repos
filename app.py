"""Tableau de bord des courses de taxis jaunes de New York, pour un moyen de paiement."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from tripdata import __version__
from tripdata.payment import PaymentType
from tripdata.stats import (
    compute_kpis,
    distance_distribution,
    hourly_speed,
    load,
    rush_hour_share,
    top_zones,
    trips_by_day,
    trips_by_hour,
    trips_by_weekday,
)

DATA_PATH = Path(os.environ.get("TRIPS_DATA", "data/trips.parquet"))

st.set_page_config(page_title="NYC Taxi", page_icon="🚕", layout="wide")


@st.cache_data(show_spinner="Chargement des courses…")
def get_data(path: str):
    return load(path)


def dollars(value: float) -> str:
    return f"{value:,.2f} $".replace(",", " ")


def main() -> None:
    if not DATA_PATH.exists():
        st.error(f"Données introuvables : `{DATA_PATH}`")
        st.stop()

    df, slug = get_data(str(DATA_PATH))
    payment = PaymentType.from_slug(os.environ.get("PAYMENT_TYPE") or slug or "inconnu")

    st.title(f"🚕 Taxis jaunes de New York : {payment.label}")
    period = f"{df['tpep_pickup_datetime'].min():%d/%m/%Y} → {df['tpep_pickup_datetime'].max():%d/%m/%Y}"
    st.caption(f"Courses payées par « {payment.label} » · {period} · source : NYC TLC")

    kpis = compute_kpis(df, tips_recorded=payment.tips_recorded)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Courses", f"{kpis.trips:,}".replace(",", " "))
    c2.metric("Prix médian", dollars(kpis.median_total))
    c3.metric("Distance médiane", f"{kpis.median_distance} mi")
    c4.metric("Durée médiane", f"{kpis.median_duration_min} min")
    if kpis.tip_rate is not None:
        c5.metric("Pourboire médian", f"{kpis.tip_rate:.0%}")
    else:
        c5.metric("Pourboire", "non enregistré", help="La TLC n'enregistre les pourboires que pour les paiements par carte.")

    st.metric("Chiffre d'affaires total", dollars(kpis.revenue))

    left, right = st.columns(2)
    with left:
        st.subheader("Courses par heure")
        st.bar_chart(trips_by_hour(df))
        st.caption(f"{rush_hour_share(df):.0%} des courses aux heures de pointe (7-10 h, 16-20 h en semaine)")
    with right:
        st.subheader("Courses par jour de la semaine")
        st.bar_chart(trips_by_weekday(df))

    st.subheader("Courses par jour")
    st.line_chart(trips_by_day(df))

    left, right = st.columns(2)
    with left:
        st.subheader("Distances")
        st.bar_chart(distance_distribution(df))
    with right:
        st.subheader("Vitesse médiane par heure (mph)")
        st.line_chart(hourly_speed(df))

    st.subheader("Zones de départ les plus fréquentes")
    zones = top_zones(df, "PULocationID", n=10)
    st.dataframe(
        zones,
        hide_index=True,
        width="stretch",
        column_config={
            "zone": st.column_config.NumberColumn("Zone TLC", format="%d"),
            "courses": st.column_config.NumberColumn("Courses"),
            "total_median": st.column_config.NumberColumn("Prix médian", format="%.2f $"),
            "part": st.column_config.ProgressColumn("Part", min_value=0, max_value=float(zones["part"].max() or 1)),
        },
    )

    with st.expander("Aperçu des données"):
        st.dataframe(df.head(200), width="stretch")
        st.caption(f"Fichier : `{DATA_PATH}` ({DATA_PATH.stat().st_size / 1e6:.1f} Mo) · version {__version__}")


main()
