# -*- coding: utf-8 -*-
"""16A - export documentaire du schema 15D1, en lecture seule.
AUCUNE duplication, sauvegarde SIMBA, creation de sous-circuit ou simulation.
Produit un ZIP leger (dessin natif et inventaire structurel).
"""
from aesim.simba import ProjectRepository
from pathlib import Path
from datetime import datetime
import hashlib
import json
import zipfile
import xml.etree.ElementTree as ET
import traceback

PATH = Path.home() / "Desktop/Bac 3 electronique/simba/projet puissance 3/Projet_Ascenseur.jsimba"
SOURCE = "15D1 - PMSM retour avec stockage 22.2s"
EXPECTED_DEVICES = 173
EXPECTED_PAIRS = 682

GROUPS = {
    "SC01_TRAJECTOIRE_VITESSE": (
        "N_MAX N_REF X_REF CORR_POSITION N_CMD X_CONT ERREUR_VITESSE "
        "PI_VITESSE IQ_COMP_GRAV IQ_REF V_CABINE X_MES X_CONT_ECH "
        "ERREUR_XREF_DIAG HORLOGE_DIAG N_DIAG_ECH HORLOGE_VIT_DIAG"),
    "SC02_COMMANDE_FOC": (
        "PARK_ABC_DQ CONSTANTE_1 ID_MES IQ_MES ID_REF ERREUR_ID ERREUR_IQ "
        "AUTORISATION_PI_D AUTORISATION_PI_Q PI_ID PI_IQ COMPENSATION_FCEM "
        "DECOUPLAGE_D DECOUPLAGE_Q PARK_DQ_ABC PARK_IREF_ABC "
        "COMPOSANTE_ZERO COMP_TM_U COMP_TM_V COMP_TM_W"),
    "SC03_PWM_TEMPS_MORTS": (
        "ENABLE_PWM PORTEUSE_PWM COMP_U COMP_V COMP_W NOT_U NOT_V NOT_W "
        "ENABLE_U_H ENABLE_U_B ENABLE_V_H ENABLE_V_B ENABLE_W_H ENABLE_W_B "
        "DT_U_H DT_U_B DT_V_H DT_V_B DT_W_H DT_W_B"),
    "SC04_COMMANDE_FREIN": (
        "SEUIL_ON SEUIL_OFF COMP_FREIN_ON COMP_FREIN_OFF RS_FREIN"),
    "SC05_GESTION_DCDC": (
        "DCDC_ERREUR_I DCDC_PI_I DCDC_MOD_PWM DCDC_PORTEUSE DCDC_COMP_PWM "
        "DCDC_NOT_PWM DCDC_DT_H DCDC_DT_B DCDC_I_REF DCDC_D_CMD DCDC_CMD_ISO "
        "DCDC_ENABLE_H DCDC_ENABLE_B DCDC_SEUIL_READY DCDC_READY "
        "DCDC_RESET_ISO DCDC_RS_ISO DCDC_ENABLE_DCDC"),
    "SC06_BILAN_ENERGETIQUE": (
        "MES_P_DC_IN MES_INT_DC_IN MES_E_DC_IN MES_P_DC_OUT MES_INT_DC_OUT "
        "MES_E_DC_OUT MES_P_DC_PERTE MES_INT_DC_PERTE MES_E_DC_PERTE "
        "MES_P_MOTEUR MES_INT_MOTEUR MES_E_MOTEUR MES_UN_WATT MES_INT_TEST "
        "MES_E_TEST MES_T FIN_P1 FIN_P2 FIN_P3 FIN_P_RESEAU FIN_INT_RESEAU "
        "FIN_E_RESEAU FIN_T FIN_U_BUS")
}
GROUPS = {k:set(v.split()) for k,v in GROUPS.items()}
DESC = {
    "SC01_TRAJECTOIRE_VITESSE": "Consignes N et x ; boucle de position ; PI vitesse ; gravite et inertie.",
    "SC02_COMMANDE_FOC": "Park, Id/Iq, PI courants, FCEM, decouplage et modulation abc.",
    "SC03_PWM_TEMPS_MORTS": "PWM 10 kHz ; autorisation ; six commandes ; temps morts 2 us.",
    "SC04_COMMANDE_FREIN": "Hysteresis 580/575 V ; commande du frein resistif de secours.",
    "SC05_GESTION_DCDC": "Gestion charge 570 V / decharge 567 V (15D1) ; PI et PWM DC/DC ; isolation.",
    "SC06_BILAN_ENERGETIQUE": "Puissances et integrales en J ; sorties echantillonnees et horloge."
}
PARAMS = ("Value Gain Rs Ke NPP J B InitialSpeed Vinit Iinit Ron Roff Vf Voltage "
    "Frequency Amplitude Offset DutyCycle PhaseShift SamplingTime RisingEdgeDelay "
    "FallingEdgeDelay NumberOfInputs Expression Disabled InitialValue FinalValue "
    "StepTime Delay Kp Ki Kd Kf Kb Umin Umax IntegrationMethod SaturationMethod "
    "Lower Upper WrappedMode TimeConstant ClosingTime OpeningTime InitialState "
    "SwitchingTime CloseTime OpenTime OnValue OffValue").split()
