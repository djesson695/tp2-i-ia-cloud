# EXPLORATION — Séance 2 (mesures 1 à 5, questions 0.1 à 1.5)

## Tableau de décisions

| Décision | Valeur |
|---|---|
| Suffixe personnel | `djabou` |
| Groupe portant le registre | `rg-dermascan-s1-djabou` |
| Registre ACR de la séance 1 | `acrdermascandjabou` |
| Rappel visé (fixé avant toute mesure) | **0,80** |
| Date de l'étiquette `a_detruire` | à relever (`az group show`) |

**Question 0.1.** Choisir le rappel après avoir vu la courbe, c'est choisir le point qui a l'air le plus flatteur sur le jeu de test, donc régler l'objectif sur les données qui devaient seulement le mesurer. Le rappel annoncé est alors biaisé à la hausse, et il n'est plus un engagement clinique, seulement une lecture de la courbe.

## Mesure 1 — versions et volumétrie

| Relevé | Valeur |
|---|---|
| Python | 3.12.5 |
| scikit-learn | 1.9.1 |
| pandas | 3.1.1 |
| Poids du fichier d'annotation | 246 Mo (`train-metadata.csv`) |

## Mesure 2 — volumétrie et structure

| Relevé | Valeur |
|---|---|
| Lignes | 401 059 |
| Colonnes | 55 |
| Patients distincts | 1 042 |
| Lésions par patient (min / médiane / max) | 1 / 241 / 9 184 |

Types : 35 `float64`, 18 texte, 2 `int64`.

**Question 1.1.** Non, une ligne n'est pas une observation indépendante. Il y a 401 059 lignes pour 1 042 patients, soit environ 385 lésions par patient en moyenne. Les lésions d'un même patient partagent sa peau, son âge, son sexe et la cabine, donc elles sont corrélées. La taille réelle de l'échantillon est proche du nombre de patients (1 042), pas du nombre de lignes. Le découpage doit donc se faire par patient (`GroupShuffleSplit`).

## Mesure 3 — colonnes à écarter pour cause de fuite

Total de lésions malignes : 393.

| Colonne | Valeurs renseignées | Dont malignes | Écartée ? |
|---|---|---|---|
| `iddx_1` | 401 059 | 393 (100 %) | Oui |
| `iddx_full` | 401 059 | 393 (100 %) | Oui |
| `iddx_2` | 1 068 | 393 (100 %) | Oui |
| `iddx_3` | 1 065 | 393 (100 %) | Oui |
| `iddx_4` | 551 | 242 (61,6 %) | Oui |
| `iddx_5` | 1 | 0 | Oui (constante) |
| `mel_thick_mm` | 63 | 63 (16,0 %) | Oui |
| `mel_mitotic_index` | 53 | 53 (13,5 %) | Oui |
| `lesion_id` | 22 058 | 393 (100 %) | Oui |

Neuf colonnes de fuite sont écartées. `iddx_1` et `iddx_full` contiennent le diagnostic lui-même, même si elles sont renseignées sur toutes les lignes dans cette version du fichier. Les malignes sont donc entièrement identifiables à partir d'elles.

Autres colonnes écartées par mon choix (hors périmètre d'inférence) :
- `tbp_lv_dnn_lesion_confidence` : sortie d'un autre modèle, absente à l'inférence. Sa moyenne est de 97,2 pour les bénignes contre 81,4 pour les malignes.
- `attribution` et `copyright_license` : provenance (hôpital source), donc un raccourci et non une mesure clinique.

**Question 1.2.** `lesion_id` n'est renseigné que pour 22 058 lésions, mais pour 100 % des 393 malignes. Il n'est donc pas une mesure sur la peau : sa seule présence révèle que la lésion a été suivie et biopsiée ou documentée, donc qu'elle a été jugée suspecte. Cet identifiant est attribué après la décision clinique de suivre ou de biopsier la lésion, c'est-à-dire après le tri que le modèle doit justement faire. À l'inférence, une nouvelle lésion n'en a pas encore.

**Question 1.3.** `iddx_1` donne 100 % parce qu'il contient le diagnostic : le modèle apprend à recopier la réponse, pas à reconnaître une lésion. Le jour où une nouvelle lésion arrive, cette colonne n'existe pas encore (elle est renseignée après examen), et le modèle n'a rien appris d'utilisable.

## Mesure 4 — valeurs manquantes et colonnes constantes

Colonnes avec valeurs manquantes, hors colonnes de fuite :

| Colonne | Taux de valeurs manquantes |
|---|---|
| `sex` | 2,87 % |
| `anatom_site_general` | 1,44 % |
| `age_approx` | 0,70 % |

Les autres colonnes manquantes (`iddx_2` à `iddx_5`, `mel_*`, `lesion_id`) sont des colonnes de fuite.

| Relevé | Valeur |
|---|---|
| Colonnes constantes | `image_type`, `iddx_5` |
| Variables restantes après retrait des fuites, identifiants et constantes | 42 (39 utilisées par le modèle après retrait de `tbp_lv_dnn_lesion_confidence`, `attribution` et `copyright_license`) |

**Question 1.4.** Raison de la retirer : elle alourdit le schéma attendu par l'API (colonne à fournir pour rien) et peut devenir non constante plus tard sans que personne l'ait voulu. Raison de consigner son existence : une colonne constante dans ce jeu peut varier dans un autre flux. Si `image_type` change un jour, c'est un signal que la source des données a changé.

## Mesure 5 — déséquilibre de la cible

| Relevé | Valeur |
|---|---|
| `target = 1` | 393 |
| `target = 0` | 400 666 |
| Taux de positifs | 0,0980 % |
| Rapport | une maligne pour 1 020 bénignes |

**Question 1.5.** Un classifieur qui répond toujours « bénin » atteint 400 666 / 401 059 = **99,902 %** d'exactitude. L'exactitude est donc inutilisable comme critère de choix : le classifieur le plus inutile y est excellent, et il ne détecte aucune lésion maligne.
