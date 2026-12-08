"""Exploration de data/train-metadata.csv (ISIC 2024) : produit les chiffres
des mesures 1 à 5 de EXPLORATION.md. Ne produit aucun modèle."""
import platform

import pandas as pd

d = pd.read_csv("data/train-metadata.csv", low_memory=False)

# --- Mesure 1 / 2 : volumétrie et structure --------------------------------
print("python :", platform.python_version(), "| pandas :", pd.__version__)
print("lignes, colonnes :", d.shape)
print("patients distincts :", d["patient_id"].nunique())
tailles = d.groupby("patient_id").size()
print("lesions par patient :", tailles.min(), int(tailles.median()), tailles.max())
print("\nTypes des colonnes :")
print(d.dtypes.value_counts().to_string())
print(d.dtypes.to_string())

# --- Mesure 3 : colonnes qui trahissent la réponse -------------------------
SUSPECTES = ["iddx_full", "iddx_1", "iddx_2", "iddx_3", "iddx_4", "iddx_5",
             "mel_thick_mm", "mel_mitotic_index", "lesion_id"]
total_malignes = int(d["target"].sum())
print(f"\nTotal malignes : {total_malignes}")
for c in SUSPECTES:
    rempli = d[c].notna().sum()
    malignes = d.loc[d[c].notna(), "target"].sum()
    print(f"{c:<22} rempli {rempli:>7}  dont malignes {int(malignes):>4} "
          f"({100 * malignes / total_malignes:5.1f} % des malignes)")

# Autre suspecte : sortie d'un autre modèle, absente à l'inférence.
if "tbp_lv_dnn_lesion_confidence" in d.columns:
    print("\ntbp_lv_dnn_lesion_confidence : moyenne par classe")
    print(d.groupby("target")["tbp_lv_dnn_lesion_confidence"].mean().to_string())

# --- Mesure 4 : manquants et constantes ------------------------------------
na = d.isna().sum()
print("\nColonnes avec valeurs manquantes (taux %) :")
print((100 * na[na > 0] / len(d)).sort_values(ascending=False).round(2).to_string())

constantes = [c for c in d.columns if d[c].nunique(dropna=True) <= 1]
print("\nconstantes :", constantes)

IDENTIFIANTS = ["isic_id", "patient_id", "target"]
ecartees = set(SUSPECTES) | set(constantes) | set(IDENTIFIANTS)
restantes = [c for c in d.columns if c not in ecartees]
print(f"variables restantes ({len(restantes)}) :", restantes)
print("Colonnes texte restantes :", [c for c in restantes if d[c].dtype == object or str(d[c].dtype) in ("str", "string")])

# --- Mesure 5 : déséquilibre ----------------------------------------------
pos = int(d["target"].sum())
neg = int((d["target"] == 0).sum())
print(f"\ntarget=1 : {pos} | target=0 : {neg}")
print(f"taux de positifs : {100 * pos / len(d):.4f} %")
print(f"une maligne pour {neg / pos:.0f} benignes")
print(f"exactitude du classifieur 'toujours benin' : {neg / len(d):.6f}")
