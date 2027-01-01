# -*- coding: utf-8 -*-
# Lecture seule : comparaison exacte avec inventaire 10D3D4B.
from aesim.simba import ProjectRepository
from pathlib import Path
import hashlib

path = Path("/Users/UTILISATEUR/Desktop/Bac 3 electronique/simba/"
            "projet puissance 3/Projet_Ascenseur.jsimba")
def sha_file(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
def digest(items):
    return hashlib.sha256("\n".join(sorted(items)).encode("utf-8")).hexdigest()

before = sha_file(path)
repo = ProjectRepository(str(path))
designs = [d for d in repo.GetDesigns()
           if str(d.Name) == "10D3D4 - PMSM validation cycle complet position"]
if len(designs) != 1:
    raise RuntimeError("Reference plate absente ou ambigue")
c = designs[0].Circuit
names = [str(d.Name) for d in c.Devices]
pins = {}
for d in c.Devices:
    for p in d.Pins:
        key = str(d.Name) + "." + str(p.Name)
        if key in pins:
            raise RuntimeError("Pin dupliquee : " + key)
        pins[key] = p
links = set()
for n, p in pins.items():
    connected = list(c.GetPinsConnectedTo(p))
    for m, q in pins.items():
        if n != m and any(x.Equals(q) for x in connected):
            links.add(" <-> ".join(sorted((n, m))))
print("Composants :", len(names), "| Pins :", len(pins), "| Connexions :", len(links))
print("SHA256 noms :", digest(names))
print("SHA256 connexions :", digest(links))
ok = (
    (len(names), len(pins), len(links)) == (111, 276, 422)
    and digest(names) == "e4b2988429eae6b28c540d676f3077cbab8894d25b49bd88a533fc2a32d2adfe"
    and digest(links) == "48823012af7e1f86e30645652da835f08109915abcde3c337b8665a8faf731b7"
    and sha_file(path) == before
)
if not ok:
    raise RuntimeError("Reference differente de l'inventaire 10D3D4B")
print("REFERENCE PLATE : TOPOLOGIE IDENTIQUE A L'INVENTAIRE 10D3D4B")
print("Projet intact. Aucune modification ni simulation.")
