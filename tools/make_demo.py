# Builds the public demo (/demo/) from the real app: invented people, demo password "demo".
# usage (from repo root): python3 -I tools/make_demo.py
import json, os, re, base64, random, calendar, datetime, hashlib, shutil
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "demo")
PW, ITER = "demo", 310000
os.makedirs(OUT, exist_ok=True)

def enc(obj, pw):
    salt, iv = os.urandom(16), os.urandom(12)
    key = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER, 32)
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), None)
    b = lambda v: base64.b64encode(v).decode()
    return {"v": 1, "kdf": "PBKDF2-SHA256", "iter": ITER, "salt": b(salt), "iv": b(iv), "ct": b(ct)}

# ---- invented people, plausible patterns ----
rnd = random.Random(7)
NAMES = ["Berger, Anna", "Novak, Ivan", "Huber, Sabine", "Kovac, Mira", "Gruber, Lukas", "Yilmaz, Elif", "Petrovic, Dragana",
         "Wagner, Thomas", "Hofer, Julia", "Demir, Ayse", "Pichler, Markus", "Babic, Jelena", "Steiner, Eva", "Kaya, Mehmet",
         "Moser, Claudia", "Jovanovic, Nada", "Bauer, Stefan", "Lang, Petra", "Simic, Goran", "Fuchs, Martina", "Ortner, Lena"]
CHEF2 = "Leitner, Paul"           # has I6 on some days
BOSS = "Brandstätter, Karin"      # Chef Mo-Fr, not in the plan
SPECIAL = {"Lang, Petra": "A2", "Fuchs, Martina": "C2"}
INFO = ["100%", "100%", "75%", "100%", "50%", "100%", "75%"]
def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    mm = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * mm + 114) // 31; da = (h + l - 7 * mm + 114) % 31 + 1
    return datetime.date(y, mo, da)
HOL = set()
for _y in (2026, 2027):
    for _m, _d in [(1, 1), (1, 6), (5, 1), (8, 15), (10, 26), (11, 1), (12, 8), (12, 25), (12, 26)]:
        HOL.add(datetime.date(_y, _m, _d))
    for _o in (1, 39, 50, 60):
        HOL.add(easter(_y) + datetime.timedelta(days=_o))
MONTHS = [(2026, m) for m in (10, 11, 12)] + [(2027, m) for m in range(1, 13)]
plans = {}
for (y, m) in MONTHS:
    n = calendar.monthrange(y, m)[1]
    people = []
    for i, name in enumerate([CHEF2] + NAMES):
        info = "100%" if i == 0 else INFO[i % len(INFO)]
        rate = {"100%": .72, "75%": .55, "50%": .38}[info]
        days = []
        for d in range(1, n + 1):
            wd = datetime.date(y, m, d).weekday()
            if i == 0:
                c = "I6" if (wd < 5 and rnd.random() < .25) or (wd >= 5 and rnd.random() < .5) else ""
            elif name in SPECIAL:
                c = SPECIAL[name] if wd < 5 and rnd.random() < .8 else ""
            else:
                p = rate * (.6 if wd >= 5 else 1)
                c = ("LD" if rnd.random() < .18 else "I9a") if rnd.random() < p else ""
            days.append({"I6": "L", "LD": "F", "I9a": "T", "A2": "S", "C2": "S"}.get(c, c))
        if rnd.random() < .45:   # absence block
            s = rnd.randint(1, n - 6); code = rnd.choice(["U", "U", "U", "ZA", "K"]); ln = 2 if code == "ZA" else rnd.randint(3, 7) if code == "K" else rnd.randint(5, 9)
            for d in range(s, min(n, s + ln) + 1):
                days[d - 1] = code if datetime.date(y, m, d).weekday() < 5 or code == "K" else ""
        if rnd.random() < .3:
            d = rnd.randint(1, n); days[d - 1] = rnd.choice(["FW", "ZK"])
        people.append({"name": name, "info": info, "days": days})
    # the head (Leitung) is a normal row in the demo: L on workdays when Leitner has no L
    lead = people[0]["days"]
    bd = []
    for d in range(1, n + 1):
        t = datetime.date(y, m, d)
        bd.append("L" if t.weekday() < 5 and t not in HOL and lead[d - 1] != "L" else "")
    if rnd.random() < .25:
        s0 = rnd.randint(1, n - 6)
        for d in range(s0, min(n, s0 + 6) + 1):
            if datetime.date(y, m, d).weekday() < 5 and datetime.date(y, m, d) not in HOL:
                bd[d - 1] = "U"; lead[d - 1] = "L"
    people.insert(0, {"name": BOSS, "info": "100%", "days": bd})
    key = f"{y}-{m:02d}"
    a, b = rnd.sample(NAMES, 2)
    ch = [{"type": "tausch", "a": a, "b": b, "d1": f"{key}-{rnd.randint(3, 13):02d}", "d2": f"{key}-{rnd.randint(14, 26):02d}", "at": f"{key}-01T08:00:00"}]
    plans[key] = {"month": key, "source": "Beispielplan", "people": people, "changes": ch}
