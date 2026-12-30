from flask import Flask, render_template_string, request, redirect, session, jsonify
import sqlite3, requests, datetime

app = Flask(__name__)
app.secret_key = "lukaboost_ultra_premium_secret_2026"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

LOGO_SVG = """<svg width="30" height="30" viewBox="0 0 100 100" fill="none"><rect width="100" height="100" rx="22" fill="#111318"/><path d="M25 20H42V65H78V80H25V20Z" fill="#fff"/><path d="M25 20H32V73H78V80H25V20Z" fill="#facc15"/><path d="M35 65C45 55 60 35 82 22C75 45 58 60 45 68L35 65Z" fill="#facc15"/><path d="M55 38L78 24L66 47L55 38Z" fill="#fff"/></svg>"""

def db():
    conn = sqlite3.connect('lukaboost.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0, api_key TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id INTEGER, category TEXT, name TEXT, rate_usd REAL, min_qty INTEGER, max_qty INTEGER, avg_time TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, service_name TEXT, link TEXT, quantity INTEGER, charge_usd REAL, api_order_id TEXT, status TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS coupons (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, amount REAL, used_by TEXT DEFAULT "")')
    c.execute('CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, subject TEXT, message TEXT, reply TEXT DEFAULT "", status TEXT DEFAULT "Ouvert")')
    c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    defaults = [
        ('panel_name', 'Luka-Boost'), ('maintenance', 'Inactive'), ('taux_fc', '2850'),
        ('api_url', 'https://josmanboost.com'), ('api_key', 'VOTRE_CLE_API_ICI'),
        ('whatsapp', '+243000000000'), ('mpesa', '0810000000'), ('airtel', '0990000000'), ('orange', '0890000000'),
        ('signup_page', 'Enabled'), ('ticket_sys', 'Enabled'), ('profit_margin', '35'),
        ('top_text', 'Bienvenue sur Luka-Boost RDC - Boost Réseaux Sociaux 24h/24 via Mobile Money'),
        ('header_code', ''), ('footer_code', '')
    ]
    for k, v in defaults:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        samples = [
            (43922, 'TikTok', 'TikTok Likes Haute Qualité [1K]', 1.02, 10, 1000000, '15 min'),
            (43923, 'TikTok', 'TikTok Abonnés Réels & Actifs [1K]', 1.80, 100, 50000, '1 heure'),
            (43924, 'TikTok', 'TikTok Vues Rapides [1K]', 0.25, 100, 5000000, '5 min'),
            (10210, 'Facebook', 'Facebook Abonnés Page & Profil [1K]', 1.00, 100, 100000, '30 min'),
            (10211, 'Facebook', 'Facebook Likes Publication [1K]', 0.80, 50, 50000, '20 min'),
            (20510, 'Instagram', 'Instagram Followers HQ [1K]', 0.95, 50, 100000, '20 min'),
            (30110, 'YouTube', 'YouTube Vues Monétisables [1K]', 1.40, 100, 500000, '2 heures'),
            (40110, 'Telegram', 'Telegram Membres Canal [1K]', 1.15, 100, 100000, '15 min')
        ]
        c.executemany("INSERT INTO services (api_service_id,category,name,rate_usd,min_qty,max_qty,avg_time) VALUES (?,?,?,?,?,?,?)", samples)
    conn.commit()
    conn.close()

init_db()

def cfg(k):
    conn = db()
    r = conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    conn.close()
    return r['value'] if r else ""

