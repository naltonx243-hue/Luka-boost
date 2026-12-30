import os, sqlite3, hashlib, requests
from datetime import datetime
from flask import Flask, request, redirect, session, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_rdc_2026")
DB = "lukaboost.db"

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def hp(p): return hashlib.sha256(p.encode()).hexdigest()

def init():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, balance REAL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY, api_id INT, plat TEXT, name TEXT, rate REAL);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, uid INT, sname TEXT, link TEXT, qty INT, charge REAL, status TEXT DEFAULT 'En cours', dt TEXT);
    CREATE TABLE IF NOT EXISTS deposits(id INTEGER PRIMARY KEY, uid INT, method TEXT, usd REAL, fc REAL, ref TEXT, status TEXT DEFAULT 'En attente');
    CREATE TABLE IF NOT EXISTS cfg(k TEXT PRIMARY KEY, v TEXT);
    """)
    for k, v in [("rate","2850"),("api_url",""),("api_key",""),("mpesa","+243810000000"),("airtel","+243990000000"),("orange","+243890000000"),("illico","+243800000000"),("wa","243824387288")]:
        c.execute("INSERT OR IGNORE INTO cfg VALUES(?,?)", (k, v))
    if not c.execute("SELECT 1 FROM services").fetchone():
        c.executemany("INSERT INTO services(api_id,plat,name,rate) VALUES(?,?,?,?)", [
            (101,"TikTok","TikTok Vues Ultra-Rapide",0.15),(102,"TikTok","TikTok Likes Haute Qualite",0.85),
            (103,"TikTok","TikTok Abonnes Reels",2.90),(201,"Instagram","Instagram Abonnes Actifs",1.80),
            (202,"Instagram","Instagram Likes Instantane",0.45),(301,"Facebook","Facebook Abonnes Page",2.40),
            (401,"YouTube","YouTube Vues Haute Retention",2.20),(501,"Telegram","Telegram Membres Canal",1.60),
            (601,"X","Twitter (X) Followers",3.10),(701,"WhatsApp","WhatsApp Membres Chaine",4.50)
        ])
    c.commit(); c.close()

init()
def cfg(): return {r["k"]: r["v"] for r in db().execute("SELECT * FROM cfg")}
def me(): return db().execute("SELECT * FROM users WHERE id=?", (session.get("uid",0),)).fetchone()

CSS = """<meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:#f8fafc;color:#0f172a;padding-bottom:50px}a{text-decoration:none;color:inherit}
.top{background:#090d16;color:#fff;padding:14px 16px;display:flex;justify-content:space-between;align-items:center}
.g{color:#22c55e}.box{max-width:460px;margin:auto;padding:16px}
.card{background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;margin-bottom:14px;box-shadow:0 4px 16px rgba(0,0,0,.04)}
.btn{display:block;width:100%;padding:13px;border-radius:12px;font-weight:800;font-size:15px;border:none;cursor:pointer;text-align:center}
.bg-g{background:#22c55e;color:#fff}.bg-grad{background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff}
input,select{width:100%;padding:12px;border-radius:10px;border:1px solid #cbd5e1;margin:6px 0 12px;font-size:14px}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.al{padding:11px;border-radius:10px;background:#dcfce7;color:#166534;font-weight:700;font-size:13px;margin-bottom:12px}
.wa{position:fixed;right:16px;bottom:16px;background:#22c55e;color:#fff;padding:12px 16px;border-radius:99px;font-weight:900;box-shadow:0 6px 18px rgba(34,197,94,.4)}
</style>"""

HOME = CSS + """<div class="top"><b>🚀 Luka-<span class="g">Boost</span></b><a href="#auth" class="g" style="font-weight:800">Connexion</a></div>
<div class="box"><div style="text-align:center;margin:14px 0 20px"><span style="background:#dcfce7;color:#15803d;padding:5px 12px;border-radius:99px;font-size:11px;font-weight:800">PANEL SMM RDC & AFRIQUE</span>
<h1 style="font-size:26px;margin:10px 0">Boostez vos Reseaux <span class="g">Rapidement</span></h1>
<p style="color:#64748b;font-size:14px">TikTok, Instagram, Facebook, YouTube & WhatsApp. Paiement M-Pesa, Airtel, Orange & Illicocash.</p></div>
<div class="card" id="auth"><h3 style="margin-bottom:10px">Connexion / Inscription</h3>
<form method="POST" action="/auth"><input name="u" placeholder="Nom d'utilisateur" required><input type="password" name="p" placeholder="Mot de passe" required>
<div class="g2"><button name="act" value="in" class="btn bg-g">Connexion</button><button name="act" value="up" class="btn" style="background:#0f172a;color:#fff">S'inscrire</button></div></form></div>
<div class="card"><h3 style="margin-bottom:10px">Nos Tarifs (1$ = {{ c.rate }} FC)</h3>
{% for s in svs %}<div style="border-bottom:1px solid #f1f5f9;padding:8px 0;font-size:13px"><b>[{{ s.plat }}]</b> {{ s.name }}<br><span class="g" style="font-weight:800">${{ "%.2f"|format(s.rate) }}/1000 ({{ "{:,.0f}".format(s.rate*(c.rate|float)) }} FC)</span></div>{% endfor %}</div>
</div><a href="https://wa.me{{ c.wa }}" class="wa">WhatsApp Support</a>"""

DASH = CSS + """<div class="top"><b>🚀 Luka-<span class="g">Boost</span></b><a href="/out" style="color:#f87171;font-size:13px;font-weight:800">Quitter</a></div>
<div class="box">{% if m %}<div class="al">{{ m }}</div>{% endif %}
<div class="g2"><div class="card"><small>Client</small><br><b>{{ u.username }}</b></div><div class="card"><small>Solde</small><br><b>${{ "%.2f"|format(u.balance) }}</b> <span class="g" style="font-size:12px">({{ "{:,.0f}".format(u.balance*(c.rate|float)) }} FC)</span></div></div>
<div class="card"><h3 style="margin-bottom:10px">Nouvelle Commande</h3><form method="POST" action="/order">
<select name="sid" id="sv" onchange="cp()">{% for s in svs %}<option value="{{ s.id }}" data-r="{{ s.rate }}">[{{ s.plat }}] {{ s.name }} (${{ "%.2f"|format(s.rate) }}/1k)</option>{% endfor %}</select>
<input type="url" name="link" placeholder="Lien de la video ou du profil (https://...)" required>
<input type="number" name="qty" id="qt" value="1000" min="10" oninput="cp()" required>
<div style="display:flex;justify-content:space-between;font-weight:900;margin-bottom:12px"><span id="pu">$ 0.00</span><span id="pf" class="g">0 FC</span></div>
<button class="btn bg-grad">Lancer la Commande</button></form></div>
<div class="card" style="background:#090d16;color:#fff"><h3 style="margin-bottom:8px">Recharger (Mobile Money RDC)</h3>
<p style="font-size:12px;color:#94a3b8;margin-bottom:10px">M-Pesa: {{ c.mpesa }} • Airtel: {{ c.airtel }}<br>Orange: {{ c.orange }} • Illicocash: {{ c.illico }}</p>
<form method="POST" action="/dep"><select name="mt"><option>M-Pesa RDC</option><option>Airtel Money RDC</option><option>Orange Money RDC</option><option>Illicocash RDC</option></select>
<input type="number" step="0.5" min="1" name="usd" placeholder="Montant en USD ($)" required><input name="ref" placeholder="ID Transaction ou votre numero" required>
<button class="btn bg-g">Confirmer le Depot</button></form></div>
<div class="card"><h3 style="margin-bottom:8px">Mes Commandes ({{ ords|length }})</h3>{% for o in ords %}<div style="border-bottom:1px solid #f1f5f9;padding:8px 0;font-size:13px"><b>#{{ o.id }} {{ o.sname }}</b><br>Qte: {{ o.qty }} • ${{ "%.2f"|format(o.charge) }} • <span class="g">{{ o.status }}</span></div>{% else %}Aucune commande.{% endfor %}</div>
</div><a href="https://wa.me{{ c.wa }}" class="wa">WhatsApp</a>
<script>const rf={{ c.rate|float }};function cp(){let s=document.getElementById('sv'),u=(s.options[s.selectedIndex].dataset.r*document.getElementById('qt').value)/1000;document.getElementById('pu').innerText='$ '+u.toFixed(3);document.getElementById('pf').innerText=Math.round(u*rf).toLocaleString()+' FC'}cp()</script>"""

ADM = CSS + """<div class="box">{% if not ok %}<form method="POST" class="card"><h3>Admin Luka-Boost</h3><input name="u" placeholder="Admin" required><input type="password" name="p" placeholder="Mot de passe" required><button class="btn bg-grad">Entrer</button></form>
{% else %}<div class="card"><h3>Depots RDC a Valider</h3>{% for d in deps %}<div style="border-bottom:1px solid #eee;padding:8px 0;font-size:13px"><b>{{ d.username }}</b> • {{ d.method }} • ${{ d.usd }} ({{ "{:,.0f}".format(d.fc) }} FC) • Ref: {{ d.ref }} [{{ d.status }}] {% if d.status=='En attente' %}<a href="/adm/ok/{{ d.id }}" class="g" style="font-weight:900">[VALIDER]</a>{% endif %}</div>{% endfor %}</div>
<form method="POST" action="/adm/cfg" class="card"><h3>Reglages API & RDC</h3><input name="api_url" value="{{ c.api_url }}" placeholder="URL API"><input name="api_key" value="{{ c.api_key }}" placeholder="Cle API"><input name="rate" value="{{ c.rate }}" placeholder="Taux 1$ en FC"><input name="mpesa" value="{{ c.mpesa }}"><input name="airtel" value="{{ c.airtel }}"><input name="orange" value="{{ c.orange }}"><input name="illico" value="{{ c.illico }}"><button class="btn bg-grad">Enregistrer</button></form>
<a href="/adm/imp" class="btn bg-g">Importer Services API</a>{% endif %}</div>"""

@app.route("/")
def index(): return redirect("/dashboard") if me() else render_template_string(HOME, c=cfg(), svs=db().execute("SELECT * FROM services").fetchall())

@app.route("/auth", methods=["POST"])
def auth():
    u, p, con = request.form["u"].strip(), hp(request.form["p"]), db()
    if request.form["act"]=="up":
        try: con.execute("INSERT INTO users(username,password) VALUES(?,?)",(u,p)); con.commit()
        except: return "Nom deja utilise. <a href='/'>Retour</a>"
    usr = con.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p)).fetchone()
    if usr: session["uid"]=usr["id"]; return redirect("/dashboard")
    return "Identifiants incorrects. <a href='/'>Retour</a>"

@app.route("/out")
def out(): session.clear(); return redirect("/")

@app.route("/dashboard")
def dash():
    u = me()
    if not u: return redirect("/")
    con = db(); return render_template_string(DASH, u=u, c=cfg(), svs=con.execute("SELECT * FROM services").fetchall(), ords=con.execute("SELECT * FROM orders WHERE uid=? ORDER BY id DESC",(u["id"],)).fetchall(), m=request.args.get("m"))

@app.route("/order", methods=["POST"])
def order():
    u, con = me(), db(); s = con.execute("SELECT * FROM services WHERE id=?",(request.form["sid"],)).fetchone(); q = int(request.form["qty"]); ch = round((s["rate"]*q)/1000,4)
    if not u or u["balance"]<ch: return redirect("/dashboard?m=Solde+insuffisant+!+Rechargez+votre+compte.")
    c = cfg()
    if c["api_url"] and c["api_key"]:
        try: requests.post(c["api_url"],data={"key":c["api_key"],"action":"add","service":s["api_id"],"link":request.form["link"],"quantity":q},timeout=6)
        except: pass
    con.execute("UPDATE users SET balance=balance-? WHERE id=?",(ch,u["id"])); con.execute("INSERT INTO orders(uid,sname,link,qty,charge,dt) VALUES(?,?,?,?,?,?)",(u["id"],s["name"],request.form["link"],q,ch,datetime.now().strftime("%d/%m %H:%M"))); con.commit()
    return redirect("/dashboard?m=Commande+lancee+avec+succes+!")

@app.route("/dep", methods=["POST"])
def dep():
    u, usd, con = me(), float(request.form["usd"]), db()
    con.execute("INSERT INTO deposits(uid,method,usd,fc,ref) VALUES(?,?,?,?,?)",(u["id"],request.form["mt"],usd,usd*float(cfg()["rate"]),request.form["ref"])); con.commit()
    return redirect("/dashboard?m=Depot+enregistre.+Validation+en+cours.")

@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method=="POST" and request.form["u"]==os.environ.get("ADMIN_USER","admin") and request.form["p"]==os.environ.get("ADMIN_PASS","admin123"): session["adm"]=1
    if not session.get("adm"): return render_template_string(ADM, ok=False)
    return render_template_string(ADM, ok=True, c=cfg(), deps=db().execute("SELECT d.*,u.username FROM deposits d JOIN users u ON d.uid=u.id ORDER BY d.id DESC").fetchall())

@app.route("/adm/ok/<int:i>")
def adm_ok(i):
    if session.get("adm"):
        con = db(); d = con.execute("SELECT * FROM deposits WHERE id=?",(i,)).fetchone()
        if d and d["status"]=="En attente": con.execute("UPDATE deposits SET status='Valide' WHERE id=?",(i,)); con.execute("UPDATE users SET balance=balance+? WHERE id=?",(d["usd"],d["uid"])); con.commit()
    return redirect("/admin")

@app.route("/adm/cfg", methods=["POST"])
def adm_cfg():
    if session.get("adm"):
        con = db(); [con.execute("INSERT OR REPLACE INTO cfg VALUES(?,?)",(k,request.form.get(k,""))) for k in ["api_url","api_key","rate","mpesa","airtel","orange","illico"]]; con.commit()
    return redirect("/admin")

@app.route("/adm/imp")
def adm_imp():
    c = cfg()
    if session.get("adm") and c["api_url"]:
        try:
            data = requests.post(c["api_url"],data={"key":c["api_key"],"action":"services"},timeout=12).json(); con = db(); con.execute("DELETE FROM services")
            for x in data[:200]:
                cat = x.get("category",""); pl = "TikTok" if "tiktok" in cat.lower() else "Instagram" if "insta" in cat.lower() else "Facebook" if "face" in cat.lower() else "YouTube" if "you" in cat.lower() else "Telegram" if "tele" in cat.lower() else "X" if "twit" in cat.lower() else "WhatsApp" if "whats" in cat.lower() else "Autres"
                con.execute("INSERT INTO services(api_id,plat,name,rate) VALUES(?,?,?,?)",(x.get("service"),pl,x.get("name"),round(float(x.get("rate",1))*1.3,4)))
            con.commit()
        except: pass
    return redirect("/admin")

if __name__=="__main__": app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