json.dump(enc({"role": "demo", "boss": "", "favs": [BOSS, CHEF2], "plans": plans}, PW), open(f"{OUT}/team.enc.json", "w"))

# ---- app shell: copy of the real app, own storage keys, own cache, shared menu ----
h = open(f"{ROOT}/index.html", encoding="utf-8").read()
def sub(old, new, count=1):
    global h
    assert h.count(old) == count, (old, h.count(old))
    h = h.replace(old, new)
sub("<title>BandPlan</title>", "<title>Klinik Dienstplan</title>")
sub('content="BandPlan"', 'content="Dienstplan"')
sub('<div class="brand">BandPlan ', '<div class="brand"><span class="bn"><small>Klinik</small>Dienstplan</span> ')
sub("Mein BandPlan", "Mein Dienstplan")
sub("<h1>BandPlan</h1><p>Dienstplan · Bitte Passwort eingeben</p>",
    '<h1>Klinik Dienstplan</h1><p>Demo mit erfundenen Namen</p><p class="demoPw">Demo-Passwort: <b>demo</b></p>')
sub('getJSON("menu.json")', 'getJSON("../menu.json")', 2)
sub("localStorage.getItem(k)", 'localStorage.getItem("demo-"+k)')
sub("localStorage.removeItem(k):localStorage.setItem(k,v)", 'localStorage.removeItem("demo-"+k):localStorage.setItem("demo-"+k,v)')
sub("</style>", ".bn{display:flex;flex-direction:column;line-height:1.02}.bn small{font-size:10.5px;font-weight:700;color:var(--mut);letter-spacing:.12em;text-transform:uppercase}.gate h1{font-size:31px}.brand{gap:6px;padding-right:10px;flex:none}.brand .pill{font-size:10px;padding:3px 7px;flex:none;white-space:nowrap}@media(max-width:380px){.brand .pill{display:none}.brand{font-size:18px;padding-right:2px}}.gate p:has(+.demoPw){margin-bottom:12px}.gate .demoPw{margin:0 0 22px;padding:8px 14px;border-radius:10px;background:color-mix(in srgb,#2d6ae0 16%,transparent);color:#9dbcff;font-size:15px}.gate .demoPw b{color:#fff;letter-spacing:.5px}\n</style>")
sub('ls.set("bp-key",null);location.reload()', 'ls.set("bp-key",null);ls.set("bp-me-demo",null);location.reload()')
# readable shift names and times for the demo
sub('const CODES={I9a:"Dienst I9a",I6:"Dienst I6",LD:"Dienst LD",A2:"Sonderdienst A2",C2:"Sonderdienst C2",I2:"Sonderdienst I2",',
    'const CODES={L:"Leitung",F:"Frühdienst",T:"Tagdienst",S:"Sonderdienst",')
sub('const SNAME={I9a:"Normaler Dienst",I6:"Chef",LD:"Frühdienst",A2:"Sonderdienst",C2:"Sonderdienst",I2:"Sonderdienst"},TIMES={I9a:"7:00–15:20",I6:"6:30–14:50",LD:"5:00–12:20"};',
    'const SNAME={L:"Leitung",F:"Frühdienst",T:"Tagdienst",S:"Sonderdienst"},TIMES={L:"6:30–14:50",F:"5:00–12:20",T:"7:00–15:20",S:"8:00–12:00"};')
