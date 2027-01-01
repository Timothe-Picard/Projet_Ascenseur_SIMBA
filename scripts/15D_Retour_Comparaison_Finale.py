# -*- coding: utf-8 -*-
"""15D - deux essais finaux de retour, sans/avec stockage.
Aucune simulation automatique. Copie de travail, controles et sauvegarde.
Les deux trajets sont des essais distincts avec nouvelle precharge.
"""
from aesim.simba import Design, ProjectRepository
from pathlib import Path
from datetime import datetime
from itertools import combinations
import hashlib, math, os, shutil, tempfile, traceback

PATH = Path.home() / "Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"
SRC = ["15C0 - PMSM mesure reseau sans stockage 22.2s",
       "15C1 - PMSM mesure reseau avec stockage 22.2s"]
DST = ["15D0 - PMSM retour sans stockage 22.2s",
       "15D1 - PMSM retour avec stockage 22.2s"]
COUNTS = [(111,276,422),(159,394,616)]
U_SC = 251.19685938534911
ACC = 2.6987646437047559
DEC = 1.9276890312176822
GRAV = 3.680042942292172
# Return inertia feedforward is -ACC during acceleration and +DEC
# during deceleration. The external gravitational torque does NOT reverse.
PI_MIN = -8 + GRAV + ACC
PI_MAX = 8 - DEC
IREF_OLD = "i3*(max(0,min(2.5,1.3347998866572313*(i1-570)))*max(0,min(1,(300-i2)/5))-max(0,min(2.5,1.3347998866572313*(560-i1)))*max(0,min(1,(i2-150)/5)))"
# Discharge only during the return. 567 V is above the nominal rectifier
# peak (565.685 V), unlike 560 V, and below the charge threshold (570 V).
# 250 V floor on MEASURED terminal voltage, not ideal capacitance voltage.
# Taper and 10 ms ramps; all hardware limits and original charge retained.
IREF_NEW = ("i3*(max(0,min(2.5,1.3347998866572313*(i1-570)))*"
            "max(0,min(1,(300-i2)/5))-"
            "max(0,min(2.5,1.3347998866572313*(567-i1)))*"
            "max(0,min(1,(i2-250)/0.5))*"
            "min(1,max(0,(time-4.2)/0.01))*"
            "min(1,max(0,(19.2-time)/0.01)))")
PARAMS = ("Value","Gain","Rs","Ke","NPP","J","B","InitialSpeed",
          "Vinit","Iinit","Ron","Roff","Vf","Voltage","Frequency","Amplitude",
          "Offset","DutyCycle","PhaseShift","SamplingTime","RisingEdgeDelay",
          "FallingEdgeDelay","NumberOfInputs","Expression","Disabled",
          "InitialValue","FinalValue","StepTime","Delay","Kp","Ki","Kd","Kf",
          "Kb","Umin","Umax","IntegrationMethod","SaturationMethod","Lower",
          "Upper","WrappedMode","TimeConstant","ClosingTime","OpeningTime",
          "InitialState","SwitchingTime","CloseTime","OpenTime","Orientation","Rotation")
SOLVER = ("EndTime","TimeStep","FixedTimeStep","StopAtSteadyState",
          "CompressScopes","BaseFrequencyParameterEnabled","BaseFrequency",
          "NumberOfBasePeriodsSavedParameterEnabled","NumberOfBasePeriodsSaved",
          "NumberOfPointsToSimulate","SaveInitialPoint","DualStageElectroThermalAnalysis")

