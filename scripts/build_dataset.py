#!/usr/bin/env python3
"""Build data/clearances.json from the FDA AI-enabled device list (HTML table) and openFDA 510(k) records.
Usage: build_dataset.py <fda_ai_list.json> <openfda_510k.json> <out.json>
Curation (inclusion/exclusion/categories) lives in this file so a refresh run is reproducible."""
import json, re, sys, datetime

fda_rows = json.load(open(sys.argv[1]))
ofda = json.load(open(sys.argv[2]))

ECG_CODES = {"DQK","DPS","DXH","MLO","DSI","DRT","MHX","MWJ","DSH","DRG","MXD","QDA","QDB","QYE","SAT","SBQ","SHP","QXO","QNL","QXX","SHS"}
NAME_RE = re.compile(r"ecg|ekg|electrocardio|arrhythm|rhythm|holter|\bqt\b|cardiac monitor", re.I)

# Not AI-ECG (wrong signal, pre-2017, or non-cardiac use) even though they pass the coarse filter
EXCLUDE = {"K223073","K252984","K250233","K242967","K250507","K252089","K081140","K131044","K142512","K160401",
           "K181988","K220766","K252284","K213794","K192004",  # heart-sound-only stethoscope AI
           "K260008","K233253","K233216","K231038","K200717"}  # QNL deterioration/ICU indices, not ECG

# Verified AI-ECG clearances that FDA has not (yet) put on its AI-enabled list; pulled from openFDA
ADD_FROM_OPENFDA = ["K231424","K250258","K254226","K223013","K252361","K262940","K262139","K211546","K252429",
                    "K232161","DEN180042","DEN180044","K201525","K200948","K212372","K221774","K243236","K201168","K240909","K201456","K260436"]

MANUAL = [  # not in either source dump (product code outside the ECG code set)
  {"id":"DEN250044","date":"2026-09-03","device":"Queen of Hearts (ACS AI ECG Model), PMcardio","company_raw":"Powerful Medical, Inc.",
   "code":"SHS","pathway":"De Novo","panel":"Cardiovascular","on_fda_ai_list":False,
   "url":"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/denovo.cfm?ID=DEN250044","source":"FDA De Novo database"},
]

CATS = ["Rhythm & ECG interpretation","Low EF & heart failure","Structural & valvular","Pulmonary hypertension & hemodynamics",
        "Ischemia & ACS","QT & drug safety","Consumer wearable & irregular rhythm","EP mapping (electrograms)"]

