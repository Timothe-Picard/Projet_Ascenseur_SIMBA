# -*- coding: utf-8 -*-
"""12A : banc de supercondensateurs equivalent, essai autonome (120 ms).
Aucune simulation lancee. Aucun changement dans les designs existants.
Telecharger et executer via l'editeur Python SIMBA, projet sauvegarde.
"""
from aesim.simba import Design, ProjectRepository, CircuitBuilder
from pathlib import Path
from datetime import datetime
from itertools import combinations
import hashlib
import math
import shutil
import traceback

PATH = Path.home() / "Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"
SOURCE = "10D3D4 - PMSM validation cycle complet position"
REF_11A = "11A - DC DC bidirectionnel essai autonome"
DEST = "12A - supercondensateurs essai autonome"
UBUS, USC, F, L, R = 565.0, 250.0, 10000.0, 0.010, 0.2
D0 = USC / UBUS
W = 2 * math.pi * 100
KP = (2 * W * L - R) / UBUS
KI = L * W**2 / UBUS
DT = 2e-6
NS, NP, C_CELL, ESR_CELL = 120, 2, 400.0, 0.003
C_EQ = NP * C_CELL / NS
ESR_EQ = NS * ESR_CELL / NP
VMIN, VMAX = 150.0, 300.0
REF_EXPR = "i1*(min(1,max(0,(time-0.01)/0.01))-2*min(1,max(0,(time-0.06)/0.01)))"
CMD_EXPR = "max(0.1,min(0.9," + format(D0, ".17g") + "+i1))"
PWM_EXPR = "2*i1-1"

# Liste exhaustive des noeuds, polarites et signaux.
NETS_11A = [
    ("V_BUS.P", "I_BUS.P"),
    ("I_BUS.N", "T_H.Collector", "D_H.Cathode"),
    ("T_H.Emitter", "D_H.Anode", "T_B.Collector", "D_B.Cathode", "L_DCDC.P"),
    ("L_DCDC.N", "R_SERIE.P"),
    ("R_SERIE.N", "I_L.P"),
    ("I_L.N", "V_SC_TEST.P"),
    ("V_BUS.N", "V_SC_TEST.N", "T_B.Emitter", "D_B.Anode", "GND.G"),
    ("I_ESSAI.Out", "I_REF.i1"),
    ("I_REF.Out", "ERREUR_I.i1"),
    ("I_L.Out", "ERREUR_I.i2"),
    ("ERREUR_I.Out", "PI_I.In"),
    ("PI_I.Out", "D_CMD.i1"),
    ("D_CMD.Out", "MOD_PWM.i1"),
    ("MOD_PWM.Out", "COMP_PWM.In1"),
    ("PORTEUSE.Out", "COMP_PWM.In2"),
    ("COMP_PWM.Out", "NOT_PWM.In", "DT_H.In"),
    ("NOT_PWM.Out", "DT_B.In"),
    ("DT_H.Out", "T_H.Gate"),
    ("DT_B.Out", "T_B.Gate"),
]
# La sonde de courant I_BUS est observee par son scope Current.
# Sa sortie de commande Out reste volontairement non raccordee.
# Toute autre broche supplementaire demeure interdite.
UNUSED_11A = {"I_BUS.Out"}
SCOPES_11A = {
    ("I_REF", "Out"), ("I_L", "Current"), ("I_BUS", "Current"),
    ("D_CMD", "Out"), ("DT_H", "Out"), ("DT_B", "Out"),
}
# Only the storage port differs. R_ESR and C_SC in series;
# VP_SC measures the complete bank at its external terminals.
NETS = [
    ("I_L.N", "R_ESR.P", "VP_SC.P")
    if net == ("I_L.N", "V_SC_TEST.P")
    else tuple("C_SC.N" if p == "V_SC_TEST.N" else p for p in net)
    + (("VP_SC.N",) if "V_SC_TEST.N" in net else ())
    for net in NETS_11A
] + [("R_ESR.N", "C_SC.P")]
UNUSED_PINS = {"I_BUS.Out", "VP_SC.Out"}
SCOPES = {
    ("I_REF", "Out"), ("I_L", "Current"), ("I_BUS", "Current"),
    ("D_CMD", "Out"), ("C_SC", "Voltage"), ("VP_SC", "Voltage"),
}
SOLVER = {
    "EndTime": 0.120, "TimeStep": 500e-9, "FixedTimeStep": True,
    "StopAtSteadyState": False, "CompressScopes": False,
    "BaseFrequencyParameterEnabled": False,
    "NumberOfBasePeriodsSavedParameterEnabled": False,
}

def check(ok, label):
    if not ok:
        raise RuntimeError("NON CONFORME : " + label)
    print(label + " : OK")

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def digest(items):
    return hashlib.sha256("\n".join(sorted(items)).encode("utf-8")).hexdigest()

