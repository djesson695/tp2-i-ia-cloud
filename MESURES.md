# MESURES — Séance 2 (mesures 6 à 17, questions 2.1 à 6.1)

Décisions : suffixe `djabou`, registre `acrdermascandjabou`, groupe `rg-dermascan-s1-djabou`, **rappel visé 0,80** (fixé avant toute mesure), graine 42, test 25 %.

## Partie 2

### Mesure 6 — découpage (par patient, aucune intersection : `assert` passé)

| Relevé | Entraînement | Test |
|---|---|---|
| Lignes | 301 005 | 100 054 |
| Patients | 781 | 261 |
| Positifs | 263 | 130 |
| Taux de positifs | 0,0874 % | 0,1299 % |

**Question 2.1.** Non, les taux diffèrent (0,087 % contre 0,130 %). `GroupShuffleSplit` ne stratifie pas : avec quelques centaines de positifs répartis entre peu de patients, un changement de graine déplace beaucoup de positifs d'un côté à l'autre. Les scores (surtout PR-AUC et seuil) varient donc sensiblement d'une graine à l'autre, et le score d'un seul découpage est une estimation bruitée.

**Question 2.2.** `handle_unknown="error"` fait planter la prédiction (`ValueError: Found unknown categories`), donc un 400 ou un 500 pour une lésion à trier. `handle_unknown="ignore"` encode la catégorie inconnue par un vecteur de zéros, et la prédiction continue sans ce signal. Je retiens `ignore` : pour un service de tri, ne pas répondre est pire que répondre avec une information en moins.

**Question 2.3.** Parce qu'une imputation calculée avant le découpage ferait entrer dans le modèle les médianes et modes du jeu de test, donc de l'information qui n'existerait pas en production. Dans le pipeline, ces statistiques sont apprises sur l'entraînement seul.

### Mesure 7 — comparaison sur le test

| Modèle | Exactitude | ROC-AUC | PR-AUC |
|---|---|---|---|
| DummyClassifier | 0,9987 | 0,500 | 0,0013 |
| Régression logistique | 0,8435 | 0,892 | 0,0298 |
| Valeur du hasard pour la PR-AUC | — | — | 0,0013 |

**Question 2.4.** Selon l'exactitude, le Dummy est meilleur (99,87 % contre 84,3 %). En réalité c'est la régression logistique : elle trouve des malignes (ROC-AUC 0,89) alors que le Dummy n'en trouve aucune. L'exactitude compte les bonnes réponses sans les pondérer, donc elle récompense la classe majoritaire. Elle ne compte pas le coût d'une maligne manquée. Avec `class_weight="balanced"`, la logistique signale beaucoup de lésions, ce qui fait baisser l'exactitude alors que le modèle s'améliore. Ce n'est pas un bug.

**Question 2.5.** Le taux de positifs du test est 130 / 100 054 = 0,001299, et la PR-AUC du hasard mesurée est 0,001299 : c'est vérifié. La PR-AUC est plus informative que la ROC-AUC quand la classe positive est très rare parce que la ROC-AUC utilise le taux de faux positifs, dilué par des centaines de milliers de bénignes : 0,89 paraît excellent. La PR-AUC utilise la précision, qui montre le coût réel en fausses alertes. Notre PR-AUC de 0,030 est environ 23 fois le hasard, mais reste très basse en valeur absolue.

### Mesure 8 — compromis rappel / précision (test)

| Seuil | Rappel | Précision | VP | FP | FN | Alertes / 1000 |
|---|---|---|---|---|---|---|
| 0,50 | 0,777 | 0,0064 | 101 | 15 632 | 29 | 157,2 |
| 0,80 | 0,569 | 0,0127 | 74 | 5 754 | 56 | 58,2 |
| 0,90 | 0,446 | 0,0178 | 58 | 3 193 | 72 | 32,5 |
| 0,99 | 0,154 | 0,0304 | 20 | 637 | 110 | 6,6 |

### Mesure 9 — seuil retenu

| Relevé | Valeur |
|---|---|
| Rappel visé | 0,80 |
| Seuil correspondant | 0,4619 |
| Précision à ce seuil | 0,00591 (0,59 %) |
| Lésions examinées par maligne trouvée | 169 |
| Faux négatifs restants | 26 sur 130 |