# id -> (category, signal, note)
OV = {
 "K170568":("Rhythm & ECG interpretation","Holter / ambulatory","First deep-learning ECG analysis platform cleared; later acquired by Philips."),
 "K171936":("Rhythm & ECG interpretation","Patch / MCT","Wearable multi-lead ECG patch with cloud analysis."),
 "K173872":("Consumer wearable & irregular rhythm","PPG (smartphone camera)","AF detection from fingertip camera PPG."),
 "K180432":("Rhythm & ECG interpretation","12-lead","Automated 12-lead interpretation marketed as AI-ECG."),
 "K181502":("Rhythm & ECG interpretation","Patch / MCT","Zio AT with ZEUS deep-learned rhythm classification."),
 "K181823":("Rhythm & ECG interpretation","Single-lead wearable","KardiaAI: AF, bradycardia, tachycardia from KardiaMobile."),
 "K182344":("Rhythm & ECG interpretation","Patch / MCT","Cloud arrhythmia detection for 15 rhythm classes."),
 "K182456":("Consumer wearable & irregular rhythm","Single-lead wearable","On-demand ECG on Verily Study Watch."),
 "K182790":("Rhythm & ECG interpretation","12-lead","Resting ECG analysis software."),
 "K183322":("Rhythm & ECG interpretation","Patch / MCT","Continuous AF detection from wearable ECG."),
 "K183704":("Rhythm & ECG interpretation","Patch / MCT","Remote cardiac monitoring with ML arrhythmia detection."),
 "K190593":("Rhythm & ECG interpretation","Patch / MCT","Zio XT/AT with updated ZEUS algorithms."),
 "K192415":("Consumer wearable & irregular rhythm","PPG + ECG wearable","Irregular pulse monitor on Study Watch."),
 "K192732":("Rhythm & ECG interpretation","Patch / MCT","BodyGuardian MCT with AI arrhythmia triage."),
 "K200036":("Rhythm & ECG interpretation","12-lead","Portable 12-lead with AI interpretation."),
 "K200833":("Rhythm & ECG interpretation","Patch / MCT","Ambulatory ECG with analysis algorithm."),
 "K201298":("EP mapping (electrograms)","Intracardiac EGM","VX1: AI identification of dispersion areas during AF ablation."),
 "K201985":("Rhythm & ECG interpretation","Single-lead wearable","KardiaAI update adding further determinations."),
 "K202527":("Rhythm & ECG interpretation","Patch / MCT","ZEUS stand-alone deep-learning rhythm classifier."),
 "K210484":("Rhythm & ECG interpretation","Insertable cardiac monitor","LINQ II with AccuRhythm (Zelda) AI false-alert reduction."),
 "K210543":("Rhythm & ECG interpretation","Insertable cardiac monitor","Implicity ILR ECG Analyzer: filters false ICM alerts."),
 "K210822":("Rhythm & ECG interpretation","Holter / ambulatory","DeepRhythmAI deep-learning arrhythmia classification."),
 "K212662":("QT & drug safety","Single-lead wearable","QTc measurement from KardiaMobile 6L."),
 "K213357":("Consumer wearable & irregular rhythm","PPG + ECG wearable","Home-use irregular pulse monitor."),
 "K213409":("Rhythm & ECG interpretation","PPG + ECG wearable","Zio Watch with ZEUS continuous AF burden."),
 "K213971":("Consumer wearable & irregular rhythm","PPG wearable","Apple AFib History: weekly AF burden estimate."),
 "K220786":("EP mapping (electrograms)","Intracardiac EGM","STAR mapping of AF drivers."),
 "K221962":("Rhythm & ECG interpretation","Insertable cardiac monitor","LINQ II AccuRhythm AI update."),
 "K222389":("Rhythm & ECG interpretation","Patch / MCT","ZEUS update."),
 "K223516":("EP mapping (electrograms)","Intracardiac EGM","VX1+ update."),
 "K223630":("Rhythm & ECG interpretation","Insertable cardiac monitor","Reveal LINQ / LINQ II AccuRhythm AI."),
 "K230292":("Consumer wearable & irregular rhythm","PPG + ECG wearable","Samsung Galaxy Watch irregular heart rhythm notification."),
 "K230553":("Rhythm & ECG interpretation","Insertable cardiac monitor","LINQ II AccuRhythm AI update."),
 "K230812":("Consumer wearable & irregular rhythm","Single-lead wearable","Withings Scan Monitor 2.0 ECG classification."),
 "K230842":("Low EF & heart failure","Insertable cardiac monitor","SignalHF: heart-failure worsening prediction from ICM data."),
 "K231010":("Rhythm & ECG interpretation","12-lead","Corvair: AliveCor KAI 12L in a clinical ECG system."),
 "K231173":("Consumer wearable & irregular rhythm","PPG wearable","Apple IRNF update."),
 "K231207":("EP mapping (electrograms)","Intracardiac EGM","CARTO 3 V8 with AI-assisted mapping features."),
 "K232035":("Rhythm & ECG interpretation","12-lead","Impala: KAI 12L 12-lead interpretation software."),
 "K232616":("EP mapping (electrograms)","Intracardiac EGM","AF-Xplorer AI mapping during AF ablation."),
 "K232686":("Pulmonary hypertension & hemodynamics","OVG + PPG","CorVista: coronary artery disease from orthogonal voltage gradient signals."),
 "K232699":("Low EF & heart failure","12-lead","First 12-lead AI-ECG low EF algorithm cleared (Mayo Clinic / nference)."),
 "K233160":("EP mapping (electrograms)","Intracardiac EGM","NeuTrace EP mapping."),
 "K233409":("Low EF & heart failure","Stethoscope single-lead ECG","Eko ELEFT: low EF screen in 15 s via digital stethoscope ECG."),
 "K233549":("Rhythm & ECG interpretation","12-lead","Tempus ECG-AF: 12-month AF risk from a normal-rhythm ECG."),
 "K233562":("Rhythm & ECG interpretation","Insertable cardiac monitor","LINQ II AccuRhythm AI update."),
 "K233666":("Pulmonary hypertension & hemodynamics","OVG + PPG","CorVista PH add-on."),
 "K233755":("Rhythm & ECG interpretation","Single-lead wearable","HeartKey Rhythm: embedded arrhythmia detection library."),
 "K233864":("Rhythm & ECG interpretation","Wearable (WCD)","ASSURE wearable cardioverter defibrillator ECG detection."),
 "K240795":("Consumer wearable & irregular rhythm","Single-lead wearable","Withings ECG App (ScanWatch)."),
 "K241197":("Rhythm & ECG interpretation","Holter / ambulatory","DeepRhythmAI update."),
 "K242129":("Rhythm & ECG interpretation","Patch / MCT","VitalRhythm arrhythmia detection on VitalPatch."),
 "K242583":("Rhythm & ECG interpretation","Patch / MCT","AT-Patch wearable ECG with analysis."),
 "K243349":("Rhythm & ECG interpretation","Patch / MCT","BodyGuardian v3 (Boston Scientific)."),
 "K243812":("EP mapping (electrograms)","Intracardiac EGM","AF-Xplorer update."),
 "K250119":("Low EF & heart failure","12-lead","Tempus ECG-Low EF: LVEF <= 40% from 12-lead."),
 "K250569":("Rhythm & ECG interpretation","Holter / ambulatory","Cardiologs Holter Platform (Philips)."),
 "K250652":("Low EF & heart failure","12-lead","Anumana LEF 1010: updated low EF algorithm."),
 "K250649":("Low EF & heart failure","12-lead","Bunkerhill ECG-EF: low ejection fraction."),
 "K250749":("EP mapping (electrograms)","Intracardiac EGM","PhysCade: AI analysis of intracardiac electrograms."),
 "K250932":("Rhythm & ECG interpretation","Holter / ambulatory","DeepRhythmAI update."),
 "K251218":("QT & drug safety","Single-lead wearable","SafeBeat Rx: outpatient QT monitoring app."),
 "K251494":("Low EF & heart failure","Stethoscope ECG + heart sounds","Eko EFAST: transformer model on ECG and phonocardiogram."),
 "K251518":("EP mapping (electrograms)","Intracardiac EGM","AF-Xplorer II."),
 "K252360":("Pulmonary hypertension & hemodynamics","12-lead","Anumana ECG-AI PH 1020."),
 "K252589":("Rhythm & ECG interpretation","12-lead","Corvair Monza clinical ECG system."),
 "K252859":("Rhythm & ECG interpretation","Patch / MCT","ZEUS Platform update."),
 "K252972":("EP mapping (electrograms)","Intracardiac EGM","CARTO 3 V8.4."),
 "K252978":("Rhythm & ECG interpretation","Holter / ambulatory","ScioCardio ECG analysis platform."),
 "K253141":("Rhythm & ECG interpretation","Holter / ambulatory","DeepRhythmAI update."),
 "K253463":("Rhythm & ECG interpretation","Insertable cardiac monitor","ILR ECG Analyzer update."),
 "K253576":("Pulmonary hypertension & hemodynamics","OVG + PPG","CorVista PCWP add-on: elevated wedge pressure."),
 "K253699":("Pulmonary hypertension & hemodynamics","12-lead","Tempus ECG-PH: mPAP > 20 mmHg signs."),
 "K253801":("Structural & valvular","12-lead","Anumana ECG-AI Cardiac Amyloidosis 1040."),
 "K254255":("Rhythm & ECG interpretation","Patch / MCT","S-Patch CardioAI."),
 "K254297":("Structural & valvular","12-lead","Tempus ECG-MR: moderate-to-severe mitral regurgitation."),
 "K254302":("Low EF & heart failure","12-lead","AiTiALVSD: LV systolic dysfunction (Medical AI, Korea)."),
 "K261729":("EP mapping (electrograms)","Intracardiac EGM","EnSite X with AI features."),
 "DEN230003":("Structural & valvular","12-lead","Viz HCM: first De Novo for ML-based cardiovascular notification software (QXO)."),
 "DEN180042":("Consumer wearable & irregular rhythm","PPG wearable","Apple Irregular Rhythm Notification Feature (De Novo)."),
 "DEN180044":("Consumer wearable & irregular rhythm","Single-lead wearable","Apple Watch ECG App (De Novo): AF classification."),
 "K201525":("Consumer wearable & irregular rhythm","Single-lead wearable","Apple ECG App 2.0: wider heart-rate range."),
 "K212516":("Consumer wearable & irregular rhythm","PPG wearable","Apple IRNF update."),
 "K163694":("Rhythm & ECG interpretation","Single-lead wearable","Rooti Rx event recorder with analysis."),
 "DEN250044":("Ischemia & ACS","12-lead","Queen of Hearts: first AI-ECG for acute coronary syndrome / STEMI-equivalent detection (De Novo)."),
 "K231424":("Rhythm & ECG interpretation","3-lead VCG (cable-free)","HeartBeam AIMIGo credit-card-sized device for arrhythmia assessment."),
 "K250258":("Rhythm & ECG interpretation","3-lead VCG (cable-free)","HeartBeam synthesized 12-lead from 3-lead VCG, cleared on appeal."),
 "K254226":("Rhythm & ECG interpretation","Single-lead wearable","PulseAI arrhythmia analysis for smartwatch ECGs (cloud API)."),
 "K223013":("Rhythm & ECG interpretation","Holter / ambulatory","AccurECG: fully automated rhythm analysis."),
 "K252361":("Rhythm & ECG interpretation","Holter / ambulatory","AccurECG 2.0 real-time analysis."),
 "K262940":("Rhythm & ECG interpretation","12-lead","Kardia 12L System with KAI 12L determinations."),
 "K262139":("Consumer wearable & irregular rhythm","Single-lead wearable","Kardia 1L personal ECG."),
 "K211546":("EP mapping (electrograms)","12-lead","vMap: non-invasive arrhythmia source localization from 12-lead ECG."),
 "K252429":("EP mapping (electrograms)","12-lead","vMap update."),
 "K232161":("Rhythm & ECG interpretation","Holter / ambulatory","DeepRhythm Platform."),
 "K200948":("Consumer wearable & irregular rhythm","Single-lead wearable","Fitbit ECG App: AF classification."),
 "K212372":("Consumer wearable & irregular rhythm","PPG wearable","Fitbit Irregular Rhythm Notifications."),
 "K221774":("Consumer wearable & irregular rhythm","Single-lead wearable","Garmin ECG App."),
 "K243236":("Consumer wearable & irregular rhythm","Single-lead wearable","WHOOP ECG feature."),
 "K201168":("Consumer wearable & irregular rhythm","Single-lead wearable","Samsung ECG Monitor App."),
 "K240909":("Consumer wearable & irregular rhythm","Single-lead wearable","Samsung ECG App v1.3."),
 "K201456":("Consumer wearable & irregular rhythm","Single-lead wearable","Withings Scan Monitor (ScanWatch)."),
 "K260436":("Low EF & heart failure","12-lead","ECG Buddy-LVD (ARPI, Korea): left ventricular systolic dysfunction from 12-lead ECG."),
 "K260332":("Structural & valvular","12-lead","EchoNext (Pathwai, from Columbia): structural heart disease needing echo, from 12-lead ECG."),
 "K253516":("Rhythm & ECG interpretation","Insertable cardiac monitor","Abbott Assert-IQ ICM with AI-assisted episode classification."),
 "K251221":("Rhythm & ECG interpretation","Insertable cardiac monitor","Abbott Assert-IQ ICM and Merlin.net AI update."),
 "K162855":("Rhythm & ECG interpretation","Insertable cardiac monitor","Reveal LINQ with TruRhythm detection algorithms."),
}