sub('</style>', ':root{--c-L:var(--c-I6);--c-F:var(--c-LD);--c-T:var(--c-I9a);--c-S:var(--c-A2)}\n</style>')
sub('(x.days[d-1]||"").trim()==="I6")};', '(x.days[d-1]||"").trim()==="L")};')
sub('--c-I6)"><div class="big"><b>Chef</b><small>Mo–Fr</small>', '--c-L)"><div class="big"><b>L</b><small>Mo–Fr</small>')
sub('(isTd?"Heute Chef":"Chef")+" · "+TIMES.I6', '(isTd?"Heute Leitung":"Leitung")+" · "+TIMES.L')
sub('(isTd?"Heute hat jemand anderer I6":"Jemand anderer hat I6")', '(isTd?"Heute hat jemand anderer die Leitung":"Jemand anderer hat die Leitung")')
sub('if(!groups.I6&&bossExtra(month,day,p))groups.I6=', 'if(!groups.L&&bossExtra(month,day,p))groups.L=')
sub('const ord=c=>c==="I6"?-1', 'const ord=c=>c==="L"?-1')
sub('grp(c,c==="I6"?"slim":"")', 'grp(c,c==="L"?"slim":"")')
sub(':c==="I6"?esc(SNAME[c]):', ':c==="L"?esc(SNAME[c]):')
sub('steht nicht im Dienstplan. Mo–Fr Chef, wenn niemand I6 hat.', 'steht nicht im Dienstplan. Mo–Fr in der Leitung, wenn sonst niemand eingeteilt ist.')
sub('if(BOSS())used.add("I6");', 'if(BOSS())used.add("L");')
sub('mit, wenn niemand I6 hat.</p>', 'mit, wenn sonst niemand die Leitung hat.</p>')
assert "I6" not in h.replace("--c-I6", ""), [l for l in h.splitlines() if "I6" in l.replace("--c-I6","")][:3]
# ---- demo-only features (the private app stays unchanged) ----
DEMO_EXTRA = [('function newsCard(){\n  const me=getMe();if(!me)return "";\n  const cur=snapMe(me);let seen=null;try{seen=JSON.parse(ls.get(seenKey())||"null")}catch(e){}\n  if(!seen||seen.name!==me||!seen.m){ls.set(seenKey(),JSON.stringify(cur));return ""}\n  const items=[];\n  Object.keys(cur.m).sort().forEach(k=>{if(k<todayKey)return;const a=seen.m[k],b=cur.m[k];\n    if(!a){items.push(`Neuer Plan: <b>${MON[+k.slice(5)-1]} ${k.slice(0,4)}</b>`);return}\n    b.forEach((c,i)=>{const d=dk(k,i+1);if(d<todayStr||(a[i]||"")===c)return;\n      items.push(`${i+1}.${+k.slice(5)}.: <s>${esc(a[i]||"frei")}</s> → <b>${esc(c||"frei")}</b>`)})});\n  if(!items.length){ls.set(seenKey(),JSON.stringify(cur));return ""}\n  const more=items.length>4?`<li class="mo">+ ${items.length-4} weitere</li>`:"";\n  return `<div class="news" role="status"><div class="nh"><b>🔔 Neu seit deinem letzten Besuch</b><button id="newsOk">Gesehen</button></div><ul>${items.slice(0,4).map(x=>`<li>${x}</li>`).join("")}${more}</ul></div>`}\n', 'function newsItems(){\n  const me=getMe();if(!me)return [];\n  const cur=snapMe(me);let seen=null;try{seen=JSON.parse(ls.get(seenKey())||"null")}catch(e){}\n  if(!seen||seen.name!==me||!seen.m){ls.set(seenKey(),JSON.stringify(cur));return []}\n  const items=[],WD=["So","Mo","Di","Mi","Do","Fr","Sa"];\n  Object.keys(cur.m).sort().forEach(k=>{if(k<todayKey)return;const a=seen.m[k],b=cur.m[k];\n    if(!a){items.push(`Neuer Plan: <b>${MON[+k.slice(5)-1]} ${k.slice(0,4)}</b>`);return}\n    b.forEach((c,i)=>{const d=dk(k,i+1);if(d<todayStr||(a[i]||"")===c)return;\n      items.push(`${WD[dt(k,i+1).getDay()]} ${i+1}.${+k.slice(5)}.: <s>${esc(a[i]||"frei")}</s> → <b>${esc(c||"frei")}</b>`)})});\n  if(!items.length)ls.set(seenKey(),JSON.stringify(cur));\n  return items}\nfunction newsCard(){const items=newsItems();if(!items.length)return "";\n  const more=items.length>4?`<li class="mo">+ ${items.length-4} weitere</li>`:"";\n  return `<div class="news" role="status"><div class="nh"><b>🔔 Neu seit deinem letzten Besuch</b><button id="newsOk">Gesehen</button></div><ul>${items.slice(0,4).map(x=>`<li>${x}</li>`).join("")}${more}</ul></div>`}\n'), ('function render(){renderTop();', 'function render(){renderTop();{const tb=document.querySelector(\'.tabs button[data-mode="day"]\');if(tb)tb.classList.toggle("dot",mode!=="day"&&newsItems().length>0)}'), ('.tabs svg{', '.tabs button.dot{position:relative}.tabs button.dot::after{content:"";position:absolute;top:5px;left:calc(50% + 7px);width:10px;height:10px;border-radius:50%;background:var(--red);box-shadow:0 0 0 2px var(--bg)}\n.tabs svg{')]
for _a, _b in DEMO_EXTRA:
    sub(_a, _b)
