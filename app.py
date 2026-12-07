"""Page vitrine Streamlit présentant SonarQube."""

import streamlit as st

st.set_page_config(page_title="Découvrir Sonar", page_icon="🔍", layout="centered")

st.title("🔍 Sonar, la qualité du code en continu")
st.write(
    "**SonarQube** (et sa version cloud **SonarCloud**) analyse automatiquement "
    "votre code source pour détecter les bugs, les failles de sécurité et la "
    "dette technique, avant qu'ils n'arrivent en production."
)

st.header("Ce que Sonar détecte")
col1, col2, col3 = st.columns(3)
col1.metric("🐞 Bugs", "Fiabilité")
col2.metric("🔒 Vulnérabilités", "Sécurité")
col3.metric("🧹 Code smells", "Maintenabilité")

st.write(
    "Il mesure aussi la **couverture de tests** et le taux de **duplication** du code."
)

st.header("Comment ça marche")
st.markdown(
    """
1. Le développeur pousse son code sur GitHub.
2. Un workflow **GitHub Actions** lance le scanner Sonar.
3. Le scanner envoie les résultats au serveur SonarQube.
4. La **Quality Gate** dit si le code est bon (✅) ou non (❌).
"""
)

st.header("La Quality Gate")
st.info(
    "C'est un ensemble de règles (ex. : 0 nouveau bug, couverture ≥ 80 %). "
    "Si une règle n'est pas respectée, la Quality Gate échoue et peut bloquer le déploiement."
)

st.header("Configuration minimale")
st.write("Un fichier `sonar-project.properties` à la racine du projet :")
st.code("sonar.projectKey=cicd-repos", language="properties")
st.write("Et deux secrets GitHub : `SONAR_TOKEN` et `SONAR_HOST_URL`.")

st.divider()
st.caption("Page de démonstration réalisée avec Streamlit.")