ALIASES = [
 (r"eko", "Eko Health"), (r"tempus", "Tempus AI"), (r"anumana", "Anumana"), (r"apple", "Apple"), (r"medtronic", "Medtronic"),
 (r"irhythm", "iRhythm"), (r"alivecor", "AliveCor"), (r"philips france|cardiologs", "Cardiologs (Philips)"),
 (r"boston scientific|preventice", "Boston Scientific (Preventice)"), (r"analytics for life|corvista", "CorVista Health"),
 (r"implicity", "Implicity"), (r"medicalgorithmics", "Medicalgorithmics"), (r"carewell", "Carewell"), (r"verily", "Verily"),
 (r"b-secur", "B-Secur"), (r"wellysis", "Wellysis"), (r"biosense", "Biosense Webster (J&J)"), (r"abbott", "Abbott"),
 (r"rhythm a[il]", "Rhythm AI"), (r"vektor", "Vektor Medical"), (r"heartbeam", "HeartBeam"), (r"pulseai", "PulseAI"),
 (r"accurkardia", "AccurKardia"), (r"bunkerhill", "Bunkerhill Health"), (r"medical ai", "Medical AI Co."), (r"synergen", "Synergen"),
 (r"safebeat", "SafeBeat Rx"), (r"physcade", "PhysCade"), (r"vitalconnect", "VitalConnect"), (r"atsens", "ATsens"),
 (r"kestra", "Kestra Medical"), (r"vivaquant", "VivaQuant"), (r"peerbridge", "Peerbridge Health"), (r"physiq", "physIQ"),
 (r"biofourmis", "Biofourmis"), (r"cardio-phoenix", "Cardio-Phoenix"), (r"rooti", "Rooti Labs"), (r"qompium", "Qompium (FibriCheck)"),
 (r"samsung", "Samsung"), (r"withings", "Withings"), (r"fitbit", "Fitbit (Google)"), (r"garmin", "Garmin"), (r"whoop", "WHOOP"),
 (r"viz\.", "Viz.ai"), (r"pathwai", "Pathwai"), (r"epic", "Epic"), (r"powerful medical", "Powerful Medical"), (r"volta", "Volta Medical"),
]
def company(raw):
    for pat, name in ALIASES:
        if re.search(pat, raw, re.I): return name
    return re.sub(r",?\s*(inc|ltd|llc|corp|co|s\.a|pte|gmbh|limited|incorporated)\.?(\s|$|,).*$", "", raw, flags=re.I).strip()