**Question 2.6.** À ce seuil, un dermatologue doit examiner environ 169 lésions pour en trouver une maligne. Devant le médecin-chef, je le présente ainsi : « pour retrouver 8 malignes sur 10, il faut accepter 169 examens par maligne trouvée ». S'il juge ce nombre inacceptable, je lui réponds que ce n'est pas un réglage mais un arbitrage : baisser le rappel réduit la charge (au seuil 0,99, 6,6 alertes pour 1000 lésions, mais 85 % des malignes manquées). Le vrai levier est un meilleur modèle (de meilleures variables, ou les images en séance 4), pas le seuil.

**Question 2.7.** Le service signale les lésions dont la probabilité dépasse le seuil et retrouve environ 80 % des malignes du jeu de test. Il ne promet pas de retrouver toutes les lésions malignes, et un « pas de signalement » ne veut pas dire « bénin ».

### Mesure 10 — paquet produit

| Relevé | Valeur |
|---|---|
| Taille du fichier | 9,3 Ko |
| Colonnes attendues déclarées | 39 |
| Durée de l'entraînement | 29,2 s |

**Question 2.8.** `prevalence_entrainement` (0,087 %) sert de référence : en séance 5, on compare la prévalence (ou la distribution des variables) du flux reçu à celle de l'entraînement. Un écart important indique que le flux ne ressemble plus aux données d'entraînement, donc que le seuil et les performances annoncés ne sont plus garantis.

**Question 2.9.** Sans `colonnes_attendues` : (1) l'API ne peut pas valider la charge avant prédiction, donc une charge incomplète produit une erreur interne (500) au lieu d'un 400 qui nomme les colonnes manquantes ; (2) `/model/info` ne peut pas documenter le contrat d'entrée, et l'ordre des colonnes n'est pas garanti.

## Partie 3

### Mesure 11 — réponses de l'API (locale)

| Appel | Code HTTP | Élément relevé |
|---|---|---|
| `GET /health` | 200 | `model_loaded: true` |
| `GET /model/info` | 200 | 39 colonnes attendues |
| `POST /predict`, charge valide | 200 | `probabilite_maligne` 0,101037, `decision` `pas_de_signalement` |
| `POST /predict`, charge incomplète (3 colonnes retirées) | 400 | 3 variables manquantes signalées |
| `POST /predict`, corps vide | 400 | `corps JSON objet non vide attendu` |

### Mesure 12 — latence de 10 appels successifs (charge valide, serveur Flask local)

Minimum 9,2 ms, médiane 9,5 ms, maximum 12,3 ms.

**Question 3.1.** Le paquet pèse 9,3 Ko, mais le chargement implique aussi l'import de scikit-learn et la désérialisation du pipeline. Le rechargement à chaque requête ajouterait ce temps (de l'ordre de plusieurs millisecondes à dizaines de millisecondes) à une prédiction qui prend ~9 ms. Je n'ai pas mesuré le rechargement : c'est une estimation.

**Question 3.2.** Parce que le seuil change au fil du temps. Avec `seuil` et `rappel_cible` dans la réponse, une décision archivée reste interprétable dans six mois : on sait à quel seuil elle a été prise et pour quel rappel visé, et `version_modele` permet de retrouver le modèle.