def index(items):
    result = {}
    for item in items:
        name = str(item.Name)
        if name in result:
            raise RuntimeError("Nom duplique : " + name)
        result[name] = item
    return result

def pins(c):
    result = {}
    for n, dev in index(c.Devices).items():
        for p in dev.Pins:
            key = n + "." + str(p.Name)
            if key in result:
                raise RuntimeError("Pin dupliquee : " + key)
            result[key] = p
    return result

def links(c):
    ps = pins(c)
    result = set()
    for n, p in ps.items():
        connected = list(c.GetPinsConnectedTo(p))
        for m, q in ps.items():
            if n != m and any(x.Equals(q) for x in connected):
                result.add(" <-> ".join(sorted((n, m))))
    return result

def source_fingerprint(d):
    c = d.Circuit
    return (
        len(list(c.Devices)), len(pins(c)), len(links(c)),
        digest(index(c.Devices)), digest(links(c)),
    )

def same(a, b):
    if isinstance(b, bool):
        return bool(a) == b
    if isinstance(b, (int, float)):
        return math.isclose(float(a), b, rel_tol=1e-9, abs_tol=1e-12)
    return str(a) == str(b)

# Parametres choisis. La porteuse est identique a la reference 10D4.
def specifications_11a(ref):
    c = index(ref.Circuit.Devices)
    source_pi = c["PI_IQ"]
    return [
        ("V_BUS", "DC Voltage Source", {"Voltage": UBUS}),
        ("V_SC_TEST", "DC Voltage Source", {"Voltage": USC}),
        ("GND", "Ground", {}),
        ("T_H", "Ideal IGBT", {"Ron": 0.0, "Vf": 0.0}),
        ("T_B", "Ideal IGBT", {"Ron": 0.0, "Vf": 0.0}),
        ("D_H", "Ideal Diode", {"Vf": 0.0}),
        ("D_B", "Ideal Diode", {"Vf": 0.0}),
        ("L_DCDC", "Inductor", {"Value": L, "Iinit": 0.0}),
        ("R_SERIE", "Resistor", {"Value": R}),
        ("I_L", "Current Probe", {"Gain": 1.0}),
        ("I_BUS", "Current Probe", {"Gain": 1.0}),
        ("I_ESSAI", "Constant", {"Value": 2.0}),
        ("I_REF", "User-Defined Expression", {"NumberOfInputs": 1, "Expression": REF_EXPR, "SamplingTime": 1/F}),
        ("ERREUR_I", "User-Defined Expression", {"NumberOfInputs": 2, "Expression": "i1-i2", "SamplingTime": 1/F}),
        ("PI_I", "Discrete PID", {"Kp": KP, "Ki": KI, "Kd": 0.0, "Kf": 0.0,
             "Kb": 0.0, "Iinit": 0.0, "Umin": 0.1-D0, "Umax": 0.9-D0,
             "SamplingTime": 1/F, "IntegrationMethod": source_pi.IntegrationMethod,
             "SaturationMethod": source_pi.SaturationMethod}),
        ("D_CMD", "User-Defined Expression", {"NumberOfInputs": 1, "Expression": CMD_EXPR, "SamplingTime": 1/F}),
        ("MOD_PWM", "User-Defined Expression", {"NumberOfInputs": 1, "Expression": PWM_EXPR, "SamplingTime": 1/F}),
        ("PORTEUSE", "Triangular Wave", {"Frequency": F, "Amplitude": 2.0, "Offset": -1.0, "DutyCycle": 0.5, "PhaseShift": 0.0}),
        ("COMP_PWM", "Comparator", {}),
        ("NOT_PWM", "Not", {}),
        ("DT_H", "Dead time", {"RisingEdgeDelay": DT, "FallingEdgeDelay": 0.0}),
        ("DT_B", "Dead time", {"RisingEdgeDelay": DT, "FallingEdgeDelay": 0.0}),
    ]

def specifications_12a(spec11):
    return [x for x in spec11 if x[0] != "V_SC_TEST"] + [
        ("R_ESR", "Resistor", {"Value": ESR_EQ}),
        ("C_SC", "Capacitor", {"Value": C_EQ, "Vinit": USC}),
        ("VP_SC", "Differential Voltage Probe", {"Gain": 1.0}),
    ]

def set_scopes(c):
    found = set()
    for n, dev in index(c.Devices).items():
        for s in dev.Scopes:
            k = (n, str(s.Name))
            s.Enabled = k in SCOPES
            if s.Enabled:
                found.add(k)
    check(found == SCOPES, "Six scopes uniquement")

