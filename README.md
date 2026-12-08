# TP2 : premier modèle de tri des lésions et son API

DermaScan, module « Industrialisation de l'IA dans le Cloud » (YNOV, Master 2).

## À lire

| Document | Contenu |
|---|---|
| [EXPLORATION.md](EXPLORATION.md) | Exploration des données ISIC 2024 |
| [MESURES.md](MESURES.md) | Mesures et réponses aux questions |
| [MODEL_CARD.md](MODEL_CARD.md) | Fiche du modèle |

## Dossiers

| Dossier | Contenu |
|---|---|
| `entrainement/` | Scripts d'exploration et d'entraînement |
| `api-s2/` | API, Dockerfile et exemple de requête (`charge.json`) |
| `sorties/` | Sorties brutes des scripts |
| `captures/` | Registre Azure et réponse de `/predict` |

Les scripts se lancent depuis la racine, par exemple `python entrainement/entrainer.py`. Placer `train-metadata.csv` dans `data/` (non versionné). Le modèle n'est pas versionné (consigne du TP) : `entrainer.py` le recrée dans `api-s2/model/`, puis l'image se construit avec `docker build api-s2`.
