# -*- coding: utf-8 -*-
"""14B : autorisation du DC/DC sur bus precharge. Aucune simulation lancee.
Projet original preserve tant que la copie de travail ne passe pas les controles.
"""
from aesim.simba import Design, ProjectRepository, CircuitBuilder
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
REF_13C = "13C - limite basse stockage decharge"
REF_14A = "14A - precharge isolation stockage PWM inactive"
DEST = "14B - DC DC demarrage PWM bus precharge"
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


# Banc passif : la source DC remplace le pont redresseur pour cet essai seulement.
# Pas de PWM, pas de moteur, pas de bypass, pas de branche frein.
# Les IGBT et leurs diodes sont conserves avec les memes polarites que 13A.
R_PRE = 68.0
R_ISO_ON = 0.1
R_ISO_LEAK = 1e7
T_ISO = 4.0
T_END = 4.05
STEP = 50e-6
CTRL_STEP = 1e-4
# Fermeture autorisee apres 4 s, bus > 550 V et bus > stockage + 50 V.
# Rampes bornées, seuil OnValue=0.9 OffValue=0.1.
ISO_EXPR = "min(1,min(max(0,(time-4)/0.001),min(max(0,(i1-550)/5),max(0,(i1-i2-50)/5))))"
NETS_14A = [
    ("V_RED.P","I_PRE.P"),
    ("I_PRE.N","R_PRECHARGE.P"),
    ("R_PRECHARGE.N","C_DC.P","VP_BUS.P","T_H.Collector","D_H.Cathode"),
    ("T_H.Emitter","D_H.Anode","T_B.Collector","D_B.Cathode","L_DCDC.P"),
    ("L_DCDC.N","R_SERIE.P"),
    ("R_SERIE.N","I_L.P"),
    ("I_L.N","K_ISO.P","R_ISO_FUITE.P","VP_ISO.P"),
    ("K_ISO.N","R_ISO_FUITE.N","VP_ISO.N","R_ESR.P","VP_SC.P"),
    ("R_ESR.N","C_SC.P"),
    ("V_RED.N","C_DC.N","T_B.Emitter","D_B.Anode","GND.G","VP_BUS.N","C_SC.N","VP_SC.N"),
    ("PWM_OFF.Out","T_H.Gate","T_B.Gate"),
    ("VP_BUS.Out","CMD_ISO.i1"),
    ("VP_SC.Out","CMD_ISO.i2"),
    ("CMD_ISO.Out","K_ISO.In"),
]
UNUSED_14A = {"I_PRE.Out","I_L.Out","VP_ISO.Out"}
SCOPES_14A = {
    ("C_DC","Voltage"),("C_SC","Voltage"),
    ("I_PRE","Current"),("I_L","Current"),
    ("VP_ISO","Voltage"),("CMD_ISO","Out"),
}
SOLVER_14A = dict(SOLVER_12A, EndTime=T_END,TimeStep=STEP)

def specifications_14a():
    return [
        ("V_RED","DC Voltage Source",{"Voltage":UBUS}),
        ("I_PRE","Current Probe",{"Gain":1.0}),
        ("R_PRECHARGE","Resistor",{"Value":R_PRE}),
        ("C_DC","Capacitor",{"Value":C_BUS,"Vinit":0.0}),
        ("VP_BUS","Differential Voltage Probe",{"Gain":1.0}),
        ("GND","Ground",{}),
        ("T_H","Ideal IGBT",{"Ron":0.0,"Vf":0.0}),
        ("T_B","Ideal IGBT",{"Ron":0.0,"Vf":0.0}),
        ("D_H","Ideal Diode",{"Vf":0.0}),
        ("D_B","Ideal Diode",{"Vf":0.0}),
        ("L_DCDC","Inductor",{"Value":L,"Iinit":0.0}),
        ("R_SERIE","Resistor",{"Value":R}),
        ("I_L","Current Probe",{"Gain":1.0}),
        ("K_ISO","Controlled Switch with Threshold",{"OnValue":0.9,"OffValue":0.1,"Ron":R_ISO_ON}),
        ("R_ISO_FUITE","Resistor",{"Value":R_ISO_LEAK}),
        ("VP_ISO","Differential Voltage Probe",{"Gain":1.0}),
        ("R_ESR","Resistor",{"Value":ESR_EQ}),
        ("C_SC","Capacitor",{"Value":C_EQ,"Vinit":USC}),
        ("VP_SC","Differential Voltage Probe",{"Gain":1.0}),
        ("PWM_OFF","Constant",{"Value":0.0}),
        # NumberOfInputs must precede Expression.
        ("CMD_ISO","User-Defined Expression",{"NumberOfInputs":2,"Expression":ISO_EXPR,"SamplingTime":CTRL_STEP}),
    ]

