from flask import Flask, render_template_string, request, redirect, session
import sqlite3, requests

app = Flask(__name__)
app.secret_key = "lukaboost_secret_2026"
SITE_NAME = "Lukaboost"
TAUX_FC = 2850
ADMIN_PASSWORD = "admin123"

def init_db():
    conn = sqlite3.connect('lukaboost.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id INTEGER, name TEXT, rate_usd REAL)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, service_name TEXT, link TEXT, quantity INTEGER, charge_usd REAL, api_order_id TEXT, status TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    for k, v in [('api_url','https://josmanboost.com'),('api_key','VOTRE_CLE_API'),('whatsapp','+243000000000'),('mpesa','0810000000'),('airtel','0990000000'),('orange','0890000000')]:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        c.execute("INSERT INTO services (api_service_id, name, rate_usd) VALUES (43922, 'TikTok Likes HQ [1K]', 1.02)")
        c.execute("INSERT INTO services (api_service_id, name, rate_usd) VALUES (43923, 'TikTok Abonnes Actifs [1K]', 1.80)")
        c.execute("INSERT INTO services (api_service_id, name, rate_usd) VALUES (10210, 'Facebook Followers Reels [1K]', 1.00)")
        c.execute("INSERT INTO services (api_service_id, name, rate_usd) VALUES (20510, 'Instagram Followers HQ [1K]', 0.95)")
    conn.commit()
    conn.close()

init_db()

def cfg(k):
    conn = sqlite3.connect('lukaboost.db')
    r = conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    conn.close()
    return r[0] if r else ""

HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lukaboost - SMM Panel RDC</title>
<style>
*{box-sizing:border-box;font-family:sans-serif}body{margin:0;background:#f4f6f9;color:#111;padding-bottom:70px}
.top{background:#111827;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center}
.logo{background:#fff;color:#111;padding:4px 10px;border-radius:6px;font-weight:900;text-decoration:none}.logo span{color:#f59e0b}
.box{max-width:500px;margin:15px auto;padding:0 15px}.card{background:#fff;border-radius:16px;padding:18px;margin-bottom:15px;box-shadow:0 2px 8px rgba(0,0,0,.05)}
.btn{display:block;width:100%;padding:13px;border-radius:25px;border:none;font-weight:700;font-size:15px;text-align:center;text-decoration:none;cursor:pointer;margin-bottom:10px}
.bg-g{background:#38c172;color:#fff}.bg-d{background:#111827;color:#fff}.bg-o{background:linear-gradient(90deg,#f59e0b,#38c172);color:#fff}
input,select{width:100%;padding:12px;border-radius:10px;border:1px solid #ddd;background:#f8fafc;margin:6px 0 14px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:15px}.stat{background:#fff;padding:12px;border-radius:12px;border:1px solid #eee}
.pay{background:#fff;border:1px solid #ddd;border-radius:12px;padding:14px;text-align:center;text-decoration:none;color:#111;display:block}
.wa{position:fixed;bottom:18px;right:18px;width:54px;height:54px;background:#25d366;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:26px;text-decoration:none}
table{width:100%;border-collapse:collapse;font-size:12px}th,td{padding:8px;border-bottom:1px solid #eee;text-align:left}
.alert{background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;margin-bottom:12px;font-weight:bold}
</style></head><body>
<div class="top"><a href="/" class="logo">📈 <span>Luka</span>boost</a>
<div>{% if session.get('user') %}<a href="/orders" style="color:#fff;margin-right:10px;text-decoration:none">Commandes</a><a href="/logout" style="color:#f87171;text-decoration:none">Quitter</a>{% else %}<a href="/admin" style="color:#f59e0b;text-decoration:none">Admin</a>{% endif %}</div></div>
<div class="box">{% if msg %}<div class="alert">{{ msg }}</div>{% endif %}{{ body|safe }}</div>
<a href="https://wa.me{{ wa.replace('+','') }}" class="wa" target="_blank">💬</a></body></html>"""

@app.route("/")
def index():
    conn = sqlite3.connect('lukaboost.db')
    wa, msg = cfg('whatsapp'), request.args.get("msg","")
    if "user" not in session:
        srvs = conn.execute("SELECT api_service_id, name, rate_usd FROM services").fetchall()
        conn.close()
        rows = "".join([f"<tr><td>{s[0]}</td><td>{s[1]}</td><td>${s[2]} ({int(s[2]*TAUX_FC)} FC)</td></tr>" for s in srvs])
        body = f"""<div class="card" style="text-align:center"><h1 style="margin-top:0">SMM Panel RDC <span style="color:#38c172">Ultra-Rapide</span></h1>
        <p style="color:#666;font-size:14px">Boostez TikTok, Facebook, Instagram et YouTube. Paiement M-Pesa, Airtel et Orange Money.</p>
        <a href="/register" class="btn bg-g">Creer un Compte</a></div>
        <div class="card"><h3 style="margin-top:0">Connexion Client</h3><form method="POST" action="/login">
        <input name="u" placeholder="Nom d'utilisateur" required><input type="password" name="p" placeholder="Mot de passe" required>
        <button class="btn bg-d">Se Connecter</button></form></div>
        <div class="card"><h3 style="margin-top:0">Tarifs / 1000</h3><table><tr><th>ID</th><th>Service</th><th>Prix</th></tr>{rows}</table></div>"""
        return render_template_string(HTML, body=body, wa=wa, msg=msg)

    u = conn.execute("SELECT username, balance FROM users WHERE username=?", (session["user"],)).fetchone()
    cnt = conn.execute("SELECT COUNT(*) FROM orders WHERE username=?", (session["user"],)).fetchone()[0]
    srvs = conn.execute("SELECT id, name, rate_usd FROM services").fetchall()
    conn.close()
    opts = "".join([f'<option value="{s[0]}" data-r="{s[2]}">{s[1]} - ${s[2]}</option>' for s in srvs])
    body = f"""<div class="grid"><div class="stat"><small>Client</small><br><b>{u[0]}</b></div>
    <div class="stat"><small>Solde</small><br><b style="color:#38c172">${u[1]:.2f} ({int(u[1]*TAUX_FC)} FC)</b></div>
    <div class="stat"><small>Commandes</small><br><b>{cnt}</b></div>
    <div class="stat"><small>Recharger</small><br><a href="/funds" style="color:#f59e0b;font-weight:bold">Ajouter fonds →</a></div></div>
    <div class="card"><h3 style="margin-top:0">🛒 Nouvelle Commande</h3><form method="POST" action="/order">
    <label>Service</label><select name="sid" id="s" onchange="c()">{opts}</select>
    <label>Lien</label><input type="url" name="link" placeholder="https://..." required>
    <label>Quantite</label><input type="number" name="qty" id="q" value="1000" oninput="c()" required>
    <label>Cout estime</label><input id="f" readonly style="font-weight:bold">
    <button class="btn bg-o">Commander maintenant</button></form></div>
    <script>function c(){{let s=document.getElementById('s'),r=parseFloat(s.options[s.selectedIndex].getAttribute('data-r')),q=parseInt(document.getElementById('q').value)||0,usd=(r/1000)*q;document.getElementById('f').value="$ "+usd.toFixed(2)+" ("+Math.round(usd*{TAUX_FC})+" FC)";}}c();</script>"""
    return render_template_string(HTML, body=body, wa=wa, msg=msg)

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
    body = """<div class="card"><h2 style="margin-top:0">Inscription</h2><form method="POST">
    <input name="u" placeholder="Nom d'utilisateur" required><input type="email" name="e" placeholder="Email" required>
    <input type="password" name="p" placeholder="Mot de passe" required><button class="btn bg-o">S'inscrire</button></form></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg=request.args.get("msg",""))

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
    wa = cfg('whatsapp').replace("+","")
    u = session["user"]
    body = f"""<div class="card"><h3 style="margin-top:0">💳 Recharger via Mobile Money RDC</h3><div class="grid">
    <a href="https://wa.me{wa}?text=Depot+MPesa+Lukaboost+{u}" class="pay" target="_blank"><b style="color:#e60000">M-Pesa</b><br><small>{cfg('mpesa')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Orange+Lukaboost+{u}" class="pay" target="_blank"><b style="color:#ff7900">Orange Money</b><br><small>{cfg('orange')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Airtel+Lukaboost+{u}" class="pay" target="_blank"><b style="color:#ed1c24">Airtel Money</b><br><small>{cfg('airtel')}</small></a>
    <a href="https://wa.me{wa}?text=Depot+Illicocash+Lukaboost+{u}" class="pay" target="_blank"><b style="color:#2563eb">Illicocash</b><br><small>Rawbank RDC</small></a>
    </div></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg="")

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
        if "order" in r: oid, st = str(r["order"]), "Envoye API"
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
    rows = conn.execute("SELECT id, service_name, quantity, charge_usd, status FROM orders WHERE username=? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    tr = "".join([f"<tr><td>#{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>${r[3]:.2f}</td><td>{r[4]}</td></tr>" for r in rows])
    return render_template_string(HTML, body=f"<div class='card'><h3>Mes Commandes</h3><table><tr><th>ID</th><th>Service</th><th>Qte</th><th>Prix</th><th>Statut</th></tr>{tr}</table></div>", wa=cfg('whatsapp'), msg="")

@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method == "POST" and request.form.get("pw") == ADMIN_PASSWORD:
        session["adm"] = True
    if not session.get("adm"):
        return render_template_string(HTML, body="<div class='card'><h3>Admin</h3><form method='POST'><input type='password' name='pw' placeholder='Mot de passe'><button class='btn bg-g'>Entrer</button></form></div>", wa=cfg('whatsapp'), msg="")
    conn = sqlite3.connect('lukaboost.db')
    msg = ""
    if request.method == "POST":
        a = request.form.get("act")
        if a == "fund":
            conn.execute("UPDATE users SET balance=balance+? WHERE username=?", (float(request.form["amt"]), request.form["u"]))
            msg = "Solde credite !"
        elif a == "srv":
            conn.execute("INSERT INTO services (api_service_id,name,rate_usd) VALUES (?,?,?)", (int(request.form["aid"]), request.form["n"], float(request.form["r"])))
            msg = "Service ajoute !"
        elif a == "cfg":
            for k in ['api_url','api_key','whatsapp','mpesa','airtel','orange']:
                conn.execute("UPDATE settings SET value=? WHERE key=?", (request.form[k], k))
            msg = "Parametres enregistres !"
        conn.commit()
    us = conn.execute("SELECT username, balance FROM users").fetchall()
    c = {k: cfg(k) for k in ['api_url','api_key','whatsapp','mpesa','airtel','orange']}
    conn.close()
    ur = "".join([f"<tr><td>{x[0]}</td><td>${x[1]:.2f}</td></tr>" for x in us])
    body = f"""<div class="card"><h3>⚙️ API & RDC</h3><form method="POST"><input type="hidden" name="act" value="cfg">
    <input name="api_url" value="{c['api_url']}"><input name="api_key" value="{c['api_key']}"><input name="whatsapp" value="{c['whatsapp']}">
    <input name="mpesa" value="{c['mpesa']}"><input name="airtel" value="{c['airtel']}"><input name="orange" value="{c['orange']}">
    <button class="btn bg-g">Enregistrer</button></form></div>
    <div class="card"><h3>💰 Crediter Client</h3><form method="POST"><input type="hidden" name="act" value="fund">
    <input name="u" placeholder="Username" required><input type="number" step="0.01" name="amt" placeholder="USD ($)" required>
    <button class="btn bg-o">Crediter</button></form><table><tr><th>Client</th><th>Solde</th></tr>{ur}</table></div>
    <div class="card"><h3>➕ Ajouter Service</h3><form method="POST"><input type="hidden" name="act" value="srv">
    <input type="number" name="aid" placeholder="ID Fournisseur" required><input name="n" placeholder="Nom service" required><input type="number" step="0.01" name="r" placeholder="Prix 1K ($)" required>
    <button class="btn bg-d">Ajouter</button></form></div>"""
    return render_template_string(HTML, body=body, wa=cfg('whatsapp'), msg=msg)