**Question 3.3.** Sans `model/modele.joblib`, le processus démarre et `/health` renvoie **503** (`model_loaded: false`, avec l'erreur `FileNotFoundError`). C'est préférable à un plantage au démarrage : la plateforme voit un service vivant mais pas prêt, retire l'instance du trafic au lieu de la redémarrer en boucle, et l'erreur reste lisible.

## Partie 4

### Mesure 13 — image de la séance 2 comparée à celle de la séance 1

| Relevé | Séance 1 | Séance 2 |
|---|---|---|
| Taille de l'image | 154 Mo | 512 Mo (build local arm64, non compressé) |
| Nombre de couches (`docker history`) | 19 entrées | 20 entrées |
| Durée de construction à froid | non relevée | 31 s (`--no-cache`, image de base déjà en local) |
| Paquets dans `pip freeze` | 7 | 18 |

**Question 4.1.** Les dépendances passent de Flask seul à scikit-learn, pandas, numpy, joblib et gunicorn, donc un écart attendu de plusieurs centaines de Mo. Vérifié : 154 Mo → 512 Mo, soit environ +358 Mo. La taille poussée sur le registre sera différente (compressée, amd64).

**Question 4.2.** Le modèle pèse 9,3 Ko et l'image 512 Mo : ce qui coûte cher dans un artefact d'inférence, ce sont les dépendances et non le modèle. Pour optimiser la taille, je commencerais par les dépendances (build multi-étapes, versions allégées), pas par le modèle.

### Mesure 15 — cohérence des versions

| Relevé | Valeur |
|---|---|
| scikit-learn ayant entraîné le modèle (champ `versions`) | 1.9.1 |
| scikit-learn épinglée dans `requirements.txt` | 1.9.1 |
| Identiques ? | Oui |
| Message d'erreur | Aucun : `/predict` a répondu 200 dans le conteneur |

Les versions étaient épinglées dès le départ (venv et image installent les mêmes), donc l'erreur décrite à la partie 4.3 ne s'est pas produite.

**Question 4.3.** Sans épinglage, l'image aurait cessé de fonctionner : (1) à la reconstruction de l'image, quand `pip` installe une nouvelle version de scikit-learn incompatible avec le pipeline sérialisé ; (2) au réentraînement, quand l'environnement d'entraînement change de version sans que l'image suive. Le plus dangereux pour un service en production est le premier : une reconstruction anodine (correctif de sécurité, nouveau déploiement) casse un service qui fonctionnait, sans qu'aucune ligne de code ait changé.

### Mesure 16 — publication

| Relevé | Valeur |
|---|---|
| Registre / dépôt | `acrdermascandjabou.azurecr.io/dermascan-api` |
| Durée du push | 20 s |
| Digest de `1.0.0` | `sha256:8279320bce2eb0feaf375b99658b1bf691ff5d6aaac347c2e36cd6fbe07155f6` |
| Taille sur le registre (compressée, linux/amd64) | 152 Mo (151 990 212 octets) ; 466 Mo décompressée en local |
| Tags présents | `1.0.0`, `s3-backup` |

Le tag `1.0.0` existait déjà (image du 2026-10-26, 46 Mo, digest `sha256:0ed6698f1139d75c137f541f707a8be2b426093551ee83349ca7340242894a0f`). Il a été écrasé, car le contrat de la séance 3 impose ce tag. L'ancienne image est conservée sous le tag `s3-backup`.

## Partie 5

**Question 5.1.** Non, le seuil ne reste pas valable. Il a été choisi pour une prévalence de 0,09 %. À une lésion maligne sur vingt (5 %), la précision à seuil constant monte fortement, mais le rapport rappel / précision n'est plus celui mesuré, et le rappel lui-même n'est pas garanti sur une population différente. Il faudrait refaire le calcul sur des données de cette consultation : réévaluer le modèle, redéfinir le rappel visé et recalculer le seuil.

**Question 5.2.** Je refuserais de garantir les performances pour les enfants et les personnes très âgées : `age_approx` va de 5 à 85 ans avec une médiane de 60 ans, donc peu de jeunes patients. Je les refuserais aussi pour les peaux foncées, mais le jeu ne contient pas de colonne de phototype : c'est une limite que je ne peux pas mesurer, et le jeu vient d'hôpitaux occidentaux. Pour la provenance, la colonne `attribution` montre un jeu dominé par quelques centres (Memorial Sloan Kettering : 129 068 lignes, soit 32 %).

## Nettoyage

### Mesure 17 — contrôles de nettoyage

Contrôles faits le 8 décembre 2026, après les séances suivantes.

| Contrôle | Valeur |
|---|---|
| Espace libéré par `docker system prune` | non relevé |
| Espace libéré en séance 1 | non relevé |
| Ressources laissées actives dans `rg-dermascan-s1-djabou` | 1 : le registre `acrdermascandjabou` |
| Étiquette `a_detruire` | absente : le groupe ne porte aucune étiquette |
| Coût journalier estimé (registre Basic) | environ 0,17 $ |
| Crédit restant (Cost Management) | 27 € |
| Écart avec le relevé de la séance 1 | non calculable, crédit non relevé en séance 1 |
| Observation | la date de destruction n'est écrite que dans ce document, pas sur la ressource |

**Question 6.1.** Phrase corrigée : « Le registre `acrdermascandjabou` (Basic, France Central, environ 0,17 $ par jour), dans `rg-dermascan-s1-djabou`, reste actif car il contient les images `dermascan-api` (`1.0.0`, `2.0.0`, `2.1.0`, `s3-backup`) utilisées par les séances et le projet fil rouge ; il sera détruit au plus tard le 30 juin 2027. Référent : Djessim Djabou. » Je l'ai corrigée parce que le registre ne contient plus la même chose : il porte maintenant plusieurs versions de l'API de tri.
