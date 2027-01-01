# -*- coding: utf-8 -*-
"""13C V3 : copie directe de 13B et limitation de decharge (75 ms).
Aucune simulation lancee. Correction ciblee des deux liens perdus.
Validation de la copie sur disque avant remplacement du projet.
Telecharger et executer via l'editeur Python SIMBA, projet sauvegarde.
"""
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
from itertools import combinations
import hashlib
import math
import shutil
import traceback
import os
import tempfile

PATH = Path.home() / "Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"
SOURCE = "10D3D4 - PMSM validation cycle complet position"
REF_11A = "11A - DC DC bidirectionnel essai autonome"
REF_12A = "12A - supercondensateurs essai autonome"
REF_13A = "13A - gestion energie bus autonome"
REF_13B = "13B - freinage secours stockage limite haute"
DEST = "13C - limite basse stockage decharge"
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
NETS_12A = [
    ("I_L.N", "R_ESR.P", "VP_SC.P")
    if net == ("I_L.N", "V_SC_TEST.P")
    else tuple("C_SC.N" if p == "V_SC_TEST.N" else p for p in net)
    + (("VP_SC.N",) if "V_SC_TEST.N" in net else ())
    for net in NETS_11A
] + [("R_ESR.N", "C_SC.P")]
UNUSED_12A = {"I_BUS.Out", "VP_SC.Out"}
SCOPES_12A = {
    ("I_REF", "Out"), ("I_L", "Current"), ("I_BUS", "Current"),
    ("D_CMD", "Out"), ("C_SC", "Voltage"), ("VP_SC", "Voltage"),
}
SOLVER_12A = {
    "EndTime": 0.120, "TimeStep": 500e-9, "FixedTimeStep": True,
    "StopAtSteadyState": False, "CompressScopes": False,
    "BaseFrequencyParameterEnabled": False,
    "NumberOfBasePeriodsSavedParameterEnabled": False,
}

# 13A : bus isole precharge, perturbation de courant et regulation externe.
C_BUS = 0.0047
V_CHARGE, V_DECHARGE = 570.0, 560.0
V_FREIN_ON, V_FREIN_OFF = 580.0, 575.0
I_MAX, I_PERT = 2.5, 0.8
K_BUS = C_BUS * 2 * math.pi * 20 / D0
PERT_EXPR = (
    "i1*(min(1,max(0,(time-0.01)/0.005))"
    "-min(1,max(0,(time-0.11)/0.005))"
    "-min(1,max(0,(time-0.125)/0.005))"
    "+min(1,max(0,(time-0.27)/0.005)))"
)
REF_AUTO = (
    "max(0,min(2.5,"+format(K_BUS,".17g")+"*(i1-570)))"
    "*max(0,min(1,(300-i2)/5))"
    "-max(0,min(2.5,"+format(K_BUS,".17g")+"*(560-i1)))"
    "*max(0,min(1,(i2-150)/5))"
)
CMD_AUTO = "max(0.1,min(0.9,i1+i2/max(1,i3)))"

