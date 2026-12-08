# syntax=docker/dockerfile:1

# =========================================================== Étage 1 : builder
# Installe les dépendances dans un venv, puis retire ce qui ne sert pas à l'exécution.
FROM python:3.15-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
# Le cache pip reste sur la machine de build (VPS) entre deux builds, pas dans l'image
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Allègement du venv :
# - tests internes des paquets (pandas/tests, numpy/*/tests, pyarrow/tests...)
# - pip, inutile une fois les dépendances installées
RUN find /opt/venv -type d \( -name tests -o -name test \) -prune -exec rm -rf {} + \
    && pip uninstall -y pip

# =========================================================== Étage 2 : runtime
# Image finale : Python + le venv + le code de l'app, rien d'autre.
FROM python:3.15-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# Utilisateur sans privilèges : l'app ne tourne pas en root
RUN useradd --create-home --uid 10001 appuser

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY app.py .
COPY budget/ budget/
COPY --chown=appuser:appuser data/exemple_releve.csv data/

# La base SQLite est écrite dans /app/data : appuser doit pouvoir y écrire
VOLUME ["/app/data"]

USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
