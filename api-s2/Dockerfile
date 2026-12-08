FROM python:3.12.7-slim-bookworm

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    MODEL_PATH=model/modele.joblib

# Les dépendances d'abord, le code ensuite : l'ordre de la séance 1 tient toujours.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Le modèle est un artefact, pas du code : il a sa propre ligne.
COPY model/modele.joblib ./model/
COPY app.py ./

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app
USER 10001:10001

EXPOSE 8000

# Forme shell via sh -c pour lire $PORT ; exec pour que gunicorn soit PID 1.
CMD ["sh", "-c", "exec gunicorn -b 0.0.0.0:${PORT} app:app"]
