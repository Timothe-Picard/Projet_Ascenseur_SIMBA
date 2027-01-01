"""Recalcul numérique sur les valeurs synthétiques issues des simulations."""
from csv import DictReader
from pathlib import Path
with (Path(__file__).parent / "bilan_15C_15D.csv").open() as f:
    data = list(DictReader(f))
sans = sum(float(r["energie_reseau_sans_stockage_J"]) for r in data)
avec = sum(float(r["energie_reseau_avec_stockage_J"]) for r in data)
reduction = 100 * (sans - avec) / sans
print(f"Sans stockage : {sans:.3f} J")
print(f"Avec stockage : {avec:.3f} J")
print(f"Gain : {sans-avec:.3f} J ({reduction:.2f} %)")
print("Somme de deux essais indépendants, deux précharges.")
assert round(reduction, 2) == 36.04