NETS_13A = [
    ("C_DC.P", "I_BUS.P", "VP_BUS.P", "I_TEST_BUS.N", "R_FREIN.P"),
    ("I_BUS.N", "T_H.Collector", "D_H.Cathode"),
    ("T_H.Emitter", "D_H.Anode", "T_B.Collector", "D_B.Cathode", "L_DCDC.P"),
    ("L_DCDC.N", "R_SERIE.P"),
    ("R_SERIE.N", "I_L.P"),
    ("I_L.N", "R_ESR.P", "VP_SC.P"),
    ("R_ESR.N", "C_SC.P"),
    ("C_DC.N", "C_SC.N", "T_B.Emitter", "D_B.Anode", "GND.G", "VP_SC.N",
     "VP_BUS.N", "I_MOTEUR_TEST.N", "T_FREIN.Emitter", "R_FUITE.N"),
    ("I_MOTEUR_TEST.P", "I_TEST_BUS.P"),
    ("I_AMPL.Out", "I_PERT.i1"),
    ("I_PERT.Out", "I_MOTEUR_TEST.In"),
    ("VP_BUS.Out", "I_REF.i1", "D_CMD.i3", "COMP_FREIN_ON.In1", "COMP_FREIN_OFF.In2"),
    ("VP_SC.Out", "I_REF.i2", "D_CMD.i2"),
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
    ("R_FREIN.N", "R_FUITE.P", "T_FREIN.Collector"),
    ("SEUIL_ON.Out", "COMP_FREIN_ON.In2"),
    ("SEUIL_OFF.Out", "COMP_FREIN_OFF.In1"),
    ("COMP_FREIN_ON.Out", "RS_FREIN.S"),
    ("COMP_FREIN_OFF.Out", "RS_FREIN.R"),
    ("RS_FREIN.Q", "T_FREIN.Gate"),
]
UNUSED_13A = {"I_BUS.Out", "I_TEST_BUS.Out", "RS_FREIN.notQ"}
SCOPES_13A = {
    ("C_DC","Voltage"), ("I_TEST_BUS","Current"), ("I_BUS","Current"),
    ("I_REF","Out"), ("I_L","Current"), ("C_SC","Voltage"),
    ("R_FREIN","Current"),
}
SOLVER_13A = dict(SOLVER_12A, EndTime=0.300)

# Nouveau scenario uniquement : memes composants, memes connexions et meme commande.
# Bus initial sous le seuil d'arret du frein ; stockage a la limite haute interne.
UBUS_13B, USC_13B = 574.5, 300.0
PERT_EXPR_13B = (
    "i1*(min(1,max(0,(time-0.005)/0.005))"
    "-min(1,max(0,(time-0.125)/0.005)))"
)
# Q est un signal logique a 100 us, pas un scope electrique supplementaire.
SCOPES_13B = SCOPES_13A | {("RS_FREIN","Q")}
SOLVER_13B = dict(SOLVER_13A, EndTime=0.150)

# 13C : courant preleve sur le bus isole precharge, stockage au seuil bas.
UBUS_13C, USC_13C = 561.0, 150.0
PERT_EXPR_13C = (
    "-i1*(min(1,max(0,(time-0.005)/0.005))"
    "-min(1,max(0,(time-0.050)/0.005)))"
)
SCOPES_13C = set(SCOPES_13B)
SOLVER_13C = dict(SOLVER_13B, EndTime=0.075)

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

def specifications_13a(spec12):
    return [x for x in spec12 if x[0] not in {"V_BUS","I_ESSAI","I_REF","D_CMD"}] + [
        ("C_DC", "Capacitor", {"Value": C_BUS, "Vinit": UBUS}),
        ("VP_BUS", "Differential Voltage Probe", {"Gain": 1.0}),
        ("I_MOTEUR_TEST", "Controlled Current Source", {}),
        ("I_TEST_BUS", "Current Probe", {"Gain": 1.0}),
        ("I_AMPL", "Constant", {"Value": I_PERT}),
        ("I_PERT", "User-Defined Expression", {"NumberOfInputs": 1, "Expression": PERT_EXPR, "SamplingTime": 1/F}),
        ("I_REF", "User-Defined Expression", {"NumberOfInputs": 2, "Expression": REF_AUTO, "SamplingTime": 1/F}),
        ("D_CMD", "User-Defined Expression", {"NumberOfInputs": 3, "Expression": CMD_AUTO, "SamplingTime": 1/F}),
        ("R_FREIN", "Resistor", {"Value": 25.0}),
        ("R_FUITE", "Resistor", {"Value": 1e7}),
        ("T_FREIN", "Ideal IGBT", {"Ron": 0.1, "Vf": 0.0}),
        ("SEUIL_ON", "Constant", {"Value": V_FREIN_ON}),
        ("SEUIL_OFF", "Constant", {"Value": V_FREIN_OFF}),
        ("COMP_FREIN_ON", "Comparator", {"SamplingTime": 1/F}),
        ("COMP_FREIN_OFF", "Comparator", {"SamplingTime": 1/F}),
        ("RS_FREIN", "Set-Reset Flip-Flop", {"SamplingTime": 1/F}),
    ]

