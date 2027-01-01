# -*- coding: utf-8 -*-
"""15C : deux cycles complets, mesures reseau natives, aucun changement electrique.
Aucune simulation automatique. Fonctions de validation des versions anterieures incluses.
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

# Switch schedule and geometry if exposed by this SIMBA release.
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


DEST15A1 = "15A1 - PMSM diagnostic reproductibilite 14C 4.35s"
PREVIOUS15A = "15A - PMSM mesure energie essai 4.35s"
REMOVED = {("R_PRECHARGE", "Current"), ("K1_BYPASS", "Current")}
SCOPE15A1 = SCOPES - REMOVED

def expected_snapshot(s0):
    # Only the enabled flags of two already-existing scopes may change.
    check({k for k,v in s0["scopes"].items() if v} == SCOPES,
          "Neuf scopes source 14C exacts")
    check(REMOVED <= set(s0["scopes"]), "Deux scopes volumineux presents")
    result = dict(s0)
    result["scopes"] = {k: (False if k in REMOVED else v)
                        for k,v in s0["scopes"].items()}
    check({k for k,v in result["scopes"].items() if v} == SCOPE15A1
          and len(SCOPE15A1) == 7, "Sept scopes de diagnostic")
    return result

def verify15a1(d, s0, expected):
    s = snapshot(d)
    check((len(s["composants"]),len(s["pins"]),len(graph(s))) == TOTALS,
          "143 composants, 357 broches, 573 paires")
    for k in ("composants", "pins", "reseau", "expressions", "solveur"):
        check(egaux(s[k], s0[k]), k + " identiques a 14C")
    check(egaux(s["scopes"], expected["scopes"]),
          "Seules deux activations de scopes sont retirees")
    check(egaux(s, expected), "Copie conforme a 14C hors deux scopes")
    return s


DEST15A2 = "15A2 - PMSM mesure energie signaux existants 4.35s"
SPEC2 = [('MES_P_DC_IN',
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
 ('MES_T',
  'User-Defined Expression',
  {'NumberOfInputs': 1, 'Expression': 'time+0*i1', 'SamplingTime': 0.001})]
NET2 = [('VP_DC.Out', 'MES_P_DC_IN.i1'),
 ('DCDC_I_BUS.Out', 'MES_P_DC_IN.i2'),
 ('MES_P_DC_IN.Out', 'MES_INT_DC_IN.In'),
 ('MES_INT_DC_IN.Out', 'MES_E_DC_IN.i1'),
 ('VP_DC.Out', 'MES_P_DC_OUT.i1'),
 ('DCDC_I_BUS.Out', 'MES_P_DC_OUT.i2'),
 ('MES_P_DC_OUT.Out', 'MES_INT_DC_OUT.In'),
 ('MES_INT_DC_OUT.Out', 'MES_E_DC_OUT.i1'),
 ('DCDC_I_L.Out', 'MES_P_DC_PERTE.i1'),
 ('DCDC_VP_ISO.Out', 'MES_P_DC_PERTE.i2'),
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
 ('VP_DC.Out', 'MES_T.i1')]
SCOPE_NEW = {('MES_E_DC_OUT', 'Out'), ('MES_E_TEST', 'Out'), ('MES_T', 'Out'), ('MES_E_DC_PERTE', 'Out'), ('MES_E_DC_IN', 'Out'), ('MES_E_MOTEUR', 'Out')}
SCOPE2 = SCOPE15A1 | SCOPE_NEW
TOTAL2 = (159, 394, 616)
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


def verify2(d,s0,expected):
    s=snapshot(d)
    oldnames=set(s0["composants"])
    newnames={n for n,_,_ in SPEC2}
    check(set(s["composants"])==oldnames|newnames,"Inventaire composants 15A2")
    check(egaux({n:s["composants"][n] for n in oldnames},s0["composants"]),
          "Parametres, modeles et positions d'origine inchanges")
    check(egaux({n:v for n,v in s["pins"].items() if n[0] in oldnames},s0["pins"]),
          "Broches originales conservees")
    got=graph(s)
    if got!=expected:
        print("Liens manquants :",sorted(expected-got))
        print("Liens inattendus :",sorted(got-expected))
        raise RuntimeError("Graphe 15A2 non equivalent")
    check((len(s["composants"]),len(s["pins"]),len(got))==TOTAL2,
          "Inventaire final "+str(TOTAL2))
    oldpins={".".join(p) for p in s0["pins"]}
    check({p for p in got if all(x in oldpins for x in p.split(" <-> "))}==graph(s0),
          "Toutes les connexions originales inchangees")
    newpins={".".join(p) for p in s["pins"] if p[0] in newnames}
    wanted={p for net in NET2 for p in net if p.split(".")[0] in newnames}|{n+".Out" for n,_ in SCOPE_NEW}
    check(newpins==wanted,"Inventaire exact nouvelles broches")
    ds=indexer(d.Circuit.Devices)
    for n,_,params in SPEC2:
        if hasattr(ds[n],"Disabled"):check(not bool(ds[n].Disabled),n+" actif")
        for k,v in params.items():check(verifier_parametre15(ds[n],k,v),n+"."+k)
    check({k for k,v in s["scopes"].items() if v}==SCOPE2,"Treize scopes")
    check(egaux({k:v for k,v in s["scopes"].items() if k[0] in oldnames},s0["scopes"]),
          "Scopes existants inchanges")
    check(egaux(s["solveur"],s0["solveur"]),"Solveur strictement identique")
    return s

def connected(c,a,b):
    return any(x.Equals(b) for x in c.GetPinsConnectedTo(a))


DEST15A3 = "15A3 - PMSM controle puissance port DCDC 4.35s"
SCOPE3 = {
    ("C_DC","Voltage"),
    ("DCDC_I_BUS","Current"),
    ("DCDC_C_SC","Voltage"),
    ("DCDC_I_L","Current"),
    ("MES_E_DC_IN","Out"),
    ("MES_E_DC_OUT","Out"),
    ("MES_E_DC_PERTE","Out"),
    ("MES_T","Out"),
}

def expected3(s2):
    check({k for k,v in s2["scopes"].items() if v}==SCOPE2,"Treize scopes source 15A2")
    check(SCOPE3<=set(s2["scopes"]),"Huit scopes disponibles, dont courant port bus")
    result=dict(s2)
    result["scopes"]={k:k in SCOPE3 for k in s2["scopes"]}
    return result

def verify3(d,s2,target):
    s=snapshot(d)
    check((len(s["composants"]),len(s["pins"]),len(graph(s)))==TOTAL2,
          "159 composants, 394 broches et 616 paires")
    for k in ("composants","pins","reseau","expressions","solveur"):
        check(egaux(s[k],s2[k]),k+" identiques a 15A2")
    check(egaux(s["scopes"],target["scopes"]),"Huit scopes exacts")
    check(egaux(s,target),"Seules les activations de scopes sont modifiees")
    return s


DEST15A5 = "15A5 - PMSM pertes pont DCDC 4.35s"
SCOPE5 = {
    ("DCDC_D_H","Voltage"), ("DCDC_D_H","Current"),
    ("DCDC_D_B","Voltage"), ("DCDC_D_B","Current"),
    ("DCDC_I_BUS","Current"), ("DCDC_I_L","Current"),
    ("C_DC","Voltage"), ("DCDC_K_ISO","Voltage"),
}

def target5(s3):
    check({k for k,v in s3["scopes"].items() if v}==SCOPE3,
          "Huit scopes source 15A3 exacts")
    check(SCOPE5 <= set(s3["scopes"]), "Huit nouveaux scopes disponibles")
    result=dict(s3)
    result["scopes"]={k:k in SCOPE5 for k in s3["scopes"]}
    return result

def verify5(d,source,target):
    actual=snapshot(d)
    check((len(actual["composants"]),len(actual["pins"]),len(graph(actual)))==TOTAL2,
          "159 composants, 394 broches, 616 paires")
    for key in ("composants","pins","reseau","expressions","solveur"):
        check(egaux(actual[key],source[key]),key+" identiques a 15A3")
    check(egaux(actual,target), "Seuls les scopes ont change")
    return actual


DEST15B = "15B - PMSM cycle complet avec stockage 22.2s"
SCOPE_B = {
    ("C_DC","Voltage"),
    ("DCDC_C_SC","Voltage"),
    ("R_FREIN","Current"),
    ("N_DIAG_ECH","Out"),
    ("X_CONT_ECH","Out"),
    ("DCDC_I_REF","Out"),
    ("MES_E_DC_IN","Out"),
    ("MES_E_DC_OUT","Out"),
    ("MES_E_DC_PERTE","Out"),
    ("MES_E_MOTEUR","Out"),
    ("MES_T","Out"),
}
SAMPLE_B = {
    "N_DIAG_ECH": 0.0001, "X_CONT_ECH": 0.001,
    "DCDC_I_REF": 0.0001, "MES_E_DC_IN": 0.001,
    "MES_E_DC_OUT": 0.001, "MES_E_DC_PERTE": 0.001,
    "MES_E_MOTEUR": 0.001, "MES_T": 0.001,
}

def expected_b(s5):
    check({k for k,v in s5["scopes"].items() if v}==SCOPE5,
          "Huit scopes source 15A5 exacts")
    missing=SCOPE_B-set(s5["scopes"])
    if missing:
        raise RuntimeError("Scopes manquants : "+str(sorted(missing)))
    check(len(SCOPE_B)==11,"Onze scopes requis disponibles")
    check(egaux(s5["solveur"]["EndTime"],4.35),"Duree source 4.35 s")
    check(egaux(s5["solveur"]["TimeStep"],500e-9),"Pas de reference 500 ns")
    check(s5["solveur"]["FixedTimeStep"] and s5["solveur"]["CompressScopes"],
          "Pas fixe et compression actifs")
    result=dict(s5)
    result["scopes"]={k:k in SCOPE_B for k in s5["scopes"]}
    result["solveur"]=dict(s5["solveur"])
    result["solveur"]["EndTime"]=22.2
    return result

def verify_b(d,s5,target):
    actual=snapshot(d)
    check((len(actual["composants"]),len(actual["pins"]),len(graph(actual)))==TOTAL2,
          "159 composants, 394 broches, 616 paires")
    for k in ("composants","pins","reseau","expressions"):
        check(egaux(actual[k],s5[k]),k+" identiques a 15A5")
    check(egaux(actual["solveur"],target["solveur"]),"Seule EndTime passe a 22.2 s")
    check(egaux(actual["scopes"],target["scopes"]),"Onze scopes exacts")
    ds=indexer(d.Circuit.Devices)
    for n,v in SAMPLE_B.items():
        check(egaux(valeur(ds[n].SamplingTime),v),n+" SamplingTime conserve")
    check(egaux(actual,target),"Copie conforme : uniquement duree et scopes")
    return actual


DEST_C0 = "15C0 - PMSM mesure reseau sans stockage 22.2s"
DEST_C1 = "15C1 - PMSM mesure reseau avec stockage 22.2s"
SCOPE_RESEAU = {
    ("V1_L1","Voltage"), ("V2_L2","Voltage"), ("V3_L3","Voltage"),
    ("R_RESEAU_1","Current"), ("R_RESEAU_2","Current"), ("R_RESEAU_3","Current"),
}
SCOPE_COMMUN = SCOPE_RESEAU | {
    ("C_DC","Voltage"), ("R_FREIN","Current"),
    ("N_DIAG_ECH","Out"), ("X_CONT_ECH","Out"),
}
SCOPE_C0 = SCOPE_COMMUN
SCOPE_C1 = SCOPE_COMMUN | {("DCDC_C_SC","Voltage")}

def verify_grid(d,s):
    ds=indexer(d.Circuit.Devices)
    g=graph(s)
    for k in (1,2,3):
        v="V"+str(k)+"_L"+str(k)
        r="R_RESEAU_"+str(k)
        l="L_RESEAU_"+str(k)
        check(egaux(valeur(ds[v].Frequency),50.),v+" 50 Hz")
        check(egaux(valeur(ds[v].Amplitude),326.5986323710904),v+" amplitude")
        check(egaux(valeur(ds[r].Value),.1),r+" 0.1 ohm")
        check(pair(v+".P",r+".N") in g and pair(r+".P",l+".N") in g,
              "Courant fourni = oppose au courant natif de "+r)
        check(pair(v+".N","Ground1.G") in g,v+" neutre commun")
    for n,period in (("N_DIAG_ECH",.0001),("X_CONT_ECH",.001)):
        check(egaux(valeur(ds[n].SamplingTime),period),n+" echantillonnage conserve")

def target_c(s,scopes):
    missing=scopes-set(s["scopes"])
    if missing:
        raise RuntimeError("Scopes natifs indisponibles : "+str(sorted(missing)))
    sol=s["solveur"]
    check(egaux(sol["EndTime"],22.2) and egaux(sol["TimeStep"],500e-9)
          and sol["FixedTimeStep"] and sol["CompressScopes"],
          "22.2 s, 500 ns, pas fixe, compression")
    check(not sol["StopAtSteadyState"] and not sol["BaseFrequencyParameterEnabled"]
          and not sol["NumberOfBasePeriodsSavedParameterEnabled"],
          "Cycle complet sans fenetre ni arret anticipe")
    target=dict(s)
    target["scopes"]={k:k in scopes for k in s["scopes"]}
    return target

def verify_c(d,original,target,scopes,counts):
    actual=snapshot(d)
    check((len(actual["composants"]),len(actual["pins"]),len(graph(actual)))==counts,
          "Inventaire composants, broches, connexions "+str(counts))
    for k in ("composants","pins","reseau","expressions","solveur"):
        check(egaux(actual[k],original[k]),k+" inchange")
    check({k for k,v in actual["scopes"].items() if v}==scopes,
          str(len(scopes))+" scopes exacts")
    check(egaux(actual,target),"Seules les activations de scopes sont modifiees")
    verify_grid(d,actual)
    return actual

def main_c():
    print("=== 15C - COMPARAISON DE L'ENERGIE RESEAU ===")
    print("15C0 sans stockage / 15C1 avec stockage.")
    print("22.2 s chacun, pas 500 ns, compression conservee.")
    print("Six scopes reseau natifs ; aucun ajout de composant ni changement de commande.")
    print("Courant reseau fourni = -R_RESEAU_k.Current (convention P vers N).")
    check(PATH.is_file(),"Projet present")
    before=sha256(PATH)
    fd,tmp=tempfile.mkstemp(prefix="Ascenseur_15C_travail_",suffix=PATH.suffix,dir=PATH.parent)
    os.close(fd)
    staging=Path(tmp)
    try:
        shutil.copy2(PATH,staging)
        check(sha256(staging)==before,"Copie de travail SHA256")
        repo=ProjectRepository(str(staging))
        ds=indexer(repo.GetDesigns()); names=set(ds)
        required={SOURCE,REF,DEST,DEST15A1,DEST15A2,DEST15A3,DEST15A5,DEST15B}
        check(required<=names,"References presentes jusqu'a 15B")
        old=snapshot(ds[SOURCE]); verify_source(ds[SOURCE],old)
        ref=snapshot(ds[REF]); pi=verify_reference(ds[REF],SPECS)
        s14=verify_destination(ds[DEST],old,actual_specs(pi),net_graph(graph(old),NETS))
        s1=verify15a1(ds[DEST15A1],s14,expected_snapshot(s14))
        verify_measurement_inputs(ds[DEST15A1],s1)
        s2=verify2(ds[DEST15A2],s1,net_graph(graph(s1),NET2))
        s3=verify3(ds[DEST15A3],s2,expected3(s2))
        s5=verify5(ds[DEST15A5],s3,target5(s3))
        sb=verify_b(ds[DEST15B],s5,expected_b(s5))
        check(egaux(old["solveur"],sb["solveur"]),
              "Solveurs 10D3D4 et 15B strictement identiques")
        check(egaux(old["composants"],{n:sb["composants"][n] for n in old["composants"]}),
              "Tous parametres originaux communs identiques")
        verify_grid(ds[SOURCE],old); verify_grid(ds[DEST15B],sb)
        originals={SOURCE:old,REF:ref,DEST:s14,DEST15A1:s1,DEST15A2:s2,
                   DEST15A3:s3,DEST15A5:s5,DEST15B:sb}
        if PREVIOUS15A in ds: originals[PREVIOUS15A]=snapshot(ds[PREVIOUS15A])
        specs=[(SOURCE,DEST_C0,old,SCOPE_C0,(111,276,422)),
               (DEST15B,DEST_C1,sb,SCOPE_C1,TOTAL2)]
        targets={}
        pending={}
        for source,dest,s,scopes,counts in specs:
            print("---",dest,"---")
            target=target_c(s,scopes);targets[dest]=target
            if dest in ds:
                verify_c(ds[dest],s,target,scopes,counts)
                print("Deja conforme, conserve :",dest)
                continue
            d=Design(ds[source]); d.Name=dest
            check(egaux(snapshot(d),s),"Clone exact de "+source)
            for key,obj in objets_scopes(d.Circuit).items():
                obj.Enabled=key in scopes
            verify_c(d,s,target,scopes,counts)
            pending[dest]=d
        for n,s in originals.items():
            check(egaux(snapshot(ds[n]),s),"Reference intacte "+n)
        if not pending:
            check(sha256(PATH)==before,"Original intact")
            print("Deux destinations deja conformes. Aucun ecrasement.")
            return
        folder=PATH.parent/"Sauvegardes"
        folder.mkdir(parents=True,exist_ok=True)
        backup=folder/(PATH.stem+"_avant_15C_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
        check(not backup.exists(),"Sauvegarde nouvelle")
        shutil.copy2(PATH,backup);check(sha256(backup)==before,"Sauvegarde SHA256")
        print("Sauvegarde :",backup)
        for d in pending.values():repo.AddDesign(d,False)
        repo.Save()
        after=indexer(ProjectRepository(str(staging)).GetDesigns())
        check(set(after)==names|set(pending),"Tous les designs conserves")
        for n,s in originals.items():
            check(egaux(snapshot(after[n]),s),"Reference intacte apres relecture "+n)
        for source,dest,s,scopes,counts in specs:
            verify_c(after[dest],s,targets[dest],scopes,counts)
        check(sha256(PATH)==before and sha256(backup)==before,
              "Original et sauvegarde intacts")
        h=sha256(staging);os.replace(staging,PATH)
        check(sha256(PATH)==h,"Projet publie identique a la copie verifiee")
        print("=== GENERATION 15C TERMINEE ===")
        print(DEST_C0,sorted(SCOPE_C0))
        print(DEST_C1,sorted(SCOPE_C1))
        print("Aucune simulation lancee. Recharger le projet sans ecraser le fichier.")
        print("Executer les deux simulations separement. Exporter un CSV ZIP par design.")
    finally:
        if staging.exists():staging.unlink()

try:
    main_c()
except Exception as exc:
    print("ERREUR 15C :",type(exc).__name__,exc)
    traceback.print_exc()
    print("Ne pas simuler. Conserver les sauvegardes. Transmettre la console.")
    raise
