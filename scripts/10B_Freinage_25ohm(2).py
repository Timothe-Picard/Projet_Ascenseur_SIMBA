# PROJET ASCENSEUR - 10B : REDIMENSIONNEMENT FREINAGE
# Essai SIMBA uniquement, a faible puissance.
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
import argparse
import math
import shutil

SOURCE = "09C3C3 - PMSM freinage IGBT stabilise"
DEST = "10B - PMSM freinage 25 Ohm"
RF = 25.0
P_GEN_MAX = 10931.689

parser = argparse.ArgumentParser()
parser.add_argument("--project-path", required=True)
args, _ = parser.parse_known_args()
path = Path(args.project_path).resolve()
repo = ProjectRepository(str(path))
designs = {str(d.Name): d for d in repo.GetDesigns()}

print("=" * 60)
print("10B - REDIMENSIONNEMENT FREINAGE")
if SOURCE not in designs or DEST in designs:
    raise RuntimeError("Source absente ou destination deja existante.")
original = designs[SOURCE]

def devices(c):
    return {str(d.Name): d for d in c.Devices}

def reseau(c):
    pins = {f"{d.Name}.{p.Name}": p
            for d in c.Devices for p in d.Pins}
    liens = set()
    for nom, p in pins.items():
        connectes = list(c.GetPinsConnectedTo(p))
        for autre, q in pins.items():
            if nom != autre and any(x.Equals(q) for x in connectes):
                liens.add(tuple(sorted((nom, autre))))
    return liens

def scopes(c):
    return {(str(d.Name), str(s.Name)): bool(s.Enabled)
            for d in c.Devices for s in d.Scopes}

def verifier(a, b, nom):
    if not math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12):
        raise RuntimeError("Valeur incorrecte : " + nom)

def profil(d):
    return [[float(v) for v in ligne] for ligne in d.TimeValueMatrix]

c0 = original.Circuit
d0 = devices(c0)
liens0 = reseau(c0)
scopes0 = scopes(c0)
for nom, param, valeur in [
    ("R_FREIN", "Value", 3300),
    ("T_FREIN", "Ron", 0.1),
    ("R_FUITE", "Value", 1e7),
    ("SEUIL_ON", "Value", 580),
    ("SEUIL_OFF", "Value", 575),
    ("C_DC", "Value", 0.0047),
    ("COMP_FREIN_ON", "SamplingTime", 1e-4),
    ("COMP_FREIN_OFF", "SamplingTime", 1e-4),
    ("RS_FREIN", "SamplingTime", 1e-4),
]:
    verifier(getattr(d0[nom], param), valeur, nom + "." + param)
if profil(d0["COUPLE_REF"]) != [[0,0],[5,0],[5.001,10],[6,10]]:
    raise RuntimeError("Profil generateur source inattendu.")
print("Design source OK")

# Modification unique : resistance de freinage.
design = Design(original)
design.Name = DEST
c = design.Circuit
d = devices(c)
d["R_FREIN"].Value = RF
verifier(d["R_FREIN"].Value, RF, "R_FREIN")
verifier(d0["R_FREIN"].Value, 3300, "R_FREIN original")
print("R_FREIN : 3300 -> 25 Ohm")

# Controle des parametres conserves.
for nom, params in {
    "T_FREIN": ["Ron"],
    "R_FUITE": ["Value"],
    "SEUIL_ON": ["Value"], "SEUIL_OFF": ["Value"],
    "C_DC": ["Value", "Vinit"],
    "PMSM_ASCENSEUR": ["Rs", "Ke", "J", "B", "NPP", "InitialSpeed"],
    "COMP_FREIN_ON": ["SamplingTime"],
    "COMP_FREIN_OFF": ["SamplingTime"],
    "RS_FREIN": ["SamplingTime"],
    **{n: ["Kp", "Ki", "Kd", "Kf", "Iinit", "Umin", "Umax", "SamplingTime"]
       for n in ("PI_ID", "PI_IQ", "PI_VITESSE")},
    **{f"DT_{p}_{s}": ["RisingEdgeDelay", "FallingEdgeDelay"]
       for p in "UVW" for s in ("H", "B")},
}.items():
    for param in params:
        verifier(getattr(d[nom], param), getattr(d0[nom], param), nom + "." + param)
    print(nom, ": inchange")

for nom in ("COMPENSATION_FCEM", "COMP_TM_U", "COMP_TM_V", "COMP_TM_W", "DECOUPLAGE_D", "DECOUPLAGE_Q", "N_REF"):
    if str(d[nom].Expression) != str(d0[nom].Expression):
        raise RuntimeError("Expression modifiee : " + nom)

if profil(d["COUPLE_REF"]) != profil(d0["COUPLE_REF"]):
    raise RuntimeError("Profil de couple modifie.")
verifier(d["N_MAX"].Value, d0["N_MAX"].Value, "N_MAX")

for nom in ("EndTime", "TimeStep", "FixedTimeStep", "CompressScopes", "StopAtSteadyState", "BaseFrequency", "NumberOfBasePeriodsSaved"):
    if getattr(design.TransientAnalysis, nom) != getattr(original.TransientAnalysis, nom):
        raise RuntimeError("Solveur modifie : " + nom)

if set(d) != set(d0) or reseau(c) != liens0 or reseau(c0) != liens0:
    raise RuntimeError("Inventaire ou cablage modifie.")
if scopes(c) != scopes0 or scopes(c0) != scopes0 or sum(scopes0.values()) != 12:
    raise RuntimeError("Scopes modifies ou nombre inattendu.")

print("Cablage, FOC, profils, solveur et 12 scopes conserves.")
print("RESULTATS THEORIQUES")
for u in (575.0, 580.0):
    i = u / (RF + 0.1)
    print(f"U={u:.0f} V : I={i:.6f} A, P_R={RF*i*i:.3f} W, P_branche={u*i:.3f} W")
print("Marge puissance branche a 575 V :", round(100*(575**2/(RF+0.1)/P_GEN_MAX-1), 3), "%")
print("Energie entre seuils :", 0.5*0.0047*(580**2-575**2), "J")

backup_dir = path.parent / "Sauvegardes"
backup_dir.mkdir(parents=True, exist_ok=True)
backup = backup_dir / ("Projet_Ascenseur_avant_10B_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".jsimba")
shutil.copy2(path, backup)
print("Sauvegarde de securite OK")
repo.AddDesign(design, False)
repo.Save()
print("GENERATION 10B TERMINEE")
print("Design :", DEST)
print("Couple generateur +10 Nm et vitesse de reference conserves.")
print("Aucune simulation lancee. Dimensionnement provisoire SIMBA uniquement.")
print("Recharge le projet dans SIMBA.")