CODE_NAMES = {"DQK":"Computer, diagnostic, programmable","DPS":"Electrocardiograph","DXH":"ECG transmitters and receivers",
 "MLO":"Ambulatory ECG with analysis algorithm","DSI":"Arrhythmia detector and alarm","DRT":"Cardiac monitor","MHX":"Physiological monitor with arrhythmia detection",
 "MWJ":"Ambulatory ECG (without analysis)","DSH":"Long-term ambulatory ECG recorder","DRG":"Physiological signal transmitter/receiver","MXD":"Insertable cardiac monitor",
 "QDA":"ECG software for OTC use","QDB":"Photoplethysmograph analysis software for OTC use","QYE":"ECG-based low ejection fraction software",
 "SAT":"ECG-based pulmonary hypertension software","SBQ":"ECG-based cardiovascular risk software","SHP":"ECG-based cardiac amyloidosis software",
 "QXO":"Cardiovascular machine learning-based notification software","QNL":"Heart failure management software (implantable monitor data)",
 "QXX":"Cardiovascular hemodynamic software","SHS":"ECG-based acute coronary syndrome software"}

def iso(d):
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", d)
    return f"{m[3]}-{m[1]}-{m[2]}" if m else d

def pathway(rec_id, ct):
    if rec_id.startswith("DEN") or (ct or "").lower().startswith("direct"): return "De Novo"
    ct = (ct or "").strip()
    return f"510(k) {ct}" if ct else "510(k)"

