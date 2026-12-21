#!/usr/bin/env python3
"""Weekly refresh: re-pull the FDA AI-enabled device list and openFDA ECG-code 510(k)s, rebuild the dataset
into a temp file, and write data/candidates_<date>.json listing anything new since data/clearances.json.
Network-only step; no LLM. Run: python3 -I scripts/refresh.py
With --apply, rows newly on FDA's AI-enabled list are merged into data/clearances.json (deterministic, no review needed); openFDA-only candidates are never auto-added.
Exit code 0 always; the candidates file carries 'new_fda_list' (authoritative, add after a glance) and
'new_openfda' (unreviewed; decide if AI-ECG) plus a coverage report."""
import json, re, sys, os, time, datetime, urllib.request, subprocess, tempfile
from html.parser import HTMLParser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TODAY = datetime.date.today().isoformat()
UA = {"User-Agent": "Mozilla/5.0"}
coverage = {}

def get(url, timeout=90):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

# 1. FDA AI-enabled device list (HTML table on the page)
class P(HTMLParser):
    def __init__(s): super().__init__(); s.rows=[]; s.row=None; s.cell=None; s.intable=False; s.href=None
    def handle_starttag(s,t,a):
        a=dict(a)
        if t=='table': s.intable=True
        if t=='tr' and s.intable: s.row=[]
        if t in('td','th') and s.row is not None: s.cell=''; s.href=None
        if t=='a' and s.cell is not None and a.get('href'): s.href=a['href']
    def handle_endtag(s,t):
        if t in('td','th') and s.row is not None: s.row.append((s.cell.strip(), s.href)); s.cell=None
        if t=='tr' and s.row is not None:
            if s.row: s.rows.append(s.row)
            s.row=None
        if t=='table': s.intable=False
    def handle_data(s,d):
        if s.cell is not None: s.cell+=d
fda_rows=[]
try:
    html=get("https://www.fda.gov/medical-devices/software-medical-device-samd/artificial-intelligence-enabled-medical-devices").decode("utf-8","replace")
    p=P(); p.feed(html)
    for r in p.rows:
        if len(r)>=6 and re.match(r'^(K|DEN|P|N|BK)\w?\d{5,}',r[1][0]):
            fda_rows.append({'date':r[0][0],'number':r[1][0],'url':r[1][1],'device':r[2][0],'company':r[3][0],'panel':r[4][0],'code':r[5][0]})
    m=re.search(r'datetime="(\d{4}-\d\d-\d\d)',html); edition=m.group(1) if m else "unknown"
    coverage["fda_ai_list"]=f"ok ({len(fda_rows)} rows, edition {edition})"
    if len(fda_rows)>500: json.dump(fda_rows,open(os.path.join(DATA,"fda_ai_list.json"),"w"),indent=0)
except Exception as e:
    coverage["fda_ai_list"]=f"FAILED: {e}"; fda_rows=json.load(open(os.path.join(DATA,"fda_ai_list.json")))

# 2. openFDA 510(k) under ECG product codes (full re-dump keeps the build reproducible)
codes=["DQK","DPS","DXH","MLO","DSI","DRT","MHX","MWJ","DSH","DRG","MXD","QDA","QDB","QYE","SAT","SBQ","SHP","QXO","QNL","QXX","SHS"]
old=json.load(open(os.path.join(DATA,"openfda_510k.json"))); new=dict(old); fails=[]
for pc in codes:
    skip=0
    while True:
        url=f"https://api.fda.gov/device/510k.json?search=product_code:{pc}+AND+decision_date:[2017-01-01+TO+2030-12-31]&limit=1000&skip={skip}"
        try: d=json.loads(get(url))
        except urllib.error.HTTPError as e:
            if e.code!=404: fails.append(pc)
            break
        except Exception as e: fails.append(pc); break
        res=d.get("results",[])
        for x in res: new[x["k_number"]]=x
        skip+=len(res)
        if not res or skip>=d["meta"]["results"]["total"]: break
        time.sleep(0.4)
    time.sleep(0.3)
coverage["openfda_510k"]=f"ok ({len(new)} records)" if not fails else f"PARTIAL, failed codes: {fails}"
json.dump(new,open(os.path.join(DATA,"openfda_510k.json"),"w"))

# 3. Rebuild to temp and diff against the published dataset
cur=json.load(open(os.path.join(DATA,"clearances.json"))); have={r["id"] for r in cur["records"]}
tmp=tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable,"-I",os.path.join(ROOT,"scripts","build_dataset.py"),os.path.join(DATA,"fda_ai_list.json"),os.path.join(DATA,"openfda_510k.json"),tmp],check=True,capture_output=True)
built=json.load(open(tmp))
new_fda=[r for r in built["records"] if r["id"] not in have]
latest=max(r["date"] for r in cur["records"]); since=(datetime.date.fromisoformat(latest)-datetime.timedelta(days=60)).isoformat()
ai=re.compile(r"\bai\b|artificial|algorithm|deep|neural|machine|intelligen|analysis|analytic|automat|detect|classif|notification|cloud|platform|software|rhythm|\becg\b|ekg",re.I)
watch=re.compile(r"eko|heartbeam|pulseai|accurkardia|idoven|cardiomatics|anumana|tempus|fitbit|google|garmin|samsung|withings|oura|biofourmis|infobionic|cardiologs|irhythm|alivecor|apple|bunkerhill|wellysis|implicity|b-secur|vivaquant|peerbridge|physiq|carewell|preventice|boston sci|medtronic|abbott|biotronik|vitalconnect|heartsciences|viz\.|powerful|pathwai|medicalgorithmics|volta|vektor|rhythm ai|ultromics|anumana|whoop|masimo|zoll|ge med|philips",re.I)
new_ofda=[{"id":k,"date":v["decision_date"],"device":v["device_name"],"company":v["applicant"],"code":v["product_code"],
           "pathway":v.get("clearance_type",""),"flag":"likely" if (v["product_code"] in {"QYE","SAT","SBQ","SHP","QXO","SHS","QDA","QDB","QNL","QXX","MLO"} or ai.search(v["device_name"]) or watch.search(v["applicant"])) else "unflagged",
           "url":f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID={k}"}
          for k,v in new.items() if v["decision_date"]>=since and k not in have and k not in {r["id"] for r in new_fda}]
new_ofda.sort(key=lambda r:r["date"],reverse=True)
applied=False
if "--apply" in sys.argv and new_fda:
    built["meta"]["built"]=TODAY
    json.dump(built,open(os.path.join(DATA,"clearances.json"),"w"),indent=1); applied=True
outp=os.path.join(DATA,f"candidates_{TODAY}.json")
json.dump({"run":TODAY,"coverage":coverage,"dataset_latest":latest,"new_fda_list":new_fda,"new_openfda":new_ofda},open(outp,"w"),indent=1)
print(json.dumps({"coverage":coverage,"new_fda_list":len(new_fda),"applied":applied,"new_openfda_likely":sum(r["flag"]=="likely" for r in new_ofda),"new_openfda_total":len(new_ofda),"file":outp},indent=1))