def verify(d, specs, nets, unused, scopes, label):
    print("--- Verification", label, "---")
    c = d.Circuit
    ds = index(c.Devices)
    check(set(ds) == {x[0] for x in specs}, str(len(specs))+" composants attendus")
    actual_pins = set(pins(c))
    connected = {p for net in nets for p in net}
    expected_pins = connected | unused
    check(sum(len(net) for net in nets) == len(connected), "Noeuds distincts")
    print("Pins physiques :", len(actual_pins), "| attendues :", len(expected_pins))
    print("Pins manquantes :", sorted(expected_pins - actual_pins))
    print("Pins inattendues :", sorted(actual_pins - expected_pins))
    check(not (connected & unused), "Pins utilisees et libres distinctes")
    check(expected_pins == actual_pins, "Inventaire des pins")
    expected = {" <-> ".join(sorted(ab)) for net in nets for ab in combinations(net, 2)}
    actual = links(c)
    if actual != expected:
        print("Liens manquants :", sorted(expected-actual))
        print("Liens nouveaux :", sorted(actual-expected))
        raise RuntimeError("Cablage non conforme")
    check(not any(p in link.split(" <-> ") for p in unused for link in actual),
          "Broches libres isolees")
    print("Graphe exact :", len(connected), "pins raccordees,",
          len(unused), "pins libres et", len(actual), "paires de connexion")
    for n, _, parameters in specs:
        if hasattr(ds[n], "Disabled"):
            check(not bool(ds[n].Disabled), n+" actif")
        for k, v in parameters.items():
            if not same(getattr(ds[n], k), v):
                raise RuntimeError("NON CONFORME : "+n+"."+k+" ; lu "+str(getattr(ds[n],k))+" ; attendu "+str(v))
    print("Parametres explicites des composants : OK")
    active = {(n,str(s.Name)) for n,dev in ds.items() for s in dev.Scopes if s.Enabled}
    print("Scopes effectifs :", sorted(active))
    check(active == scopes, "Scopes")
    for k,v in SOLVER.items():
        check(same(getattr(d.TransientAnalysis,k),v), "Solveur."+k)
    if hasattr(d.TransientAnalysis,"NumberOfPointsToSimulate"):
        check(float(d.TransientAnalysis.NumberOfPointsToSimulate) <= 0, "Aucune limite prioritaire de points")

def verify_11a(d, specs):
    verify(d, specs, NETS_11A, UNUSED_11A, SCOPES_11A, "11A - source")

def verify_12a(d, specs):
    verify(d, specs, NETS, UNUSED_PINS, SCOPES, "12A - destination")

def common_components_unchanged(d11, d12):
    a, b = index(d11.Circuit.Devices), index(d12.Circuit.Devices)
    for n in sorted(set(a) & set(b)):
        if str(a[n].GetType().FullName) != str(b[n].GetType().FullName):
            raise RuntimeError("Type modifie : "+n)
        # These defaults affect timing, modulation, solver behavior or probe gain.
        # Compare also where not listed explicitly in specifications.
        for key in ("SamplingTime", "Disabled", "Gain", "Frequency", "Amplitude", "Offset",
                    "DutyCycle", "PhaseShift", "RisingEdgeDelay", "FallingEdgeDelay",
                    "Ron", "Vf", "Iinit", "Value", "Kp", "Ki", "Kd", "Kf", "Kb",
                    "IntegrationMethod", "SaturationMethod"):
            if hasattr(a[n],key) and hasattr(b[n],key):
                v,w = getattr(a[n],key),getattr(b[n],key)
                try:
                    if math.isnan(float(v)) and math.isnan(float(w)):
                        continue
                except (TypeError, ValueError, OverflowError):
                    pass
                if not same(w,v):
                    raise RuntimeError("Parametre commun modifie : "+n+"."+key)
    print("Types et parametres des composants communs : OK")

def build(ref, specs):
    d = Design()
    d.Name = DEST
    b = CircuitBuilder(d.Circuit)
    # Mode classique pour privilegier les connexions directes sans labels.
    if hasattr(b, "RandomSeed"):
        b.RandomSeed = 12
    devices = {}
    for n, model, parameters in specs:
        print("Ajout :", n, "/", model)
        obj = b.AddDevice(model)
        if obj is None:
            raise RuntimeError("Modele introuvable : "+model)
        obj.Name = n
        for k,v in parameters.items():
            setattr(obj,k,v)
        devices[n] = obj
    def resolve(key):
        n, p = key.split(".", 1)
        obj = devices[n]
        found = [q for q in obj.Pins if str(q.Name) == p]
        if len(found) != 1:
            raise RuntimeError("Pin manquante : "+key+" ; presentes : "+str([str(q.Name) for q in obj.Pins]))
        return found[0]
    for net in NETS:
        ps = [resolve(k) for k in net]
        try:
            b.AddConnection(ps)
        except TypeError:
            from System import Array
            b.AddConnection(Array[type(ps[0])](ps))
    print("Construction du schema autonome 12A...")
    b.Build()
    for k,v in SOLVER.items():
        setattr(d.TransientAnalysis,k,v)
    if hasattr(d.TransientAnalysis,"NumberOfPointsToSimulate") and float(d.TransientAnalysis.NumberOfPointsToSimulate) > 0:
        d.TransientAnalysis.NumberOfPointsToSimulate = 0
    set_scopes(d.Circuit)
    return d

