import os, sqlite3, hashlib, requests
from datetime import datetime
from flask import Flask, request, redirect, session, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_rdc_2026")
DB = "lukaboost.db"

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def hp(p): return hashlib.sha256(p.encode()).hexdigest()

def init():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, email TEXT UNIQUE, password TEXT, balance REAL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY, api_id INT, plat TEXT, name TEXT, rate REAL, min_q INT DEFAULT 10, max_q INT DEFAULT 500000);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, uid INT, sname TEXT, link TEXT, qty INT, charge REAL, status TEXT DEFAULT 'En cours', dt TEXT);
    CREATE TABLE IF NOT EXISTS deposits(id INTEGER PRIMARY KEY, uid INT, method TEXT, usd REAL, fc REAL, ref TEXT, status TEXT DEFAULT 'En attente', dt TEXT);
    CREATE TABLE IF NOT EXISTS cfg(k TEXT PRIMARY KEY, v TEXT);
    """)
    for k, v in [("rate","2850"),("margin","30"),("api_url",""),("api_key",""),("mpesa","+243810000000"),("airtel","+243990000000"),("orange","+243890000000"),("illico","+243800000000"),("wa","243824387288")]:
        c.execute("INSERT OR IGNORE INTO cfg VALUES(?,?)", (k, v))
    if not c.execute("SELECT 1 FROM services").fetchone():
        svs = [(101,"TikTok","TikTok Vues Ultra-Rapide (Monetisable)",0.15),(102,"TikTok","TikTok Likes Haute Qualite",0.85),(103,"TikTok","TikTok Abonnes Reels Garanti",2.90),(201,"Instagram","Instagram Abonnes Actifs HQ",1.80),(202,"Instagram","Instagram Likes Instantane",0.45),(301,"Facebook","Facebook Abonnes Page + Likes",2.40),(401,"YouTube","YouTube Vues Haute Retention",2.20),(402,"YouTube","YouTube Abonnes Sans Chute",8.50),(501,"Telegram","Telegram Membres Canal/Groupe",1.60),(601,"X","Twitter (X) Followers HQ",3.10),(701,"WhatsApp","WhatsApp Membres Chaine",4.50)]
        c.executemany("INSERT INTO services(api_id,plat,name,rate) VALUES(?,?,?,?)", svs)
    c.commit(); c.close()

init()
def cfg(): return {r["k"]: r["v"] for r in db().execute("SELECT * FROM cfg")}
def me(): return db().execute("SELECT * FROM users WHERE id=?", (session.get("uid",0),)).fetchone()

CSS = """<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{--bg:#f8fafc;--card:#fff;--txt:#0f172a;--mut:#64748b;--bd:#e2e8f0;--gr:#22c55e;--grad:linear-gradient(90deg,#f59e0b,#22c55e);--in:#f1f5f9}
body.dark{--bg:#090d16;--card:#111827;--txt:#f8fafc;--mut:#94a3b8;--bd:#1f2937;--in:#1e293b}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:var(--bg);color:var(--txt);padding-bottom:40px}a{text-decoration:none;color:inherit}
.box{max-width:480px;margin:auto;padding:0 15px}.top{background:var(--card);border-bottom:1px solid var(--bd);padding:12px 16px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:20}
.logo{font-weight:900;font-size:20px;display:flex;align-items:center;gap:8px}.ico{background:#0f172a;color:#facc15;padding:5px 9px;border-radius:9px;font-size:14px}
.pill{display:inline-block;padding:6px 14px;border-radius:99px;background:#dcfce7;color:#15803d;font-size:11px;font-weight:800;margin-bottom:10px}
h1{font-size:28px;font-weight:900;line-height:1.2;margin-bottom:12px}.g{color:#22c55e}
.card{background:var(--card);border:1px solid var(--bd);border-radius:20px;padding:20px;margin-bottom:14px;box-shadow:0 4px 20px rgba(0,0,0,.04)}
.btn{display:block;width:100%;padding:14px;border-radius:99px;font-weight:800;font-size:15px;border:none;cursor:pointer;text-align:center}
.bg-g{background:linear-gradient(135deg,#4ade80,#22c55e);color:#fff}.bg-d{background:#0f172a;color:#fff}.bg-grad{background:var(--grad);color:#fff;border-radius:14px}
input,select{width:100%;padding:12px;border-radius:12px;border:1px solid var(--bd);background:var(--in);color:var(--txt);margin:5px 0 12px;font-size:14px;outline:none}
label{font-size:12px;font-weight:700;display:block;text-align:left}.g2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.g4{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-bottom:14px}
.net{background:#0f172a;color:#fff;padding:10px 4px;border-radius:12px;text-align:center;font-size:11px;font-weight:800;cursor:pointer;border:2px solid transparent}.net.act{border-color:#22c55e}
.pay{background:#fff;color:#0f172a;padding:14px;border-radius:16px;text-align:center;cursor:pointer;border:2.5px solid transparent;position:relative}.pay.sel{border-color:#22c55e}
.tag{position:absolute;top:6px;right:6px;background:#e0f2fe;color:#0284c7;font-size:9px;font-weight:800;padding:2px 6px;border-radius:5px}
.drawer{position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:50;display:none}.drawer.open{display:block}
.panel{width:270px;height:100%;background:#090d16;color:#fff;padding:18px;position:relative}
.rib{position:absolute;top:14px;right:-26px;background:var(--grad);font-size:9px;font-weight:900;padding:3px 28px;transform:rotate(45deg)}
.al{padding:12px;border-radius:12px;background:#dcfce7;color:#166534;font-size:13px;font-weight:700;margin-bottom:12px}.al.e{background:#fee2e2;color:#991b1b}
.wa{position:fixed;right:16px;bottom:18px;background:#22c55e;color:#fff;width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:900;box-shadow:0 6px 20px rgba(34,197,94,.4)}
footer{background:#090d16;color:#94a3b8;padding:30px 16px;margin-top:24px;font-size:13px}</style>"""

HOME = CSS + """<div class="top"><a href="/" class="logo"><span class="ico">🚀</span>Luka-<span class="g">Boost</span></a><a href="{{ '/dashboard' if u else '/reg' }}" class="btn bg-d" style="width:auto;padding:8px 16px;font-size:13px">{{ 'Dashboard' if u else "S'inscrire" }}</a></div>
<div class="box" style="text-align:center;padding-top:24px">{% if m %}<div class="al {{ 'e' if e else '' }}">{{ m }}</div>{% endif %}
<span class="pill">🛡️ PANEL SECURISE ET FIABLE</span><h1>Fournisseur SMM Panel <span class="g">Fiable & Ultra-Rapide</span></h1>
<p style="color:var(--mut);font-size:14px;margin-bottom:18px">Propulsez vos reseaux sociaux en RDC et en Afrique. Paiement Mobile Money instantane.</p>
<div style="display:flex;flex-direction:column;gap:10px;margin-bottom:24px"><a href="/reg" class="btn bg-g">Creer un Compte</a><a href="#svs" class="btn bg-d">Voir Nos Services</a></div>
<div class="card"><h2>Espace Client</h2><p style="color:var(--mut);font-size:13px;margin-bottom:14px">Connectez-vous a votre tableau de bord</p>
<form method="POST" action="/login"><input name="u" placeholder="Utilisateur ou Email" required><input type="password" name="p" placeholder="Mot de passe" required><button class="btn bg-g" style="border-radius:14px">Se Connecter</button></form>
<p style="margin-top:12px;font-size:13px">Pas encore de compte ? <a href="/reg" class="g" style="font-weight:800">S'inscrire</a></p></div>
<div class="g2"><div class="card"><div style="font-size:24px;font-weight:900">25,400+</div><div style="font-size:11px;color:var(--mut)">UTILISATEURS</div></div><div class="card"><div style="font-size:24px;font-weight:900;color:#f59e0b">4,850+</div><div style="font-size:11px;color:var(--mut)">SERVICES</div></div></div>
<div class="card"><h3>Comment Ca Marche</h3><p style="color:var(--mut);font-size:13px;margin-top:8px">1. Inscription rapide • 2. Recharge M-Pesa, Airtel, Orange, Illicocash • 3. Collez votre lien • 4. Livraison immediate 24/7.</p></div>
<div class="card" id="svs" style="text-align:left"><h3 style="margin-bottom:10px">Catalogue Services RDC</h3>{% for s in svs %}<div style="border-bottom:1px solid var(--bd);padding:8px 0;font-size:13px"><b>[{{ s.plat }}]</b> {{ s.name }}<br><span class="g" style="font-weight:800">${{ "%.2f"|format(s.rate) }}/1000 ({{ "{:,.0f}".format(s.rate*(c.rate|float)) }} FC)</span></div>{% endfor %}</div>
</div><footer><div class="box"><b style="color:#fff;font-size:18px">Luka-<span class="g">Boost</span>.</b><p style="margin:8px 0">Congo Kinshasa (RDC) • Support WhatsApp +{{ c.wa }}</p><a href="/admin">Administration</a></div></footer><a href="https://wa.me{{ c.wa }}" class="wa">WA</a>"""

REG = CSS + """<div class="top"><a href="/" class="logo"><span class="ico">🚀</span>Luka-<span class="g">Boost</span></a><a href="/" class="g" style="font-weight:800">Connexion</a></div>
<div class="box" style="padding-top:24px"><h2 style="margin-bottom:14px">S'inscrire maintenant</h2>{% if m %}<div class="al e">{{ m }}</div>{% endif %}
<form method="POST" class="card"><label>Utilisateur</label><input name="u" required><label>Email</label><input type="email" name="em" required><label>Mot de passe</label><input type="password" name="p" required><button class="btn bg-grad">Creer mon compte</button></form></div>"""

DASH = CSS + """<div class="top" style="background:#090d16;color:#fff"><div style="display:flex;gap:10px;align-items:center"><button onclick="document.getElementById('dr').classList.add('open')" style="background:none;border:none;color:#fff;font-size:22px">☰</button><span class="logo"><span class="ico">🚀</span>Luka-<span class="g">Boost</span></span></div><button onclick="document.body.classList.toggle('dark')" style="background:#1e293b;color:#facc15;border:none;padding:6px 12px;border-radius:99px;font-size:12px">Mode</button></div>
<div class="drawer" id="dr" onclick="if(event.target==this)this.classList.remove('open')"><div class="panel"><div style="background:#111827;border:1px solid #22c55e;border-radius:16px;padding:16px;text-align:center;margin-bottom:16px;position:relative;overflow:hidden"><div class="rib">NOUVEAU</div><b>{{ u.username }}</b><div style="background:var(--grad);padding:6px;border-radius:99px;margin-top:8px;font-weight:800;font-size:13px">${{ "%.2f"|format(u.balance) }} ({{ "{:,.0f}".format(u.balance*(c.rate|float)) }} FC)</div></div>
<a href="/dashboard?t=order" style="display:block;padding:12px;font-weight:700">Nouvelle commande</a><a href="/dashboard?t=funds" style="display:block;padding:12px;font-weight:700">Ajouter des fonds</a><a href="/dashboard?t=orders" style="display:block;padding:12px;font-weight:700">Historique</a><a href="/logout" style="display:block;padding:12px;color:#f87171;font-weight:700">Deconnexion</a></div></div>
<div class="box" style="padding-top:14px">{% if m %}<div class="al {{ 'e' if e else '' }}">{{ m }}</div>{% endif %}
<div class="g2"><div class="card" style="padding:12px"><small style="color:var(--mut)">Solde</small><div style="font-weight:900">${{ "%.2f"|format(u.balance) }} <span class="g" style="font-size:12px">({{ "{:,.0f}".format(u.balance*(c.rate|float)) }} FC)</span></div></div><div class="card" style="padding:12px"><small style="color:var(--mut)">Commandes</small><div style="font-weight:900">{{ ords|length }}</div></div></div>
<div class="g2" style="margin-bottom:12px"><a href="/dashboard?t=order" class="btn" style="background:#f59e0b;color:#fff;border-radius:12px;padding:10px;font-size:13px">Commander</a><a href="/dashboard?t=funds" class="btn" style="background:var(--card);border:1.5px solid #f59e0b;color:#f59e0b;border-radius:12px;padding:10px;font-size:13px">Ajouter fonds</a></div>
{% if t=='order' %}<div class="g4">{% for p in ['ALL','TikTok','Instagram','Facebook','YouTube','Telegram','X','WhatsApp'] %}<div class="net {{ 'act' if p=='ALL' else '' }}" onclick="flt('{{ p }}',this)">{{ p }}</div>{% endfor %}</div>
<form method="POST" action="/order" class="card"><label>Service</label><select name="sid" id="sv" onchange="cp()">{% for s in svs %}<option value="{{ s.id }}" data-p="{{ s.plat }}" data-r="{{ s.rate }}">#{{ s.id }} - {{ s.name }} (${{ "%.2f"|format(s.rate) }}/1k)</option>{% endfor %}</select>
<label>Lien</label><input type="url" name="link" placeholder="https://..." required><label>Quantite</label><input type="number" name="qty" id="qt" value="1000" min="10" oninput="cp()" required>
<div style="display:flex;justify-content:space-between;font-weight:900;margin-bottom:12px"><span id="pu">$ 0.00</span><span id="pf" class="g">0 FC</span></div><button class="btn bg-grad">Soumettre</button></form>
{% elif t=='funds' %}<div class="card" style="background:#090d16;color:#fff"><p style="font-size:12px;font-weight:800;margin-bottom:10px">MOBILE MONEY RDC</p>
<div class="g2"><div class="pay sel" onclick="sp('M-Pesa','{{ c.mpesa }}',this)"><span class="tag">RDC</span><b>M-Pesa</b><br><small>Vodacom</small></div><div class="pay" onclick="sp('Orange','{{ c.orange }}',this)"><span class="tag">RDC</span><b>Orange</b><br><small>Orange RDC</small></div><div class="pay" onclick="sp('Airtel','{{ c.airtel }}',this)"><span class="tag">RDC</span><b>Airtel</b><br><small>Airtel RDC</small></div><div class="pay" onclick="sp('Illicocash','{{ c.illico }}',this)"><span class="tag">RDC</span><b>Illicocash</b><br><small>Rawbank</small></div></div>
<div style="background:#111827;padding:12px;border-radius:12px;margin:12px 0"><small>Numero de depot :</small><div id="pn" class="g" style="font-size:18px;font-weight:900">{{ c.mpesa }}</div></div>
<form method="POST" action="/dep"><input type="hidden" name="mt" id="pm" value="M-Pesa"><label style="color:#fff">Montant USD ($)</label><input type="number" step="0.5" min="1" name="usd" id="du" value="5" oninput="cd()" required><div id="df" class="g" style="font-size:12px;font-weight:800;margin-bottom:10px">A payer : 14,250 FC</div><label style="color:#fff">Ref Transaction / Numero</label><input name="ref" required><button class="btn bg-grad">Confirmer le depot</button></form></div>
{% else %}<div class="card">{% for o in ords %}<div style="border-bottom:1px solid var(--bd);padding:8px 0;font-size:13px"><b>#{{ o.id }} {{ o.sname }}</b><br>Qte: {{ o.qty }} • ${{ "%.2f"|format(o.charge) }} • <span class="g">{{ o.status }}</span></div>{% else %}Aucune commande.{% endfor %}</div>{% endif %}</div>
<script>const rf={{ c.rate|float }};function cp(){let s=document.getElementById('sv');if(!s)return;let u=(s.options[s.selectedIndex].dataset.r*document.getElementById('qt').value)/1000;document.getElementById('pu').innerText='$ '+u.toFixed(3);document.getElementById('pf').innerText=Math.round(u*rf).toLocaleString()+' FC'}
function flt(p,e){document.querySelectorAll('.net').forEach(x=>x.classList.remove('act'));e.classList.add('act');let s=document.getElementById('sv'),f=-1;for(let i=0;i<s.options.length;i++){let ok=(p=='ALL'||s.options[i].dataset.p==p);s.options[i].style.display=ok?'':'none';if(ok&&f<0)f=i}if(f>=0){s.selectedIndex=f;cp()}}
function sp(m,n,e){document.querySelectorAll('.pay').forEach(x=>x.classList.remove('sel'));e.classList.add('sel');document.getElementById('pm').value=m;document.getElementById('pn').innerText=n}
function cd(){document.getElementById('df').innerText='A payer : '+Math.round(document.getElementById('du').value*rf).toLocaleString()+' FC'}cp()</script>"""

ADM = CSS + """<div class="box" style="padding-top:24px">{% if not ok %}<form method="POST" class="card"><h2>Admin Luka-Boost</h2><input name="u" placeholder="Admin" required><input type="password" name="p" placeholder="Mot de passe" required><button class="btn bg-grad">Connexion</button></form>
{% else %}<div class="card"><h3>Validation Depots RDC</h3>{% for d in deps %}<div style="border-bottom:1px solid var(--bd);padding:8px 0;font-size:13px"><b>{{ d.username }}</b> • {{ d.method }} • ${{ d.usd }} ({{ "{:,.0f}".format(d.fc) }} FC) • Ref: {{ d.ref }} [{{ d.status }}] {% if d.status=='En attente' %}<a href="/adm/ok/{{ d.id }}" class="g" style="font-weight:900">[Valider]</a>{% endif %}</div>{% endfor %}</div>
<form method="POST" action="/adm/cfg" class="card"><h3>Reglages API & RDC</h3><label>URL API</label><input name="api_url" value="{{ c.api_url }}"><label>Cle API</label><input name="api_key" value="{{ c.api_key }}"><label>Taux 1$ en FC</label><input name="rate" value="{{ c.rate }}"><label>M-Pesa</label><input name="mpesa" value="{{ c.mpesa }}"><label>Airtel</label><input name="airtel" value="{{ c.airtel }}"><label>Orange</label><input name="orange" value="{{ c.orange }}"><label>Illicocash</label><input name="illico" value="{{ c.illico }}"><button class="btn bg-grad">Sauvegarder</button></form>
<a href="/adm/imp" class="btn bg-g">Importer Services API</a>{% endif %}</div>"""

@app.route("/")
def index(): return render_template_string(HOME, u=me(), c=cfg(), svs=db().execute("SELECT * FROM services").fetchall(), m=request.args.get("m"), e=request.args.get("e"))

@app.route("/reg", methods=["GET","POST"])
def reg():
    if request.method=="POST":
        try:
            con=db(); con.execute("INSERT INTO users(username,email,password) VALUES(?,?,?)",(request.form["u"],request.form["em"],hp(request.form["p"]))); con.commit()
            session["uid"]=con.execute("SELECT id FROM users WHERE username=?",(request.form["u"],)).fetchone()["id"]; return redirect("/dashboard")
        except: return render_template_string(REG, m="Utilisateur deja pris")
    return render_template_string(REG, m=None)

@app.route("/login", methods=["POST"])
def login():
    u=db().execute("SELECT * FROM users WHERE (username=? OR email=?) AND password=?",(request.form["u"],request.form["u"],hp(request.form["p"]))).fetchone()
    if u: session["uid"]=u["id"]; return redirect("/dashboard")
    return redirect("/?m=Identifiants+incorrects&e=1")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")

@app.route("/dashboard")
def dash():
    u=me()
    if not u: return redirect("/")
    con=db(); return render_template_string(DASH, u=u, c=cfg(), t=request.args.get("t","order"), svs=con.execute("SELECT * FROM services").fetchall(), ords=con.execute("SELECT * FROM orders WHERE uid=? ORDER BY id DESC",(u["id"],)).fetchall(), m=request.args.get("m"), e=request.args.get("e"))

@app.route("/order", methods=["POST"])
def order():
    u=me(); con=db(); s=con.execute("SELECT * FROM services WHERE id=?",(request.form["sid"],)).fetchone(); q=int(request.form["qty"]); ch=round((s["rate"]*q)/1000,4)
    if not u or u["balance"]<ch: return redirect("/dashboard?t=funds&m=Solde+insuffisant&e=1")
    c=cfg()
    if c["api_url"] and c["api_key"]:
        try: requests.post(c["api_url"],data={"key":c["api_key"],"action":"add","service":s["api_id"],"link":request.form["link"],"quantity":q},timeout=6)
        except: pass
    con.execute("UPDATE users SET balance=balance-? WHERE id=?",(ch,u["id"])); con.execute("INSERT INTO orders(uid,sname,link,qty,charge,dt) VALUES(?,?,?,?,?,?)",(u["id"],s["name"],request.form["link"],q,ch,datetime.now().strftime("%d/%m %H:%M"))); con.commit()
    return redirect("/dashboard?t=orders&m=Commande+envoyee")

@app.route("/dep", methods=["POST"])
def dep():
    u=me(); usd=float(request.form["usd"]); con=db(); con.execute("INSERT INTO deposits(uid,method,usd,fc,ref,dt) VALUES(?,?,?,?,?,?)",(u["id"],request.form["mt"],usd,usd*float(cfg()["rate"]),request.form["ref"],datetime.now().strftime("%d/%m %H:%M"))); con.commit()
    return redirect("/dashboard?t=funds&m=Depot+enregistre")

@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method=="POST" and request.form["u"]==os.environ.get("ADMIN_USER","admin") and request.form["p"]==os.environ.get("ADMIN_PASS","admin123"): session["adm"]=1
    if not session.get("adm"): return render_template_string(ADM, ok=False)
    return render_template_string(ADM, ok=True, c=cfg(), deps=db().execute("SELECT d.*,u.username FROM deposits d JOIN users u ON d.uid=u.id ORDER BY d.id DESC").fetchall())

@app.route("/adm/ok/<int:i>")
def adm_ok(i):
    if session.get("adm"):
        con=db(); d=con.execute("SELECT * FROM deposits WHERE id=?",(i,)).fetchone()
        if d and d["status"]=="En attente": con.execute("UPDATE deposits SET status='Valide' WHERE id=?",(i,)); con.execute("UPDATE users SET balance=balance+? WHERE id=?",(d["usd"],d["uid"])); con.commit()
    return redirect("/admin")

@app.route("/adm/cfg", methods=["POST"])
def adm_cfg():
    if session.get("adm"):
        con=db(); [con.execute("INSERT OR REPLACE INTO cfg VALUES(?,?)",(k,request.form.get(k,""))) for k in ["api_url","api_key","rate","mpesa","airtel","orange","illico"]]; con.commit()
    return redirect("/admin")

@app.route("/adm/imp")
def adm_imp():
    c=cfg()
    if session.get("adm") and c["api_url"]:
        try:
            data=requests.post(c["api_url"],data={"key":c["api_key"],"action":"services"},timeout=12).json(); con=db(); con.execute("DELETE FROM services")
            for x in data[:250]:
                cat=x.get("category",""); pl="TikTok" if "tiktok" in cat.lower() else "Instagram" if "insta" in cat.lower() else "Facebook" if "face" in cat.lower() else "YouTube" if "you" in cat.lower() else "Telegram" if "tele" in cat.lower() else "X" if "twit" in cat.lower() else "WhatsApp" if "whats" in cat.lower() else "Autres"
                con.execute("INSERT INTO services(api_id,plat,name,rate) VALUES(?,?,?,?)",(x.get("service"),pl,x.get("name"),round(float(x.get("rate",1))*1.3,4)))
            con.commit()
        except: pass
    return redirect("/admin")

if __name__=="__main__": app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