def specifications_13b(spec13):
    replacements = {
        "C_DC": {"Vinit": UBUS_13B},
        "C_SC": {"Vinit": USC_13B},
        "I_PERT": {"Expression": PERT_EXPR_13B},
    }
    return [(n, model, dict(params, **replacements.get(n, {})))
            for n, model, params in spec13]

def specifications_13c(spec13):
    replacements = {
        "C_DC": {"Vinit": UBUS_13C},
        "C_SC": {"Vinit": USC_13C},
        "I_PERT": {"Expression": PERT_EXPR_13C},
    }
    return [(n, model, dict(params, **replacements.get(n, {})))
            for n, model, params in spec13]

def verify(d, specs, nets, unused, scopes, label, solver=SOLVER_12A):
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
    for k,v in solver.items():
        check(same(getattr(d.TransientAnalysis,k),v), "Solveur."+k)
    if hasattr(d.TransientAnalysis,"NumberOfPointsToSimulate"):
        check(float(d.TransientAnalysis.NumberOfPointsToSimulate) <= 0, "Aucune limite prioritaire de points")

def verify_11a(d, specs):
    verify(d, specs, NETS_11A, UNUSED_11A, SCOPES_11A, "11A - source")

def verify_12a(d, specs):
    verify(d, specs, NETS_12A, UNUSED_12A, SCOPES_12A, "12A - destination")

def verify_13a(d, specs):
    verify(d, specs, NETS_13A, UNUSED_13A, SCOPES_13A, "13A - destination", SOLVER_13A)

def verify_13b(d, specs):
    verify(d, specs, NETS_13A, UNUSED_13A, SCOPES_13B, "13B - destination", SOLVER_13B)

def verify_13c(d, specs):
    verify(d, specs, NETS_13A, UNUSED_13A, SCOPES_13C, "13C - destination", SOLVER_13C)

def common_components_unchanged(d11, d12, exclusions=()):
    a, b = index(d11.Circuit.Devices), index(d12.Circuit.Devices)
    for n in sorted((set(a) & set(b)) - set(exclusions)):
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

# Les deux liaisons effectivement perdues, selon la console de V2.
REPAIRABLE = (
    ("I_L.Out", "ERREUR_I.i2"),
    ("RS_FREIN.Q", "T_FREIN.Gate"),
)

def pair(a, b):
    return " <-> ".join(sorted((a, b)))

def repair_copy_links(c, source_links):
    actual = links(c)
    missing = source_links - actual
    extra = actual - source_links
    allowed = {pair(a, b) for a, b in REPAIRABLE}
    print("Liens manquants de la copie :", sorted(missing))
    print("Liens nouveaux de la copie :", sorted(extra))
    check(not extra and missing <= allowed,
          "Seules les deux pertes observees sont autorisees")
    for a, b in REPAIRABLE:
        k = pair(a, b)
        if k not in missing:
            continue
        ps = pins(c)
        before = links(c)
        check(not any(a in l.split(" <-> ") or b in l.split(" <-> ")
                      for l in before), "Extremites logiquement isolees : "+k)
        print("Reconnexion directe :", a, "->", b)
        c.AddConnection(ps[a], ps[b])
        after = links(c)
        check(after == before | {k}, "Une seule liaison restauree : "+k)
    check(links(c) == source_links, "Graphe de la copie restaure exactement")

