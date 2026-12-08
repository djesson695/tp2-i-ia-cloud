"""Parties 2.1 à 2.5 : découpage par patient, pipeline, seuil, sérialisation."""
import json
import platform
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score,
                             precision_recall_curve, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ---------------------------------------------------------------------------
# Décisions (à reporter dans MESURES.md). RAPPEL_VISE est fixé AVANT de voir
# la courbe : le modifier après coup invalide la démarche (question 0.1).
# ---------------------------------------------------------------------------
RAPPEL_VISE = 0.80
GRAINE = 42
TAUX_TEST = 0.25
VERSION_MODELE = "1.0.0"

FUITES = ["iddx_full", "iddx_1", "iddx_2", "iddx_3", "iddx_4", "iddx_5",
          "mel_thick_mm", "mel_mitotic_index", "lesion_id"]
IDENTIFIANTS = ["isic_id", "patient_id"]
# Hors périmètre d'inférence : sortie d'un autre modèle (absente en production)
# et métadonnées de provenance (hôpital source = raccourci, pas une mesure).
ABSENTES_EN_PROD = ["tbp_lv_dnn_lesion_confidence", "attribution", "copyright_license"]

t0 = time.time()
d = pd.read_csv("data/train-metadata.csv", low_memory=False)
y = d["target"].to_numpy()
groupes = d["patient_id"].to_numpy()

constantes = [c for c in d.columns if d[c].nunique(dropna=True) <= 1]
ecartees = set(FUITES + IDENTIFIANTS + ABSENTES_EN_PROD + constantes + ["target"])
X = d[[c for c in d.columns if c not in ecartees]].copy()
colonnes_numeriques = X.select_dtypes(include="number").columns.tolist()
colonnes_categorielles = [c for c in X.columns if c not in colonnes_numeriques]
print(f"{X.shape[1]} variables : {len(colonnes_numeriques)} numériques, "
      f"{len(colonnes_categorielles)} catégorielles {colonnes_categorielles}")

# --- 2.1 découpage sans fuite de patients -----------------------------------
decoupe = GroupShuffleSplit(n_splits=1, test_size=TAUX_TEST, random_state=GRAINE)
train, test = next(decoupe.split(X, y, groups=groupes))
assert not (set(groupes[train]) & set(groupes[test])), "fuite de patients"
print("\nMesure 6 — découpage")
for nom, idx in (("train", train), ("test", test)):
    print(f"{nom:<6} lignes {len(idx):>7} patients {len(set(groupes[idx])):>5} "
          f"positifs {int(y[idx].sum()):>4} taux {100 * y[idx].mean():.4f} %")

# --- 2.2 pipeline -----------------------------------------------------------
pre = ColumnTransformer([
    ("num", Pipeline([("imputation", SimpleImputer(strategy="median")),
                      ("echelle", StandardScaler())]), colonnes_numeriques),
    ("cat", Pipeline([("imputation", SimpleImputer(strategy="most_frequent")),
                      ("encodage", OneHotEncoder(handle_unknown="ignore"))]),
     colonnes_categorielles),
])
modele = Pipeline([("pre", pre),
                   ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))])

# --- 2.3 entraînement et piège de l'exactitude -------------------------------
reference = DummyClassifier(strategy="most_frequent").fit(X.iloc[train], y[train])
modele.fit(X.iloc[train], y[train])

proba = modele.predict_proba(X.iloc[test])[:, 1]
proba_ref = reference.predict_proba(X.iloc[test])[:, 1]
y_test = y[test]
print("\nMesure 7 — comparaison sur le test")
resultats = {}
for nom, m, p in (("Dummy", reference, proba_ref), ("LogReg", modele, proba)):
    resultats[nom] = dict(
        exactitude=accuracy_score(y_test, m.predict(X.iloc[test])),
        roc_auc=roc_auc_score(y_test, p),
        pr_auc=average_precision_score(y_test, p))
    print(nom, {k: round(v, 6) for k, v in resultats[nom].items()})
print("hasard (PR-AUC) :", y_test.mean())

# --- 2.4 choix du seuil ------------------------------------------------------
print("\nMesure 8 — compromis")
print("seuil  rappel  precision   VP    FP    FN  alertes/1000")
for s in (0.50, 0.80, 0.90, 0.99):
    pred = proba >= s
    vp = int((pred & (y_test == 1)).sum())
    fp = int((pred & (y_test == 0)).sum())
    fn = int((~pred & (y_test == 1)).sum())
    rap = vp / max(vp + fn, 1)
    pre_ = vp / max(vp + fp, 1)
    print(f"{s:4.2f}  {rap:6.3f}  {pre_:9.4f}  {vp:4d} {fp:5d} {fn:4d}  {1000 * pred.mean():8.1f}")

precision, rappel, seuils = precision_recall_curve(y_test, proba)
# precision_recall_curve renvoie un seuil de MOINS que de points ; rappel est
# décroissant : le dernier indice qui garantit le rappel visé = seuil le plus
# haut (le moins d'alertes) qui l'atteint encore.
i = np.where(rappel >= RAPPEL_VISE)[0][-1]
seuil_retenu = float(seuils[min(i, len(seuils) - 1)])
pred = proba >= seuil_retenu
vp = int((pred & (y_test == 1)).sum())
fp = int((pred & (y_test == 0)).sum())
fn = int((~pred & (y_test == 1)).sum())
print("\nMesure 9 — seuil retenu")
print("rappel visé :", RAPPEL_VISE)
print("seuil       :", round(seuil_retenu, 6))
print("rappel obtenu :", round(vp / (vp + fn), 4), "| précision :", round(vp / (vp + fp), 5))
print("lésions examinées par maligne trouvée :", round(1 / (vp / (vp + fp))))
print("faux négatifs restants :", fn, "sur", int(y_test.sum()))

# --- 2.5 sérialisation avec métadonnées ----------------------------------------
duree = time.time() - t0
paquet = {
    "pipeline": modele,
    "version": VERSION_MODELE,
    "colonnes_attendues": X.columns.tolist(),
    "colonnes_numeriques": colonnes_numeriques,
    "colonnes_categorielles": colonnes_categorielles,
    "seuil": seuil_retenu,
    "rappel_cible": RAPPEL_VISE,
    "metriques": {
        "pr_auc": resultats["LogReg"]["pr_auc"],
        "roc_auc": resultats["LogReg"]["roc_auc"],
        "pr_auc_hasard": float(y_test.mean()),
        "rappel_test": vp / (vp + fn),
        "precision_test": vp / (vp + fp),
    },
    "prevalence_entrainement": float(y[train].mean()),
    "entraine_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                 "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__},
}
joblib.dump(paquet, "api-s2/model/modele.joblib")

# Charges de test pour l'API : une ligne réelle du jeu de test.
ligne = X.iloc[test[0]].where(X.iloc[test[0]].notna(), None).to_dict()
ligne = {k: (v.item() if hasattr(v, "item") else v) for k, v in ligne.items()}
json.dump(ligne, open("api-s2/charge.json", "w"), indent=2)

import os
print("\nMesure 10 — paquet")
print("taille Ko :", round(os.path.getsize("api-s2/model/modele.joblib") / 1024, 1))
print("colonnes attendues :", len(paquet["colonnes_attendues"]))
print("durée entraînement s :", round(duree, 1))
print("versions :", paquet["versions"])
