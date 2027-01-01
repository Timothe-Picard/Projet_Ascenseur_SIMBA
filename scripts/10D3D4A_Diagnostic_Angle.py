# 10D3D4A - diagnostic angle / courants - SIMBA
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
import argparse, hashlib, shutil, math, traceback

SOURCE = "10D3D4 - PMSM validation cycle complet position"
REF = "10D3D3C1 - PMSM reference electrique pas fixe 500ns"
DEST = "10D3D4A - PMSM diagnostic angle 13.15s"
PATH = "/Users/UTILISATEUR/Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"

SCOPES = {
    ("N_DIAG_ECH", "Out"), ("HORLOGE_VIT_DIAG", "Out"),
    ("PARK_ABC_DQ", "Angle"), ("ID_MES", "Out"),
    ("IQ_MES", "Out"), ("IQ_REF", "Out")
}
SOLVEUR = {
    "EndTime": 22.2, "TimeStep": 500e-9,
    "FixedTimeStep": True, "StopAtSteadyState": False,
    "CompressScopes": True,
    "BaseFrequencyParameterEnabled": False,
    "NumberOfBasePeriodsSavedParameterEnabled": False,
    "BaseFrequency": 10000.0,
    "NumberOfBasePeriodsSaved": 200
}
OPTIONNELS = ("NumberOfPointsToSimulate", "SaveInitialPoint",
              "DualStageElectroThermalAnalysis")
PARAMS = ("Value", "Gain", "Rs", "Ke", "NPP", "J", "B",
          "InitialSpeed", "Vinit", "Iinit", "Ron", "Roff", "Vf",
          "Voltage", "Frequency", "Amplitude", "Offset",
          "DutyCycle", "PhaseShift", "SamplingTime",
          "RisingEdgeDelay", "FallingEdgeDelay", "NumberOfInputs",
          "Expression", "Disabled", "InitialValue", "FinalValue",
          "StepTime", "Delay", "Kp", "Ki", "Kd", "Kf", "Kb",
          "Umin", "Umax", "IntegrationMethod", "SaturationMethod",
          "Lower", "Upper", "WrappedMode", "TimeConstant")

def check(ok, label):
    if not ok:
        raise RuntimeError("NON CONFORME : " + label)
    print(label + " : OK")

