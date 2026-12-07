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
            days.append(c)
        if rnd.random() < .45:   # absence block
            s = rnd.randint(1, n - 6); code = rnd.choice(["U", "U", "U", "ZA", "K"]); ln = 2 if code == "ZA" else rnd.randint(3, 7) if code == "K" else rnd.randint(5, 9)
            for d in range(s, min(n, s + ln) + 1):
                days[d - 1] = code if datetime.date(y, m, d).weekday() < 5 or code == "K" else ""
        if rnd.random() < .3:
            d = rnd.randint(1, n); days[d - 1] = rnd.choice(["FW", "ZK"])
        people.append({"name": name, "info": info, "days": days})
    key = f"{y}-{m:02d}"
    a, b = rnd.sample(NAMES, 2)
    ch = [{"type": "tausch", "a": a, "b": b, "d1": f"{key}-{rnd.randint(3, 13):02d}", "d2": f"{key}-{rnd.randint(14, 26):02d}", "at": f"{key}-01T08:00:00"}]
    plans[key] = {"month": key, "source": "Beispielplan", "people": people, "changes": ch}
json.dump(enc({"role": "demo", "boss": BOSS, "favs": [BOSS, CHEF2], "plans": plans}, PW), open(f"{OUT}/team.enc.json", "w"))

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