def pair(a,b):
    return " <-> ".join(sorted((a,b)))

def expected_links(nets):
    return {pair(a,b) for net in nets for a,b in combinations(net,2)}

def repair_missing(c, nets):
    # CircuitBuilder may omit some routes. Never accept extra links.
    expected = expected_links(nets)
    actual = links(c)
    print("Liens manquants apres construction :", sorted(expected-actual))
    print("Liens inattendus :", sorted(actual-expected))
    check(actual <= expected,"Aucun court-circuit de noeuds distincts")
    while actual != expected:
        # Join two connected components of a single intended node.
        before = actual
        candidates = sorted(expected-before)
        a,b = candidates[0].split(" <-> ")
        ps = pins(c)
        print("Reconnexion ciblee :",a,b)
        c.AddConnection(ps[a],ps[b])
        actual = links(c)
        check(before < actual and actual <= expected,
              "Progres strict du graphe, aucun lien inattendu")
    check(actual==expected,"Graphe exact du nouveau design")

def verify_14a(d,spec):
    verify(d,spec,NETS_14A,UNUSED_14A,SCOPES_14A,"14A",SOLVER_14A)


# 14B : bus deja charge, banc autonome de 13A, interrupteur de 14A.
# IGBT bloques jusqu'a l'autorisation issue d'un comparateur binaire.
T_END_14B=0.105
STEP_14B=500e-9
ISO_14B="min(1,min(max(0,(time-0.005)/0.001),min(max(0,(i1-550)/5),max(0,(i1-i2-50)/5))))"
START_14B="min(i1,min(1,max(0,(time-0.010)/0.001)))"
# Perturbation negative seule : verifie une demande de courant en decharge.
PERT_14B="-i1*(min(1,max(0,(time-0.020)/0.005))-min(1,max(0,(time-0.085)/0.005)))"
REF_14B="i3*("+REF_AUTO+")"
ERROR_14B="i3*(i1-i2)"
NETS_14B=[]
for net in NETS_13A:
    if net==("I_L.N","R_ESR.P","VP_SC.P"):
        NETS_14B.extend([
            ("I_L.N","K_ISO.P","R_ISO_FUITE.P","VP_ISO.P"),
            ("K_ISO.N","R_ISO_FUITE.N","VP_ISO.N","R_ESR.P","VP_SC.P"),
        ])
    elif net[0]=="VP_BUS.Out":
        NETS_14B.append(net+("CMD_ISO.i1",))
    elif net[0]=="VP_SC.Out":
        NETS_14B.append(net+("CMD_ISO.i2",))
    elif net==("COMP_PWM.Out","NOT_PWM.In","DT_H.In"):
        NETS_14B.append(("COMP_PWM.Out","NOT_PWM.In","ENABLE_H.In1"))
    elif net==("NOT_PWM.Out","DT_B.In"):
        NETS_14B.append(("NOT_PWM.Out","ENABLE_B.In1"))
    else:
        NETS_14B.append(net)
NETS_14B += [
    ("CMD_ISO.Out","K_ISO.In","CMD_START.i1"),
    ("CMD_START.Out","ENABLE_DCDC.In1"),
    ("SEUIL_ENABLE.Out","ENABLE_DCDC.In2"),
    ("ENABLE_DCDC.Out","ENABLE_H.In2","ENABLE_B.In2","I_REF.i3","ERREUR_I.i3"),
    ("ENABLE_H.Out","DT_H.In"),
    ("ENABLE_B.Out","DT_B.In"),
]
UNUSED_14B=UNUSED_13A|{"VP_ISO.Out"}
# 6 signaux a resolution electrique/PWM et 3 a 100 us (ou selon scope logique).
SCOPES_14B={
    ("C_DC","Voltage"),("I_L","Current"),("I_TEST_BUS","Current"),
    ("VP_ISO","Voltage"),("DT_H","Out"),("DT_B","Out"),
    ("I_REF","Out"),("CMD_ISO","Out"),("ENABLE_DCDC","Out"),
}
SOLVER_14B=dict(SOLVER_13A,EndTime=T_END_14B,TimeStep=STEP_14B)

