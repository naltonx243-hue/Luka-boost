from flask import Flask, render_template_string, request, redirect, session
import sqlite3, requests

app = Flask(__name__)
app.secret_key = "lukaboost_master_key_2026"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

# Logo SVG fidèle à votre image Luka-Boost (fusée jaune & blanche)
LOGO_SVG = """<svg width="28" height="28" viewBox="0 0 100 100" fill="none"><rect width="100" height="100" rx="20" fill="#111318"/><path d="M25 20H42V65H78V80H25V20Z" fill="#fff"/><path d="M25 20H32V73H78V80H25V20Z" fill="#facc15"/><path d="M35 65C45 55 60 35 82 22C75 45 58 60 45 68L35 65Z" fill="#facc15"/><path d="M55 38L78 24L66 47L55 38Z" fill="#fff"/></svg>"""

def init_db():
    conn = sqlite3.connect('lukaboost.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id INTEGER, category TEXT, name TEXT, rate_usd REAL, min_qty INTEGER, max_qty INTEGER)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, service_name TEXT, link TEXT, quantity INTEGER, charge_usd REAL, api_order_id TEXT, status TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    defaults = [
        ('panel_name', 'Luka-Boost'), ('maintenance', 'Inactive'), ('taux_fc', '2850'),
        ('api_url', 'https://josmanboost.com'), ('api_key', 'VOTRE_CLE_API_ICI'),
        ('whatsapp', '+243000000000'), ('mpesa', '0810000000'), ('airtel', '0990000000'), ('orange', '0890000000'),
        ('signup_page', 'Enabled'), ('ticket_sys', 'Enabled'), ('top_text', 'Bienvenue sur Luka-Boost RDC - Paiement Mobile Money 24/7'),
        ('header_code', ''), ('footer_code', '')
    ]
    for k, v in defaults:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (43922, 'TikTok', 'TikTok Likes Haute Qualite [1K]', 1.02, 10, 1000000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (43923, 'TikTok', 'TikTok Abonnes Reels [1K]', 1.80, 100, 50000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (10210, 'Facebook', 'Facebook Abonnes Page [1K]', 1.00, 100, 100000)")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty) VALUES (20510, 'Instagram', 'Instagram Followers HQ [1K]', 0.95, 50, 100000)")
    conn.commit()
    conn.close()

init_db()

def cfg(k):
    conn = sqlite3.connect('lukaboost.db')
    r = conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    conn.close()
    return r[0] if r else ""

CLIENT_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ pname }} - SMM Panel RDC</title>
<style>
:root{--bg:#f1f5f9;--card:#fff;--txt:#0f172a;--mut:#64748b;--inp:#f8fafc;--brd:#e2e8f0;--yel:#facc15;--grn:#10b981}
body.dark{--bg:#0b0f19;--card:#131a2a;--txt:#f8fafc;--mut:#94a3b8;--inp:#1e293b;--brd:#334155}
*{box-sizing:border-box;font-family:sans-serif}body{margin:0;background:var(--bg);color:var(--txt);padding-bottom:80px}
.top{background:#111318;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100}
.brand{display:flex;align-items:center;gap:8px;color:#fff;text-decoration:none;font-weight:900;font-size:18px}.brand span{color:var(--yel)}
.box{max-width:500px;margin:16px auto;padding:0 15px}.card{background:var(--card);border-radius:18px;padding:20px;margin-bottom:16px;border:1px solid var(--brd)}
.btn{display:block;width:100%;padding:14px;border-radius:12px;border:none;font-weight:800;font-size:15px;text-align:center;text-decoration:none;cursor:pointer;margin-bottom:10px}
.bg-y{background:var(--yel);color:#111}.bg-d{background:#111318;color:#fff}.bg-g{background:var(--grn);color:#fff}
input,select{width:100%;padding:13px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);margin:5px 0 14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}.stat{background:var(--card);padding:14px;border-radius:14px;border:1px solid var(--brd)}
.pay{background:#fff;color:#111;border:1px solid #ddd;border-radius:14px;padding:14px;text-align:center;text-decoration:none;display:block}
.wa{position:fixed;bottom:18px;right:18px;width:54px;height:54px;background:#25d366;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:26px;text-decoration:none}
table{width:100%;border-collapse:collapse;font-size:12px}th,td{padding:9px 6px;border-bottom:1px solid var(--brd);text-align:left}
.alert{background:#fef3c7;color:#92400e;padding:11px;border-radius:10px;margin-bottom:12px;font-weight:700}
</style>{{ hcode|safe }}</head><body>
<div class="top"><a href="/" class="brand">{{ logo|safe }} <div>Luka<span>-Boost</span></div></a>
<div><button onclick="document.body.classList.toggle('dark')" style="background:#222;border:none;color:#fff;padding:6px 10px;border-radius:15px">🌙</button>
{% if session.get('user') %}<a href="/orders" style="color:#fff;margin:0 10px;text-decoration:none;font-size:13px">Commandes</a><a href="/logout" style="color:#f87171;text-decoration:none;font-size:13px">Quitter</a>
{% else %}<a href="/admin" style="color:#facc15;margin-left:10px;text-decoration:none;font-size:13px;font-weight:bold">Admin</a>{% endif %}</div></div>
<div class="box">{% if top_txt %}<div style="background:#111318;color:#facc15;padding:8px 12px;border-radius:10px;font-size:12px;margin-bottom:12px;text-align:center">📢 {{ top_txt }}</div>{% endif %}
{% if msg %}<div class="alert">{{ msg }}</div>{% endif %}{{ body|safe }}</div>
<a href="https://wa.me{{ wa.replace('+','') }}" class="wa" target="_blank">💬</a>{{ fcode|safe }}</body></html>"""

@app.route("/")
def index():
    if cfg('maintenance') == 'Active' and not session.get('adm'):
        return "<div style='text-align:center;padding:50px;font-family:sans-serif'><h1>🚧 Site en maintenance</h1><p>Luka-Boost revient dans quelques minutes.</p></div>"
    conn = sqlite3.connect('lukaboost.db')
    wa, msg, taux = cfg('whatsapp'), request.args.get("msg",""), int(cfg('taux_fc') or 2850)
    if "user" not in session:
        srvs = conn.execute("SELECT api_service_id, category, name, rate_usd FROM services").fetchall()
        conn.close()
        rows = "".join([f"<tr><td>{s[0]}</td><td><b>{s[1]}</b> - {s[2]}</td><td><b>${s[3]}</b><br><small>{int(s[3]*taux)} FC</small></td></tr>" for s in srvs])
        reg_btn = '<a href="/register" class="btn bg-y">Créer un Compte Gratuit</a>' if cfg('signup_page')=='Enabled' else ''
        body = f"""<div class="card" style="text-align:center"><h1 style="margin-top:0">Boostez vos réseaux avec <span style="color:#f59e0b">{cfg('panel_name')}</span></h1>
        <p style="color:var(--mut);font-size:14px">Abonnés, Likes et Vues réels en RDC. Paiement M-Pesa, Airtel Money & Orange Money.</p>{reg_btn}</div>
        <div class="card"><h3 style="margin-top:0">Connexion Client</h3><form method="POST" action="/login">
        <input name="u" placeholder="Nom d'utilisateur" required><input type="password" name="p" placeholder="Mot de passe" required>
        <button class="btn bg-d">Se Connecter</button></form></div>
        <div class="card"><h3 style="margin-top:0">Catalogue des Services (/ 1000)</h3><table><tr><th>ID</th><th>Service</th><th>Prix</th></tr>{rows}</table></div>"""
        return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=body, wa=wa, msg=msg, top_txt=cfg('top_text'), hcode=cfg('header_code'), fcode=cfg('footer_code'))

    u = conn.execute("SELECT username, balance FROM users WHERE username=?", (session["user"],)).fetchone()
    cnt = conn.execute("SELECT COUNT(*) FROM orders WHERE username=?", (session["user"],)).fetchone()[0]
    srvs = conn.execute("SELECT id, category, name, rate_usd FROM services").fetchall()
    conn.close()
    opts = "".join([f'<option value="{s[0]}" data-r="{s[3]}">[{s[1]}] {s[2]} - ${s[3]}</option>' for s in srvs])
    body = f"""<div class="grid2"><div class="stat"><small>Client</small><br><b>👤 {u[0]}</b></div>
    <div class="stat"><small>Solde</small><br><b style="color:#10b981">${u[1]:.2f} ({int(u[1]*taux)} FC)</b></div>
    <div class="stat"><small>Commandes</small><br><b>📦 {cnt}</b></div>
    <div class="stat"><small>Portefeuille</small><br><a href="/funds" style="color:#f59e0b;font-weight:bold">Recharger →</a></div></div>
    <div class="card"><h3 style="margin-top:0">🛒 Nouvelle Commande</h3><form method="POST" action="/order">
    <label>Service</label><select name="sid" id="s" onchange="c()">{opts}</select>
    <label>Lien</label><input type="url" name="link" placeholder="https://..." required>
    <label>Quantité</label><input type="number" name="qty" id="q" value="1000" oninput="c()" required>
    <label>Frais estimés</label><input id="f" readonly style="font-weight:bold">
    <button class="btn bg-y">Lancer la commande</button></form></div>
    <script>function c(){{let s=document.getElementById('s'),r=parseFloat(s.options[s.selectedIndex].getAttribute('data-r')),q=parseInt(document.getElementById('q').value)||0,usd=(r/1000)*q;document.getElementById('f').value="$ "+usd.toFixed(2)+" ("+Math.round(usd*{taux})+" FC)";}}c();</script>"""
    return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=body, wa=wa, msg=msg, top_txt=cfg('top_text'), hcode=cfg('header_code'), fcode=cfg('footer_code'))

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
            return redirect("/register?msg=Nom+deja+pris")
    body = """<div class="card"><h2 style="margin-top:0">Créer un Compte</h2><form method="POST">
    <input name="u" placeholder="Nom d'utilisateur" required><input type="email" name="e" placeholder="Email" required>
    <input type="password" name="p" placeholder="Mot de passe" required><button class="btn bg-y">S'inscrire</button></form></div>"""
    return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=body, wa=cfg('whatsapp'), msg=request.args.get("msg",""), top_txt="", hcode="", fcode="")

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
    wa, u = cfg('whatsapp').replace("+",""), session["user"]
    body = f"""<div class="card"><h3 style="margin-top:0">💳 Recharger via Mobile Money RDC</h3><div class="grid2">
    <a href="https://wa.me{wa}?text=Depot+MPesa+LukaBoost+{u}" class="pay" target="_blank"><b style="color:#e60000">M-Pesa</b><br><small>{cfg('mpesa')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Orange+LukaBoost+{u}" class="pay" target="_blank"><b style="color:#ff7900">Orange Money</b><br><small>{cfg('orange')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Airtel+LukaBoost+{u}" class="pay" target="_blank"><b style="color:#ed1c24">Airtel Money</b><br><small>{cfg('airtel')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Illicocash+LukaBoost+{u}" class="pay" target="_blank"><b style="color:#2563eb">Illicocash</b><br><small>Rawbank RDC</small></a>
    </div></div>"""
    return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=body, wa=cfg('whatsapp'), msg="", top_txt="", hcode="", fcode="")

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
        if "order" in r: oid, st = str(r["order"]), "Completed"
    except: st = "Failed"
    conn.execute("UPDATE users SET balance=balance-? WHERE username=?", (cost, session["user"]))
    conn.execute("INSERT INTO orders (username,service_name,link,quantity,charge_usd,api_order_id,status) VALUES (?,?,?,?,?,?,?)", (session["user"],s[1],request.form["link"],qty,cost,oid,st))
    conn.commit()
    conn.close()
    return redirect("/orders")

@app.route("/orders")
def orders():
    if "user" not in session: return redirect("/")
    conn = sqlite3.connect('lukaboost.db')
    rows = conn.execute("SELECT id, service_name, quantity, charge_usd, status FROM orders WHERE username=? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    tr = "".join([f"<tr><td>#{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>${r[3]:.2f}</td><td>{r[4]}</td></tr>" for r in rows])
    return render_template_string(CLIENT_HTML, pname=cfg('panel_name'), logo=LOGO_SVG, body=f"<div class='card'><h3>Mes Commandes</h3><table><tr><th>ID</th><th>Service</th><th>Qté</th><th>Prix</th><th>Statut</th></tr>{tr}</table></div>", wa=cfg('whatsapp'), msg="", top_txt="", hcode="", fcode="")

# --- PAGE ADMINISTRATEUR STYLE STARNEET / LUKA-BOOST ---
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

    conn = sqlite3.connect('lukaboost.db')
    msg = ""
    if request.method == "POST":
        a = request.form.get("act")
        if a == "settings":
            for k in ['panel_name','maintenance','taux_fc','api_url','api_key','whatsapp','mpesa','airtel','orange','signup_page','ticket_sys','top_text','header_code','footer_code']:
                if k in request.form:
                    conn.execute("UPDATE settings SET value=? WHERE key=?", (request.form[k], k))
            msg = "Paramètres mis à jour avec succès !"
        elif a == "fund":
            conn.execute("UPDATE users SET balance=balance+? WHERE username=?", (float(request.form["amt"]), request.form["u"]))
            msg = "Solde client crédité !"
        elif a == "srv":
            conn.execute("INSERT INTO services (api_service_id,category,name,rate_usd,min_qty,max_qty) VALUES (?,?,?,?,10,1000000)",
                         (int(request.form["aid"]), request.form["cat"], request.form["n"], float(request.form["r"])))
            msg = "Nouveau service ajouté !"
        elif a == "del_srv":
            conn.execute("DELETE FROM services WHERE id=?", (int(request.form["sid"]),))
            msg = "Service supprimé !"
        conn.commit()

    tot_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    tot_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    fail_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE status='Failed'").fetchone()[0]
    tot_pay = conn.execute("SELECT IFNULL(SUM(charge_usd),0) FROM orders").fetchone()[0]
    users = conn.execute("SELECT username, email, balance FROM users").fetchall()
    srvs = conn.execute("SELECT id, api_service_id, category, name, rate_usd FROM services").fetchall()
    ords = conn.execute("SELECT id, username, service_name, quantity, charge_usd, status FROM orders ORDER BY id DESC LIMIT 15").fetchall()
    c = {k: cfg(k) for k in ['panel_name','maintenance','taux_fc','api_url','api_key','whatsapp','mpesa','airtel','orange','signup_page','ticket_sys','top_text','header_code','footer_code']}
    conn.close()

    u_rows = "".join([f"<tr><td>{u[0]}</td><td>{u[1]}</td><td><b>${u[2]:.2f}</b></td></tr>" for u in users])
    s_rows = "".join([f"<tr><td>{s[1]}</td><td>[{s[2]}] {s[3]}</td><td><b>${s[4]}</b></td><td><form method='POST' style='margin:0'><input type='hidden' name='act' value='del_srv'><input type='hidden' name='sid' value='{s[0]}'><button style='background:#ef4444;color:#fff;border:none;padding:4px 8px;border-radius:4px'>X</button></form></td></tr>" for s in srvs])
    o_rows = "".join([f"<tr><td>#{o[0]}</td><td>{o[1]}</td><td>{o[2]} ({o[3]})</td><td>${o[4]:.2f}</td><td>{o[5]}</td></tr>" for o in ords])

    ADMIN_DASH = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Admin Dashboard - Luka-Boost</title>
    <style>
    *{{box-sizing:border-box;font-family:sans-serif}}body{{margin:0;background:#f3f4f6;color:#111;padding-bottom:60px}}
    .navtop{{background:#fff;padding:12px 16px;border-bottom:1px solid #e5e7eb;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:50}}
    .menu{{display:none;background:#fff;border-bottom:1px solid #ddd;padding:10px 16px}}.menu.show{{display:block}}
    .mitem{{display:block;padding:10px 12px;color:#2563eb;text-decoration:none;font-weight:600;border-radius:6px;font-size:14px}}
    .mitem.act{{background:#2563eb;color:#fff}}
    .wrap{{max-width:600px;margin:16px auto;padding:0 14px}}
    .stat-card{{background:#fff;border-radius:10px;padding:18px;margin-bottom:12px;border:1px solid #e5e7eb;display:flex;justify-content:space-between;align-items:center}}
    .stat-num{{font-size:26px;font-weight:800;color:#111}}
    .block{{border-radius:10px;padding:18px;margin-bottom:16px;color:#fff}}
    .b-yel{{background:#f59e0b;color:#111}}.b-pur{{background:#7c3aed}}.b-blu{{background:#0284c7}}.b-org{{background:#ea580c}}.b-pnk{{background:#f472b6;color:#111}}.b-grn{{background:#16a34a}}.b-wht{{background:#fff;color:#111;border:1px solid #e5e7eb}}
    label{{display:block;font-weight:700;font-size:13px;margin:8px 0 4px}}
    input,select,textarea{{width:100%;padding:11px;border-radius:6px;border:1px solid rgba(0,0,0,0.15);background:#fff;color:#111;font-size:14px;margin-bottom:8px}}
    .btn-blue{{background:#2563eb;color:#fff;border:none;padding:13px 22px;border-radius:6px;font-size:15px;font-weight:700;cursor:pointer;width:100%}}
    table{{width:100%;border-collapse:collapse;font-size:12px;background:#fff;color:#111}}th,td{{padding:8px;border-bottom:1px solid #eee;text-align:left}}
    </style></head><body>
    <div class="navtop">
        <div style="display:flex;align-items:center;gap:8px;font-weight:900">{LOGO_SVG} Luka-Boost Admin</div>
        <button onclick="document.getElementById('m').classList.toggle('show')" style="border:1px solid #ccc;background:#fff;padding:6px 10px;border-radius:6px;font-size:18px">☰</button>
    </div>
    <div class="menu" id="m">
        <a href="#dash" class="mitem act" onclick="document.getElementById('m').classList.remove('show')">📊 Admin Dashboard</a>
        <a href="#users" class="mitem" onclick="document.getElementById('m').classList.remove('show')">👥 Users ({tot_users})</a>
        <a href="#services" class="mitem" onclick="document.getElementById('m').classList.remove('show')">☰ Services & Prix</a>
        <a href="#orders" class="mitem" onclick="document.getElementById('m').classList.remove('show')">🛍️ Orders ({tot_orders})</a>
        <a href="#settings" class="mitem" onclick="document.getElementById('m').classList.remove('show')">⚙️ Settings & API Fournisseur</a>
        <a href="/" class="mitem" style="color:#16a34a">🌐 Voir le site client</a>
    </div>

    <div class="wrap" id="dash">
        {f'<div style="background:#dcfce7;color:#166534;padding:12px;border-radius:8px;margin-bottom:14px;font-weight:bold">{msg}</div>' if msg else ''}
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Total Users</div><div class="stat-num">{tot_users}</div></div><span style="font-size:28px">👥</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Total Orders</div><div class="stat-num">{tot_orders}</div></div><span style="font-size:28px">🛒</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Failed Orders</div><div class="stat-num" style="color:#ef4444">{fail_orders}</div></div><span style="font-size:28px">⚠️</span></div>
        <div class="stat-card"><div><div style="color:#6b7280;font-size:13px">Payments ($)</div><div class="stat-num" style="color:#16a34a">${tot_pay:.2f}</div></div><span style="font-size:28px">💳</span></div>

        <div class="block b-wht" id="services">
            <h3 style="margin-top:0">➕ Ajouter un Service & Fixer votre Prix</h3>
            <form method="POST"><input type="hidden" name="act" value="srv">
            <label>ID Service chez le fournisseur (ex: 43922)</label><input type="number" name="aid" required>
            <label>Catégorie (ex: TikTok, Facebook, Instagram)</label><input name="cat" required>
            <label>Nom du service affiché au client</label><input name="n" required>
            <label>Votre Prix de vente pour 1000 en USD ($)</label><input type="number" step="0.01" name="r" required>
            <button class="btn-blue">Ajouter le service</button></form>
            <h4 style="margin:16px 0 8px">Services actifs</h4>
            <table><tr><th>ID API</th><th>Service</th><th>Votre Prix</th><th>Suppr</th></tr>{s_rows}</table>
        </div>

        <div class="block b-wht" id="users">
            <h3 style="margin-top:0">💰 Créditer le solde d'un client</h3>
            <form method="POST"><input type="hidden" name="act" value="fund">
            <label>Nom d'utilisateur du client</label><input name="u" required>
            <label>Montant reçu en USD ($)</label><input type="number" step="0.01" name="amt" required>
            <button class="btn-blue" style="background:#16a34a">Créditer le compte</button></form>
            <h4 style="margin:16px 0 8px">Liste des utilisateurs</h4>
            <table><tr><th>Username</th><th>Email</th><th>Solde</th></tr>{u_rows}</table>
        </div>

        <form method="POST" id="settings"><input type="hidden" name="act" value="settings">
            <div class="block b-yel">
                <label>Panel name</label><input name="panel_name" value="{c['panel_name']}">
                <label>Maintenance mode</label><select name="maintenance"><option {'selected' if c['maintenance']=='Inactive' else ''}>Inactive</option><option {'selected' if c['maintenance']=='Active' else ''}>Active</option></select>
            </div>
            <div class="block b-pur">
                <h4 style="margin:0 0 8px">🔗 Connexion API Fournisseur (Automatisation)</h4>
                <label>URL API Fournisseur (ex: https://josmanboost.com)</label><input name="api_url" value="{c['api_url']}">
                <label>Clé API Fournisseur</label><input name="api_key" value="{c['api_key']}">
                <label>Taux de change (1 USD en Francs Congolais FC)</label><input type="number" name="taux_fc" value="{c['taux_fc']}">
            </div>
            <div class="block b-blu">
                <h4 style="margin:0 0 8px">🇨🇩 Moyen de paiement RDC & Support</h4>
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
                <label>Top Slid Text (Annonce en haut du site)</label><input name="top_text" value="{c['top_text']}">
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
