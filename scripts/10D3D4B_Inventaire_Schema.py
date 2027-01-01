# -*- coding: utf-8 -*-
# 10D3D4B - Inventaire en lecture seule. Aucune simulation.
from aesim.simba import ProjectRepository
from pathlib import Path
from datetime import datetime
import hashlib
import traceback

PATH = Path("/Users/UTILISATEUR/Desktop/Bac 3 electronique/simba/"
            "projet puissance 3/Projet_Ascenseur.jsimba")
SOURCE = "10D3D4 - PMSM validation cycle complet position"

PARAMS = ("Value", "Gain", "Rs", "Ke", "NPP", "J", "B",
          "InitialSpeed", "Vinit", "Iinit", "Ron", "Roff", "Vf",
          "Voltage", "Frequency", "Amplitude", "Offset", "DutyCycle",
          "PhaseShift", "SamplingTime", "RisingEdgeDelay",
          "FallingEdgeDelay", "NumberOfInputs", "Expression",
          "Disabled", "InitialValue", "FinalValue", "StepTime",
          "Delay", "Kp", "Ki", "Kd", "Kf", "Kb", "Umin", "Umax",
          "IntegrationMethod", "SaturationMethod", "Lower", "Upper",
          "WrappedMode", "TimeConstant")

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    print("=== 10D3D4B - INVENTAIRE EN LECTURE SEULE ===")
    avant = sha(PATH)
    repo = ProjectRepository(str(PATH))
    designs = list(repo.GetDesigns())
    sources = [d for d in designs if str(d.Name) == SOURCE]
    if len(sources) != 1:
        raise RuntimeError("Design source absent ou ambigu : " + SOURCE)
    c = sources[0].Circuit
    devices = sorted(list(c.Devices), key=lambda d: str(d.Name))
    pins, lignes = {}, ["Design : " + SOURCE, "SHA256 : " + avant]
    lignes.append("Nombre de designs : " + str(len(designs)))
    lignes.append("\n=== COMPOSANTS / PARAMETRES / PINS ===")
    noms = set()
    for d in devices:
        n = str(d.Name)
        if n in noms:
            raise RuntimeError("Composant duplique : " + n)
        noms.add(n)
        pos = getattr(d, "Position", None)
        xy = (str(pos.X) + ", " + str(pos.Y)
              if hasattr(pos, "X") and hasattr(pos, "Y") else str(pos))
        lignes.append("\n" + n + " | " + str(d.GetType().FullName)
                      + " | Position : " + xy)
        for k in PARAMS:
            if hasattr(d, k):
                lignes.append("  " + k + " = " + str(getattr(d, k)))
        for k in ("Ld", "Lq", "TimeValueMatrix"):
            if hasattr(d, k):
                m = getattr(d, k)
                if m is not None:
                    lignes.append("  " + k + " = " +
                                  repr([[float(v) for v in row] for row in m]))
        for p in d.Pins:
            key = (n, str(p.Name))
            if key in pins:
                raise RuntimeError("Pin dupliquee : " + str(key))
            pins[key] = p
            lignes.append("  Pin " + key[1] + " : " + str(p.GetType().FullName))
        for s in d.Scopes:
            lignes.append("  Scope " + str(s.Name) +
                          " | actif=" + str(bool(s.Enabled)))

    print("Composants et pins lus. Analyse des connexions...")
    liens = set()
    for a, p in pins.items():
        connected = list(c.GetPinsConnectedTo(p))
        for b, q in pins.items():
            if a != b and any(x.Equals(q) for x in connected):
                liens.add(tuple(sorted((a, b))))

    lignes.append("\n=== CONNEXIONS UNIQUES ===")
    for a, b in sorted(liens):
        lignes.append(".".join(a) + " <-> " + ".".join(b))
    utilisees = {p for lien in liens for p in lien}
    lignes.append("\n=== PINS SANS AUTRE PIN CONNECTEE ===")
    lignes.extend(".".join(p) for p in sorted(set(pins) - utilisees))

    lignes.append("\n=== API CIRCUIT : NOMS DISPONIBLES ===")
    mots = ("subcircuit", "connect", "annotation", "text", "device")
    lignes.extend(n for n in dir(c) if any(m in n.lower() for m in mots))
    resume = ("Composants : %d | Pins : %d | Connexions uniques : %d"
              % (len(devices), len(pins), len(liens)))
    lignes.append("\n" + resume)
    if sha(PATH) != avant:
        raise RuntimeError("Projet modifie pendant la lecture. Arret.")
    lignes.append("SHA256 projet apres lecture : identique")
    contenu = "\n".join(lignes) + "\n"

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    sortie = PATH.parent / ("10D3D4B_Inventaire_" + stamp + ".txt")
    print(resume)
    try:
        with sortie.open("x", encoding="utf-8") as f:
            f.write(contenu)
        if sortie.read_text(encoding="utf-8") != contenu:
            raise RuntimeError("Verification du fichier texte echouee")
    except Exception:
        print(contenu)
        raise
    print("Fichier cree : " + str(sortie))
    print("Projet intact : SHA256 identique.")
    print("Aucune simulation. Aucun design ajoute ou modifie.")
    print("=== INVENTAIRE TERMINE ===")

try:
    main()
except Exception as exc:
    print("ERREUR INVENTAIRE :", exc)
    traceback.print_exc()
    raise
# FIN DU SCRIPT
