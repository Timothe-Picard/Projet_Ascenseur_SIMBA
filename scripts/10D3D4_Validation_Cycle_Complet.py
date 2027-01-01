# -*- coding: utf-8 -*-
# 10D3D4 - validation du cycle complet - SIMBA uniquement
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
import argparse
import hashlib
import math
import shutil
import traceback

SOURCE = "10D3D3C2B - PMSM validation commutations fenetre 20ms"
REFERENCE = "10D3D3C1 - PMSM reference electrique pas fixe 500ns"
DEST = "10D3D4 - PMSM validation cycle complet position"

CHEMIN = (
    "/Users/UTILISATEUR/Desktop/Bac 3 electronique/simba/"
    "projet puissance 3/Projet_Ascenseur.jsimba"
)

SCOPES_SOURCE = {
    ("PORTEUSE_PWM", "Out"), ("ENABLE_U_H", "Out"),
    ("ENABLE_U_B", "Out"), ("DT_U_H", "Out"),
    ("DT_U_B", "Out"), ("I_U", "Current"), ("C_DC", "Voltage")
}

SCOPES_DEST = {
    ("N_DIAG_ECH", "Out"), ("HORLOGE_VIT_DIAG", "Out"),
    ("X_CONT_ECH", "Out"), ("X_REF", "Out"),
    ("HORLOGE_DIAG", "Out"), ("ID_MES", "Out"),
    ("IQ_MES", "Out"), ("IQ_REF", "Out"),
    ("C_DC", "Voltage"), ("R_FREIN", "Current")
}

SOURCE_SOLVEUR = {
    "EndTime": 10.5, "TimeStep": 500e-9,
    "FixedTimeStep": True, "StopAtSteadyState": False,
    "CompressScopes": False,
    "BaseFrequencyParameterEnabled": True,
    "BaseFrequency": 10000.0,
    "NumberOfBasePeriodsSavedParameterEnabled": True,
    "NumberOfBasePeriodsSaved": 200
}

MODIFICATIONS = {
    "EndTime": 22.2, "CompressScopes": True,
    "BaseFrequencyParameterEnabled": False,
    "NumberOfBasePeriodsSavedParameterEnabled": False
}

OPTIONNELS = (
    "NumberOfPointsToSimulate", "SaveInitialPoint",
    "DualStageElectroThermalAnalysis"
)

PARAMETRES = (
    "Value", "Gain", "Rs", "Ke", "NPP", "J", "B", "InitialSpeed",
    "Vinit", "Iinit", "Ron", "Roff", "Vf", "Voltage", "Frequency",
    "Amplitude", "Offset", "DutyCycle", "PhaseShift", "SamplingTime",
    "RisingEdgeDelay", "FallingEdgeDelay", "NumberOfInputs",
    "Expression", "Disabled", "InitialValue", "FinalValue",
    "StepTime", "Delay", "Kp", "Ki", "Kd", "Kf", "Kb", "Umin",
    "Umax", "IntegrationMethod", "SaturationMethod", "Lower",
    "Upper", "WrappedMode", "TimeConstant"
)

MATRICES = ("Ld", "Lq", "TimeValueMatrix")
INVENTAIRE = (111, 276, 422, 20)

def titre(s):
    print("=" * 60)
    print(s)
    print("=" * 60)

def verifier(ok, nom):
    if not ok:
        raise RuntimeError("NON CONFORME : " + nom)
    print(nom + " : OK")

