# syntax=docker/dockerfile:1

# Une image par moyen de paiement :
#   docker build --build-arg PAYMENT_TYPE=carte -t tripdata:carte .
# Valeurs : carte, especes, flex, gratuit, litige

# ============================================================ Étage 1 : deps
# Dépendances Python dans un venv allégé. Identique pour toutes les variantes :
# construit une fois, puis réutilisé depuis le cache.
FROM python:3.15-slim AS deps

ENV PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
# Le cache pip reste sur la machine de build, pas dans l'image
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Allègement : tests internes des paquets et pip, inutiles à l'exécution
RUN find /opt/venv -type d \( -name tests -o -name test \) -prune -exec rm -rf {} + \
    && pip uninstall -y pip

# ============================================================ Étage 2 : data
# Prépare les données de la variante : filtre sur le moyen de paiement,
# nettoyage, colonnes réduites, parquet recompressé en ZSTD niveau 19.
# Le fichier brut (67 Mo) reste dans cet étage et n'atteint jamais l'image finale.
FROM deps AS data

WORKDIR /build
COPY tripdata/ tripdata/
COPY data/yellow_tripdata_2025-07.parquet raw/

ARG PAYMENT_TYPE=carte
RUN python -m tripdata.prepare \
        --payment-type "${PAYMENT_TYPE}" \
        --input raw/yellow_tripdata_2025-07.parquet \
        --output /out/trips.parquet

# ============================================================ Étage 3 : runtime
# Image finale : Python + venv + code + les données compressées de la variante.
# Ordre important : tout ce qui est commun aux variantes d'abord (couches identiques,
# partagées sur le registre), ce qui dépend de PAYMENT_TYPE tout à la fin.
FROM python:3.15-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    TRIPS_DATA=/app/data/trips.parquet

# Utilisateur sans privilèges : l'app ne tourne pas en root
RUN useradd --create-home --uid 10001 appuser

COPY --from=deps /opt/venv /opt/venv

WORKDIR /app
COPY app.py .
COPY tripdata/ tripdata/

USER appuser
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]

# --- Partie propre à la variante ---
COPY --from=data /out/trips.parquet data/trips.parquet

ARG PAYMENT_TYPE=carte
ENV PAYMENT_TYPE=${PAYMENT_TYPE}
LABEL org.opencontainers.image.title="tripdata-${PAYMENT_TYPE}" \
      org.opencontainers.image.description="Tableau de bord taxis NYC, paiement : ${PAYMENT_TYPE}"