SOLVER = ("EndTime TimeStep FixedTimeStep StopAtSteadyState CompressScopes "
    "BaseFrequencyParameterEnabled BaseFrequency NumberOfBasePeriodsSavedParameterEnabled "
    "NumberOfBasePeriodsSaved NumberOfPointsToSimulate SaveInitialPoint "
    "DualStageElectroThermalAnalysis").split()

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def export_native(c, folder):
    svg = folder / "01_Schema_Original_15D1.svg"
    try:
        result = c.SaveAsSvg(str(svg))
        if result is False or not svg.is_file() or svg.stat().st_size < 100:
            raise RuntimeError("Export SVG vide ou refuse")
        if ET.parse(svg).getroot().tag.split("}")[-1] != "svg":
            raise RuntimeError("Fichier SVG non reconnu")
        print("Schema SVG cree :", svg.name)
        return svg
    except Exception as e:
        print("SVG non disponible :", e)
        if svg.exists():
            svg.unlink()
    png = folder / "01_Schema_Original_15D1.png"
    try:
        result = c.SaveAsPng(str(png))
        if result is False or not png.is_file() or png.stat().st_size < 100:
            raise RuntimeError("Export PNG vide ou refuse")
        with png.open("rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError("Fichier PNG non reconnu")
        print("Schema PNG cree :", png.name)
        return png
    except Exception as e:
        print("PNG non disponible :", e)
        if png.exists():
            png.unlink()
        return None

def optional_params(obj, keys):
    result = {}
    for key in keys:
        try:
            v = getattr(obj, key)
            if not callable(v):
                result[key] = str(v)
        except Exception:
            pass
    return result

def inventory(design, folder):
    c = design.Circuit
    devices = {}
    pins = {}
    by_hash = {}
    by_family = {n: g for g, members in GROUPS.items() for n in members}
    for dev in c.Devices:
        name = str(dev.Name)
        if name in devices:
            raise RuntimeError("Nom de composant duplique : " + name)
        rec = {"type": str(dev.GetType().Name),
               "family": by_family.get(name, "PUISSANCE_ET_MESURES"),
               "position": [float(dev.Position.X), float(dev.Position.Y)],
               "parameters": optional_params(dev, PARAMS),
               "geometry": optional_params(dev, ("RotationAngle","HorizontallyFlipped",
                                      "VerticallyFlipped","UnrotatedWidth","UnrotatedHeight")),
               "pins": {},
               "scopes": {}}
        for prop in ("Ld","Lq","TimeValueMatrix"):
            try:
                m = getattr(dev, prop)
                if m is not None:
                    rec["parameters"][prop] = [[float(v) for v in row] for row in m]
            except Exception:
                pass
        for sc in dev.Scopes:
            rec["scopes"][str(sc.Name)] = bool(sc.Enabled)
        for pin in dev.Pins:
            key = (name, str(pin.Name))
            if key in pins:
                raise RuntimeError("Broche dupliquee : " + str(key))
            pins[key] = pin
            by_hash.setdefault(int(pin.GetHashCode()), []).append((key,pin))
            rec["pins"][key[1]] = str(pin.GetType().FullName)
        devices[name] = rec

    parent = {k:k for k in pins}
    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for key, pin in pins.items():
        for q in c.GetPinsConnectedTo(pin):
            matches = [k for k,p in by_hash.get(int(q.GetHashCode()),[]) if q.Equals(p)]
            if not matches:
                matches = [k for k,p in pins.items() if q.Equals(p)]
            if len(matches) != 1:
                raise RuntimeError("Correspondance de broche ambigue : " + str(key))
            parent[root(key)] = root(matches[0])

    nets = {}
    for k in pins:
        nets.setdefault(root(k), []).append(k)
    nets = sorted(sorted(v) for v in nets.values())
    count = sum(len(v) * (len(v)-1) // 2 for v in nets)
    target_a = ("FIN_P1", "i2")
    target_b = ("FIN_UR1", "Out")
    target_ok = any(target_a in v and target_b in v for v in nets)
    expected = len(devices) == EXPECTED_DEVICES and count == EXPECTED_PAIRS and target_ok
    info = {
        "source": SOURCE, "purpose": "inventaire original en lecture seule",
        "device_count": len(devices), "pin_count": len(pins), "pair_count": count,
        "fin_p1_connected_to_fin_ur1": target_ok,
        "matches_expected_inventory": expected,
        "solver": optional_params(design.TransientAnalysis, SOLVER),
        "groups_documentary_only": {n: {"description": DESC[n], "members": sorted(g & set(devices))}
                                    for n,g in GROUPS.items()},
        "devices": devices,
        "nets": [{"id": "N%03d" % (j+1), "pins": v} for j,v in enumerate(nets)]
    }
    destination = folder / "02_Inventaire_15D1.json"
    destination.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Inventaire :", len(devices), "composants,", len(pins), "broches,", count, "paires")
    print("FIN_P1.i2 / FIN_UR1.Out :", "connectes" if target_ok else "NON CONNECTES")
    print("Conforme a l'inventaire de reference :", "OUI" if expected else "NON - a examiner")
    return destination, info

def main():
    print("=== EXPORT DOCUMENTAIRE 15D1 - LECTURE SEULE ===")
    if not PATH.is_file():
        raise FileNotFoundError(str(PATH))
    initial = sha256(PATH)
    repo = ProjectRepository(str(PATH))
    matches = [d for d in repo.GetDesigns() if str(d.Name) == SOURCE]
    if len(matches) != 1:
        raise RuntimeError("Design 15D1 introuvable ou non unique")
    design = matches[0]
    folder = PATH.parent / ("Export_Schema_15D1_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    folder.mkdir(exist_ok=False)
    files = []
    notes = ["Export documentaire du design ORIGINAL : " + SOURCE,
             "Aucune duplication de design, modification, sauvegarde du projet ou simulation.",
             "Le regroupement est uniquement fonctionnel/documentaire ; aucun sous-circuit natif cree."]
    drawing = export_native(design.Circuit, folder)
    if drawing:
        files.append(drawing)
        notes.append("Dessin natif : " + drawing.name)
    else:
        notes.append("Export graphique indisponible sur cette version : fournir une capture ou un export manuel.")
    try:
        data, info = inventory(design, folder)
        files.append(data)
        notes.extend(["Composants : " + str(info["device_count"]),
                      "Broches : " + str(info["pin_count"]),
                      "Paires : " + str(info["pair_count"]),
                      "FIN_P1.i2 / FIN_UR1.Out : " + str(info["fin_p1_connected_to_fin_ur1"]),
                      "Inventaire attendu : " + str(info["matches_expected_inventory"])])
    except Exception as e:
        notes.append("Inventaire non produit : " + str(e))
        print("Inventaire non produit :", e)
        traceback.print_exc()
    after = sha256(PATH)
    if initial != after:
        raise RuntimeError("Le fichier source a change pendant la lecture. ZIP non publie.")
    notes.extend(["SHA256 source avant/apres identique : " + initial,
                  "Aucune simulation lancee. Aucun fichier .jsimba cree.",
                  "Les resultats numeriques 15C/15D ne sont pas modifies."])
    log = folder / "03_Controle_Export.txt"
    log.write_text("\n".join(notes) + "\n", encoding="utf-8")
    files.append(log)
    if not drawing and len(files) == 1:
        raise RuntimeError("Ni dessin ni inventaire disponible : fournir une capture manuelle.")
    out = folder / "16A_Exports_Schema.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:
            raise RuntimeError("ZIP corrompu")
    print("Projet original intact : SHA256 identique.")
    print("Aucune simulation. Aucun design ajoute ni modifie.")
    print("ZIP a envoyer :", out)
    print("=== EXPORT TERMINE ===")

try:
    main()
except Exception as e:
    print("ERREUR EXPORT :", type(e).__name__, e)
    traceback.print_exc()
    raise
