# -*- coding: utf-8 -*-
"""15A : instrumentation energetique, essai court 4.35 s.
Aucune simulation lancee. Ajout de sondes en parallele et de blocs de mesure.
Aucun fil d'origine coupe, aucun changement de commande ou de puissance.
"""
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
from itertools import combinations
import hashlib, math, os, shutil, tempfile, traceback

PATH=Path.home()/"Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"

SOURCE="10D3D4 - PMSM validation cycle complet position"

REF="14B - DC DC demarrage PWM bus precharge"

DEST="14C - PMSM stockage integre demarrage 4.35s"

SPECS = [('DCDC_T_H', 'Ideal IGBT', {'Ron': 0.0, 'Vf': 0.0}),
 ('DCDC_T_B', 'Ideal IGBT', {'Ron': 0.0, 'Vf': 0.0}),
 ('DCDC_D_H', 'Ideal Diode', {'Vf': 0.0}),
 ('DCDC_D_B', 'Ideal Diode', {'Vf': 0.0}),
 ('DCDC_L_DCDC', 'Inductor', {'Value': 0.01, 'Iinit': 0.0}),
 ('DCDC_R_SERIE', 'Resistor', {'Value': 0.2}),
 ('DCDC_I_L', 'Current Probe', {'Gain': 1.0}),
 ('DCDC_I_BUS', 'Current Probe', {'Gain': 1.0}),
 ('DCDC_ERREUR_I',
  'User-Defined Expression',
  {'NumberOfInputs': 3, 'Expression': 'i3*(i1-i2)', 'SamplingTime': 0.0001}),
 ('DCDC_PI_I',
  'Discrete PID',
  {'Kp': 0.02188738161833482,
   'Ki': 6.9873305494437945,
   'Kd': 0.0,
   'Kf': 0.0,
   'Kb': 0.0,
   'Iinit': 0.0,
   'Umin': -0.34247787610619473,
   'Umax': 0.4575221238938053,
   'SamplingTime': 0.0001,
   'IntegrationMethod': 'COPY_NATIVE',
   'SaturationMethod': 'COPY_NATIVE'}),
 ('DCDC_MOD_PWM',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': '2*i1-1', 'SamplingTime': 0.0001}),
 ('DCDC_PORTEUSE',
  'Triangular Wave',
  {'Frequency': 10000.0, 'Amplitude': 2.0, 'Offset': -1.0, 'DutyCycle': 0.5, 'PhaseShift': 0.0}),
 ('DCDC_COMP_PWM', 'Comparator', {'SamplingTime': 0.0}),
 ('DCDC_NOT_PWM', 'Not', {'SamplingTime': 0.0}),
 ('DCDC_DT_H', 'Dead time', {'RisingEdgeDelay': 2e-06, 'FallingEdgeDelay': 0.0}),
 ('DCDC_DT_B', 'Dead time', {'RisingEdgeDelay': 2e-06, 'FallingEdgeDelay': 0.0}),
 ('DCDC_R_ESR', 'Resistor', {'Value': 0.18}),
 ('DCDC_C_SC', 'Capacitor', {'Value': 6.666666666666667, 'Vinit': 250.0}),
 ('DCDC_VP_SC', 'Differential Voltage Probe', {'Gain': 1.0}),
 ('DCDC_I_REF',
  'User-Defined Expression',
  {'NumberOfInputs': 3,
   'Expression': 'i3*(max(0,min(2.5,1.3347998866572313*(i1-570)))*max(0,min(1,(300-i2)/5))-max(0,min(2.5,1.3347998866572313*(560-i1)))*max(0,min(1,(i2-150)/5)))',
   'SamplingTime': 0.0001}),
 ('DCDC_D_CMD',
  'User-Defined Expression',
  {'NumberOfInputs': 3, 'Expression': 'max(0.1,min(0.9,i1+i2/max(1,i3)))', 'SamplingTime': 0.0001}),
 ('DCDC_K_ISO', 'Controlled Switch with Threshold', {'OnValue': 0.9, 'OffValue': 0.1, 'Ron': 0.1}),
 ('DCDC_R_ISO_FUITE', 'Resistor', {'Value': 10000000.0}),
 ('DCDC_VP_ISO', 'Differential Voltage Probe', {'Gain': 1.0}),
 ('DCDC_CMD_ISO',
  'User-Defined Expression',
  {'NumberOfInputs': 2,
   'Expression': 'min(1,min(max(0,(time-4.005)/0.001),min(max(0,(i1-550)/5),max(0,(i1-i2-50)/5))))',
   'SamplingTime': 0.0001}),
 ('DCDC_ENABLE_H', 'AND', {'SamplingTime': 0.0}),
 ('DCDC_ENABLE_B', 'AND', {'SamplingTime': 0.0}),
 ('DCDC_SEUIL_READY', 'Constant', {'Value': 0.99}),
 ('DCDC_READY', 'Comparator', {'SamplingTime': 0.0001}),
 ('DCDC_RESET_ISO', 'Step', {'InitialValue': 1.0, 'FinalValue': 0.0, 'StepTime': 4.005, 'SamplingTime': 0.0001}),
 ('DCDC_RS_ISO', 'Set-Reset Flip-Flop', {'SamplingTime': 0.0001}),
 ('DCDC_ENABLE_DCDC', 'Dead time', {'RisingEdgeDelay': 0.005, 'FallingEdgeDelay': 0.0, 'SamplingTime': 0.0})]

NETS = [('C_DC.P', 'DCDC_I_BUS.P'),
 ('DCDC_I_BUS.N', 'DCDC_T_H.Collector', 'DCDC_D_H.Cathode'),
 ('DCDC_T_H.Emitter', 'DCDC_D_H.Anode', 'DCDC_T_B.Collector', 'DCDC_D_B.Cathode', 'DCDC_L_DCDC.P'),
 ('DCDC_L_DCDC.N', 'DCDC_R_SERIE.P'),
 ('DCDC_R_SERIE.N', 'DCDC_I_L.P'),
 ('DCDC_I_L.N', 'DCDC_K_ISO.P', 'DCDC_R_ISO_FUITE.P', 'DCDC_VP_ISO.P'),
 ('DCDC_K_ISO.N', 'DCDC_R_ISO_FUITE.N', 'DCDC_VP_ISO.N', 'DCDC_R_ESR.P', 'DCDC_VP_SC.P'),
 ('DCDC_R_ESR.N', 'DCDC_C_SC.P'),
 ('C_DC.N', 'DCDC_C_SC.N', 'DCDC_T_B.Emitter', 'DCDC_D_B.Anode', 'DCDC_VP_SC.N'),
 ('VP_DC.Out', 'DCDC_I_REF.i1', 'DCDC_D_CMD.i3', 'DCDC_CMD_ISO.i1'),
 ('DCDC_VP_SC.Out', 'DCDC_I_REF.i2', 'DCDC_D_CMD.i2', 'DCDC_CMD_ISO.i2'),
 ('DCDC_I_REF.Out', 'DCDC_ERREUR_I.i1'),
 ('DCDC_I_L.Out', 'DCDC_ERREUR_I.i2'),
 ('DCDC_ERREUR_I.Out', 'DCDC_PI_I.In'),
 ('DCDC_PI_I.Out', 'DCDC_D_CMD.i1'),
 ('DCDC_D_CMD.Out', 'DCDC_MOD_PWM.i1'),
 ('DCDC_MOD_PWM.Out', 'DCDC_COMP_PWM.In1'),
 ('DCDC_PORTEUSE.Out', 'DCDC_COMP_PWM.In2'),
 ('DCDC_COMP_PWM.Out', 'DCDC_NOT_PWM.In', 'DCDC_ENABLE_H.In1'),
 ('DCDC_NOT_PWM.Out', 'DCDC_ENABLE_B.In1'),
 ('DCDC_DT_H.Out', 'DCDC_T_H.Gate'),
 ('DCDC_DT_B.Out', 'DCDC_T_B.Gate'),
 ('DCDC_ENABLE_DCDC.Out', 'DCDC_ENABLE_H.In2', 'DCDC_ENABLE_B.In2', 'DCDC_I_REF.i3', 'DCDC_ERREUR_I.i3'),
 ('DCDC_ENABLE_H.Out', 'DCDC_DT_H.In'),
 ('DCDC_ENABLE_B.Out', 'DCDC_DT_B.In'),
 ('DCDC_CMD_ISO.Out', 'DCDC_READY.In1'),
 ('DCDC_SEUIL_READY.Out', 'DCDC_READY.In2'),
 ('DCDC_READY.Out', 'DCDC_RS_ISO.S'),
 ('DCDC_RESET_ISO.Out', 'DCDC_RS_ISO.R'),
 ('DCDC_RS_ISO.Q', 'DCDC_K_ISO.In', 'DCDC_ENABLE_DCDC.In')]

UNUSED = {'DCDC_VP_ISO.Out', 'DCDC_RS_ISO.notQ', 'DCDC_I_BUS.Out'}

TOTALS = (143, 357, 573)

SCOPES={
    ("C_DC","Voltage"),("R_PRECHARGE","Current"),("K1_BYPASS","Current"),
    ("DCDC_I_L","Current"),("DCDC_C_SC","Voltage"),
    ("DCDC_VP_ISO","Voltage"),("DCDC_ENABLE_DCDC","Out"),
    ("DCDC_I_REF","Out"),("N_DIAG_ECH","Out"),
}

OLD_FP=(111,276,422,
    "e4b2988429eae6b28c540d676f3077cbab8894d25b49bd88a533fc2a32d2adfe",
    "48823012af7e1f86e30645652da835f08109915abcde3c337b8665a8faf731b7")

SOLVER={"EndTime":4.35,"TimeStep":500e-9,"FixedTimeStep":True,
        "StopAtSteadyState":False,"CompressScopes":True,
        "BaseFrequencyParameterEnabled":False,
        "NumberOfBasePeriodsSavedParameterEnabled":False}

SOURCE_SOLVEUR = {
    "EndTime": 10.5, "TimeStep": 500e-9,
    "FixedTimeStep": True, "StopAtSteadyState": False,
    "CompressScopes": False,
    "BaseFrequencyParameterEnabled": True,
    "BaseFrequency": 10000.0,
    "NumberOfBasePeriodsSavedParameterEnabled": True,
    "NumberOfBasePeriodsSaved": 200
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

def valeur(v):
    if v is None or isinstance(v, (str, bool, int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError, OverflowError):
        return str(v)

def booleen_natif(v):
    # SIMBA may expose BoolParameter as a wrapper, string, or numeric 0/1.
    # Never use bool("False") or accept arbitrary nonzero values.
    if isinstance(v,bool):
        return v
    if isinstance(v,(int,float)):
        if v==0:return False
        if v==1:return True
    if hasattr(v,"Value"):
        raw=getattr(v,"Value")
        if raw is not v and not callable(raw):
            try:return booleen_natif(raw)
            except (TypeError,ValueError):pass
    t=str(v).strip().lower()
    if t in ("false","0","0.0"):return False
    if t in ("true","1","1.0"):return True
    try:
        f=float(v)
        if f==0:return False
        if f==1:return True
    except (TypeError,ValueError,OverflowError):pass
    raise ValueError("Booleen SIMBA non reconnu : "+repr(v)+" / "+str(type(v)))

def verifier_parametre15(dev,k,v):
    raw=getattr(dev,k)
    if k=="WrappedMode":
        print("WrappedMode lu :",repr(raw),"type :",str(type(raw)),
              "attendu :",v)
        return booleen_natif(raw)==v
    return egaux(valeur(raw),v)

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
            for k in PARAMETRES if hasattr(d, k) and not callable(getattr(d, k))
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

PARAMETRES += ("ClosingTime","OpeningTime","InitialState","SwitchingTime",
               "CloseTime","OpenTime","Orientation","Rotation")

def check(ok,label):
    if not ok: raise RuntimeError("NON CONFORME : "+label)
    print(label+" : OK")

def digest(items):
    return hashlib.sha256("\n".join(sorted(items)).encode("utf-8")).hexdigest()

def pins(c):
    return {n+"."+str(p.Name):p for n,d in indexer(c.Devices).items() for p in d.Pins}

def pair(a,b):
    return " <-> ".join(sorted((a,b)))

def net_graph(old,nets):
    # Union of actual original electrical/control nets and independent new nets.
    groups=[]
    for group in [p.split(" <-> ") for p in old]+list(nets):
        g=set(group)
        merge=[x for x in groups if x&g]
        for x in merge:
            g|=x
            groups.remove(x)
        groups.append(g)
    return {pair(a,b) for g in groups for a,b in combinations(g,2)}

def graph(s):
    return {pair(".".join(a),".".join(b)) for a,b in s["reseau"]}

def verify_source(d,s):
    current=(len(s["composants"]),len(s["pins"]),len(s["reseau"]),
             digest(s["composants"]),digest(graph(s)))
    print("Inventaire reference :",current[:3])
    check(current==OLD_FP,"Reference plate identique a 10D3D4B")
    old=indexer(d.Circuit.Devices)
    for n,k,v in [("C_DC","Value",.0047),("C_DC","Vinit",0.0),
                  ("R_PRECHARGE","Value",68.),("R_FREIN","Value",25.),
                  ("SEUIL_ON","Value",580.),("SEUIL_OFF","Value",575.),
                  ("ENABLE_PWM","StepTime",4.15),("VP_DC","Gain",1.)]:
        check(egaux(valeur(getattr(old[n],k)),v),n+"."+k)
    check(pair("C_DC.P","VP_DC.P") in graph(s) and
          pair("C_DC.N","VP_DC.N") in graph(s),"Polarite VP_DC")
    check(s["solveur"]["EndTime"]==22.2 and
          egaux(s["solveur"]["TimeStep"],500e-9) and
          bool(s["solveur"]["FixedTimeStep"]),"Solveur de reference")
    for k in ("NumberOfPointsToSimulate","DualStageElectroThermalAnalysis"):
        if k in s["solveur"]:
            check(not bool(s["solveur"][k]) or
                  (k=="NumberOfPointsToSimulate" and float(s["solveur"][k])<=0),
                  "Option solveur "+k)

def verify_reference(ref,specs):
    # Check every reused explicit parameter against the already validated 14B.
    ds=indexer(ref.Circuit.Devices)
    check(len(ds)==45 and len(pins(ref.Circuit))==110,"Inventaire 14B")
    skip={"DCDC_SEUIL_READY","DCDC_READY","DCDC_RESET_ISO","DCDC_RS_ISO","DCDC_ENABLE_DCDC"}
    for n,model,params in specs:
        if n in skip:continue
        old=ds[n[5:]]
        for k,v in params.items():
            if n=="DCDC_CMD_ISO" and k=="Expression":
                v=v.replace("time-4.005","time-0.005")
            if v=="COPY_NATIVE":continue
            check(egaux(valeur(getattr(old,k)),v),"14B "+n[5:]+"."+k)
    return ds["PI_I"]

def actual_specs(pi):
    return [(n,m,{k:(getattr(pi,k) if v=="COPY_NATIVE" else v) for k,v in p.items()})
            for n,m,p in SPECS]

def verify_destination(d,s0,specs,expected):
    s=snapshot(d)
    oldnames=set(s0["composants"])
    newnames={n for n,_,_ in specs}
    check(set(s["composants"])==oldnames|newnames,"Inventaire composants")
    oldpins={k:v for k,v in s["pins"].items() if k[0] in oldnames}
    check(egaux(oldpins,s0["pins"]),"Toutes pins moteur conservees")
    check(egaux({n:s["composants"][n] for n in oldnames},s0["composants"]),
          "Parametres, matrices et positions des composants d'origine")
    got=graph(s)
    if got!=expected:
        print("Liens manquants :",sorted(expected-got))
        print("Liens inattendus :",sorted(got-expected))
        raise RuntimeError("Graphe non equivalent")
    check((len(s["composants"]),len(s["pins"]),len(got))==TOTALS,
          "Inventaire final "+str(TOTALS))
    expected_new={p for net in NETS for p in net if p.startswith("DCDC_")}|UNUSED
    actual_new={".".join(p) for p in s["pins"] if p[0] in newnames}
    check(actual_new==expected_new,"Inventaire exact nouvelles broches")
    ds=indexer(d.Circuit.Devices)
    for n,_,params in specs:
        if hasattr(ds[n],"Disabled"):check(not bool(ds[n].Disabled),n+" actif")
        for k,v in params.items():
            check(egaux(valeur(getattr(ds[n],k)),valeur(v)),n+"."+k)
    check({k for k,v in s["scopes"].items() if v}==SCOPES,"Neuf scopes")
    sol=dict(s0["solveur"])
    sol.update(SOLVER)
    check(egaux(s["solveur"],sol),"Solveur destination")
    return s

def connected(c,a,b):
    return any(x.Equals(b) for x in c.GetPinsConnectedTo(a))

DEST15="15A - PMSM mesure energie essai 4.35s"
SPEC15=[('MES_V_L1', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_I_L1', 'Differential Voltage Probe', {'Gain': 10.0, 'SamplingTime': 0.0}),
 ('MES_V_L2', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_I_L2', 'Differential Voltage Probe', {'Gain': 10.0, 'SamplingTime': 0.0}),
 ('MES_V_L3', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_I_L3', 'Differential Voltage Probe', {'Gain': 10.0, 'SamplingTime': 0.0}),
 ('MES_V_PRE', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_V_FREIN', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_V_SC_INT', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0}),
 ('MES_P_RESEAU',
  'User-Defined Expression',
  {'NumberOfInputs': 6, 'Expression': 'i1*i4+i2*i5+i3*i6', 'SamplingTime': 0.0}),
 ('MES_INT_RESEAU',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_RESEAU',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_LIGNE',
  'User-Defined Expression',
  {'NumberOfInputs': 3, 'Expression': '0.1*(i1*i1+i2*i2+i3*i3)', 'SamplingTime': 0.0}),
 ('MES_INT_LIGNE',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_LIGNE',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_PRE',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1*i1/68', 'SamplingTime': 0.0}),
 ('MES_INT_PRE',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_PRE',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_FREIN',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1*i1/25', 'SamplingTime': 0.0}),
 ('MES_INT_FREIN',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_FREIN',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_FREIN_TOTAL',
  'User-Defined Expression',
  {'NumberOfInputs': 2, 'Expression': 'i1*i2/25', 'SamplingTime': 0.0}),
 ('MES_INT_FREIN_TOTAL',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_FREIN_TOTAL',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_DC_IN',
  'User-Defined Expression',
  {'NumberOfInputs': 2, 'Expression': 'max(0,i1*i2)', 'SamplingTime': 0.0}),
 ('MES_INT_DC_IN',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_DC_IN',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_DC_OUT',
  'User-Defined Expression',
  {'NumberOfInputs': 2, 'Expression': 'max(0,-i1*i2)', 'SamplingTime': 0.0}),
 ('MES_INT_DC_OUT',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_DC_OUT',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_DC_PERTE',
  'User-Defined Expression',
  {'NumberOfInputs': 2, 'Expression': '0.38*i1*i1+i1*i2', 'SamplingTime': 0.0}),
 ('MES_INT_DC_PERTE',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_DC_PERTE',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_P_MOTEUR',
  'User-Defined Expression',
  {'NumberOfInputs': 4, 'Expression': 'i1*i2+i3*i4', 'SamplingTime': 0.0}),
 ('MES_INT_MOTEUR',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_MOTEUR',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_UN_WATT', 'Constant', {'Value': 1.0}),
 ('MES_INT_TEST',
  'Integral',
  {'TimeConstant': 1.0,
   'InitialValue': 0.0,
   'Lower': -1000000000.0,
   'Upper': 1000000000.0,
   'WrappedMode': False,
   'SamplingTime': 0.0}),
 ('MES_E_TEST',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_U_DC',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_U_SC',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_W_L_RESEAU',
  'User-Defined Expression',
  {'NumberOfInputs': 3, 'Expression': '0.00005*(i1*i1+i2*i2+i3*i3)', 'SamplingTime': 0.001}),
 ('MES_W_L_DC',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': '0.005*i1*i1', 'SamplingTime': 0.001}),
 ('MES_N',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_X',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'i1', 'SamplingTime': 0.001}),
 ('MES_T',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'time+0*i1', 'SamplingTime': 0.001}),
 ('MES_V_ISO', 'Differential Voltage Probe', {'Gain': 1.0, 'SamplingTime': 0.0})]
NET15=[('V1_L1.P', 'MES_V_L1.P'),
 ('V1_L1.N', 'MES_V_L1.N'),
 ('R_RESEAU_1.N', 'MES_I_L1.P'),
 ('R_RESEAU_1.P', 'MES_I_L1.N'),
 ('V2_L2.P', 'MES_V_L2.P'),
 ('V2_L2.N', 'MES_V_L2.N'),
 ('R_RESEAU_2.N', 'MES_I_L2.P'),
 ('R_RESEAU_2.P', 'MES_I_L2.N'),
 ('V3_L3.P', 'MES_V_L3.P'),
 ('V3_L3.N', 'MES_V_L3.N'),
 ('R_RESEAU_3.N', 'MES_I_L3.P'),
 ('R_RESEAU_3.P', 'MES_I_L3.N'),
 ('R_PRECHARGE.P', 'MES_V_PRE.P'),
 ('R_PRECHARGE.N', 'MES_V_PRE.N'),
 ('R_FREIN.P', 'MES_V_FREIN.P'),
 ('R_FREIN.N', 'MES_V_FREIN.N'),
 ('DCDC_C_SC.P', 'MES_V_SC_INT.P'),
 ('DCDC_C_SC.N', 'MES_V_SC_INT.N'),
 ('MES_V_L1.Out', 'MES_P_RESEAU.i1'),
 ('MES_V_L2.Out', 'MES_P_RESEAU.i2'),
 ('MES_V_L3.Out', 'MES_P_RESEAU.i3'),
 ('MES_I_L1.Out', 'MES_P_RESEAU.i4'),
 ('MES_I_L2.Out', 'MES_P_RESEAU.i5'),
 ('MES_I_L3.Out', 'MES_P_RESEAU.i6'),
 ('MES_P_RESEAU.Out', 'MES_INT_RESEAU.In'),
 ('MES_INT_RESEAU.Out', 'MES_E_RESEAU.i1'),
 ('MES_I_L1.Out', 'MES_P_LIGNE.i1'),
 ('MES_I_L2.Out', 'MES_P_LIGNE.i2'),
 ('MES_I_L3.Out', 'MES_P_LIGNE.i3'),
 ('MES_P_LIGNE.Out', 'MES_INT_LIGNE.In'),
 ('MES_INT_LIGNE.Out', 'MES_E_LIGNE.i1'),
 ('MES_V_PRE.Out', 'MES_P_PRE.i1'),
 ('MES_P_PRE.Out', 'MES_INT_PRE.In'),
 ('MES_INT_PRE.Out', 'MES_E_PRE.i1'),
 ('MES_V_FREIN.Out', 'MES_P_FREIN.i1'),
 ('MES_P_FREIN.Out', 'MES_INT_FREIN.In'),
 ('MES_INT_FREIN.Out', 'MES_E_FREIN.i1'),
 ('VP_DC.Out', 'MES_P_FREIN_TOTAL.i1'),
 ('MES_V_FREIN.Out', 'MES_P_FREIN_TOTAL.i2'),
 ('MES_P_FREIN_TOTAL.Out', 'MES_INT_FREIN_TOTAL.In'),
 ('MES_INT_FREIN_TOTAL.Out', 'MES_E_FREIN_TOTAL.i1'),
 ('VP_DC.Out', 'MES_P_DC_IN.i1'),
 ('DCDC_I_BUS.Out', 'MES_P_DC_IN.i2'),
 ('MES_P_DC_IN.Out', 'MES_INT_DC_IN.In'),
 ('MES_INT_DC_IN.Out', 'MES_E_DC_IN.i1'),
 ('VP_DC.Out', 'MES_P_DC_OUT.i1'),
 ('DCDC_I_BUS.Out', 'MES_P_DC_OUT.i2'),
 ('MES_P_DC_OUT.Out', 'MES_INT_DC_OUT.In'),
 ('MES_INT_DC_OUT.Out', 'MES_E_DC_OUT.i1'),
 ('DCDC_I_L.Out', 'MES_P_DC_PERTE.i1'),
 ('DCDC_K_ISO.P', 'MES_V_ISO.P'),
 ('DCDC_K_ISO.N', 'MES_V_ISO.N'),
 ('MES_V_ISO.Out', 'MES_P_DC_PERTE.i2'),
 ('MES_P_DC_PERTE.Out', 'MES_INT_DC_PERTE.In'),
 ('MES_INT_DC_PERTE.Out', 'MES_E_DC_PERTE.i1'),
 ('U_UV.Out', 'MES_P_MOTEUR.i1'),
 ('I_U.Out', 'MES_P_MOTEUR.i2'),
 ('U_WV.Out', 'MES_P_MOTEUR.i3'),
 ('I_W.Out', 'MES_P_MOTEUR.i4'),
 ('MES_P_MOTEUR.Out', 'MES_INT_MOTEUR.In'),
 ('MES_INT_MOTEUR.Out', 'MES_E_MOTEUR.i1'),
 ('MES_UN_WATT.Out', 'MES_INT_TEST.In'),
 ('MES_INT_TEST.Out', 'MES_E_TEST.i1'),
 ('VP_DC.Out', 'MES_U_DC.i1'),
 ('MES_V_SC_INT.Out', 'MES_U_SC.i1'),
 ('MES_I_L1.Out', 'MES_W_L_RESEAU.i1'),
 ('MES_I_L2.Out', 'MES_W_L_RESEAU.i2'),
 ('MES_I_L3.Out', 'MES_W_L_RESEAU.i3'),
 ('DCDC_I_L.Out', 'MES_W_L_DC.i1'),
 ('VITESSE_RPM.Out', 'MES_N.i1'),
 ('X_CONT.Out', 'MES_X.i1'),
 ('VP_DC.Out', 'MES_T.i1')]
SCOPE15={('MES_E_DC_OUT', 'Out'), ('MES_N', 'Out'), ('MES_E_PRE', 'Out'), ('MES_U_SC', 'Out'), ('MES_W_L_DC', 'Out'), ('MES_E_FREIN', 'Out'), ('MES_E_MOTEUR', 'Out'), ('MES_U_DC', 'Out'), ('MES_E_DC_IN', 'Out'), ('MES_T', 'Out'), ('MES_E_RESEAU', 'Out'), ('MES_E_DC_PERTE', 'Out'), ('MES_W_L_RESEAU', 'Out'), ('MES_E_FREIN_TOTAL', 'Out'), ('MES_X', 'Out'), ('MES_E_LIGNE', 'Out'), ('MES_E_TEST', 'Out')}
TOTAL15=(190, 476, 782)

def verify_measurement_inputs(d,s):
    devices=indexer(d.Circuit.Devices)
    g=graph(s)
    for k in range(1,4):
        r="R_RESEAU_"+str(k)
        l="L_RESEAU_"+str(k)
        v="V"+str(k)+"_L"+str(k)
        check(egaux(valeur(devices[r].Value),.1),r+" = 0.1 ohm")
        check(egaux(valeur(devices[l].Value),.0001),l+" = 100 uH")
        check(pair(v+".P",r+".N") in g and pair(r+".P",l+".N") in g,
              "Sens courant reseau "+str(k))
    for n in ("VP_DC","DCDC_I_BUS","DCDC_I_L","DCDC_VP_ISO","U_UV","U_WV","I_U","I_W"):
        dev=devices[n]
        check(egaux(valeur(dev.Gain),1.),n+" gain unitaire")
        if hasattr(dev,"SamplingTime"):
            ts=float(dev.SamplingTime)
            check(math.isnan(ts) or ts==0.,n+" mesure non echantillonnee explicitement")
    check(pair("R_FREIN.P","C_DC.P") in g,"Branche frein mesure au bus")
    for n,q in [("U_UV.P","I_U.P"),("U_UV.N","I_V.P"),
                ("U_WV.P","I_W.P"),("U_WV.N","I_V.P"),
                ("I_U.N","PMSM_ASCENSEUR.A"),("I_W.N","PMSM_ASCENSEUR.C")]:
        check(pair(n,q) in g,"Convention deux wattmetres "+n)
    check(egaux(valeur(devices["DCDC_C_SC"].Value),20./3.) and
          egaux(valeur(devices["DCDC_C_SC"].Vinit),250.),"Stockage 20/3 F et 250 V")
    check(egaux(valeur(devices["DCDC_L_DCDC"].Value),.01),"Inductance DC/DC 10 mH")

def verify15(d,s0,expected):
    s=snapshot(d)
    oldnames=set(s0["composants"])
    newnames={n for n,_,_ in SPEC15}
    check(set(s["composants"])==oldnames|newnames,"Inventaire composants 15A")
    check(egaux({n:s["composants"][n] for n in oldnames},s0["composants"]),
          "Modeles, parametres et positions originaux inchanges")
    check(egaux({k:v for k,v in s["pins"].items() if k[0] in oldnames},s0["pins"]),
          "Broches originales conservees")
    got=graph(s)
    if got!=expected:
        print("Liens manquants :",sorted(expected-got))
        print("Liens inattendus :",sorted(got-expected))
        raise RuntimeError("Graphe 15A non equivalent")
    check((len(s["composants"]),len(s["pins"]),len(got))==TOTAL15,
          "Inventaire final "+str(TOTAL15))
    oldpins={".".join(p) for p in s0["pins"]}
    check({p for p in got if all(x in oldpins for x in p.split(" <-> "))}==graph(s0),
          "Toutes les connexions entre anciennes broches inchangees")
    newpins={".".join(p) for p in s["pins"] if p[0] in newnames}
    wanted={p for net in NET15 for p in net if p.startswith("MES_")}|{n+".Out" for n,_ in SCOPE15}
    check(newpins==wanted,"Inventaire exact nouvelles broches")
    ds=indexer(d.Circuit.Devices)
    for n,_,params in SPEC15:
        if hasattr(ds[n],"Disabled"):check(not bool(ds[n].Disabled),n+" actif")
        for k,v in params.items():
            check(verifier_parametre15(ds[n],k,v),n+"."+k)
    check({k for k,v in s["scopes"].items() if v}==SCOPE15,"17 scopes echantillonnes a 1 ms")
    check(egaux(s["solveur"],s0["solveur"]),"Solveur strictement identique a 14C")
    return s

def build15(d,s0,expected):
    c=d.Circuit
    old=indexer(c.Devices)
    # Reserve a zone above the previous devices. Do not move any existing item.
    ymin=min(int(x.Position.Y) for x in old.values())
    x0=int(old["C_DC"].Position.X)-80
    y0=ymin-330
    for i,(n,model,params) in enumerate(SPEC15):
        x=x0+(i%7)*65
        y=y0+(i//7)*42
        if n=="MES_V_ISO":
            # Keep the new probe near the loss calculator; avoid the long unused output route.
            x=x0+104
            y=y0+168
        print("Ajout :",n,model,x,y)
        dev=c.AddDevice(model,x,y)
        check(dev is not None,"Composant "+n)
        dev.Name=n
        if "NumberOfInputs" in params:
            dev.NumberOfInputs=params["NumberOfInputs"]
        for k,v in params.items():
            if k!="NumberOfInputs":setattr(dev,k,v)
            if k=="WrappedMode":
                raw=getattr(dev,k)
                if booleen_natif(raw)!=v and hasattr(raw,"Value"):
                    print("Correction BooleanParameter.Value",n)
                    raw.Value=v
                check(verifier_parametre15(dev,k,v),n+"."+k+" apres creation")
    ps=pins(c)
    newpins={p for p in ps if p.startswith("MES_")}
    wanted={p for net in NET15 for p in net if p.startswith("MES_")}|{n+".Out" for n,_ in SCOPE15}
    print("Pins manquantes :",sorted(wanted-newpins))
    print("Pins inattendues :",sorted(newpins-wanted))
    check(newpins==wanted,"Inventaire broches ajoutees avant cablage")
    for net in NET15:
        a=net[0]
        for b in net[1:]:
            ps=pins(c)
            if not connected(c,ps[a],ps[b]):
                print("Connexion :",a,b)
                c.AddConnection(ps[a],ps[b])
                ps=pins(c)
                if not connected(c,ps[a],ps[b]):
                    # Only retry with the reversed route, or a pin that is already
                    # electrically/logically equivalent AND intended in the graph.
                    print("Route directe refusee : tentative inverse",b,a)
                    c.AddConnection(ps[b],ps[a])
                    ps=pins(c)
                if not connected(c,ps[a],ps[b]):
                    for alt in sorted(ps):
                        if alt in (a,b) or pair(alt,b) not in expected:
                            continue
                        if not connected(c,ps[a],ps[alt]):
                            continue
                        # Do not attempt to drive an existing control net from
                        # an input; this fallback is only for electrical probes.
                        if not (b.endswith(".P") or b.endswith(".N")):
                            continue
                        print("Route alternative sur le meme noeud :",alt,b)
                        c.AddConnection(ps[alt],ps[b])
                        ps=pins(c)
                        if connected(c,ps[a],ps[b]):
                            break
                check(connected(c,ps[a],ps[b]),"Liaison "+a+" / "+b)
    scopes=objets_scopes(c)
    check(SCOPE15<=set(scopes),"Disponibilite des 17 scopes")
    for k,obj in scopes.items():obj.Enabled=k in SCOPE15
    return verify15(d,s0,expected)

def main15():
    print("=== 15A V3 - MESURE ENERGIE - ESSAI 4.35 s ===")
    print("Integration continue (TimeConstant=1), export seulement a 1 ms.")
    print("Duree et pas solveur identiques a 14C ; aucune simulation lancee.")
    print("Puissances positives : reseau vers bus, DC/DC entrant vers stockage, moteur absorbe.")
    check(PATH.is_file(),"Projet present")
    before=sha256(PATH)
    fd,tmp=tempfile.mkstemp(prefix="Ascenseur_15A_travail_",suffix=PATH.suffix,dir=PATH.parent)
    os.close(fd)
    staging=Path(tmp)
    try:
        shutil.copy2(PATH,staging)
        check(sha256(staging)==before,"Copie de travail SHA256")
        repo=ProjectRepository(str(staging))
        ds=indexer(repo.GetDesigns())
        names=set(ds)
        check({SOURCE,REF,DEST}<=names,"References 10D3D4, 14B, 14C presentes")
        old=snapshot(ds[SOURCE])
        verify_source(ds[SOURCE],old)
        ref=snapshot(ds[REF])
        pi=verify_reference(ds[REF],SPECS)
        spec14=actual_specs(pi)
        expected14=net_graph(graph(old),NETS)
        s0=verify_destination(ds[DEST],old,spec14,expected14)
        verify_measurement_inputs(ds[DEST],s0)
        expected15=net_graph(graph(s0),NET15)
        check(len(expected15)==TOTAL15[2],"Graphe theorique "+str(TOTAL15[2]))
        if DEST15 in ds:
            verify15(ds[DEST15],s0,expected15)
            check(sha256(PATH)==before,"Original intact")
            print("Destination deja conforme. Aucun ecrasement.")
            return
        d=Design(ds[DEST])
        d.Name=DEST15
        check(egaux(snapshot(d),s0),"Clone exact de 14C")
        snap=build15(d,s0,expected15)
        for n,s in ((SOURCE,old),(REF,ref),(DEST,s0)):
            check(egaux(snapshot(ds[n]),s),"Reference intacte "+n)
        folder=PATH.parent/"Sauvegardes"
        folder.mkdir(parents=True,exist_ok=True)
        backup=folder/(PATH.stem+"_avant_15A_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
        check(not backup.exists(),"Sauvegarde nouvelle")
        shutil.copy2(PATH,backup)
        check(sha256(backup)==before,"Sauvegarde SHA256")
        print("Sauvegarde :",backup)
        repo.AddDesign(d,False)
        repo.Save()
        after=indexer(ProjectRepository(str(staging)).GetDesigns())
        check(set(after)==names|{DEST15},"Tous designs conserves")
        for n,s in ((SOURCE,old),(REF,ref),(DEST,s0)):
            check(egaux(snapshot(after[n]),s),"Reference intacte apres relecture "+n)
        final=verify15(after[DEST15],s0,expected15)
        check(egaux(final,snap),"Destination identique apres relecture")
        check(sha256(PATH)==before and sha256(backup)==before,"Original et sauvegarde intacts")
        h=sha256(staging)
        os.replace(staging,PATH)
        check(sha256(PATH)==h,"Projet publie identique a copie verifiee")
        print("=== GENERATION 15A V3 TERMINEE ===")
        print(DEST15)
        print("Aucune simulation lancee. Recharger le projet sans ecraser le fichier.")
        print("Scopes :",sorted(SCOPE15))
    finally:
        if staging.exists():staging.unlink()

try:
    main15()
except Exception as exc:
    print("ERREUR 15A :",type(exc).__name__,exc)
    traceback.print_exc()
    print("Ne pas simuler. Conserver les sauvegardes. Transmettre la console.")
    raise