def url_for(rec_id):
    if rec_id.startswith("DEN"): return f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/denovo.cfm?ID={rec_id}"
    return f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID={rec_id}"

out = {}
for r in fda_rows:
    if not r["panel"].lower().startswith("cardio"): continue
    if r["code"] not in ECG_CODES and not NAME_RE.search(r["device"]): continue
    if r["number"] in EXCLUDE: continue
    d = iso(r["date"])
    if d < "2017-01-01": continue
    o = ofda.get(r["number"], {})
    out[r["number"]] = {"id": r["number"], "date": o.get("decision_date") or d, "device": re.sub(r"\s+"," ",o.get("device_name") or r["device"]),
        "company": company(o.get("applicant") or r["company"]), "company_raw": o.get("applicant") or r["company"], "code": r["code"],
        "pathway": pathway(r["number"], o.get("clearance_type")), "panel": "Cardiovascular", "on_fda_ai_list": True,
        "url": url_for(r["number"]), "source": "FDA AI-enabled device list"}
for k in ADD_FROM_OPENFDA:
    o = ofda[k]
    out[k] = {"id": k, "date": o["decision_date"], "device": re.sub(r"\s+"," ",o["device_name"]), "company": company(o["applicant"]), "company_raw": o["applicant"],
        "code": o["product_code"], "pathway": pathway(k, o.get("clearance_type")), "panel": "Cardiovascular", "on_fda_ai_list": False,
        "url": url_for(k), "source": "openFDA 510(k) (not yet on FDA AI list)"}
for m in MANUAL:
    m = dict(m); m["company"] = company(m["company_raw"]); out[m["id"]] = m

missing = []
for rec in out.values():
    cat, sig, note = OV.get(rec["id"], (None, None, None))
    if not cat:
        missing.append(rec["id"]); cat, sig, note = "Rhythm & ECG interpretation", "Unspecified", "Auto-added from FDA's AI-enabled device list; indication category and signal pending curation."
    rec.update({"category": cat, "signal": sig, "note": note, "code_name": CODE_NAMES.get(rec["code"], rec["code"]),
                "ecg_based": not sig.startswith("PPG") and sig != "OVG + PPG"})
recs = sorted(out.values(), key=lambda r: r["date"], reverse=True)
meta = {"built": datetime.date.today().isoformat(), "fda_list_edition": "2026-12-09", "count": len(recs),
        "categories": CATS, "codes": sorted(ECG_CODES)}
json.dump({"meta": meta, "records": recs}, open(sys.argv[3], "w"), indent=1)
print(len(recs), "records; no category override for:", missing)
from collections import Counter
print(Counter(r["category"] for r in recs)); print(Counter(r["pathway"] for r in recs)); print(Counter(r["date"][:4] for r in recs))