CLIENT_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ pname }} - Fournisseur SMM Panel Fiable & Ultra-Rapide</title>
<link href="https://googleapis.com" rel="stylesheet">
<style>
:root{--bg:#f1f5f9;--card:#fff;--txt:#0f172a;--mut:#64748b;--inp:#f8fafc;--brd:#e2e8f0;--yel:#facc15;--grn:#10b981;--org:#f59e0b}
body.dark{--bg:#0b0f19;--card:#131a2a;--txt:#f8fafc;--mut:#94a3b8;--inp:#1e293b;--brd:#334155}
*{box-sizing:border-box;font-family:'Plus Jakarta Sans',sans-serif}
body{margin:0;background:var(--bg);color:var(--txt);padding-bottom:85px;transition:.2s}
.top{background:#111318;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;box-shadow:0 4px 12px rgba(0,0,0,.2)}
.brand{display:flex;align-items:center;gap:8px;color:#fff;text-decoration:none;font-weight:800;font-size:18px}.brand span{color:var(--yel)}
.side{position:fixed;top:0;left:-290px;width:275px;height:100%;background:#111318;color:#fff;z-index:999;transition:.3s;padding:18px;overflow-y:auto;box-shadow:5px 0 25px rgba(0,0,0,.7)}
.side.open{left:0}
.nav{display:flex;align-items:center;gap:10px;color:#cbd5e1;text-decoration:none;padding:12px 14px;border-radius:12px;margin-bottom:6px;font-weight:600;font-size:14px}
.nav.act,.nav:hover{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff}
.box{max-width:540px;margin:16px auto;padding:0 15px}
.card{background:var(--card);border-radius:18px;padding:20px;margin-bottom:16px;border:1px solid var(--brd);box-shadow:0 4px 16px rgba(0,0,0,.03)}
.pill{display:inline-block;background:#d1fae5;color:#065f46;padding:5px 12px;border-radius:20px;font-size:11px;font-weight:800;margin-bottom:10px}
h1{font-size:25px;font-weight:800;line-height:1.25;margin:0 0 10px}
h1 span{background:linear-gradient(90deg,#f59e0b,#10b981);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.btn{display:block;width:100%;padding:14px;border-radius:12px;border:none;font-weight:800;font-size:15px;text-align:center;text-decoration:none;cursor:pointer;margin-bottom:10px}
.bg-y{background:var(--yel);color:#111}.bg-d{background:#111318;color:#fff}.bg-g{background:var(--grn);color:#fff}.bg-o{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff}
label{display:block;font-size:13px;font-weight:700;margin-bottom:5px}
input,select,textarea{width:100%;padding:12px 14px;border-radius:11px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px;margin-bottom:13px;outline:none}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}.stat{background:var(--card);padding:14px;border-radius:14px;border:1px solid var(--brd)}
.sgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:14px}
.sbtn{background:var(--card);border:1px solid var(--brd);color:var(--txt);padding:10px 4px;border-radius:12px;font-size:12px;font-weight:700;cursor:pointer;text-align:center}
.sbtn.on,.sbtn:hover{background:#111318;color:#facc15;border-color:#facc15}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;background:var(--card);padding:6px;border-radius:13px;margin-bottom:14px;border:1px solid var(--brd)}
.tab{padding:10px;border-radius:9px;text-align:center;font-weight:700;font-size:13px;text-decoration:none;color:var(--mut)}
.tab.act{background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff}
.pay{background:#fff;color:#111;border:1px solid #e2e8f0;border-radius:14px;padding:15px;text-align:center;text-decoration:none;display:block;position:relative}
.tag{position:absolute;top:7px;right:7px;background:#dbeafe;color:#1e40af;font-size:9px;font-weight:800;padding:2px 6px;border-radius:5px}
.plogo{width:42px;height:42px;border-radius:11px;margin:4px auto 8px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:11px}
.wa{position:fixed;bottom:18px;right:18px;width:54px;height:54px;background:#25d366;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:26px;text-decoration:none;box-shadow:0 5px 18px rgba(37,211,102,.4);z-index:90}
table{width:100%;border-collapse:collapse;font-size:12px}th{color:var(--mut);font-size:10px;text-transform:uppercase}th,td{padding:9px 5px;border-bottom:1px solid var(--brd);text-align:left}
.alert{background:#fef3c7;color:#92400e;padding:11px;border-radius:10px;margin-bottom:12px;font-size:13px;font-weight:700;border-left:4px solid #f59e0b}
</style>{{ hcode|safe }}</head><body>

<div class="top">
    <div style="display:flex;align-items:center;gap:10px">
        <button onclick="document.getElementById('s').classList.toggle('open')" style="background:none;border:none;color:#fff;font-size:24px;cursor:pointer">☰</button>
        <a href="/" class="brand">{{ logo|safe }} <div>Luka<span>-Boost</span></div></a>
    </div>
    <div style="display:flex;align-items:center;gap:8px">
        <button onclick="document.body.classList.toggle('dark');localStorage.setItem('dk',document.body.classList.contains('dark'))" style="background:#222;border:none;color:#fff;padding:6px 10px;border-radius:15px">🌙</button>
        {% if session.get('user') %}<span style="background:#10b981;padding:5px 10px;border-radius:20px;font-size:12px;font-weight:800">${{ "%.2f"|format(bal) }}</span>{% endif %}
    </div>
</div>

<div class="side" id="s">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px">
        <a href="/" class="brand">{{ logo|safe }} <div>Luka<span>-Boost</span></div></a>
        <button onclick="document.getElementById('s').classList.remove('open')" style="background:#ef4444;color:#fff;border:none;border-radius:50%;width:30px;height:30px">✕</button>
    </div>
    {% if session.get('user') %}
        <div style="background:#1e293b;padding:14px;border-radius:14px;margin-bottom:16px">
            <div style="font-weight:800;font-size:15px;margin-bottom:6px">👤 {{ session['user'] }}</div>
            <div style="background:linear-gradient(90deg,#f59e0b,#10b981);padding:6px 10px;border-radius:8px;font-weight:800;font-size:13px">$ {{ "%.2f"|format(bal) }} ({{ (bal*taux)|int }} FC)</div>
        </div>
        <a href="/" class="nav act">🛒 Nouvelle commande</a>
        <a href="/funds" class="nav">💳 Ajouter des fonds & Coupon</a>
        <a href="/orders" class="nav">📦 Historique commandes</a>
        <a href="/services" class="nav">📋 Catalogue & Tarifs</a>
        {% if tsys=='Enabled' %}<a href="/tickets" class="nav">🎫 Support & Tickets</a>{% endif %}
        <a href="/api-docs" class="nav">🔌 API Revendeur</a>
        <a href="/logout" class="nav" style="color:#f87171">🚪 Déconnexion</a>
    {% else %}
        <a href="/" class="nav act">🏠 Accueil & Connexion</a>
        <a href="/register" class="nav">✨ Créer un compte</a>
        <a href="/services" class="nav">📋 Nos services & Tarifs</a>
        <a href="/admin" class="nav">🔐 Administration</a>
    {% endif %}
</div>

<div class="box">
    {% if top_txt %}<div style="background:#111318;color:#facc15;padding:8px 12px;border-radius:10px;font-size:12px;margin-bottom:12px;text-align:center">📢 {{ top_txt }}</div>{% endif %}
    {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
    {{ body|safe }}
</div>
<a href="https://wa.me{{ wa.replace('+','') }}?text=Bonjour%20Luka-Boost" class="wa" target="_blank">💬</a>
<script>if(localStorage.getItem('dk')==='true')document.body.classList.add('dark');</script>
{{ fcode|safe }}</body></html>"""

def render_client(body, msg="", bal=0):
    return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=body, wa=cfg('whatsapp'), msg=msg, bal=bal, taux=int(cfg('taux_fc') or 2850), tsys=cfg('ticket_sys'), top_txt=cfg('top_text'), hcode=cfg('header_code'), fcode=cfg('footer_code'))

@app.route("/")
def index():
    if cfg('maintenance') == 'Active' and not session.get('adm'):
        return "<div style='text-align:center;padding:50px;font-family:sans-serif'><h1>🚧 Site en maintenance</h1><p>Luka-Boost revient dans quelques minutes.</p></div>"
    conn = db()
    msg, taux = request.args.get("msg",""), int(cfg('taux_fc') or 2850)
    if "user" not in session:
        conn.close()
        reg_btn = '<a href="/register" class="btn bg-y">Créer un Compte Gratuit</a>' if cfg('signup_page')=='Enabled' else ''
        body = f"""<div class="card" style="text-align:center"><div class="pill">🛡️ PANEL N°1 EN RDC & AFRIQUE</div>
        <h1>Propulsez vos réseaux sociaux <span>en quelques minutes</span></h1>
        <p style="color:var(--mut);font-size:14px;line-height:1.6">Abonnés, Likes et Vues réels sur TikTok, Facebook, Instagram, YouTube et Telegram. Livraison automatique 24h/24.</p>
        {reg_btn}<a href="/services" class="btn bg-d">Voir Nos Services & Tarifs</a></div>
        <div class="card"><h2 style="text-align:center;margin:0 0 14px;font-size:20px">Espace Client</h2>
        <form method="POST" action="/login">
        <label>Nom d'utilisateur</label><input name="u" placeholder="Votre identifiant" required>
        <label>Mot de passe</label><input type="password" name="p" placeholder="••••••••" required>
        <button class="btn bg-o">Se Connecter</button></form></div>"""
        return render_client(body, msg, 0)

    u = conn.execute("SELECT username, balance FROM users WHERE username=?", (session["user"],)).fetchone()
    cnt = conn.execute("SELECT COUNT(*) FROM orders WHERE username=?", (session["user"],)).fetchone()[0]
    srvs = conn.execute("SELECT id, category, name, rate_usd, min_qty, max_qty, avg_time FROM services").fetchall()
    conn.close()
    opts = "".join([f'<option value="{s["id"]}" data-cat="{s["category"]}" data-r="{s["rate_usd"]}" data-min="{s["min_qty"]}" data-max="{s["max_qty"]}" data-t="{s["avg_time"]}">[{s["category"]}] {s["name"]} - ${s["rate_usd"]}</option>' for s in srvs])
    body = f"""<div class="grid2">
    <div class="stat"><small style="color:var(--mut)">Compte</small><div style="font-weight:800;font-size:15px">👤 {u['username']}</div></div>
    <div class="stat"><small style="color:var(--mut)">Solde</small><div style="font-weight:800;font-size:15px;color:#10b981">$ {u['balance']:.2f}</div><small style="color:var(--mut)">≈ {int(u['balance']*taux)} FC</small></div>
    <div class="stat"><small style="color:var(--mut)">Commandes</small><div style="font-weight:800;font-size:15px">📦 {cnt}</div></div>
    <div class="stat"><small style="color:var(--mut)">Portefeuille</small><div><a href="/funds" style="color:#f59e0b;font-weight:800;text-decoration:none;font-size:14px">Recharger →</a></div></div>
    </div>
    <div class="sgrid">
        <button type="button" class="sbtn on" onclick="flt('ALL',this)">🌐 Tout</button>
        <button type="button" class="sbtn" onclick="flt('TikTok',this)">🎵 TikTok</button>
        <button type="button" class="sbtn" onclick="flt('Instagram',this)">📸 Insta</button>
        <button type="button" class="sbtn" onclick="flt('Facebook',this)">📘 Fb</button>
        <button type="button" class="sbtn" onclick="flt('YouTube',this)">▶️ YouTube</button>
        <button type="button" class="sbtn" onclick="flt('Telegram',this)">✈️ Tg</button>
        <button type="button" class="sbtn" onclick="flt('Twitter',this)">🐦 X/Tw</button>
        <button type="button" class="sbtn" onclick="flt('Spotify',this)">🎧 Spotify</button>
    </div>
    <div class="tabs"><a href="/" class="tab act">🛒 Nouvelle commande</a><a href="/funds" class="tab">💳 Ajouter des fonds</a></div>
    <div class="card"><form method="POST" action="/order">
    <label>Service</label><select name="sid" id="s" onchange="c()">{opts}</select>
    <label>Temps moyen</label><input id="tm" readonly value="15 min">
    <label>Lien du profil ou de la vidéo</label><input type="url" name="link" placeholder="https://..." required>
    <label>Quantité</label><input type="number" name="qty" id="q" value="1000" oninput="c()" required>
    <div id="mm" style="font-size:11px;color:var(--mut);margin:-10px 0 12px">Min: 10 - Max: 1000000</div>
    <label>Frais à payer</label><input id="f" readonly style="font-weight:800;font-size:16px;color:#10b981">
    <button class="btn bg-o">Soumettre la commande</button></form></div>
    <script>
    const allOpts = Array.from(document.getElementById('s').options);
    function flt(cat, btn){{
        document.querySelectorAll('.sbtn').forEach(b=>b.classList.remove('on')); btn.classList.add('on');
        let sel = document.getElementById('s'); sel.innerHTML='';
        allOpts.forEach(o=>{{ if(cat==='ALL'||o.dataset.cat.toLowerCase().includes(cat.toLowerCase())) sel.add(o); }});
        c();
    }}
    function c(){{
        let s=document.getElementById('s'); if(!s.options.length)return;
        let o=s.options[s.selectedIndex],r=parseFloat(o.dataset.r),q=parseInt(document.getElementById('q').value)||0,usd=(r/1000)*q;
        document.getElementById('tm').value=o.dataset.t;
        document.getElementById('mm').innerText="Min: "+o.dataset.min+" - Max: "+o.dataset.max;
        document.getElementById('f').value="$ "+usd.toFixed(2)+"  ("+Math.round(usd*{taux})+" FC)";
    }} c();
    </script>"""
    return render_client(body, msg, u['balance'])

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        conn = db()
        try:
            akey = "lk_" + request.form["u"].lower() + "_2026"
            conn.execute("INSERT INTO users (username,email,password,balance,api_key,created_at) VALUES (?,?,?,0,?,?)",
                         (request.form["u"],request.form["e"],request.form["p"],akey,str(datetime.date.today())))
            conn.commit()
            session["user"] = request.form["u"]
            conn.close()
            return redirect("/")
        except:
            conn.close()
            return redirect("/register?msg=Ce+nom+est+déjà+utilisé")
    body = """<div class="card"><h2 style="text-align:center;margin-top:0">Créer un Compte</h2><form method="POST">
    <label>Nom d'utilisateur</label><input name="u" required><label>Email</label><input type="email" name="e" required>
    <label>Mot de passe</label><input type="password" name="p" required><button class="btn bg-y">S'inscrire</button></form></div>"""
    return render_client(body, request.args.get("msg",""), 0)

@app.route("/login", methods=["POST"])
def login():
    conn = db()
    u = conn.execute("SELECT username FROM users WHERE username=? AND password=?", (request.form["u"],request.form["p"])).fetchone()
    conn.close()
    if u:
        session["user"] = u['username']
        return redirect("/")
    return redirect("/?msg=Identifiants+incorrects")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/funds", methods=["GET","POST"])
def funds():
    if "user" not in session: return redirect("/")
    conn = db()
    msg = ""
    if request.method == "POST":
        code = request.form.get("code","").strip().upper()
        cp = conn.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
        if cp and session["user"] not in cp["used_by"]:
            conn.execute("UPDATE users SET balance=balance+? WHERE username=?", (cp["amount"], session["user"]))
            conn.execute("UPDATE coupons SET used_by=used_by||? WHERE id=?", (session["user"]+",", cp["id"]))
            conn.commit()
            msg = f"Coupon validé ! +${cp['amount']:.2f} ajoutés à votre solde."
        else:
            msg = "Code coupon invalide ou déjà utilisé."
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()['balance']
    conn.close()
    wa, u = cfg('whatsapp').replace("+",""), session["user"]
    body = f"""<div class="tabs"><a href="/" class="tab">🛒 Nouvelle commande</a><a href="/funds" class="tab act">💳 Ajouter des fonds</a></div>
    <div class="card" style="background:#111318;color:#fff">
    <div style="font-size:12px;font-weight:800;margin-bottom:12px">PAIEMENT MOBILE MONEY RDC 🇨🇩</div>
    <div class="grid2">
    <a href="https://wa.me{wa}?text=Depot+MPesa+LukaBoost+{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#e60000">M-Pesa</div><b>M-Pesa</b><br><small>{cfg('mpesa')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Orange+LukaBoost+{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#ff7900">Orange</div><b>Orange Money</b><br><small>{cfg('orange')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Airtel+LukaBoost+{u}" class="pay" target="_blank"><span class="tag">RDC</span><div class="plogo" style="background:#ed1c24">Airtel</div><b>Airtel Money</b><br><small>{cfg('airtel')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Illicocash+LukaBoost+{u}" class="pay" target="_blank"><span class="tag">RAWBANK</span><div class="plogo" style="background:#2563eb">Illico</div><b>Illicocash</b><br><small>Rawbank RDC</small></a>
    </div></div>
    <div class="card"><h3 style="margin-top:0">🎟️ Utiliser un Code Promo / Coupon</h3>
    <form method="POST"><input name="code" placeholder="Entrez votre code promo" required><button class="btn bg-g">Activer le coupon</button></form></div>"""
    return render_client(body, msg, bal)

@app.route("/order", methods=["POST"])
def order():
    if "user" not in session: return redirect("/")
    conn = db()
    u = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()
    s = conn.execute("SELECT * FROM services WHERE id=?", (request.form["sid"],)).fetchone()
    qty = int(request.form["qty"])
    cost = (s['rate_usd']/1000.0)*qty
    if u['balance'] < cost:
        conn.close()
        return redirect("/funds")
    oid, st = "LOCAL", "Pending"
    try:
        r = requests.post(cfg('api_url'), data={"key":cfg('api_key'),"action":"add","service":s['api_service_id'],"link":request.form["link"],"quantity":qty}, timeout=12).json()
        if "order" in r: oid, st = str(r["order"]), "In progress"
        else: st = "Failed"
    except: st = "Failed"
    conn.execute("UPDATE users SET balance=balance-? WHERE username=?", (cost, session["user"]))
    conn.execute("INSERT INTO orders (username,service_name,link,quantity,charge_usd,api_order_id,status,created_at) VALUES (?,?,?,?,?,?,?,?)",
                 (session["user"],s['name'],request.form["link"],qty,cost,oid,st,str(datetime.date.today())))
    conn.commit()
    conn.close()
    return redirect("/orders")

@app.route("/orders")
def orders():
    if "user" not in session: return redirect("/")
    conn = db()
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()['balance']
    rows = conn.execute("SELECT * FROM orders WHERE username=? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    tr = "".join([f"<tr><td>#{r['id']}</td><td>{r['service_name']}</td><td>{r['quantity']}</td><td>${r['charge_usd']:.2f}</td><td><span class='pill' style='margin:0'>{r['status']}</span></td></tr>" for r in rows])
    return render_client(f"<div class='card'><h3 style='margin-top:0'>📦 Historique des commandes</h3><table><tr><th>ID</th><th>Service</th><th>Qté</th><th>Prix</th><th>Statut</th></tr>{tr if tr else '<tr><td colspan=5>Aucune commande</td></tr>'}</table></div>", "", bal)

@app.route("/services")
def services():
    conn = db()
    taux = int(cfg('taux_fc') or 2850)
    rows = conn.execute("SELECT * FROM services").fetchall()
    u = conn.execute("SELECT balance FROM users WHERE username=?", (session.get("user",""),)).fetchone()
    conn.close()
    tr = "".join([f"<tr><td>{r['api_service_id']}</td><td><b>{r['category']}</b> - {r['name']}</td><td><b>${r['rate_usd']}</b><br><small>{int(r['rate_usd']*taux)} FC</small></td></tr>" for r in rows])
    return render_client(f"<div class='card'><h3 style='margin-top:0'>📋 Catalogue & Tarifs / 1K</h3><table><tr><th>ID</th><th>Service</th><th>Prix</th></tr>{tr}</table></div>", "", u['balance'] if u else 0)

@app.route("/tickets", methods=["GET","POST"])
def tickets():
    if "user" not in session: return redirect("/")
    conn = db()
    if request.method == "POST":
        conn.execute("INSERT INTO tickets (username,subject,message) VALUES (?,?,?)", (session["user"],request.form["sub"],request.form["msg"]))
        conn.commit()
    bal = conn.execute("SELECT balance FROM users WHERE username=?", (session["user"],)).fetchone()['balance']
    tks = conn.execute("SELECT * FROM tickets WHERE username=? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    lst = "".join([f"<div style='border-bottom:1px solid var(--brd);padding:10px 0'><b>#{t['id']} {t['subject']}</b> ({t['status']})<p style='margin:4px 0;font-size:13px'>{t['message']}</p>{'<div style=\"background:#dcfce7;color:#065f46;padding:8px;border-radius:8px;font-size:12px\"><b>Réponse Admin :</b> '+t['reply']+'</div>' if t['reply'] else ''}</div>" for t in tks])
    body = f"""<div class="card"><h3 style="margin-top:0">🎫 Ouvrir un Ticket Support</h3><form method="POST">
    <input name="sub" placeholder="Sujet (ex: Commande #12, Dépôt M-Pesa)" required><textarea name="msg" placeholder="Décrivez votre demande..." required></textarea>
    <button class="btn bg-y">Envoyer le ticket</button></form></div><div class="card"><h3 style="margin-top:0">Mes Tickets</h3>{lst if lst else '<p>Aucun ticket.</p>'}</div>"""
    return render_client(body, "", bal)

@app.route("/api-docs")
def api_docs():
    if "user" not in session: return redirect("/")
    conn = db()
    u = conn.execute("SELECT * FROM users WHERE username=?", (session["user"],)).fetchone()
    conn.close()
    body = f"""<div class="card"><h3 style="margin-top:0">🔌 API Revendeur Luka-Boost</h3>
    <label>URL API</label><input value="{request.host_url}api/v2" readonly>
    <label>Votre Clé API</label><input value="{u['api_key']}" readonly>
    <p style="font-size:12px;color:var(--mut)">Compatible avec tous les scripts SMM Panels (action: services, add, balance).</p></div>"""
    return render_client(body, "", u['balance'])

@app.route("/api/v2", methods=["POST","GET"])
def api_v2():
    key = request.values.get("key","")
    act = request.values.get("action","")
    conn = db()
    u = conn.execute("SELECT * FROM users WHERE api_key=?", (key,)).fetchone()
    if not u:
        conn.close()
        return jsonify({"error": "Invalid API key"})
    if act == "balance":
        conn.close()
        return jsonify({"balance": str(u['balance']), "currency": "USD"})
    elif act == "services":
        srvs = conn.execute("SELECT * FROM services").fetchall()
        conn.close()
        return jsonify([{"service": s['id'], "name": s['name'], "category": s['category'], "rate": str(s['rate_usd']), "min": str(s['min_qty']), "max": str(s['max_qty'])} for s in srvs])
    conn.close()
    return jsonify({"error": "Action unsupported"})

# --- PAGE ADMINISTRATEUR ULTRA-COMPLETE ---
ADMIN_LOGIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Login - Luka-Boost</title>
<style>
*{box-sizing:border-box;font-family:sans-serif}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#6366f1 0%,#a855f7 35%,#ec4899 70%,#f59e0b 100%);padding:20px}
.glass{width:100%;max-width:380px;background:rgba(255,255,255,0.18);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,0.35);border-radius:24px;padding:32px 24px;color:#fff;box-shadow:0 15px 35px rgba(0,0,0,0.2)}
.avatar{width:76px;height:76px;border-radius:50%;border:2px solid rgba(255,255,255,0.7);margin:0 auto 24px;display:flex;align-items:center;justify-content:center;font-size:38px;background:rgba(255,255,255,0.15)}
input{width:100%;padding:14px 18px;border-radius:30px;border:1px solid rgba(255,255,255,0.4);background:rgba(255,255,255,0.15);color:#fff;font-size:15px;margin-bottom:14px;outline:none}
input::placeholder{color:rgba(255,255,255,0.85)}
.btn{width:100%;padding:14px;border-radius:30px;border:none;background:#fff;color:#111;font-size:17px;font-weight:700;cursor:pointer;margin-top:8px}
</style></head><body>
<div class="glass"><div class="avatar">👤</div>
{% if err %}<p style="text-align:center;background:rgba(0,0,0,0.4);padding:8px;border-radius:10px;font-size:13px">{{ err }}</p>{% endif %}
<form method="POST">
<input name="u" placeholder="Nom d'utilisateur (admin)" required>
<input type="password" name="pw" placeholder="Mot de passe" required>
<input name="code" placeholder="Enter Code from Authenticator App (If Setup)">
<label style="display:flex;align-items:center;gap:8px;font-size:14px;margin:6px 0 18px"><input type="checkbox" checked style="width:18px;height:18px;margin:0"> Remember me</label>
<button class="btn">Login</button>
</form></div></body></html>"""

@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method == "POST" and "pw" in request.form:
        if request.form.get("pw") == ADMIN_PASS:
            session["adm"] = True
        else:
            return render_template_string(ADMIN_LOGIN_HTML, err="Mot de passe incorrect")
    if not session.get("adm"):
        return render_template_string(ADMIN_LOGIN_HTML, err="")

    conn = db()
    msg = ""
    if request.method == "POST":
        a = request.form.get("act")
        if a == "settings":
            for k in ['panel_name','maintenance','taux_fc','api_url','api_key','profit_margin','whatsapp','mpesa','airtel','orange','signup_page','ticket_sys','top_text','header_code','footer_code']:
                if k in request.form:
                    conn.execute("UPDATE settings SET value=? WHERE key=?", (request.form[k], k))
            msg = "Paramètres mis à jour avec succès !"
        elif a == "fund":
            conn.execute("UPDATE users SET balance=balance+? WHERE username=?", (float(request.form["amt"]), request.form["u"]))
            msg = "Solde client crédité !"
        elif a == "srv":
            conn.execute("INSERT INTO services (api_service_id,category,name,rate_usd,min_qty,max_qty,avg_time) VALUES (?,?,?,?,10,1000000,'15 min')",
                         (int(request.form["aid"]), request.form["cat"], request.form["n"], float(request.form["r"])))
            msg = "Nouveau service ajouté !"
        elif a == "del_srv":
            conn.execute("DELETE FROM services WHERE id=?", (int(request.form["sid"]),))
            msg = "Service supprimé !"
        elif a == "sync_api":
            try:
                margin = 1 + (float(cfg('profit_margin') or 35) / 100.0)
                data = requests.post(cfg('api_url'), data={"key": cfg('api_key'), "action": "services"}, timeout=15).json()
                if isinstance(data, list):
                    count = 0
                    for item in data[:40]:
                        rate = round(float(item.get("rate", 1)) * margin, 2)
                        conn.execute("INSERT INTO services (api_service_id,category,name,rate_usd,min_qty,max_qty,avg_time) VALUES (?,?,?,?,?,?,?)",
                                     (int(item["service"]), item.get("category","Importé"), item["name"], rate, int(item.get("min",10)), int(item.get("max",100000)), "15 min"))
                        count += 1
                    msg = f"{count} services importés automatiquement avec +{cfg('profit_margin')}% de marge !"
                else:
                    msg = "Erreur API : vérifiez votre URL et votre Clé API."
            except Exception as e:
                msg = "Impossible de joindre l'API fournisseur."
        elif a == "coupon":
            conn.execute("INSERT OR IGNORE INTO coupons (code,amount) VALUES (?,?)", (request.form["code"].upper(), float(request.form["amt"])))
            msg = "Coupon créé !"
        elif a == "reply_tk":
            conn.execute("UPDATE tickets SET reply=?, status='Répondu' WHERE id=?", (request.form["rep"], int(request.form["tid"])))
            msg = "Réponse envoyée au client !"
        conn.commit()

    tot_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    tot_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    fail_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE status='Failed'").fetchone()[0]
    tot_pay = conn.execute("SELECT IFNULL(SUM(charge_usd),0) FROM orders").fetchone()[0]
    users = conn.execute("SELECT * FROM users").fetchall()
    srvs = conn.execute("SELECT * FROM services").fetchall()
    ords = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20").fetchall()
    tks = conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
    c = {k: cfg(k) for k in ['panel_name','maintenance','taux_fc','api_url','api_key','profit_margin','whatsapp','mpesa','airtel','orange','signup_page','ticket_sys','top_text','header_code','footer_code']}
    conn.close()

    u_rows = "".join([f"<tr><td>{u['username']}</td><td>{u['email']}</td><td><b>${u['balance']:.2f}</b></td></tr>" for u in users])
    s_rows = "".join([f"<tr><td>{s['api_service_id']}</td><td>[{s['category']}] {s['name']}</td><td><b>${s['rate_usd']}</b></td><td><form method='POST' style='margin:0'><input type='hidden' name='act' value='del_srv'><input type='hidden' name='sid' value='{s['id']}'><button style='background:#ef4444;color:#fff;border:none;padding:4px 8px;border-radius:4px'>X</button></form></td></tr>" for s in srvs])
    o_rows = "".join([f"<tr><td>#{o['id']}</td><td>{o['username']}</td><td>{o['service_name']} ({o['quantity']})</td><td>${o['charge_usd']:.2f}</td><td>{o['status']}</td></tr>" for o in ords])
    t_rows = "".join([f"<div style='border-bottom:1px solid #eee;padding:8px 0'><b>#{t['id']} {t['username']} - {t['subject']}</b>: {t['message']}<form method='POST' style='margin-top:6px;display:flex;gap:6px'><input type='hidden' name='act' value='reply_tk'><input type='hidden' name='tid' value='{t['id']}'><input name='rep' placeholder='Votre réponse...' value='{t['reply']}' style='margin:0'><button class='btn-blue' style='width:auto;padding:8px 14px'>Répondre</button></form></div>" for t in tks])

    ADMIN_DASH = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Admin Dashboard - Luka-Boost</title>
    <style>
    *{{box-sizing:border-box;font-family:sans-serif}}body{{margin:0;background:#f3f4f6;color:#111;padding-bottom:60px}}
    .navtop{{background:#fff;padding:12px 16px;border-bottom:1px solid #e5e7eb;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:50}}
    .menu{{display:none;background:#fff;border-bottom:1px solid #ddd;padding:10px 16px}}.menu.show{{display:block}}
    .mitem{{display:block;padding:10px 12px;color:#2563eb;text-decoration:none;font-weight:600;border-radius:6px;font-size:14px}}
    .mitem.act{{background:#2563eb;color:#fff}}
    .wrap{{max-width:620px;margin:16px auto;padding:0 14px}}
    .stat-card{{background:#fff;border-radius:10px;padding:18px;margin-bottom:12px;border:1px solid #e5e7eb;display:flex;justify-content:space-between;align-items:center}}
    .stat-num{{font-size:26px;font-weight:800;color:#111}}
    .block{{border-radius:10px;padding:18px;margin-bottom:16px;color:#fff}}
    .b-yel{{background:#f59e0b;color:#111}}.b-pur{{background:#7c3aed}}.b-blu{{background:#0284c7}}.b-org{{background:#ea580c}}.b-pnk{{background:#f472b6;color:#111}}.b-grn{{background:#16a34a}}.b-wht{{background:#fff;color:#111;border:1px solid #e5e7eb}}
    label{{display:block;font-weight:700;font-size:13px;margin:8px 0 4px}}
    input,select,textarea{{width:100%;padding:11px;border-radius:6px;border:1px solid rgba(0,0,0,0.15);background:#fff;color:#111;font-size:14px;margin-bottom:8px}}
    .btn-blue{{background:#2563eb;color:#fff;border:none;padding:13px 20px;border-radius:6px;font-size:15px;font-weight:700;cursor:pointer;width:100%}}
    table{{width:100%;border-collapse:collapse;font-size:12px;background:#fff;color:#111}}th,td{{padding:8px;border-bottom:1px solid #eee;text-align:left}}
    </style></head><body>
    <div class="navtop">
        <div style="display:flex;align-items:center;gap:8px;font-weight:900">{LOGO_SVG} Luka-Boost Admin</div>
        <button onclick="document.getElementById('m').classList.toggle('show')" style="border:1px solid #ccc;background:#fff;padding:6px 10px;border-radius:6px;font-size:18px">☰</button>
    </div>
    <div class="menu" id="m">
        <a href="#dash" class="mitem act" onclick="document.getElementById('m').classList.remove('show')">📊 Admin Dashboard</a>
        <a href="#users" class="mitem" onclick="document.getElementById('m').classList.remove('show')">👥 Users ({tot_users})</a>
        <a href="#services" class="mitem" onclick="document.getElementById('m').classList.remove('show')">☰ Services & Import API</a>
        <a href="#orders" class="mitem" onclick="document.getElementById('m').classList.remove('show')">🛍️ Orders ({tot_orders})</a>
        <a href="#coupons" class="mitem" onclick="document.getElementById('m').classList.remove('show')">🎟️ Coupons & Tickets</a>
        <a href="#settings" class="mitem" onclick="document.getElementById('m').classList.remove('show')">⚙️ Settings & Fournisseur</a>
        <a href="/" class="mitem" style="color:#16a34a">🌐 Voir le site client</a>
    </div>

    <div class="wrap" id="dash">
        {f'<div style="background:#dcfce7;color:#166534;padding:12px;border-radius:8px;margin-bottom:14px;font-weight:bold">{msg}</div>' if msg else ''}
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Total Users</div><div class="stat-num">{tot_users}</div></div><span style="font-size:28px">👥</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Total Orders</div><div class="stat-num">{tot_orders}</div></div><span style="font-size:28px">🛒</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Failed Orders</div><div class="stat-num" style="color:#ef4444">{fail_orders}</div></div><span style="font-size:28px">⚠️</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Payments ($)</div><div class="stat-num" style="color:#16a34a">${tot_pay:.2f}</div></div><span style="font-size:28px">💳</span></div>

        <div class="block b-wht" id="services">
            <h3 style="margin-top:0">⚡ Importation Automatique & Ajout de Service</h3>
            <form method="POST" style="margin-bottom:16px"><input type="hidden" name="act" value="sync_api">
                <button class="btn-blue" style="background:#7c3aed">🔄 Importer les services du fournisseur (+{c['profit_margin']}% marge)</button>
            </form>
            <form method="POST"><input type="hidden" name="act" value="srv">
            <label>ID Service Fournisseur</label><input type="number" name="aid" required>
            <label>Catégorie (TikTok, Instagram, Facebook, YouTube...)</label><input name="cat" required>
            <label>Nom du service affiché</label><input name="n" required>
            <label>Votre Prix de vente pour 1000 ($)</label><input type="number" step="0.01" name="r" required>
            <button class="btn-blue">Ajouter manuellement</button></form>
            <h4 style="margin:16px 0 8px">Catalogue actif ({len(srvs)} services)</h4>
            <table><tr><th>ID</th><th>Service</th><th>Prix</th><th>Suppr</th></tr>{s_rows}</table>
        </div>

        <div class="block b-wht" id="users">
            <h3 style="margin-top:0">💰 Créditer un client</h3>
            <form method="POST"><input type="hidden" name="act" value="fund">
            <label>Nom d'utilisateur</label><input name="u" required>
            <label>Montant reçu en USD ($)</label><input type="number" step="0.01" name="amt" required>
            <button class="btn-blue" style="background:#16a34a">Créditer le solde</button></form>
            <h4 style="margin:16px 0 8px">Clients inscrits</h4>
            <table><tr><th>Username</th><th>Email</th><th>Solde</th></tr>{u_rows}</table>
        </div>

        <div class="block b-wht" id="coupons">
            <h3 style="margin-top:0">🎟️ Créer un Code Promo & Répondre aux Tickets</h3>
            <form method="POST" style="margin-bottom:16px"><input type="hidden" name="act" value="coupon">
            <input name="code" placeholder="Code promo (ex: LUKA2026)" required>
            <input type="number" step="0.01" name="amt" placeholder="Bonus en USD ($)" required>
            <button class="btn-blue" style="background:#ea580c">Créer le coupon</button></form>
            <h4>Tickets Support ({len(tks)})</h4>{t_rows if t_rows else '<p style="font-size:13px;color:#666">Aucun ticket.</p>'}
        </div>

        <form method="POST" id="settings"><input type="hidden" name="act" value="settings">
            <div class="block b-yel">
                <label>Panel name</label><input name="panel_name" value="{c['panel_name']}">
                <label>Maintenance mode</label><select name="maintenance"><option {'selected' if c['maintenance']=='Inactive' else ''}>Inactive</option><option {'selected' if c['maintenance']=='Active' else ''}>Active</option></select>
            </div>
            <div class="block b-pur">
                <h4 style="margin:0 0 8px">🔗 API Fournisseur & Marge Bénéficiaire</h4>
                <label>URL API Fournisseur</label><input name="api_url" value="{c['api_url']}">
                <label>Clé API Fournisseur</label><input name="api_key" value="{c['api_key']}">
                <label>Marge bénéficiaire automatique (%)</label><input type="number" name="profit_margin" value="{c['profit_margin']}">
                <label>Taux 1 USD en FC</label><input type="number" name="taux_fc" value="{c['taux_fc']}">
            </div>
            <div class="block b-blu">
                <h4 style="margin:0 0 8px">🇨🇩 Paiements RDC & WhatsApp</h4>
                <label>WhatsApp Support</label><input name="whatsapp" value="{c['whatsapp']}">
                <label>Numéro M-Pesa</label><input name="mpesa" value="{c['mpesa']}">
                <label>Numéro Airtel Money</label><input name="airtel" value="{c['airtel']}">
                <label>Numéro Orange Money</label><input name="orange" value="{c['orange']}">
            </div>
            <div class="block b-org">
                <label>Ticket system</label><select name="ticket_sys"><option {'selected' if c['ticket_sys']=='Enabled' else ''}>Enabled</option><option {'selected' if c['ticket_sys']=='Disabled' else ''}>Disabled</option></select>
            </div>
            <div class="block b-pnk">
                <label>Signup page</label><select name="signup_page"><option {'selected' if c['signup_page']=='Enabled' else ''}>Enabled</option><option {'selected' if c['signup_page']=='Disabled' else ''}>Disabled</option></select>
                <label>Top Slid Text</label><input name="top_text" value="{c['top_text']}">
            </div>
            <div class="block b-grn">
                <label>Header codes</label><textarea name="header_code" rows="2">{c['header_code']}</textarea>
                <label>Footer codes</label><textarea name="footer_code" rows="2">{c['footer_code']}</textarea>
            </div>
            <button class="btn-blue">Update Settings</button>
        </form>

        <div class="block b-wht" id="orders" style="margin-top:16px">
            <h3 style="margin-top:0">🛍️ Dernières Commandes</h3>
            <table><tr><th>ID</th><th>Client</th><th>Service</th><th>Frais</th><th>Statut</th></tr>{o_rows}</table>
        </div>
    </div></body></html>"""
    return ADMIN_DASH