def build_from_13b(ref13b, spec13b, specs):
    # Copie native, correction ciblee si necessaire. Pas de CircuitBuilder.
    print("Copie native de 13B, sans reconstruction du cablage...")
    d = Design(ref13b)
    d.Name = DEST
    repair_copy_links(d.Circuit, links(ref13b.Circuit))
    verify_13b(d,spec13b)
    check(source_fingerprint(d)==source_fingerprint(ref13b),
          "Copie 13B strictement equivalente avant modification")
    common_components_unchanged(ref13b,d)
    ds = index(d.Circuit.Devices)
    ds["C_DC"].Vinit = UBUS_13C
    ds["C_SC"].Vinit = USC_13C
    ds["I_PERT"].Expression = PERT_EXPR_13C
    d.TransientAnalysis.EndTime = SOLVER_13C["EndTime"]
    verify_13c(d,specs)
    print("Deux tensions initiales, profil de courant et duree uniquement modifies.")
    return d

def generate(staging):
    print("=== 13C V3 - LIMITATION DE DECHARGE / LIMITE BASSE DU STOCKAGE ===")
    print("Bus isole precharge :", UBUS_13C, "V ; C :", C_BUS, "F")
    print("Stockage initial :", USC_13C, "V ; C :", C_EQ, "F ; ESR :", ESR_EQ, "ohm")
    print("Consigne de decharge reduite entre 155 et 150 V aux bornes du stockage.")
    print("A 150 V internes, l'ondulation ESR peut encore autoriser un faible courant.")
    print("Sans autre alimentation, la tension du bus doit diminuer lors du prelevement.")
    print("Le test ne desactive pas la PWM et ne simule pas une isolation physique.")
    print("Regulation du bus, PI et frein de 13A conserves.")
    print("Prelevement : rampe 5-10 ms, palier -0.8 A jusqu'a 50 ms, rampe 50-55 ms.")
    print("Charge ideale retiree :", -0.8*0.045, "C")
    print("Variation ideale de tension du bus sans aide :", -0.8*0.045/C_BUS, "V")
    print("Duree : 0.075 s ; pas : 500 ns ; 150000 intervalles")
    print("Banc de simulation uniquement. Pas de reseau, demarrage ou protection materielle modelisee.")
    check(PATH.is_file(), "Projet present")
    before = sha(PATH)
    shutil.copy2(PATH, staging)
    check(sha(staging) == before, "Copie de travail SHA256")
    repo = ProjectRepository(str(staging))
    designs = index(repo.GetDesigns())
    names = set(designs)
    check({SOURCE,REF_11A,REF_12A,REF_13A,REF_13B} <= names,
          "References 10D3D4, 11A, 12A, 13A et 13B presentes")
    flat, ref11, ref12, ref13, ref13b = (designs[n] for n in (SOURCE,REF_11A,REF_12A,REF_13A,REF_13B))
    fp = source_fingerprint(flat)
    check(fp == (
        111,276,422,
        "e4b2988429eae6b28c540d676f3077cbab8894d25b49bd88a533fc2a32d2adfe",
        "48823012af7e1f86e30645652da835f08109915abcde3c337b8665a8faf731b7"
        ), "Reference plate intacte")
    spec11 = specifications_11a(flat)
    spec12 = specifications_12a(spec11)
    spec13 = specifications_13a(spec12)
    verify_11a(ref11,spec11)
    verify_12a(ref12,spec12)
    verify_13a(ref13,spec13)
    fp11, fp12, fp13 = map(source_fingerprint,(ref11,ref12,ref13))
    spec13b = specifications_13b(spec13)
    verify_13b(ref13b,spec13b)
    fp13b = source_fingerprint(ref13b)
    specs = specifications_13c(spec13)
    if DEST in designs:
        verify_13c(designs[DEST],specs)
        common_components_unchanged(ref13,designs[DEST])
        check(source_fingerprint(designs[DEST])==fp13,"Topologie 13A / 13C identique")
        check(sha(PATH)==before,"Projet intact")
        print("Destination existante conforme : aucun ecrasement.")
        print("=== GENERATION 13C TERMINEE ===")
        return
    d = build_from_13b(ref13b,spec13b,specs)
    print("--- Verification avant enregistrement ---")
    verify_13c(d,specs)
    common_components_unchanged(ref13,d)
    common_components_unchanged(ref13b,d)
    check(source_fingerprint(d)==fp13,"Topologie 13A / 13C identique")
    verify_11a(ref11,spec11)
    verify_12a(ref12,spec12)
    verify_13a(ref13,spec13)
    check(source_fingerprint(ref11)==fp11,"Source 11A intacte en memoire")
    check(source_fingerprint(ref12)==fp12,"Source 12A intacte en memoire")
    check(source_fingerprint(ref13)==fp13,"Source 13A intacte en memoire")
    verify_13b(ref13b,spec13b)
    check(source_fingerprint(ref13b)==fp13b,"Source 13B intacte en memoire")
    check(source_fingerprint(flat)==fp,"Reference plate intacte en memoire")
    check(sha(PATH)==before,"Projet toujours intact")
    folder=PATH.parent/"Sauvegardes"
    folder.mkdir(parents=True,exist_ok=True)
    backup=folder/(PATH.stem+"_avant_13C_V3_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
    check(not backup.exists(),"Sauvegarde nouvelle")
    shutil.copy2(PATH,backup)
    check(sha(backup)==before,"Sauvegarde SHA256")
    print("Sauvegarde :",backup)
    check(sha(PATH)==before,"Projet non modifie depuis ouverture")
    repo.AddDesign(d,False)
    check(sha(PATH)==before,"Projet avant Save en copie de travail")
    repo.Save()
    print("--- Relecture de la copie de travail ---")
    after=index(ProjectRepository(str(staging)).GetDesigns())
    check(set(after)==names|{DEST},"Tous les designs d'origine conserves")
    check(source_fingerprint(after[SOURCE])==fp,"Reference plate conservee")
    check(source_fingerprint(after[REF_11A])==fp11,"Reference 11A conservee")
    check(source_fingerprint(after[REF_12A])==fp12,"Reference 12A conservee")
    check(source_fingerprint(after[REF_13A])==fp13,"Reference 13A conservee")
    check(source_fingerprint(after[REF_13B])==fp13b,"Reference 13B conservee")
    verify_13b(after[REF_13B],spec13b)
    verify_11a(after[REF_11A],spec11)
    verify_12a(after[REF_12A],spec12)
    verify_13a(after[REF_13A],spec13)
    verify_13c(after[DEST],specs)
    common_components_unchanged(after[REF_13A],after[DEST])
    common_components_unchanged(after[REF_13B],after[DEST])
    check(source_fingerprint(after[DEST])==fp13,"Topologie 13A / 13C identique apres relecture")
    check(sha(backup)==before,"Sauvegarde intacte")
    check(sha(PATH)==before,"Original inchange avant publication")
    validated_sha = sha(staging)
    os.replace(staging, PATH)
    check(sha(PATH)==validated_sha,"Projet publie identique a la copie verifiee")
    print("=== GENERATION 13C TERMINEE ===")
    print("Designs :",len(names),"->",len(after))
    print("Aucune simulation lancee. Transmettre la console.")
    print("Scopes :",sorted(SCOPES_13C))

def main():
    check(PATH.is_file(), "Projet present")
    # Meme dossier que le projet : pas de changement des chemins relatifs.
    fd, filename = tempfile.mkstemp(prefix="Ascenseur_13C_V3_travail_",
                                    suffix=PATH.suffix, dir=PATH.parent)
    os.close(fd)
    staging = Path(filename)
    try:
        generate(staging)
    finally:
        if staging.exists():
            staging.unlink()

try:
    main()
except Exception as exc:
    print("ERREUR 13C V3 :",type(exc).__name__,exc)
    traceback.print_exc()
    print("Ne pas simuler. Conserver les sauvegardes. Transmettre la console.")
    raise