def specifications_14b(flat):
    spec13=specifications_13a(specifications_12a(specifications_11a(flat)))
    overrides={
        "I_PERT":{"Expression":PERT_14B},
        "I_REF":{"NumberOfInputs":3,"Expression":REF_14B},
        "ERREUR_I":{"NumberOfInputs":3,"Expression":ERROR_14B},
        "COMP_PWM":{"SamplingTime":0.0},
        "NOT_PWM":{"SamplingTime":0.0},
    }
    # NumberOfInputs before Expression (dict order inherited).
    return [(n,model,dict(params,**overrides.get(n,{})))
            for n,model,params in spec13]+[
        ("K_ISO","Controlled Switch with Threshold",{"OnValue":.9,"OffValue":.1,"Ron":R_ISO_ON}),
        ("R_ISO_FUITE","Resistor",{"Value":R_ISO_LEAK}),
        ("VP_ISO","Differential Voltage Probe",{"Gain":1.0}),
        ("CMD_ISO","User-Defined Expression",{"NumberOfInputs":2,"Expression":ISO_14B,"SamplingTime":1/F}),
        ("CMD_START","User-Defined Expression",{"NumberOfInputs":1,"Expression":START_14B,"SamplingTime":1/F}),
        ("SEUIL_ENABLE","Constant",{"Value":.99}),
        ("ENABLE_DCDC","Comparator",{"SamplingTime":1/F}),
        ("ENABLE_H","AND",{"SamplingTime":0.0}),
        ("ENABLE_B","AND",{"SamplingTime":0.0}),
    ]

def verify_14b(d,spec):
    verify(d,spec,NETS_14B,UNUSED_14B,SCOPES_14B,"14B",SOLVER_14B)

def build_14b(spec):
    d=Design()
    d.Name=DEST
    b=CircuitBuilder(d.Circuit)
    if hasattr(b,"RandomSeed"):
        b.RandomSeed=14
    devices={}
    for name,model,params in spec:
        print("Ajout :",name,"/",model)
        dev=b.AddDevice(model)
        check(dev is not None,"Modele disponible "+model)
        dev.Name=name
        devices[name]=dev
        # Apply arity before expressions regardless of dictionary order.
        if "NumberOfInputs" in params:
            dev.NumberOfInputs=params["NumberOfInputs"]
        for k,v in params.items():
            if k!="NumberOfInputs":
                setattr(dev,k,v)
    ps={n+"."+str(p.Name):p for n,dev in devices.items() for p in dev.Pins}
    expected={p for n in NETS_14B for p in n}|UNUSED_14B
    print("Pins manquantes :",sorted(expected-set(ps)))
    print("Pins inattendues :",sorted(set(ps)-expected))
    check(set(ps)==expected,"Inventaire exact des broches avant construction")
    for net in NETS_14B:
        arr=[ps[k] for k in net]
        try:
            b.AddConnection(arr)
        except TypeError:
            from System import Array
            b.AddConnection(Array[type(arr[0])](arr))
    b.Build()
    repair_missing(d.Circuit,NETS_14B)
    for k,v in SOLVER_14B.items():
        setattr(d.TransientAnalysis,k,v)
    if hasattr(d.TransientAnalysis,"NumberOfPointsToSimulate") and float(d.TransientAnalysis.NumberOfPointsToSimulate)>0:
        d.TransientAnalysis.NumberOfPointsToSimulate=0
    for n,dev in index(d.Circuit.Devices).items():
        for scope in dev.Scopes:
            scope.Enabled=(n,str(scope.Name)) in SCOPES_14B
    verify_14b(d,spec)
    return d