def valeur(v):
    if v is None or isinstance(v, (str, bool, int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError, OverflowError):
        return str(v)

def egaux(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return (math.isnan(a) and math.isnan(b)) or math.isclose(
            a, b, rel_tol=1e-9, abs_tol=1e-12
        )
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(egaux(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(egaux(x, y) for x, y in zip(a, b))
    return a == b

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def indexer(objets):
    d = {}
    for obj in objets:
        nom = str(obj.Name)
        if nom in d:
            raise RuntimeError("Nom duplique : " + nom)
        d[nom] = obj
    return d

def objets_scopes(c):
    resultat = {}
    for nom, d in indexer(c.Devices).items():
        for s in d.Scopes:
            cle = (nom, str(s.Name))
            if cle in resultat:
                raise RuntimeError("Scope duplique : " + ".".join(cle))
            resultat[cle] = s
    return resultat

def position(d):
    p = getattr(d, "Position", None)
    if p is None:
        return None
    if hasattr(p, "X") and hasattr(p, "Y"):
        return (valeur(p.X), valeur(p.Y))
    return str(p)

def snapshot(design):
    c = design.Circuit
    composants, pins, types_pins, expressions = {}, {}, {}, {}
    for nom, d in indexer(c.Devices).items():
        params = {
            k: valeur(getattr(d, k))
            for k in PARAMETRES if hasattr(d, k)
        }
        for k in MATRICES:
            if hasattr(d, k):
                m = getattr(d, k)
                params[k] = None if m is None else [
                    [float(v) for v in ligne] for ligne in m
                ]
        if "Expression" in params:
            expressions[nom] = params["Expression"]
        composants[nom] = (
            str(d.GetType().FullName), position(d), params
        )
        for p in d.Pins:
            cle = (nom, str(p.Name))
            if cle in pins:
                raise RuntimeError("Pin dupliquee : " + ".".join(cle))
            pins[cle] = p
            types_pins[cle] = str(p.GetType().FullName)

    liens = set()
    for nom, p in pins.items():
        connectes = list(c.GetPinsConnectedTo(p))
        if connectes:
            for autre, q in pins.items():
                if autre != nom and any(x.Equals(q) for x in connectes):
                    liens.add(tuple(sorted((nom, autre))))

    ta = design.TransientAnalysis
    solveur = {p: valeur(getattr(ta, p)) for p in SOURCE_SOLVEUR}
    for p in OPTIONNELS:
        if hasattr(ta, p):
            solveur[p] = valeur(getattr(ta, p))

    return {
        "composants": composants, "pins": types_pins,
        "reseau": liens, "expressions": expressions,
        "solveur": solveur,
        "scopes": {k: bool(s.Enabled) for k, s in objets_scopes(c).items()}
    }

def comparer(s, attendu, nom):
    for k in attendu:
        verifier(egaux(s[k], attendu[k]), nom + " / " + k)

def actifs(s):
    return {k for k, v in s["scopes"].items() if v}

def verifier_source(s):
    verifier(
        tuple(len(s[k]) for k in ("composants", "pins", "reseau", "expressions"))
        == INVENTAIRE, "Inventaire 111/276/422/20"
    )
    verifier(actifs(s) == SCOPES_SOURCE, "Sept scopes source")
    for p, v in SOURCE_SOLVEUR.items():
        verifier(egaux(s["solveur"][p], v), "Solveur." + p)
    if "NumberOfPointsToSimulate" in s["solveur"]:
        verifier(float(s["solveur"]["NumberOfPointsToSimulate"]) <= 0,
                 "Aucune limite prioritaire de points")
    if "DualStageElectroThermalAnalysis" in s["solveur"]:
        verifier(not bool(s["solveur"]["DualStageElectroThermalAnalysis"]),
                 "Analyse electrothermique desactivee")

    refs = {
        "PMSM_ASCENSEUR": {"J": 34.16824465587154, "Rs": .67,
                          "Ke": 8.838834764831843, "NPP": 4,
                          "B": 0, "InitialSpeed": 0},
        "N_MAX": {"Value": 50},
        "N_DIAG_ECH": {"SamplingTime": .0001},
        "HORLOGE_VIT_DIAG": {"SamplingTime": .0001},
        "X_CONT": {"TimeConstant": 76.8, "SamplingTime": 0, "InitialValue": 0},
        "X_CONT_ECH": {"SamplingTime": .001},
        "HORLOGE_DIAG": {"SamplingTime": .001},
        "X_REF": {"SamplingTime": .001},
        "ID_REF": {"Value": 0},
        "PI_VITESSE": {"Kp": 1.0990441499781591, "Ki": 1.0990441499781591,
                       "Umin": -2.3922680264901457, "Umax": 5.301235356295244},
        "PI_ID": {"Kp": .3336204587882966, "Ki": 4.470514147763175},
        "PI_IQ": {"Kp": .03336204587882966, "Ki": 4.470514147763175},
        "PORTEUSE_PWM": {"Frequency": 10000, "Amplitude": 2, "Offset": -1},
        "C_DC": {"Value": .0047}, "R_FREIN": {"Value": 25},
        "SEUIL_ON": {"Value": 580}, "SEUIL_OFF": {"Value": 575},
        "COUPLE_REF": {"TimeValueMatrix": [
            [0, 0], [4.2, 0], [4.7, 48.790937241609164],
            [22.2, 48.790937241609164]]}
    }
    for phase in "UVW":
        for branche in ("H", "B"):
            refs["DT_" + phase + "_" + branche] = {
                "RisingEdgeDelay": 2e-6, "FallingEdgeDelay": 0
            }
    for nom, params in refs.items():
        for p, v in params.items():
            verifier(egaux(s["composants"][nom][2][p], v), nom + "." + p)

    manquants = SCOPES_DEST - s["scopes"].keys()
    if manquants:
        print("Scopes manquants :", sorted(manquants))
        for nom, _ in sorted(manquants):
            print("Scopes disponibles pour", nom, ":",
                  sorted(k for k in s["scopes"] if k[0] == nom))
        raise RuntimeError("Scopes demandes indisponibles.")
    print("Dix scopes destination disponibles : OK")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-path", default=CHEMIN)
    args, _ = parser.parse_known_args()
    path = Path(args.project_path).expanduser().resolve()
    titre("10D3D4 - VALIDATION DU CYCLE COMPLET")
    verifier(path.is_file() and path.suffix.lower() == ".jsimba",
             "Fichier projet present")
    print("Projet :", path)
    print("Source :", SOURCE)
    print("Destination :", DEST)

    titre("DIMENSIONNEMENT")
    kv = 1 / 76.8
    vmax = 50 * kv
    distance = vmax * (5 / 2 + 3 + 7 / 2)
    print("Vitesse cabine maximale :", vmax, "m/s")
    print("Distance theorique :", distance, "m")
    print("Nombre de pas :", round(22.2 / 500e-9))
    print("Points vitesse theoriques :", round(22.2 / .0001) + 1)
    print("Points position theoriques :", round(22.2 / .001) + 1)
    verifier(egaux(distance, 5.859375), "Distance theorique")

    titre("OUVERTURE ET VERIFICATION SOURCE")
    empreinte = sha256(path)
    repo = ProjectRepository(str(path))
    ds = indexer(repo.GetDesigns())
    noms0 = set(ds)
    print("Nombre designs avant :", len(noms0))
    verifier(SOURCE in ds and REFERENCE in ds, "Designs de reference presents")
    original = ds[SOURCE]
    s0 = snapshot(original)
    verifier_source(s0)
    ref = snapshot(ds[REFERENCE])
    for k in ("composants", "pins", "reseau", "expressions"):
        verifier(egaux(s0[k], ref[k]), "Reference C1 / " + k)

    attendu = dict(s0)
    attendu["solveur"] = dict(s0["solveur"])
    attendu["solveur"].update(MODIFICATIONS)
    attendu["scopes"] = {k: k in SCOPES_DEST for k in s0["scopes"]}

    if DEST in ds:
        comparer(snapshot(ds[DEST]), attendu, "Destination existante")
        verifier(sha256(path) == empreinte, "Fichier projet intact")
        print("Design deja conforme. Aucun ecrasement.")
        return

    titre("DUPLICATION ET CONFIGURATION")
    design = Design(original)
    design.Name = DEST
    ta = design.TransientAnalysis
    for p, v in MODIFICATIONS.items():
        setattr(ta, p, v)
    for k, s in objets_scopes(design.Circuit).items():
        s.Enabled = k in SCOPES_DEST

    comparer(snapshot(design), attendu, "Destination avant Save")
    comparer(snapshot(original), s0, "Source avant Save")
    verifier(sha256(path) == empreinte, "Projet intact")

    titre("SAUVEGARDE DE SECURITE")
    dossier = path.parent / "Sauvegardes"
    dossier.mkdir(parents=True, exist_ok=True)
    sauvegarde = dossier / (
        path.stem + "_avant_10D3D4_" +
        datetime.now().strftime("%Y%m%d_%H%M%S_%f") + path.suffix
    )
    verifier(not sauvegarde.exists(), "Nouvelle sauvegarde")
    shutil.copy2(path, sauvegarde)
    verifier(sha256(sauvegarde) == empreinte, "Integrite SHA256 sauvegarde")
    verifier(sha256(path) == empreinte, "Projet avant AddDesign")
    print("Sauvegarde :", sauvegarde)
    print("SHA256 :", empreinte)

    titre("ENREGISTREMENT")
    repo.AddDesign(design, False)
    verifier(sha256(path) == empreinte, "Projet avant Save")
    repo.Save()

    titre("VERIFICATION APRES SAVE")
    rouvert = ProjectRepository(str(path))
    fin = indexer(rouvert.GetDesigns())
    verifier(set(fin) == noms0 | {DEST}, "Inventaire final designs")
    comparer(snapshot(fin[SOURCE]), s0, "Source apres Save")
    comparer(snapshot(fin[DEST]), attendu, "Destination apres Save")
    verifier(sha256(sauvegarde) == empreinte, "Sauvegarde conservee")

    titre("GENERATION 10D3D4 TERMINEE")
    print("Nombre designs avant :", len(noms0))
    print("Nombre designs apres :", len(fin))
    print("Composants / pins / liens / expressions :", INVENTAIRE)
    print("EndTime : 22.2 s")
    print("TimeStep : 500 ns, fixe")
    print("CompressScopes : True")
    print("BaseFrequencyParameterEnabled : False")
    print("NumberOfBasePeriodsSavedParameterEnabled : False")
    print("Scopes actifs :")
    for k in sorted(SCOPES_DEST):
        print(" - " + ".".join(k))
    print("Nombre scopes :", len(SCOPES_DEST))
    print("Aucune simulation lancee. Transmettre la console complete.")

try:
    main()
except Exception as exc:
    titre("ERREUR PENDANT LA GENERATION 10D3D4")
    print(type(exc).__name__ + " : " + str(exc))
    traceback.print_exc()
    print("Ne lance pas la simulation.")
    print("Conserver les sauvegardes et transmettre la console.")
    raise

# FIN DU SCRIPT 10D3D4
