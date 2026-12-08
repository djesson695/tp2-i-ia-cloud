# Model card — DermaScan, tri de lésions cutanées

## Usage prévu
Le tri : classer par probabilité de malignité les lésions détectées par les cabines, pour décider lesquelles méritent un examen par un dermatologue. Rien d'autre.

## Usage explicitement exclu
- Diagnostic : la décision `pas_de_signalement` ne signifie pas « bénin ».
- Remplacement de l'examen d'un dermatologue.
- Utilisation sur des enfants, ou sur une population dont la prévalence diffère nettement de celle de l'entraînement, sans réétalonnage du seuil.
- Dépistage dans une consultation spécialisée.

## Données d'entraînement
ISIC 2024 (`train-metadata.csv`, International Skin Imaging Collaboration) : 401 059 lésions, 1 042 patients, 393 malignes. Prévalence de 0,098 %, 0,087 % sur l'ensemble d'entraînement du découpage, ce qui est très inférieur à la prévalence d'une consultation spécialisée. Les lésions viennent de plusieurs centres hospitaliers, dont 7 apparaissent dans la colonne `attribution`.

## Variables utilisées
39 variables : 34 numériques (mesures de la cabine : couleur, taille, contour, symétrie, position 3D, âge) et 5 catégorielles (`sex`, `anatom_site_general`, `tbp_tile_type`, `tbp_lv_location`, `tbp_lv_location_simple`).

## Variables écartées, avec le motif
- Fuites (diagnostic ou renseignées après diagnostic) : `iddx_full`, `iddx_1` à `iddx_5`, `mel_thick_mm`, `mel_mitotic_index`, `lesion_id`.
- Identifiants : `isic_id`, `patient_id`.
- Constantes : `image_type`.
- Absentes en production : `tbp_lv_dnn_lesion_confidence` (sortie d'un autre modèle).
- Provenance (raccourci) : `attribution`, `copyright_license`.

## Performance
Sur 100 054 lésions de test (261 patients, 130 malignes), découpage par patient : PR-AUC 0,030 contre 0,0013 pour le hasard (environ 23 fois mieux), ROC-AUC 0,892. La PR-AUC reste très basse en valeur absolue. Le score vient d'un seul découpage et varie avec la graine.

## Seuil et compromis
Rappel visé 0,80, fixé avant les mesures. Seuil 0,4619 : rappel de 0,80 sur le test, précision de 0,59 %, soit **169 lésions examinées par maligne trouvée**, et 26 malignes sur 130 manquées.

## Populations et angles morts
Le jeu vient d'hôpitaux occidentaux, avec une médiane de 60 ans (de 5 à 85 ans) : enfants et personnes très âgées sont peu représentés. Aucun phototype n'est fourni, donc la performance sur peaux foncées n'est pas mesurable avec ces données. Un centre (Memorial Sloan Kettering) fournit 32 % des lignes. Le sexe est manquant pour 2,9 % des lésions.

## Versions
Modèle `1.0.0` ; image `dermascan-api:1.0.0` ; digest `sha256:8279320bce2eb0feaf375b99658b1bf691ff5d6aaac347c2e36cd6fbe07155f6` (registre `acrdermascandjabou`, tag `1.0.0`). Environnement d'entraînement : Python 3.12.5, scikit-learn 1.9.1, pandas 3.1.1, numpy 2.5.5, joblib 1.6.0.
