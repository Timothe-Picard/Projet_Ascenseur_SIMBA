# Construction et validation du modèle avec Python

## 1. Environnement

Le projet se sert de l'API `aesim.simba` pour ouvrir un dépôt SIMBA, récupérer un design, créer ou modifier ses composants, contrôler les broches, enregistrer de nouveaux designs et préparer les simulations. Pendant le projet, les calculs lourds étaient ensuite lancés dans SIMBA Desktop et les courbes étaient analysées à partir des exports CSV. Le module Python doit être installé dans un environnement compatible et activé suivant la documentation officielle. Aucune clé de licence n'est stockée ici.

## 2. Ouverture, duplication et création de l'étage de puissance

Extraits simplifiés des scripts [11A V2](../scripts/11A_DCDC_Bidirectionnel_V2.py) et [15D](../scripts/15D_Retour_Comparaison_Finale.py). Les variables de contexte sont définies dans les scripts complets.

```python
from aesim.simba import Design, ProjectRepository, CircuitBuilder

repo = ProjectRepository(str(PATH))
designs = {str(d.Name): d for d in repo.GetDesigns()}
d = Design(designs[SOURCE])
d.Name = DEST
c = d.Circuit

# Création autonome via CircuitBuilder (11A).
b = CircuitBuilder(c)
obj = b.AddDevice("Inductor")
obj.Name = "L_DCDC"
obj.Value = 0.010   # H
```

Dans un banc neuf, le script réunit les références des broches d'un même nœud dans une liste et utilise :

```python
b.AddConnection(ps)   # ps : liste de pins résolues, pas de chaînes
b.Build()
```

Dans une modification de design existant (15D), la création de liaisons ciblées utilise directement l'objet circuit :

```python
c.AddConnection(ps[a], ps[b])  # dictionnaire de pins indexées par repère
```

## 3. Vérifier la topologie avant d'enregistrer

Le nombre de composants ne suffit pas. Pour chaque composant, indexer ses broches par `NomComposant.NomBroche`, puis construire les paires non orientées du graphe à partir de `GetPinsConnectedTo`. Les objets de broche remontés par Python.NET sont comparés avec `Equals`.

```python
ps = {str(d.Name) + "." + str(p.Name): p
      for d in c.Devices for p in d.Pins}
graph = set()
for a, p in ps.items():
    linked = list(c.GetPinsConnectedTo(p))
    for b, q in ps.items():
        if a != b and any(x.Equals(q) for x in linked):
            graph.add(tuple(sorted((a, b))))
if graph != expected:
    raise RuntimeError("Connexions non equivalentes")
```

`expected` est construit à partir du graphe de référence et des nœuds attendus après modification. Un nœud de plusieurs broches doit être traité comme toutes les paires de ce nœud. Cette méthode permet de repérer les connexions manquantes et parasites. Il faut également comparer paramètres, noms, matrice moteur, scopes et solveur ; un graphe identique seul ne suffit pas.

Les scripts prennent une sauvegarde datée avant écriture et contrôlent les designs après rechargement. Une erreur de validation interrompt le processus. **Les 23 fichiers sont des scripts historiques : ils ont été vérifiés syntaxiquement dans le dossier documentaire, pas tous réexécutés dans cet environnement.**

## 4. Simulation et résultats

Les scripts de génération du projet séparent la création de la simulation afin de ne pas lancer de longs essais automatiquement. Configuration typique du cycle complet :

```python
ta = d.TransientAnalysis
ta.TimeStep = 500e-9
ta.EndTime = 22.2
ta.FixedTimeStep = True
ta.CompressScopes = True
```

Exemple d'appel de simulation suivant l'[API officielle SIMBA](https://simba.io/product/python_library) (à utiliser uniquement avec un design testé et des scopes choisis) :

```python
job = d.TransientAnalysis.NewJob()
status = job.Run()
# Le statut est à contrôler et le nom du signal doit être connu.
# signal = job.GetSignalByName("R1 - Instantaneous Voltage")
# t, y = job.TimePoints, signal.DataPoints
```

Le projet privilégiait une exécution manuelle après les contrôles. Un cas de 22,2 s avec un pas de 500 ns représente 44,4 millions d'intervalles : la RAM et le temps de calcul dépendent du solveur et des scopes. Pour les essais longs, seulement huit scopes actifs sont conservés dans le design final ; les puissances sont intégrées avant l'échantillonnage de l'énergie à 1 ms. Les résultats d'anciens essais de commutation restent la référence pour les transitoires rapides.

## 5. Export en lecture seule

Le script [16A](../scripts/16A_Export_Schema_Lecture_Seule.py) produit le SVG du schéma, l'inventaire des broches et connexions et le contrôle SHA256. La connexion FIN_P1.i2–FIN_UR1.Out est présente dans le design original. Le hash identique avant/après prouve que le fichier source n'a pas été modifié lors de l'export.