def check_refs(ds):
    keys=(SOURCE,REF_11A,REF_12A,REF_13A,REF_13B,REF_13C,REF_14A)
    check(set(keys)<=set(ds),"References 10D3D4 a 14A presentes")
    flat=ds[SOURCE]
    fp=source_fingerprint(flat)
    check(fp==(111,276,422,
        "e4b2988429eae6b28c540d676f3077cbab8894d25b49bd88a533fc2a32d2adfe",
        "48823012af7e1f86e30645652da835f08109915abcde3c337b8665a8faf731b7"),"Reference plate intacte")
    s11=specifications_11a(flat)
    s12=specifications_12a(s11)
    s13=specifications_13a(s12)
    verify_11a(ds[REF_11A],s11)
    verify_12a(ds[REF_12A],s12)
    verify_13a(ds[REF_13A],s13)
    verify_13b(ds[REF_13B],specifications_13b(s13))
    verify_13c(ds[REF_13C],specifications_13c(s13))
    verify_14a(ds[REF_14A],specifications_14a())
    return {n:source_fingerprint(ds[n]) for n in keys}

def generate(staging):
    print("=== 14B - DEMARRAGE DC/DC APRES PRECHARGE ===")
    print("Bus initial 565 V ; stockage 250 V ; bus isole precharge.")
    print("K_ISO fermeture cible vers 6 ms ; PWM et PI autorises vers 11 ms.")
    print("Prelevement -0.8 A : rampe 20-25 ms ; palier 25-85 ; retour 85-90 ms.")
    print("Duree",T_END_14B,"s ; pas",STEP_14B,"s ;",round(T_END_14B/STEP_14B),"intervalles")
    print("Rapport cyclique ideal",D0,"; ondulation ideale",USC*(1-D0)/(L*F),"A crete a crete")
    print("Essai autonome ; precharge reelle, reseau et moteur non modelises.")
    before=sha(PATH)
    shutil.copy2(PATH,staging)
    check(sha(staging)==before,"Copie de travail SHA256")
    repo=ProjectRepository(str(staging))
    ds=index(repo.GetDesigns())
    names=set(ds)
    fps=check_refs(ds)
    spec=specifications_14b(ds[SOURCE])
    if DEST in ds:
        verify_14b(ds[DEST],spec)
        check(sha(PATH)==before,"Projet intact")
        print("Destination existante conforme : aucun ecrasement.")
        print("=== GENERATION 14B TERMINEE ===")
        return
    d=build_14b(spec)
    fp_new=source_fingerprint(d)
    check(sha(PATH)==before,"Original inchange")
    folder=PATH.parent/"Sauvegardes"
    folder.mkdir(parents=True,exist_ok=True)
    backup=folder/(PATH.stem+"_avant_14B_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
    check(not backup.exists(),"Sauvegarde nouvelle")
    shutil.copy2(PATH,backup)
    check(sha(backup)==before,"Sauvegarde SHA256")
    print("Sauvegarde :",backup)
    repo.AddDesign(d,False)
    repo.Save()
    print("--- Relecture copie de travail ---")
    after=index(ProjectRepository(str(staging)).GetDesigns())
    check(set(after)==names|{DEST},"Tous les designs d'origine conserves")
    check(check_refs(after)==fps,"Empreintes des references conservees")
    verify_14b(after[DEST],spec)
    check(source_fingerprint(after[DEST])==fp_new,"Graphe 14B conserve apres relecture")
    check(sha(backup)==before,"Sauvegarde intacte")
    check(sha(PATH)==before,"Original inchange avant publication")
    final_hash=sha(staging)
    os.replace(staging,PATH)
    check(sha(PATH)==final_hash,"Projet publie identique a la copie verifiee")
    print("=== GENERATION 14B TERMINEE ===")
    print("Aucune simulation lancee. Scopes :",sorted(SCOPES_14B))

def main():
    check(PATH.is_file(),"Projet present")
    fd,filename=tempfile.mkstemp(prefix="Ascenseur_14B_travail_",suffix=PATH.suffix,dir=PATH.parent)
    os.close(fd)
    staging=Path(filename)
    try:
        generate(staging)
    finally:
        if staging.exists():staging.unlink()

try:
    main()
except Exception as exc:
    print("ERREUR 14B :",type(exc).__name__,exc)
    traceback.print_exc()
    print("Ne pas simuler. Conserver les sauvegardes. Transmettre la console.")
    raise
