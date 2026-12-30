from flask import Flask, render_template_string, request, redirect, session
import sqlite3, requests

app = Flask(__name__)
app.secret_key = "lukaboost_pro_key_2026"
SITE_NAME = "Lukaboost"
TAUX_FC = 2850
ADMIN_PASSWORD = "admin123"

def init_db():
    conn = sqlite3.connect('lukaboost.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id INTEGER, category TEXT, name TEXT, rate_usd REAL, min_qty INTEGER, max_qty INTEGER)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, service_name TEXT, link TEXT, quantity INTEGER, charge_usd REAL, api_order_id TEXT, status TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    for k, v in [('api_url','https://josmanboost.com'),('api_key','VOTRE_CLE_API'),('whatsapp','+243000000000'),('mpesa','0810000000'),('airtel','0990000000'),('orange','0890000000')]:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (43922, 'TikTok', 'TikTok Likes Haute Qualite [1K]', 1.02, 10, 1000000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (43923, 'TikTok', 'TikTok Abonnes Reels & Actifs [1K]', 1.80, 100, 50000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (10210, 'Facebook', 'Facebook Abonnes Page & Profil [1K]', 1.00, 100, 100000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (20510, 'Instagram', 'Instagram Followers HQ [1K]', 0.95, 50, 100000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (30110, 'YouTube', 'YouTube Vues Rapides [1K]', 1.40, 100, 500000)")
    conn.commit()
    conn.close()

init_db()

def cfg(k):
    conn = sqlite3.connect('lukaboost.db')
    r = conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    conn.close()
    return r[0] if r else ""

HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lukaboost.com - Fournisseur SMM Panel Fiable & Ultra-Rapide</title>
<link href="https://googleapis.com" rel="stylesheet">
<style>
:root{--bg:#f1f5f9;--card:#fff;--txt:#0f172a;--mut:#64748b;--inp:#f8fafc;--brd:#e2e8f0;--grn:#10b981;--org:#f59e0b}
body.dark{--bg:#0b0f19;--card:#131a2a;--txt:#f8fafc;--mut:#94a3b8;--inp:#1e293b;--brd:#334155}
*{box-sizing:border-box;font-family:'Plus Jakarta Sans',sans-serif}
body{margin:0;background:var(--bg);color:var(--txt);padding-bottom:85px;transition:.2s}
.top{background:#0f172a;color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;box-shadow:0 4px 12px rgba(0,0,0,.15)}
.brand{background:#fff;color:#0f172a;padding:5px 12px;border-radius:8px;font-weight:800;font-size:17px;text-decoration:none;display:flex;align-items:center;gap:6px}
.brand span{color:var(--org)}
.side{position:fixed;top:0;left:-290px;width:275px;height:100%;background:#0f172a;color:#fff;z-index:999;transition:.3s;padding:20px;box-shadow:5px 0 25px rgba(0,0,0,.6)}
.side.open{left:0}
.nav{display:flex;align-items:center;gap:10px;color:#cbd5e1;text-decoration:none;padding:13px 15px;border-radius:12px;margin-bottom:8px;font-weight:600;font-size:14px}
.nav.act,.nav:hover{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff}
.box{max-width:520px;margin:18px auto;padding:0 16px}
.card{background:var(--card);border-radius:20px;padding:22px;margin-bottom:18px;border:1px solid var(--brd);box-shadow:0 4px 20px rgba(0,0,0,.04)}
.pill{display:inline-block;background:#d1fae5;color:#065f46;padding:6px 14px;border-radius:30px;font-size:11px;font-weight:800;letter-spacing:.5px;margin-bottom:12px}
h1{font-size:26px;font-weight:800;line-height:1.25;margin:0 0 12px}
h1 span{background:linear-gradient(90deg,#10b981,#f59e0b);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.btn{display:block;width:100%;padding:15px;border-radius:14px;border:none;font-weight:700;font-size:15px;text-align:center;text-decoration:none;cursor:pointer;margin-bottom:10px;transition:.2s}
.bg-g{background:var(--grn);color:#fff;box-shadow:0 4px 14px rgba(16,185,129,.35)}
.bg-d{background:#0f172a;color:#fff}
.bg-o{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff;box-shadow:0 4px 14px rgba(245,158,11,.35)}
label{display:block;font-size:13px;font-weight:700;margin-bottom:5px;color:var(--txt)}
input,select{width:100%;padding:13px 15px;border-radius:12px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px;margin-bottom:14px;outline:none}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
.stat{background:var(--card);padding:15px;border-radius:16px;border:1px solid var(--brd)}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;background:var(--card);padding:6px;border-radius:14px;margin-bottom:16px;border:1px solid var(--brd)}
.tab{padding:11px;border-radius:10px;text-align:center;font-weight:700;font-size:13px;text-decoration:none;color:var(--mut)}
.tab.act{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff}
.pay{background:#fff;color:#0f172a;border-radius:16px;padding:16px;text-align:center;text-decoration:none;display:block;border:1px solid #e2e8f0;position:relative}
.tag{position:absolute;top:8px;right:8px;background:#dbeafe;color:#1e40af;font-size:9px;font-weight:800;padding:2px 6px;border-radius:6px}
.plogo{width:44px;height:44px;border-radius:12px;margin:4px auto 8px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:12px}
.wa{position:fixed;bottom:20px;right:20px;width:56px;height:56px;background:#25d366;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:28px;text-decoration:none;box-shadow:0 6px 20px rgba(37,211,102,.4);z-index:90}
table{width:100%;border-collapse:collapse;font-size:12px}th{color:var(--mut);font-weight:700;text-transform:uppercase;font-size:10px}th,td{padding:10px 6px;border-bottom:1px solid var(--brd);text-align:left}
.alert{background:#fef3c7;color:#92400e;padding:12px;border-radius:12px;margin-bottom:14px;font-size:13px;font-weight:700;border-left:4px solid #f59e0b}
.feats{display:flex;justify-content:space-around;text-align:center;margin:18px 0;font-size:12px;font-weight:700;color:var(--mut)}
</style></head><body>
<div class="top">
    <div style="display:flex;align-items:center;gap:12px">
        <button onclick="document.getElementById('s').classList.toggle('open')" style="background:none;border:none;color:#fff;font-size:24px;cursor:pointer">☰</button>
        <a href="/" class="brand">📈 <span>Luka</span>boost</a>
    </div>
    <div style="display:flex;align-items:center;gap:10px">
        <button onclick="document.body.classList.toggle('dark');localStorage.setItem('dk',document.body.classList.contains('dark'))" style="background:#1e293b;border:1px solid #334155;border-radius:20px;padding:6px 10px;color:#fff;cursor:pointer">🌙</button>
        {% if session.get('user') %}<span style="background:#10b981;padding:5px 10px;border-radius:20px;font-size:12px;font-weight:800">${{ "%.2f"|format(bal) }}</span>{% endif %}
    </div>
</div>

<div class="side" id="s">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px">
        <a href="/" class="brand">📈 <span>Luka</span>boost</a>
        <button onclick="document.getElementById('s').classList.remove('open')" style="background:#ef4444;color:#fff;border:none;border-radius:50%;width:32px;height:32px;font-weight:bold">✕</button>
    </div>
    {% if session.get('user') %}
        <div style="background:#1e293b;padding:14px;border-radius:14px;margin-bottom:18px;border:1px solid #334155">
            <div style="font-size:12px;color:#94a3b8">Bienvenue,</div>
            <div style="font-weight:800;font-size:16px;margin-bottom:6px">👤 {{ session['user'] }}</div>
            <div style="background:linear-gradient(90deg,#f59e0b,#10b981);padding:6px 10px;border-radius:8px;font-weight:800;font-size:13px">$ {{ "%.2f"|format(bal) }} ({{ (bal*2850)|int }} FC)</div>
        </div>
        <a href="/" class="nav act">🛒 Nouvelle commande</a>
        <a href="/funds" class="nav">💳 Ajouter des fonds</a>
        <a href="/orders" class="nav">📦 Mes commandes</a>
        <a href="/services" class="nav">📋 Catalogue services</a>
        <a href="https://wa.me{{ wa.replace('+','') }}" class="nav" target="_blank">💬 Support WhatsApp</a>
        <a href="/logout" class="nav" style="color:#f87171">🚪 Déconnexion</a>
    {% else %}
        <a href="/" class="nav act">🏠 Accueil & Connexion</a>
        <a href="/register" class="nav">✨ Créer un compte</a>
        <a href="/services" class="nav">📋 Nos services & Tarifs</a>
        <a href="/admin" class="nav">🔐 Administration</a>
    {% endif %}
</div>

<div class="box">{% if msg %}<div class="alert">{{ msg }}</div>{% endif %}{{ body|safe }}</div>
<a href="https://wa.me{{ wa.replace('+','') }}?text=Bonjour%20Lukaboost" class="wa" target="_blank">💬</a>
<script>if(localStorage.getItem('dk')==='true')document.body.classList.add('dark');</script>
</body></html>"""

@app.route("/")
def index():
    conn = sqlite3.connect('lukaboost.db')
    wa, msg = cfg('whatsapp'), request.args.get("msg","")
    if "user" not in session:
        conn.close()
        body = """<div class="card" style="text-align:center">
        <div class="pill">🛡️ PANEL N°1 EN RDC & AFRIQUE</div>
        <h1>Propulsez vos réseaux sociaux <span>en quelques minutes</span></h1>
        <p style="color:var(--mut);font-size:14px;line-height:1.6">Abonnés, Likes et Vues réels sur TikTok, Facebook, Instagram et YouTube. Livraison automatique 24h/24.</p>
        <div class="feats"><div>⚡ Instantané</div><div>🔒 Sans mot de passe</div><div>🇨🇩 Mobile Money</div></div>
        <a href="/register" class="btn bg-g">Créer un Compte Gratuit</a>
        <a href="/services" class="btn bg-d">Voir Nos Services</a></div>
        <div class="card"><h2 style="text-align:center;margin:0 0 6px;font-size:20px">Espace Client</h2>
        <p style="text-align:center;color:var(--mut);font-size:13px;margin:0 0 18px">Accédez à votre tableau de bord</p>
        <form method="POST" action="/login">
        <label>Nom d'utilisateur</label><input name="u" placeholder="Votre identifiant" required>
        <label>Mot de passe</label><input type="password" name="p" placeholder="••••••••" required>
        <button class="btn bg-o">Se Connecter</button></form></div>"""
        return render_template_string(HTML, body=body, wa=wa, msg=msg, bal=0)

    u = conn.execute("SELECT username, balance FROM users WHERE username=?", (session["user"],)).fetchone()
    cnt = conn.execute("SELECT COUNT(*) FROM orders WHERE username=?", (session["user"],)).fetchone()[0]
    srvs = conn.execute("SELECT id, category, name, rate_usd, min_qty, max_qty FROM services").fetchall()
    conn.close()
    opts = "".join([f'<option value="{s[0]}" data-r="{s[3]}" data-min="{s[4]}" data-max="{s[5]}">[{s[1]}] {s[2]} - ${s[3]}</option>' for s in srvs])
    body = f"""<div class="grid2">
    <div class="stat"><small style="color:var(--mut)">Compte</small><div style="font-weight:800;font-size:16px">👤 {u[0]}</div></div>
    <div class="stat"><small style="color:var(--mut)">Solde disponible</small><div style="font-weight:800;font-size:16px;color:#10b981">$ {u[1]:.2f}</div><small style="color:var(--mut)">≈ {int(u[1]*TAUX_FC)} FC</small></div>
    <div class="stat"><small style="color:var(--mut)">Commandes</small><div style="font-weight:800;font-size:16px">📦 {cnt}</div></div>
    <div class="stat"><small style="color:var(--mut)">Assistance</small><div><a href="https://wa.me{wa.replace('+','')}" style="color:#f59e0b;font-weight:800;text-decoration:none;font-size:14px">WhatsApp 24/7 →</a></div></div>
    </div>
    <div class="tabs"><a href="/" class="tab act">🛒 Nouvelle commande</a><a href="/funds" class="tab">💳 Ajouter des fonds</a></div>
    <div class="card"><form method="POST" action="/order">
    <label>Choisir le service</label><select name="sid" id="s" onchange="c()">{opts}</select>
    <label>Lien du profil ou de la vidéo</label><input type="url" name="link" placeholder="https://tiktok.com@..." required>
    <label>Quantité</label><input type="number" name="qty" id="q" value="1000" oninput="c()" required>
    <div id="mm" style="font-size:11px;color:var(--mut);margin:-10px 0 12px">Min: 10 - Max: 1000000</div>
    <label>Total à payer</label><input id="f" readonly style="font-weight:800;font-size:16px;color:#10b981">
    <button class="btn bg-o">Lancer la commande</button></form></div>
    <script>function c(){{let s=document.getElementById('s'),o=s.options[s.selectedIndex],r=parseFloat(o.getAttribute('data-r')),q=parseInt(document.getElementById('q').value)||0,usd=(r/1000)*q;document.getElementById('mm').innerText="Min: "+o.getAttribute('data-min')+" - Max: "+o.getAttribute('data-max');document.getElementById('f').value="$ "+usd.toFixed(2)+"  ("+Math.round(usd*{TAUX_FC})+" FC)";}}c();</script>"""
    return render_template_string(HTML, body=body, wa=wa, msg=msg, bal=u[1])

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        conn = sqlite3.connect('lukaboost.db')
        try:
            conn.execute("INSERT INTO users (username,email,password,balance) VALUES (?,?,?,0)", (request.form["u"],request.form["e"],request.form["p"]))
            conn.commit()
            session["user"] = request.form["u"]
            conn.close()
            return redirect("/")
        except:
            conn.close()
            return redirect("/register?msg=Ce+nom+est+deja+utilise")
    body = """<div class="card"><h2 style="text-align:center;margin-top:0">Créer un Compte</h2><form method="POST">
    <label>Nom d'utilisateur</label><input name="u" placeholder="Ex: jean243" required>
    <label>Adresse Email</label><input type="email" name="e" placeholder="exemple@gmail.com" required>
    <label>Mot de passe</label><input type="password" name="p" placeholder="••••••••" required>
    <button class="btn bg-o">S'inscrire maintenant</button></form>
    <p style="text-align:center;font-size:13px;margin:10px 0 0">Déjà inscrit ? <a href="/" style="color:#10b981;font-weight:700">Connexion</a></p></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg=request.args.get("msg",""), bal=0)

@app.route("/login", methods=["POST"])
def login():
    conn = sqlite3.connect('lukaboost.db')
    u = conn.execute("SELECT username FROM users WHERE username=? AND password=?", (request.form["u"],request.form["p"])).fetchone()
    conn.close()
    if u:
        session["user"] = u[0]
        return redirect("/")
    return redirect("/?msg=Identifiants+incorrects")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/funds")
def funds():
    if "user" not in session: return redirect("/")
    conn = sqlite3.connect('lukaboost.db')
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()[0]
    conn.close()
    wa, u = cfg('whatsapp').replace("+",""), session["user"]
    body = f"""<div class="tabs"><a href="/" class="tab">🛒 Nouvelle commande</a><a href="/funds" class="tab act">💳 Ajouter des fonds</a></div>
    <div class="card" style="background:#0f172a;color:#fff">
    <div style="font-size:12px;font-weight:800;margin-bottom:14px;letter-spacing:.5px">PAIEMENT MOBILE MONEY RDC & CARTE 🇨🇩</div>
    <div class="grid2">
    <a href="https://wa.me{wa}?text=Bonjour%20Lukaboost,%20depot%20M-Pesa%20pour%20{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#e60000">M-Pesa</div><b>M-Pesa</b><br><small style="color:#64748b">{cfg('mpesa')}</small></a>
    <a href="https://wa.me{wa}?text=Bonjour%20Lukaboost,%20depot%20Orange%20Money%20pour%20{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#ff7900">Orange</div><b>Orange Money</b><br><small style="color:#64748b">{cfg('orange')}</small></a>
    <a href="https://wa.me{wa}?text=Bonjour%20Lukaboost,%20depot%20Airtel%20Money%20pour%20{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#ed1c24">Airtel</div><b>Airtel Money</b><br><small style="color:#64748b">{cfg('airtel')}</small></a>
    <a href="https://wa.me{wa}?text=Bonjour%20Lukaboost,%20depot%20Illicocash%20pour%20{u}" class="pay" target="_blank"><span class="tag">RAWBANK</span><div class="plogo" style="background:#2563eb">Illico</div><b>Illicocash</b><br><small style="color:#64748b">Rawbank RDC</small></a>
    </div><p style="font-size:12px;color:#94a3b8;text-align:center;margin:12px 0 0">Touchez votre opérateur pour effectuer le dépôt et créditer votre compte immédiatement.</p></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg="", bal=bal)

@app.route("/order", methods=["POST"])
def order():
    if "user" not in session: return redirect("/")
    conn = sqlite3.connect('lukaboost.db')
    u = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()
    s = conn.execute("SELECT api_service_id, name, rate_usd FROM services WHERE id=?", (request.form["sid"],)).fetchone()
    qty = int(request.form["qty"])
    cost = (s[2]/1000.0)*qty
    if u[0] < cost:
        conn.close()
        return redirect("/funds")
    oid, st = "LOCAL", "En cours"
    try:
        r = requests.post(cfg('api_url'), data={"key":cfg('api_key'),"action":"add","service":s[0],"link":request.form["link"],"quantity":qty}, timeout=10).json()
        if "order" in r: oid, st = str(r["order"]), "Envoyé API"
    except: pass
    conn.execute("UPDATE users SET balance=balance-? WHERE username=?", (cost, session["user"]))
    conn.execute("INSERT INTO orders (username,service_name,link,quantity,charge_usd,api_order_id,status) VALUES (?,?,?,?,?,?,?)", (session["user"],s[1],request.form["link"],qty,cost,oid,st))
    conn.commit()
    conn.close()
    return redirect("/orders")

@app.route("/orders")
def orders():
    if "user" not in session: return redirect("/")
    conn = sqlite3.connect('lukaboost.db')
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()[0]
    rows = conn.execute("SELECT id, service_name, quantity, charge_usd, status FROM orders WHERE username=? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    tr = "".join([f"<tr><td>#{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>${r[3]:.2f}</td><td><span class='pill' style='margin:0'>{r[4]}</span></td></tr>" for r in rows])
    return render_template_string(HTML, body=f"<div class='card'><h3 style='margin-top:0'>📦 Historique des commandes</h3><table><tr><th>ID</th><th>Service</th><th>Qté</th><th>Prix</th><th>Statut</th></tr>{tr if tr else '<tr><td colspan=5>Aucune commande</td></tr>'}</table></div>", wa=cfg('whatsapp'), msg="", bal=bal)

@app.route("/services")
def services():
    conn = sqlite3.connect('lukaboost.db')
    rows = conn.execute("SELECT api_service_id, category, name, rate_usd FROM services").fetchall()
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session.get("user",""),)).fetchone()
    conn.close()
    tr = "".join([f"<tr><td>{r[0]}</td><td><b>{r[1]}</b><br>{r[2]}</td><td><b>${r[3]}</b><br><small>{int(r[3]*TAUX_FC)} FC</small></td></tr>" for r in rows])
    return render_template_string(HTML, body=f"<div class='card'><h3 style='margin-top:0'>📋 Catalogue & Tarifs / 1K</h3><table><tr><th>ID</th><th>Service</th><th>Tarif</th></tr>{tr}</table></div>", wa=cfg('whatsapp'), msg="", bal=bal[0] if bal else 0)

@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method == "POST" and request.form.get("pw") == ADMIN_PASSWORD:
        session["adm"] = True
    if not session.get("adm"):
        return render_template_string(HTML, body="<div class='card'><h3 style='margin-top:0'>🔐 Espace Administrateur</h3><form method='POST'><input type='password' name='pw' placeholder='Mot de passe Admin' required><button class='btn bg-g'>Connexion Admin</button></form></div>", wa=cfg('whatsapp'), msg="", bal=0)
    conn = sqlite3.connect('lukaboost.db')
    msg = ""
    if request.method == "POST":
        a = request.form.get("act")
        if a == "fund":
            conn.execute("UPDATE users SET balance=balance+? WHERE username=?", (float(request.form["amt"]), request.form["u"]))
            msg = "Solde client crédité !"
        elif a == "srv":
            conn.execute("INSERT INTO services (api_service_id,category,name,rate_usd,min_qty,max_qty) VALUES (?,?,?,?,10,1000000)", (int(request.form["aid"]), request.form["cat"], request.form["n"], float(request.form["r"])))
            msg = "Nouveau service ajouté !"
        elif a == "cfg":
            for k in ['api_url','api_key','whatsapp','mpesa','airtel','orange']:
                conn.execute("UPDATE settings SET value=? WHERE key=?", (request.form[k], k))
            msg = "Configuration sauvegardée !"
        conn.commit()
    us = conn.execute("SELECT username, balance FROM users").fetchall()
    c = {k: cfg(k) for k in ['api_url','api_key','whatsapp','mpesa','airtel','orange']}
    conn.close()
    ur = "".join([f"<tr><td>{x[0]}</td><td><b>${x[1]:.2f}</b></td></tr>" for x in us])
    body = f"""<div class="card"><h3 style="margin-top:0">⚙️ API Fournisseur & Mobile Money</h3><form method="POST"><input type="hidden" name="act" value="cfg">
    <label>URL API</label><input name="api_url" value="{c['api_url']}"><label>Clé API</label><input name="api_key" value="{c['api_key']}">
    <label>WhatsApp</label><input name="whatsapp" value="{c['whatsapp']}"><label>M-Pesa</label><input name="mpesa" value="{c['mpesa']}">
    <label>Airtel Money</label><input name="airtel" value="{c['airtel']}"><label>Orange Money</label><input name="orange" value="{c['orange']}">
    <button class="btn bg-g">Enregistrer</button></form></div>
    <div class="card"><h3 style="margin-top:0">💰 Créditer un client</h3><form method="POST"><input type="hidden" name="act" value="fund">
    <input name="u" placeholder="Nom d'utilisateur du client" required><input type="number" step="0.01" name="amt" placeholder="Montant en USD ($)" required>
    <button class="btn bg-o">Ajouter le solde</button></form><table><tr><th>Client</th><th>Solde</th></tr>{ur}</table></div>
    <div class="card"><h3 style="margin-top:0">➕ Ajouter un Service</h3><form method="POST"><input type="hidden" name="act" value="srv">
    <input type="number" name="aid" placeholder="ID Service Fournisseur" required><input name="cat" placeholder="Réseau (ex: TikTok)" required>
    <input name="n" placeholder="Nom du service" required><input type="number" step="0.01" name="r" placeholder="Prix de vente / 1000 ($)" required>
    <button class="btn bg-d">Ajouter au catalogue</button></form></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg=msg, bal=0)