def ck(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def val(v):
    if v is None or isinstance(v,(str,bool,int,float)):
        return v
    try: return float(v)
    except (ValueError,TypeError,OverflowError): return str(v)

def eq(a,b):
    if isinstance(a,dict) and isinstance(b,dict):
        return a.keys()==b.keys() and all(eq(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        return len(a)==len(b) and all(eq(x,y) for x,y in zip(a,b))
    if isinstance(a,bool) or isinstance(b,bool): return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return (math.isnan(a) and math.isnan(b)) or math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-12)
    return a==b

def boolean(v):
    if hasattr(v,"Value") and not callable(v.Value):
        return boolean(v.Value)
    t=str(v).lower()
    if t in ("false","0","0.0"): return False
    if t in ("true","1","1.0"): return True
    raise RuntimeError("Booleen inconnu "+repr(v))

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def index(items):
    result={}
    for d in items:
        n=str(d.Name)
        ck(n not in result,"Nom duplique "+n)
        result[n]=d
    return result

def pins(c):
    return {n+"."+str(p.Name):p for n,d in index(c.Devices).items() for p in d.Pins}

def scopes(c):
    return {(n,str(s.Name)):s for n,d in index(c.Devices).items() for s in d.Scopes}

def pair(a,b): return tuple(sorted((a,b)))

def snapshot(d):
    c=d.Circuit; ps=pins(c); devs=index(c.Devices)
    graph=set()
    for a,p in ps.items():
        linked=list(c.GetPinsConnectedTo(p))
        if linked:
            for b,q in ps.items():
                if a!=b and any(x.Equals(q) for x in linked): graph.add(pair(a,b))
    comp={}
    for n,x in devs.items():
        params={k:val(getattr(x,k)) for k in PARAMS if hasattr(x,k) and not callable(getattr(x,k))}
        for k in ("Ld","Lq","TimeValueMatrix"):
            if hasattr(x,k):
                m=getattr(x,k)
                params[k]=None if m is None else [[float(v) for v in row] for row in m]
        comp[n]=(str(x.GetType().FullName),(val(x.Position.X),val(x.Position.Y)),params)
    return dict(comp=comp,pins={n:str(p.GetType().FullName) for n,p in ps.items()},graph=graph,
                solver={k:val(getattr(d.TransientAnalysis,k)) for k in SOLVER if hasattr(d.TransientAnalysis,k)},
                scopes={k:bool(s.Enabled) for k,s in scopes(c).items()})

def union_graph(old,links):
    groups=[]
    for a,b in list(old)+links:
        g={a,b}
        for x in list(groups):
            if x&g: g|=x;groups.remove(x)
        groups.append(g)
    return {pair(a,b) for g in groups for a,b in combinations(g,2)}

def check_source(d,s,i):
    ck((len(s["comp"]),len(s["pins"]),len(s["graph"]))==COUNTS[i],"Inventaire 15C non conforme")
    sol=s["solver"]
    ck(eq(sol["EndTime"],22.2) and eq(sol["TimeStep"],500e-9)
       and boolean(sol["FixedTimeStep"]) and boolean(sol["CompressScopes"]),"Solveur 15C")
    ck(not boolean(sol["StopAtSteadyState"]) and not boolean(sol["BaseFrequencyParameterEnabled"])
       and not boolean(sol["NumberOfBasePeriodsSavedParameterEnabled"]),"Enregistrement cycle complet")
    for k in (1,2,3):
        v="V%d_L%d"%(k,k);r="R_RESEAU_%d"%k;l="L_RESEAU_%d"%k
        ck(eq(s["comp"][v][2]["Frequency"],50.) and eq(s["comp"][v][2]["Amplitude"],326.5986323710904),"Source 400 V")
        ck(eq(s["comp"][r][2]["Value"],.1),"Resistance reseau")
        ck(pair(v+".P",r+".N") in s["graph"] and pair(r+".P",l+".N") in s["graph"] and
           pair(v+".N","Ground1.G") in s["graph"],"Polarite reseau")
    ck(eq(s["comp"]["X_CONT"][2]["InitialValue"],0.),"Origine de position")
    for n in ("N_REF","X_REF"):
        ck(isinstance(s["comp"][n][2]["Expression"],str) and
           len(s["comp"][n][2]["Expression"])>0,"Profil "+n)
    ff=s["comp"]["IQ_COMP_GRAV"][2]["Expression"]
    ck("i1-i2/13.258252147247763+" in ff and
       "2.6987646437047559*" in ff and "-1.9276890312176822*" in ff,
       "Expression de compensation inertielle source non reconnue")
    pi=s["comp"]["PI_VITESSE"][2]
    ck(eq(pi["Umin"],-8+GRAV+DEC) and eq(pi["Umax"],8-ACC),
       "Limites PI source non reconnues")
    if i:
        ck(eq(s["comp"]["DCDC_C_SC"][2]["Vinit"],250.) and
           eq(s["comp"]["DCDC_C_SC"][2]["Value"],20/3),"Stockage initial 15C")
        ck(s["comp"]["DCDC_I_REF"][2]["Expression"]==IREF_OLD,"Regulation DCDC source exacte")
    print("Source conforme :",d.Name)

def spec_expr(n,count,e,ts=0.):
    return (n,"User-Defined Expression",dict(NumberOfInputs=count,Expression=e,SamplingTime=ts))

def plan(i):
    specs=[];links=[]
    for k in (1,2,3):
        v="V%d_L%d"%(k,k);r="R_RESEAU_%d"%k
        vu="FIN_U%d"%k;vr="FIN_UR%d"%k;w="FIN_P%d"%k
        for n in (vu,vr):
            specs.append((n,"Differential Voltage Probe",dict(Gain=1.)))
        specs.append(spec_expr(w,2,"-10*i1*i2"))
        links.extend([(v+".P",vu+".P"),(v+".N",vu+".N"),
                      (r+".P",vr+".P"),(r+".N",vr+".N"),
                      (vu+".Out",w+".i1"),(vr+".Out",w+".i2")])
    specs += [spec_expr("FIN_P_RESEAU",3,"i1+i2+i3"),
              ("FIN_INT_RESEAU","Integral",dict(TimeConstant=1.,InitialValue=0.,
                   Lower=-1e9,Upper=1e9,WrappedMode=False,SamplingTime=0.)),
              spec_expr("FIN_E_RESEAU",1,"i1",.001),
              spec_expr("FIN_T",1,"time+0*i1",.001),
              spec_expr("FIN_U_BUS",1,"i1",.001)]
    links += [("FIN_P%d.Out"%k,"FIN_P_RESEAU.i%d"%k) for k in (1,2,3)]
    links += [("FIN_P_RESEAU.Out","FIN_INT_RESEAU.In"),
              ("FIN_INT_RESEAU.Out","FIN_E_RESEAU.i1"),
              ("VP_DC.Out","FIN_T.i1"),("VP_DC.Out","FIN_U_BUS.i1")]
    wanted={("FIN_E_RESEAU","Out"),("FIN_T","Out"),("FIN_U_BUS","Out"),
            ("N_DIAG_ECH","Out"),("X_CONT_ECH","Out"),("IQ_COMP_GRAV","Out")}
    if i:
        wanted|={("DCDC_C_SC","Voltage"),("DCDC_I_REF","Out")}
    return specs,links,wanted

def changes(s,i):
    c={n:{"Expression":"-("+s["comp"][n][2]["Expression"]+")"} for n in ("N_REF","X_REF")}
    ff=s["comp"]["IQ_COMP_GRAV"][2]["Expression"]
    c["IQ_COMP_GRAV"]={"Expression":ff.replace("2.6987646437047559*","(-2.6987646437047559)*").replace("-1.9276890312176822*","+1.9276890312176822*")}
    c["PI_VITESSE"]={"Umin":PI_MIN,"Umax":PI_MAX}
    if i:
        c["DCDC_C_SC"]={"Vinit":U_SC}
        c["DCDC_I_REF"]={"Expression":IREF_NEW}
    return c

def verify(d,s,i):
    specs,links,wanted=plan(i); actual=snapshot(d)
    oldnames=set(s["comp"]);newnames={n for n,_,_ in specs}
    ck(set(actual["comp"])==oldnames|newnames,"Inventaire nouveau")
    expected={n:(t,p,dict(params)) for n,(t,p,params) in s["comp"].items()}
    for n,params in changes(s,i).items(): expected[n][2].update(params)
    ck(eq({n:actual["comp"][n] for n in oldnames},expected),"Parametres originaux hors modifications autorisees")
    ck(eq({n:p for n,p in actual["pins"].items() if n.split(".")[0] in oldnames},s["pins"]),"Broches d'origine")
    target=union_graph(s["graph"],links)
    if target!=actual["graph"]:
        print("Liens manquants :",sorted(target-actual["graph"]))
        print("Liens inattendus :",sorted(actual["graph"]-target))
        raise RuntimeError("Graphe non conforme")
    ck({p for p in actual["graph"] if all(x in s["pins"] for x in p)}==s["graph"],"Connexions d'origine intactes")
    ds=index(d.Circuit.Devices)
    for n,model,params in specs:
        p=actual["comp"][n][2]
        for k,v in params.items():
            ck(boolean(getattr(ds[n],k))==v if k=="WrappedMode" else eq(p[k],v),"Parametre "+n+"."+k)
        if hasattr(ds[n],"Disabled"): ck(not boolean(ds[n].Disabled),"Bloc actif "+n)
    ck(eq(actual["solver"],s["solver"]),"Solveur conserve")
    ck({k for k,v in actual["scopes"].items() if v}==wanted,"Scopes exacts")
    print("Verification OK :",d.Name)
    print("Scopes :",sorted(wanted))
    return actual

def build(d,s,i):
    c=d.Circuit;ds=index(c.Devices)
    for n,params in changes(s,i).items():
        for k,v in params.items():
            print("Modification :",n,k,v)
            setattr(ds[n],k,v)
    specs,links,wanted=plan(i)
    ymin=min(int(x.Position.Y) for x in ds.values())
    x0=int(ds["C_DC"].Position.X)-80
    for j,(n,m,params) in enumerate(specs):
        print("Ajout :",n,m)
        dev=c.AddDevice(m,x0+(j%5)*90,ymin-400+(j//5)*65)
        ck(dev is not None,"Ajout "+n)
        dev.Name=n
        if "NumberOfInputs" in params: dev.NumberOfInputs=params["NumberOfInputs"]
        for k,v in params.items():
            if k=="NumberOfInputs":continue
            setattr(dev,k,v)
            if k=="WrappedMode":
                raw=getattr(dev,k)
                if boolean(raw)!=v and hasattr(raw,"Value"):raw.Value=v
                ck(boolean(getattr(dev,k))==v,"WrappedMode")
        if m=="Differential Voltage Probe" and hasattr(dev,"SamplingTime"):
            raw=float(dev.SamplingTime)
            ck(math.isnan(raw) or raw==0.,"Sonde doit etre continue")
    for a,b in links:
        ps=pins(c)
        ck(a in ps and b in ps,"Broche manquante "+a+" / "+b)
        if not any(x.Equals(ps[b]) for x in c.GetPinsConnectedTo(ps[a])):
            c.AddConnection(ps[a],ps[b])
        ps=pins(c)
        ck(any(x.Equals(ps[b]) for x in c.GetPinsConnectedTo(ps[a])),"Liaison "+a+" / "+b)
    ss=scopes(c);ck(wanted<=set(ss),"Scopes disponibles")
    for k,o in ss.items():o.Enabled=k in wanted
    return verify(d,s,i)

def main():
    print("=== 15D - DERNIERE COMPARAISON SUR TRAJET RETOUR ===")
    print("Deux essais autonomes de 22.2 s, pas 500 ns, aucune simulation automatique.")
    print("Retour attendu -5.859375 m relatif, vitesse -50 rpm.")
    print("Tension stockage initiale :",U_SC,"V ; seuil restitution 567 V.")
    print("Energie reseau par integration continue ; sortie echantillonnee a 1 ms.")
    ck(PATH.is_file(),"Projet absent : "+str(PATH))
    original=sha(PATH)
    fd,tmp=tempfile.mkstemp(prefix="Ascenseur_15D_",suffix=PATH.suffix,dir=PATH.parent);os.close(fd)
    stage=Path(tmp)
    try:
        shutil.copy2(PATH,stage)
        ck(sha(stage)==original,"Copie de travail")
        repo=ProjectRepository(str(stage));ds=index(repo.GetDesigns());names=set(ds)
        ck(set(SRC)<=names,"Designs 15C0 et 15C1 manquants")
        base=[snapshot(ds[n]) for n in SRC]
        for i in range(2):check_source(ds[SRC[i]],base[i],i)
        ck(eq(base[0]["comp"],{n:base[1]["comp"][n] for n in base[0]["comp"]}),"Parametres moteur communs")
        ck(eq(base[0]["solver"],base[1]["solver"]),"Solveurs communs")
        pending={};final={}
        for i,n in enumerate(DST):
            if n in ds:
                final[n]=verify(ds[n],base[i],i)
                continue
            d=Design(ds[SRC[i]]);d.Name=n
            ck(eq(snapshot(d),base[i]),"Clone exact")
            final[n]=build(d,base[i],i)
            pending[n]=d
        for i,n in enumerate(SRC):ck(eq(snapshot(ds[n]),base[i]),"Source conservee "+n)
        if not pending:
            print("Destinations deja conformes. Aucun ecrasement.")
            return
        folder=PATH.parent/"Sauvegardes";folder.mkdir(exist_ok=True)
        backup=folder/(PATH.stem+"_avant_15D_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+PATH.suffix)
        ck(not backup.exists(),"Sauvegarde nouvelle")
        shutil.copy2(PATH,backup);ck(sha(backup)==original,"Sauvegarde SHA256")
        for d in pending.values():repo.AddDesign(d,False)
        repo.Save()
        after=index(ProjectRepository(str(stage)).GetDesigns())
        ck(set(after)==names|set(pending),"Tous les designs conserves")
        for i,n in enumerate(SRC):ck(eq(snapshot(after[n]),base[i]),"Source intacte apres relecture")
        for i,n in enumerate(DST):ck(eq(verify(after[n],base[i],i),final[n]),"Destination relue conforme")
        ck(sha(PATH)==original and sha(backup)==original,"Original et sauvegarde intacts")
        h=sha(stage);os.replace(stage,PATH);ck(sha(PATH)==h,"Publication verifiee")
        print("Sauvegarde :",backup)
        print("=== GENERATION 15D TERMINEE ===")
        print("Recharger le projet sans ecraser le fichier ; simuler 15D0 puis 15D1.")
        print("Exporter UN CSV ZIP avec tous les scopes actifs par design.")
    finally:
        if stage.exists():stage.unlink()

try:
    main()
except Exception as e:
    print("ERREUR 15D :",type(e).__name__,e)
    traceback.print_exc()
    print("Ne pas simuler un design non verifie. Transmettre la console.")
    raise
