FROM python:3.15-slim

# Utilisateur sans privilèges : l'app ne tourne pas en root
RUN useradd --create-home --uid 10001 appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY budget/ budget/
COPY data/exemple_releve.csv data/

# La base SQLite est écrite dans /app/data : appuser doit pouvoir y écrire
RUN chown -R appuser:appuser /app/data
VOLUME ["/app/data"]

USER appuser

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
