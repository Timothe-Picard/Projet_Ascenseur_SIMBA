# -*- coding: utf-8 -*-
"""15A4 - Inventaire natif des pertes DC/DC (lecture seule).
N'ajoute aucun design, ne lance aucune simulation, ne sauvegarde pas le projet.
Lit une copie temporaire et imprime les parametres et scopes exposes.
"""
from aesim.simba import ProjectRepository
from pathlib import Path
from datetime import datetime
import hashlib
import shutil
import tempfile
import traceback

PATH = Path.home() / "Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"
SOURCE = "15A3 - PMSM controle puissance port DCDC 4.35s"
DEVICES = [
    "DCDC_T_H", "DCDC_T_B", "DCDC_D_H", "DCDC_D_B",
    "DCDC_K_ISO", "DCDC_R_ISO_FUITE", "DCDC_R_SERIE", "DCDC_R_ESR",
    "DCDC_L_DCDC", "DCDC_C_SC", "DCDC_I_BUS", "DCDC_I_L",
    "DCDC_VP_ISO", "VP_DC", "C_DC",
    "T_U_H", "T_U_B", "D_U_H", "D_U_B",
]
# Include scalar parameters even if reflection does not list them.
KNOWN = {
    "Ron", "Roff", "Vf", "Gon", "Goff", "Resistance", "OnResistance",
    "OffResistance", "ForwardVoltage", "Conductance", "LeakageResistance",
    "LeakageCurrent", "SnubberResistance", "SnubberCapacitance",
    "Rsnubber", "Csnubber", "Value", "Vinit", "Iinit", "Gain",
    "OnValue", "OffValue", "SamplingTime", "Disabled",
    "Temperature", "JunctionTemperature", "Eon", "Eoff",
    "ReverseRecovery", "SwitchingLoss", "ConductionLoss",
}
TOKENS = ("resist", "conduct", "leak", "snub", "loss", "switch",
          "recovery", "thermal", "temperature", "voltage", "current",
          "onstate", "offstate", "capacit", "induct", "parameter")
SKIP = {"Parameters", "ParameterValues", "ParameterDefinitions", "Parent",
        "Circuit", "Design", "Repository", "Device", "Definition", "Scopes",
        "Pins", "Position", "Name", "Uid", "Id"}

def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def property_names(obj):
    names = set()
    try:
        for p in obj.GetType().GetProperties():
            if p.CanRead and len(list(p.GetIndexParameters())) == 0:
                names.add(str(p.Name))
    except Exception as e:
        print("  Reflection indisponible :", type(e).__name__, str(e))
    try:
        names.update(n for n in dir(obj) if not n.startswith("_"))
    except Exception:
        pass
    return names

def value_text(v):
    if callable(v):
        return None
    if isinstance(v, (str, int, float, bool)) or v is None:
        return repr(v)
    # Native SIMBA parameter wrappers can expose Value.
    try:
        q = getattr(v, "Value")
        if not callable(q) and q is not v:
            return ("Value=" + str(q))[:250]
    except Exception:
        pass
    try:
        return repr(float(v))
    except Exception:
        return str(v)[:250]

def inventory(d):
    try:
        typ = str(d.GetType().FullName)
    except Exception:
        typ = str(type(d))
    print("\n---", str(d.Name), "/", typ, "---")
    names = property_names(d)
    print("Membres exposes :", ", ".join(sorted(names)))
    selected = (KNOWN | {n for n in names
                if any(k in n.lower() for k in TOKENS)}) - SKIP
    for name in sorted(selected):
        try:
            v = getattr(d, name)
        except AttributeError:
            continue
        except Exception as e:
            print("  ", name, ": lecture impossible", type(e).__name__)
            continue
        try:
            val = value_text(v)
            if val is not None:
                print("  ", name, "=", val)
        except Exception as e:
            print("  ", name, ": conversion impossible", type(e).__name__)
    try:
        print("  Scopes (nom exact, actif) :")
        for sc in d.Scopes:
            print("   ", str(sc.Name), str(sc.Enabled))
    except Exception as e:
        print("  Scopes non lisibles :", type(e).__name__, str(e))
    try:
        print("  Pins :", ", ".join(str(p.Name) for p in d.Pins))
    except Exception as e:
        print("  Pins non lisibles :", type(e).__name__)

def main():
    print("=== 15A4 - INVENTAIRE PERTES DC/DC - LECTURE SEULE ===")
    if not PATH.is_file():
        raise FileNotFoundError(str(PATH))
    original = sha256(PATH)
    try:
        with tempfile.TemporaryDirectory(prefix="Ascenseur_15A4_") as folder:
            copy = Path(folder) / PATH.name
            shutil.copy2(PATH, copy)
            if sha256(copy) != original:
                raise RuntimeError("Copie non identique")
            repo = ProjectRepository(str(copy))
            ds = {str(d.Name): d for d in repo.GetDesigns()}
            if SOURCE not in ds:
                raise RuntimeError("Design 15A3 introuvable : " + SOURCE)
            d = ds[SOURCE]
            circuit = d.Circuit
            devices = {str(x.Name): x for x in circuit.Devices}
            print("Design :", SOURCE)
            print("Composants :", len(devices))
            if len(devices) != 159:
                raise RuntimeError("Inventaire 15A3 inattendu")
            print("Options du solveur :")
            ta = d.TransientAnalysis
            for n in ("EndTime", "TimeStep", "FixedTimeStep", "CompressScopes",
                      "NumberOfBasePeriodsSavedParameterEnabled",
                      "BaseFrequencyParameterEnabled", "StopAtSteadyState"):
                try:
                    print("  ", n, "=", value_text(getattr(ta, n)))
                except Exception as e:
                    print("  ", n, "non lisible", type(e).__name__)
            for n in DEVICES:
                if n not in devices:
                    print("\n---", n, "ABSENT ---")
                    continue
                inventory(devices[n])
            # No Save, AddDesign, or simulation call.
            del d, circuit, devices, ds, repo
    finally:
        if sha256(PATH) != original:
            raise RuntimeError("Le fichier original a change durant la lecture")
        print("Projet original intact : SHA256 identique.")
    print("=== INVENTAIRE 15A4 TERMINE ===")
    print("Aucune simulation, aucun design ajoute ou modifie.")

try:
    main()
except Exception:
    traceback.print_exc()
    print("ERREUR 15A4 - transmettre la console, ne pas simuler.")
    raise