def val(v):
    if v is None or isinstance(v, (str, bool, int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError, OverflowError):
        return str(v)

def eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return (math.isnan(a) and math.isnan(b)) or math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(eq(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(eq(x, y) for x, y in zip(a, b))
    return a == b

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def index(objets):
    r = {}
    for d in objets:
        n = str(d.Name)
        if n in r:
            raise RuntimeError("Nom duplique : " + n)
        r[n] = d
    return r

def scopes(c):
    r = {}
    for n, d in index(c.Devices).items():
        for s in d.Scopes:
            k = (n, str(s.Name))
            if k in r:
                raise RuntimeError("Scope duplique : " + str(k))
            r[k] = s
    return r

def snapshot(design):
    c = design.Circuit
    composants, pins, types, expressions = {}, {}, {}, {}
    for n, d in index(c.Devices).items():
        p = {k: val(getattr(d, k)) for k in PARAMS if hasattr(d, k)}
        for k in ("Ld", "Lq", "TimeValueMatrix"):
            if hasattr(d, k):
                m = getattr(d, k)
                p[k] = None if m is None else [[float(v) for v in row] for row in m]
        pos = getattr(d, "Position", None)
        pos = (val(pos.X), val(pos.Y)) if hasattr(pos, "X") and hasattr(pos, "Y") else str(pos)
        composants[n] = (str(d.GetType().FullName), pos, p)
        if "Expression" in p:
            expressions[n] = p["Expression"]
        for q in d.Pins:
            k = (n, str(q.Name))
            if k in pins:
                raise RuntimeError("Pin dupliquee : " + str(k))
            pins[k] = q
            types[k] = str(q.GetType().FullName)
    liens = set()
    for n, p in pins.items():
        connected = list(c.GetPinsConnectedTo(p))
        if connected:
            for m, q in pins.items():
                if n != m and any(x.Equals(q) for x in connected):
                    liens.add(tuple(sorted((n, m))))
    ta = design.TransientAnalysis
    sol = {k: val(getattr(ta, k)) for k in SOLVEUR}
    for k in OPTIONNELS:
        if hasattr(ta, k):
            sol[k] = val(getattr(ta, k))
    return {"composants": composants, "pins": types, "liens": liens,
            "expressions": expressions, "solveur": sol,
            "scopes": {k: bool(s.Enabled) for k, s in scopes(c).items()}}

def comparer(a, b, label):
    for k in b:
        check(eq(a[k], b[k]), label + " / " + k)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-path", default=PATH)
    args, _ = parser.parse_known_args()
    path = Path(args.project_path).expanduser().resolve()
    print("=== 10D3D4A - DIAGNOSTIC ANGLE 13.15 S ===")
    check(path.is_file() and path.suffix.lower() == ".jsimba", "Projet present")
    empreinte = sha(path)
    repo = ProjectRepository(str(path))
    ds = index(repo.GetDesigns())
    noms = set(ds)
    check(SOURCE in ds and REF in ds, "References presentes")
    original = ds[SOURCE]
    s0 = snapshot(original)
    check(tuple(len(s0[k]) for k in ("composants", "pins", "liens", "expressions"))
          == (111, 276, 422, 20), "Inventaire 111/276/422/20")
    ref = snapshot(ds[REF])
    for k in ("composants", "pins", "liens", "expressions"):
        check(eq(s0[k], ref[k]), "Reference C1 / " + k)
    for k, v in SOLVEUR.items():
        check(eq(s0["solveur"][k], v), "Solveur." + k)
    if "NumberOfPointsToSimulate" in s0["solveur"]:
        check(float(s0["solveur"]["NumberOfPointsToSimulate"]) <= 0, "Aucune limite prioritaire de points")
    if "DualStageElectroThermalAnalysis" in s0["solveur"]:
        check(not bool(s0["solveur"]["DualStageElectroThermalAnalysis"]), "Electrothermique desactivee")
    print("Scopes manquants :", sorted(SCOPES - s0["scopes"].keys()))
    check(SCOPES <= s0["scopes"].keys(), "Six scopes disponibles")
    attendu = dict(s0)
    attendu["solveur"] = dict(s0["solveur"], EndTime=13.15)
    attendu["scopes"] = {k: k in SCOPES for k in s0["scopes"]}
    if DEST in ds:
        comparer(snapshot(ds[DEST]), attendu, "Destination existante")
        check(sha(path) == empreinte, "Projet intact")
        print("Destination conforme, aucun ecrasement.")
        return
    design = Design(original)
    design.Name = DEST
    design.TransientAnalysis.EndTime = 13.15
    for k, s in scopes(design.Circuit).items():
        s.Enabled = k in SCOPES
    comparer(snapshot(design), attendu, "Destination avant Save")
    comparer(snapshot(original), s0, "Source avant Save")
    check(sha(path) == empreinte, "Projet intact")
    dossier = path.parent / "Sauvegardes"
    dossier.mkdir(parents=True, exist_ok=True)
    backup = dossier / (path.stem + "_avant_10D3D4A_" +
                        datetime.now().strftime("%Y%m%d_%H%M%S_%f") + path.suffix)
    check(not backup.exists(), "Nouvelle sauvegarde")
    shutil.copy2(path, backup)
    check(sha(backup) == empreinte, "Sauvegarde SHA256")
    check(sha(path) == empreinte, "Projet avant AddDesign")
    print("Sauvegarde :", backup)
    repo.AddDesign(design, False)
    check(sha(path) == empreinte, "Projet avant Save")
    repo.Save()
    fin = index(ProjectRepository(str(path)).GetDesigns())
    check(set(fin) == noms | {DEST}, "Inventaire designs final")
    comparer(snapshot(fin[SOURCE]), s0, "Source conservee")
    comparer(snapshot(fin[DEST]), attendu, "Destination enregistree")
    check(sha(backup) == empreinte, "Sauvegarde intacte")
    print("=== GENERATION 10D3D4A TERMINEE ===")
    print("Designs :", len(noms), "->", len(fin))
    print("Pas 500 ns. Duree 13.15 s. Compression active.")
    print("Nombre de pas : 26300000")
    print("Deux premiers pics a diagnostiquer; troisieme hors fenetre.")
    for k in sorted(SCOPES):
        print(" - " + ".".join(k))
    print("Aucune simulation lancee. Transmettre la console.")

try:
    main()
except Exception as exc:
    print("ERREUR 10D3D4A :", exc)
    traceback.print_exc()
    print("Ne lance pas la simulation.")
    raise

# FIN DU SCRIPT 10D3D4A
