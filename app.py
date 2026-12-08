"""Budgetly : interface Streamlit."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from budget import __version__
from budget.categorizer import Categorizer
from budget.database import Database
from budget.export import to_csv, to_json
from budget.importer import ImportError_, read_csv_bytes
from budget.models import Budget, Category
from budget.stats import (
    average_monthly_expenses,
    check_budgets,
    expenses_by_category,
    recurring_expenses,
    summarize_by_month,
    top_expenses,
)

DB_PATH = os.environ.get("BUDGETLY_DB", "data/budgetly.db")
SAMPLE_FILE = Path(__file__).parent / "data" / "exemple_releve.csv"

st.set_page_config(page_title="Budgetly", page_icon="💶", layout="wide")


@st.cache_resource
def get_db() -> Database:
    return Database(DB_PATH)


def euros(value: float) -> str:
    return f"{value:,.2f} €".replace(",", " ").replace(".", ",")


def transactions_df(transactions) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": t.id,
                "Date": t.date,
                "Libellé": t.label,
                "Montant": t.amount,
                "Catégorie": t.category.value,
            }
            for t in transactions
        ]
    )


# ---------------------------------------------------------------- pages


def page_dashboard(db: Database) -> None:
    st.title("Tableau de bord")
    months = db.months()
    if not months:
        st.info("Aucune transaction. Commence par importer un relevé dans l'onglet **Import**.")
        return

    month = st.selectbox("Mois", months)
    all_tx = db.list_transactions()
    month_tx = [t for t in all_tx if t.month == month]

    summary = next((s for s in summarize_by_month(all_tx) if s.month == month), None)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Revenus", euros(summary.income))
    col2.metric("Dépenses", euros(-summary.expenses))
    col3.metric("Solde", euros(summary.balance))
    col4.metric("Taux d'épargne", f"{summary.savings_rate:.0%}")

    left, right = st.columns(2)
    with left:
        st.subheader("Dépenses par catégorie")
        by_cat = expenses_by_category(month_tx)
        if by_cat:
            st.bar_chart(pd.Series({c.value: v for c, v in by_cat.items()}))
        else:
            st.write("Pas de dépense ce mois-ci.")
    with right:
        st.subheader("Évolution mensuelle")
        hist = pd.DataFrame(
            [{"Mois": s.month, "Revenus": s.income, "Dépenses": -s.expenses} for s in summarize_by_month(all_tx)]
        ).set_index("Mois")
        st.line_chart(hist)

    st.subheader("Budgets")
    alerts = check_budgets(all_tx, db.list_budgets(), month)
    if not alerts:
        st.caption("Aucun budget défini (onglet **Budgets**).")
    for a in alerts:
        if a.level == "over":
            st.error(a.message)
        elif a.level == "warning":
            st.warning(a.message)
        else:
            st.progress(min(a.spent / a.limit, 1.0), text=f"{a.category.value} : {euros(a.spent)} / {euros(a.limit)}")

    st.subheader("Plus grosses dépenses")
    top = top_expenses(month_tx, n=5)
    if top:
        st.dataframe(transactions_df(top).drop(columns=["id"]), hide_index=True, use_container_width=True)

    st.caption(f"Dépense moyenne mensuelle : {euros(-average_monthly_expenses(all_tx))}")


def page_transactions(db: Database) -> None:
    st.title("Transactions")
    col1, col2, col3 = st.columns(3)
    month = col1.selectbox("Mois", ["Tous"] + db.months())
    cat_label = col2.selectbox("Catégorie", ["Toutes"] + [c.value for c in Category])
    search = col3.text_input("Recherche")

    transactions = db.list_transactions(
        month=None if month == "Tous" else month,
        category=None if cat_label == "Toutes" else Category(cat_label),
        search=search or None,
    )
    st.caption(f"{len(transactions)} transaction(s)")
    if not transactions:
        return

    df = transactions_df(transactions)
    edited = st.data_editor(
        df,
        hide_index=True,
        use_container_width=True,
        disabled=["id", "Date", "Libellé", "Montant"],
        column_config={
            "Catégorie": st.column_config.SelectboxColumn(options=[c.value for c in Category]),
            "Montant": st.column_config.NumberColumn(format="%.2f €"),
        },
        key="tx_editor",
    )
    if st.button("Enregistrer les catégories"):
        changed = 0
        for (_, before), (_, after) in zip(df.iterrows(), edited.iterrows()):
            if before["Catégorie"] != after["Catégorie"]:
                db.update_category(int(after["id"]), Category(after["Catégorie"]))
                changed += 1
        st.success(f"{changed} transaction(s) mise(s) à jour")

    st.subheader("Dépenses récurrentes détectées")
    rec = recurring_expenses(db.list_transactions())
    if rec:
        st.table(pd.DataFrame(rec, columns=["Libellé", "Montant moyen", "Nb de mois"]))
    else:
        st.caption("Aucune dépense récurrente détectée.")

    st.subheader("Export")
    c1, c2 = st.columns(2)
    c1.download_button("Télécharger en CSV", to_csv(transactions), "transactions.csv", "text/csv")
    c2.download_button("Télécharger en JSON", to_json(transactions), "transactions.json", "application/json")


def page_import(db: Database) -> None:
    st.title("Import de relevé")
    st.write(
        "Importe un export CSV de ta banque. Les formats courants sont reconnus "
        "(séparateur `;` ou `,`, colonnes *Débit/Crédit* ou *Montant*, dates jj/mm/aaaa)."
    )
    uploaded = st.file_uploader("Fichier CSV", type=["csv"])
    auto = st.checkbox("Catégoriser automatiquement", value=True)

    data = None
    if uploaded is not None:
        data = uploaded.getvalue()
    elif SAMPLE_FILE.exists() and st.button("Utiliser le relevé d'exemple"):
        data = SAMPLE_FILE.read_bytes()

    if data is None:
        return

    try:
        transactions, errors = read_csv_bytes(data)
    except ImportError_ as e:
        st.error(f"Import impossible : {e}")
        return

    if auto:
        Categorizer().apply(transactions)
    added = db.add_transactions(transactions)
    st.success(f"{added} transaction(s) importée(s), {len(transactions) - added} doublon(s) ignoré(s).")
    if errors:
        with st.expander(f"{len(errors)} ligne(s) ignorée(s)"):
            for err in errors:
                st.write(err)


def page_budgets(db: Database) -> None:
    st.title("Budgets mensuels")
    budgets = {b.category: b for b in db.list_budgets()}

    with st.form("budget_form"):
        cat_label = st.selectbox("Catégorie", [c.value for c in Category if c != Category.SALAIRE])
        current = budgets.get(Category(cat_label))
        limit = st.number_input(
            "Plafond mensuel (€)", min_value=0.0, step=10.0, value=current.monthly_limit if current else 200.0
        )
        if st.form_submit_button("Enregistrer"):
            db.set_budget(Budget(Category(cat_label), limit))
            st.success("Budget enregistré")
            st.rerun()

    if budgets:
        st.subheader("Budgets définis")
        for cat, b in budgets.items():
            c1, c2 = st.columns([4, 1])
            c1.write(f"**{cat.value}** : {euros(b.monthly_limit)} / mois")
            if c2.button("Supprimer", key=f"del_{cat.name}"):
                db.remove_budget(cat)
                st.rerun()


def page_settings(db: Database) -> None:
    st.title("Paramètres")
    st.write(f"Base de données : `{DB_PATH}`")
    st.write(f"Version : {__version__}")
    st.divider()
    st.subheader("Zone dangereuse")
    confirm = st.checkbox("Je confirme vouloir supprimer toutes les transactions")
    if st.button("Tout supprimer", type="primary", disabled=not confirm):
        db.delete_all()
        st.success("Toutes les transactions ont été supprimées.")


PAGES = {
    "Tableau de bord": page_dashboard,
    "Transactions": page_transactions,
    "Import": page_import,
    "Budgets": page_budgets,
    "Paramètres": page_settings,
}


def main() -> None:
    st.sidebar.title("💶 Budgetly")
    choice = st.sidebar.radio("Navigation", list(PAGES))
    PAGES[choice](get_db())


main()