open(f"{OUT}/index.html", "w", encoding="utf-8").write(h)

sw = open(f"{ROOT}/sw.js").read()
sw = re.sub(r'const V="bp-v\d+"', 'const V="bpd-v1"', sw)
sw = sw.replace("ks.filter(k=>k!==V)", 'ks.filter(k=>k.startsWith("bpd-")&&k!==V)')
sw = sw.replace("// BandPlan offline cache", "// Offline cache")
assert 'bpd-v1' in sw and 'startsWith("bpd-")' in sw
open(f"{OUT}/sw.js", "w").write("// Demo copy of the service worker (only touches its own bpd- caches)\n" + sw)

man = json.load(open(f"{ROOT}/manifest.webmanifest"))
man.update(name="Klinik Dienstplan", short_name="Dienstplan")
json.dump(man, open(f"{OUT}/manifest.webmanifest", "w"), ensure_ascii=False)
for d in ("icons", "fonts"):
    shutil.copytree(f"{ROOT}/{d}", f"{OUT}/{d}", dirs_exist_ok=True)
# own "KD" icon in the same style as the real one
from PIL import Image, ImageDraw, ImageFont
def icon(size, pad=0):
    S = 1024; im = Image.new("RGB", (S, S)); dr = ImageDraw.Draw(im)
    for y in range(S):
        t = y / (S - 1); dr.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip((26, 37, 49), (15, 20, 25))))
    sc = 1 - pad
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", int(430 * sc))
    bb = dr.textbbox((0, 0), "KD", font=f); w, h = bb[2] - bb[0], bb[3] - bb[1]
    top = S / 2 - (h + 140 * sc) / 2
    dr.text((S / 2 - w / 2 - bb[0], top - bb[1]), "KD", font=f, fill=(238, 242, 245))
    cy, r, gap = top + h + 112 * sc, 34 * sc, 106 * sc
    for i, c in enumerate([(107, 156, 255), (255, 162, 87), (169, 139, 255), (63, 197, 126)]):
        cx = S / 2 + (i - 1.5) * gap; dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    return im.resize((size, size), Image.LANCZOS)
for name, size, pad in [("icon-512.png", 512, 0), ("icon-192.png", 192, 0), ("apple-touch-icon.png", 180, 0), ("maskable-512.png", 512, .2)]:
    icon(size, pad).save(f"{OUT}/icons/{name}")
print("demo ok:", sorted(plans)[0], "…", sorted(plans)[-1])
