"""API d'inférence DermaScan — contrat de la séance 3 :
PORT (défaut 8000), MODEL_PATH (défaut model/modele.joblib), SEUIL (optionnel),
GET /health, GET /model/info, POST /predict."""
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, request

app = Flask(__name__)

# Chargement au démarrage, PAS dans la fonction de vue.
# Un modèle absent ne plante pas le processus : /health signalera le 503.
PAQUET = PIPELINE = None
ERREUR = None
try:
    PAQUET = joblib.load(os.environ.get("MODEL_PATH", "model/modele.joblib"))
    PIPELINE = PAQUET["pipeline"]
    SEUIL = float(os.environ.get("SEUIL", PAQUET["seuil"]))
    COLONNES = PAQUET["colonnes_attendues"]
except Exception as exc:  # noqa: BLE001
    PIPELINE = None
    SEUIL = None
    COLONNES = []
    ERREUR = f"{type(exc).__name__}: {exc}"


@app.get("/health")
def health():
    if PIPELINE is None:
        return jsonify({"status": "unavailable", "model_loaded": False, "error": ERREUR}), 503
    return jsonify({"status": "ok", "model_loaded": True}), 200


@app.get("/model/info")
def model_info():
    if PIPELINE is None:
        return jsonify({"error": "modele non charge", "detail": ERREUR}), 503
    return jsonify({
        "version": PAQUET["version"],
        "seuil": SEUIL,
        "rappel_cible": PAQUET["rappel_cible"],
        "metriques": PAQUET["metriques"],
        "prevalence_entrainement": PAQUET["prevalence_entrainement"],
        "entraine_le": PAQUET.get("entraine_le"),
        "colonnes_attendues": COLONNES,
    })


@app.post("/predict")
def predict():
    if PIPELINE is None:
        return jsonify({"error": "modele non charge"}), 503
    charge = request.get_json(silent=True)
    if not isinstance(charge, dict) or not charge:
        return jsonify({"error": "corps JSON objet non vide attendu"}), 400
    manquantes = [c for c in COLONNES if c not in charge]
    if manquantes:
        return jsonify({"error": "colonnes manquantes",
                        "nb_manquantes": len(manquantes),
                        "manquantes": manquantes[:10]}), 400
    try:
        ligne = pd.DataFrame([{c: charge[c] for c in COLONNES}], columns=COLONNES)
        proba = float(PIPELINE.predict_proba(ligne)[0, 1])
    except Exception as exc:  # noqa: BLE001  (types invalides -> 400, jamais 500)
        return jsonify({"error": "charge invalide", "detail": f"{type(exc).__name__}: {exc}"}), 400
    return jsonify({
        "probabilite_maligne": round(proba, 6),
        "seuil": SEUIL,
        "decision": "examen_recommande" if proba >= SEUIL else "pas_de_signalement",
        "version_modele": PAQUET["version"],
        "rappel_cible": PAQUET["rappel_cible"],
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