def main():
    print("=== 12A - SUPERCONDENSATEURS - ESSAI AUTONOME ===")
    print("Cellules :", NS, "S", NP, "P | C cellule :", C_CELL, "F | ESR cellule :", ESR_CELL, "ohm")
    print("C equivalent :", C_EQ, "F | ESR :", ESR_EQ, "ohm | V initiale :", USC, "V")
    print("E initiale :", 0.5*C_EQ*USC**2, "J")
    print("E utilisable 150-300 V :", 0.5*C_EQ*(VMAX**2-VMIN**2), "J")
    print("Delta V ideale en 40 ms a 2 A :", 2*0.040/C_EQ, "V")
    print("Chute ESR a 2 A :", 2*ESR_EQ, "V")
    print("Duree : 0.120 s ; pas : 500 ns ; 240000 intervalles")
    print("Modele de simulation uniquement. Pas de protection materielle modelisee.")
    check(PATH.is_file(), "Projet present")
    before = sha(PATH)
    repo = ProjectRepository(str(PATH))
    designs = index(repo.GetDesigns())
    names = set(designs)
    check(SOURCE in designs, "Reference 10D3D4 presente")
    check(REF_11A in designs, "Reference 11A presente")
    flat = designs[SOURCE]
    ref = designs[REF_11A]
    fp = source_fingerprint(flat)
    check(fp == (
        111,276,422,
        "e4b2988429eae6b28c540d676f3077cbab8894d25b49bd88a533fc2a32d2adfe",
        "48823012af7e1f86e30645652da835f08109915abcde3c337b8665a8faf731b7"
        ), "Reference plate intacte")
    spec11 = specifications_11a(flat)
    verify_11a(ref,spec11)
    fp11 = source_fingerprint(ref)
    specs = specifications_12a(spec11)
    if DEST in designs:
        verify_12a(designs[DEST],specs)
        common_components_unchanged(ref,designs[DEST])
        check(sha(PATH)==before,"Projet intact")
        print("=== GENERATION 12A TERMINEE ===")
        print("Destination existante conforme : aucun ecrasement.")
        return
    d = build(ref,specs)
    print("--- Verification avant enregistrement ---")
    verify_12a(d,specs)
    common_components_unchanged(ref,d)
    verify_11a(ref,spec11)
    check(source_fingerprint(ref)==fp11,"Source 11A intacte en memoire")
    check(source_fingerprint(flat)==fp,"Reference plate intacte en memoire")
    check(sha(PATH)==before,"Projet toujours intact")
    folder=PATH.parent/"Sauvegardes"
    folder.mkdir(parents=True,exist_ok=True)
    backup=folder/(PATH.stem+"_avant_12A_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
    check(not backup.exists(),"Sauvegarde nouvelle")
    shutil.copy2(PATH,backup)
    check(sha(backup)==before,"Sauvegarde SHA256")
    print("Sauvegarde :",backup)
    check(sha(PATH)==before,"Projet non modifie depuis ouverture")
    repo.AddDesign(d,False)
    check(sha(PATH)==before,"Projet avant Save")
    repo.Save()
    print("--- Relecture du projet ---")
    after=index(ProjectRepository(str(PATH)).GetDesigns())
    check(set(after)==names|{DEST},"Tous les designs d'origine conserves")
    check(source_fingerprint(after[SOURCE])==fp,"Reference plate conservee")
    check(source_fingerprint(after[REF_11A])==fp11,"Reference 11A conservee")
    verify_11a(after[REF_11A],spec11)
    verify_12a(after[DEST],specs)
    common_components_unchanged(after[REF_11A],after[DEST])
    check(sha(backup)==before,"Sauvegarde intacte")
    print("=== GENERATION 12A TERMINEE ===")
    print("Designs :",len(names),"->",len(after))
    print("Aucune simulation lancee. Transmettre la console.")
    print("Scopes :",sorted(SCOPES))

try:
    main()
except Exception as exc:
    print("ERREUR 12A :",type(exc).__name__,exc)
    traceback.print_exc()
    print("Ne pas simuler. Conserver les sauvegardes. Transmettre la console.")
    raise
