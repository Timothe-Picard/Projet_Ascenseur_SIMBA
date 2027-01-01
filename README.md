# Récupération d'énergie d'un ascenseur — SIMBA

**Timothé Picard et Alex Crosnier**  
HELHa — Bachelier en électronique, 3e année — Puissance 3  
Année académique 2026–2027

## Objectif

Étudier un variateur d'ascenseur à moteur synchrone à aimants permanents (PMSM) et l'intérêt d'un stockage par supercondensateurs relié au bus continu par un convertisseur DC/DC bidirectionnel. Comparer les énergies prélevées au réseau avec et sans stockage sur les mêmes trajets.

Le modèle est généré, modifié et contrôlé par des scripts Python avec l'API `aesim.simba`. Les simulations sont effectuées dans SIMBA, puis analysées à partir des exports CSV. La campagne concerne un modèle scolaire, non une installation certifiée.

![Architecture fonctionnelle du système](docs/figures/16A_Architecture_Fonctionnelle.png)

## Résultats principaux

| Essai | Sans stockage | Avec stockage |
|---|---:|---:|
| Aller générateur (15C) | 1429,666 J | 1463,086 J |
| Retour consommateur (15D) | 3991,792 J | 2004,439 J |
| Somme | 5421,458 J | 3467,525 J |

Réduction de **36,04 %** sur la somme de deux essais séparés incluant chacun une précharge. Le stockage accumule 1999,541 J à l'aller, puis restitue net 1987,050 J au retour. Il reste environ 12,49 J au-dessus de l'état initial. Ce n'est pas un rendement global ni une économie annuelle.

![Comparaison des énergies réseau](docs/figures/15D_Bilan_Aller_Retour.png)

## Documentation

- [Dossier technique détaillé](docs/Dossier_technique.md) : historique complet, dimensionnements, courbes et inventaire des 173 composants.
- [Méthode Python et contrôles](docs/Methode_Python.md) : génération, câblage, validation et lancement d'un essai.
- [Sources scientifiques et documentation](docs/Sources.md).
- [Scripts SIMBA](scripts/) : sélection des scripts historiques conservés, avec leurs prérequis. Les scripts ne sont pas un générateur indépendant de toutes les étapes initiales.
- [Synthèse numérique des essais](resultats/bilan_15C_15D.csv) et [calcul vérifiable](resultats/recalcul_bilan.py).
- [Schéma original vectoriel](schema/Schema_Ascenseur_15D1.pdf) et [inventaire JSON](schema/02_Inventaire_15D1.json). Les schémas de principe ont été séparés par famille fonctionnelle ; le design original reste plat.

## Reproduction

Le projet original `Projet_Ascenseur.jsimba`, le dossier complet de scripts antérieurs et les gros exports CSV n'accompagnent pas cette archive. Les scripts historiques nécessitent les designs sources indiqués dans leur code et une installation/licence SIMBA compatible. La version utilisée dans le projet était SIMBA Desktop 26.11.27.0, avec l'API Python aesim.simba 2026.10.28 dans l'environnement externe constaté en décembre 2026. Voir les [instructions officielles](https://doc.simba.io/python_api/overview/) pour l'installation et l'activation.

Les scripts historiques sont à exécuter sur une copie sauvegardée du projet : certains créent et enregistrent des designs. Ils ne lancent généralement pas automatiquement la simulation. Les fichiers d'origine et les sauvegardes ne doivent pas être écrasés par une ancienne instance ouverte de SIMBA. **Ne pas publier une clé d'activation, un jeton GitHub ni des données personnelles inutiles.**

## État du schéma

L'export 16A en lecture seule confirme 173 composants, 433 broches et 682 paires de broches connectées. Aucun sous-circuit natif n'a été validé : une tentative de duplication a perdu une liaison. Le modèle 15D1 reste la référence. Les dessins explicatifs sont distincts du circuit simulé.

La publication du rapport académique synthétique est prévue séparément.
