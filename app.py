import os, sqlite3, json, secrets, requests
from datetime import datetime
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_ultra_secret_2027_key")
DB_PATH = os.environ.get("DB_PATH", "lukaboost.db")
ADMIN_USER = os.environ.get("ADMIN_USER", "Kenalton")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "Km671234")
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT,
        whatsapp TEXT, password TEXT, balance REAL DEFAULT 0, api_key TEXT,
        referred_by INTEGER, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS services(
        id INTEGER PRIMARY KEY AUTOINCREMENT, network TEXT, category TEXT, name TEXT,
        provider TEXT DEFAULT 'Main', api_service_id TEXT, cost_rate REAL DEFAULT 0,
        sell_rate REAL DEFAULT 1, min_qty INTEGER DEFAULT 10, max_qty INTEGER DEFAULT 100000,
        avg_time TEXT DEFAULT '5 - 15 minutes')""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER,
        service_name TEXT, link TEXT, quantity INTEGER, charge REAL, provider_cost REAL,
        api_order_id TEXT, status TEXT DEFAULT 'En cours', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS deposits(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        method TEXT, country TEXT, phone TEXT, tx_id TEXT, amount_usd REAL,
        status TEXT DEFAULT 'En attente', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS coupons(
        code TEXT PRIMARY KEY, amount REAL, max_uses INTEGER DEFAULT 100, used INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        subject TEXT, message TEXT, reply TEXT DEFAULT '', status TEXT DEFAULT 'Ouvert', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS child_panels(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        domain TEXT, status TEXT DEFAULT 'En attente', created_at TEXT)""")
    defaults = {
        "usd_cdf": "2850", "usd_xof": "615", "whatsapp": "243864636855",
        "email": "Lukaboost01@gmail.com",
        "announcement": "Bienvenue sur Luka-Boost ! Paiements Mobile Money RDC & Afrique 24/7.",
        "providers": "{}", "withdrawn": "0",
        "updates": "2027-01-02 : Lancement de Luka-Boost v2.0 + Paiements Mobile Money instantanés !"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        demo = [
            ("TikTok", "TikTok - Likes [ Profils HQ - DRC ]", "TikTok Likes ~ Bot Account", "Main", "43922", 0.50, 1.02, 10, 1000000, "5 minutes"),
            ("TikTok", "TikTok - Abonnés Réels Afrique", "TikTok Followers HQ Rapide", "Main", "43923", 1.80, 3.50, 50, 50000, "15 minutes"),
            ("Instagram", "Instagram - Abonnés Profils VIP", "Instagram Followers Garantis 30j", "Main", "10210", 1.20, 2.40, 50, 100000, "10 minutes"),
            ("Facebook", "Facebook - Abonnés Page & Profil", "Facebook Page Likes + Followers", "Main", "20415", 1.50, 2.90, 100, 50000, "20 minutes"),
            ("YouTube", "YouTube - Vues Monétisables", "YouTube Views Haute Rétention", "Main", "30112", 1.40, 2.80, 100, 500000, "30 minutes")
        ]
        c.executemany("INSERT INTO services(network,category,name,provider,api_service_id,cost_rate,sell_rate,min_qty,max_qty,avg_time) VALUES(?,?,?,?,?,?,?,?,?,?)", demo)
    conn.commit(); conn.close()

init_db()
def get_cfg():
    conn = get_db()
    rows = conn.execute("SELECT k, v FROM settings").fetchall()
    conn.close()
    return {r["k"]: r["v"] for r in rows}

def login_required(f):
    @wraps(f)
    def wrap(*a, **kw):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrap

def send_to_provider(srv, link, qty):
    cfg = get_cfg()
    provs = json.loads(cfg.get("providers", "{}"))
    p = provs.get(srv["provider"])
    if not p or not p.get("url") or not p.get("key"):
        return f"LB-{secrets.token_hex(3).upper()}"
    try:
        r = requests.post(p["url"], data={
            "key": p["key"], "action": "add",
            "service": srv["api_service_id"], "link": link, "quantity": qty
        }, timeout=12).json()
        return str(r.get("order", f"LB-{secrets.token_hex(3).upper()}"))
    except Exception:
        return f"LB-{secrets.token_hex(3).upper()}"
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (u, u)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], p):
            session["user_id"] = user["id"]
            return redirect(url_for("index"))
        flash("Identifiant ou mot de passe incorrect.")
    return render_template_string(AUTH_HTML, mode="login", cfg=get_cfg(), ref=request.args.get("ref", ""))
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        e = request.form.get("email", "").strip()
        w = request.form.get("whatsapp", "").strip()
        p1 = request.form.get("password", "")
        p2 = request.form.get("confirm_password", "")
        ref = request.form.get("ref", "").strip()
        if not u or not e or not p1:
            flash("Veuillez remplir tous les champs obligatoires.")
        elif p1 != p2:
            flash("Les mots de passe ne correspondent pas.")
        else:
            conn = get_db()
            try:
                ref_id = int(ref) if ref.isdigit() else None
                conn.execute(
                    "INSERT INTO users(username,email,whatsapp,password,api_key,referred_by,created_at) VALUES(?,?,?,?,?,?,?)",
                    (u, e, w, generate_password_hash(p1), secrets.token_hex(16), ref_id, datetime.now().strftime("%Y-%m-%d %H:%M"))
                )
                conn.commit()
                user = conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()
                session["user_id"] = user["id"]
                conn.close()
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                conn.close()
                flash("Ce nom d'utilisateur est déjà pris.")
    return render_template_string(AUTH_HTML, mode="register", cfg=get_cfg(), ref=request.args.get("ref", ""))
@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("login"))

@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if not user:
        conn.close()
        session.clear()
        return redirect(url_for("login"))
    act = request.form.get("action", "")
    if request.method == "POST":
        if act == "order":
            sid = int(request.form.get("service_id", 0))
            link = request.form.get("link", "").strip()
            qty = int(request.form.get("quantity", 0))
            srv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
            if srv and link and srv["min_qty"] <= qty <= srv["max_qty"]:
                charge = round((srv["sell_rate"] * qty) / 1000.0, 4)
                pcost = round((srv["cost_rate"] * qty) / 1000.0, 4)
                if user["balance"] >= charge:
                    oid = send_to_provider(srv, link, qty)
                    conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, user["id"]))
                    conn.execute(
                        "INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (user["id"], sid, srv["name"], link, qty, charge, pcost, oid, "En cours", datetime.now().strftime("%Y-%m-%d %H:%M"))
                    )
                    conn.commit()
                    flash(f"✅ Commande #{oid} lancée avec succès !")
                else:
                    flash("❌ Solde insuffisant. Veuillez ajouter des fonds.")
            else:
                flash("⚠️ Vérifiez le lien et les limites Min/Max.")
        elif act == "mass_order":
            lines = request.form.get("mass_data", "").strip().splitlines()
            ok_cnt = 0
            for ln in lines:
                parts = [x.strip() for x in ln.split("|")]
                if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
                    sid, link, qty = int(parts[0]), parts[1], int(parts[2])
                    srv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
                    u_now = conn.execute("SELECT balance FROM users WHERE id=?", (user["id"],)).fetchone()
                    if srv and srv["min_qty"] <= qty <= srv["max_qty"]:
                        charge = round((srv["sell_rate"] * qty) / 1000.0, 4)
                        pcost = round((srv["cost_rate"] * qty) / 1000.0, 4)
                        if u_now["balance"] >= charge:
                            oid = send_to_provider(srv, link, qty)
                            conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, user["id"]))
                            conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                         (user["id"], sid, srv["name"], link, qty, charge, pcost, oid, "En cours", datetime.now().strftime("%Y-%m-%d %H:%M")))
                            ok_cnt += 1
            conn.commit()
            flash(f"✅ {ok_cnt} commande(s) de masse lancée(s) !")
        elif act == "deposit":
            method = request.form.get("method", "M-Pesa")
            country = request.form.get("country", "RDC")
            phone = request.form.get("phone", "").strip()
            tx_id = request.form.get("tx_id", "").strip()
            amt = float(request.form.get("amount_usd", 0) or 0)
            if amt >= 1 and tx_id:
                conn.execute("INSERT INTO deposits(user_id,username,method,country,phone,tx_id,amount_usd,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                             (user["id"], user["username"], method, country, phone, tx_id, amt, "En attente", datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                flash("✅ Demande de dépôt envoyée ! Validation sous 5 minutes.")
            else:
                flash("⚠️ Montant minimum $1 et ID de transaction requis.")
        elif act == "coupon":
            code = request.form.get("code", "").strip().upper()
            cp = conn.execute("SELECT * FROM coupons WHERE code=? AND used < max_uses", (code,)).fetchone()
            if cp:
                conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (cp["amount"], user["id"]))
                conn.execute("UPDATE coupons SET used=used+1 WHERE code=?", (code,))
                conn.commit()
                flash(f"🎁 Code promo appliqué : +${cp['amount']} crédités !")
            else:
                flash("❌ Code promo invalide ou expiré.")
        elif act == "ticket":
            subj = request.form.get("subject", "").strip()
            msg = request.form.get("message", "").strip()
            if subj and msg:
                conn.execute("INSERT INTO tickets(user_id,username,subject,message,created_at) VALUES(?,?,?,?,?)",
                             (user["id"], user["username"], subj, msg, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                flash("📩 Ticket envoyé au support !")
        elif act == "child_panel":
            dom = request.form.get("domain", "").strip()
            if dom:
                conn.execute("INSERT INTO child_panels(user_id,username,domain,created_at) VALUES(?,?,?,?)",
                             (user["id"], user["username"], dom, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                flash("🌐 Demande de panneau enfant enregistrée !")
        conn.close()
        return redirect(url_for("index"))
    services = conn.execute("SELECT * FROM services ORDER BY id ASC").fetchall()
    categories = sorted(list(set(s["category"] for s in services)))
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    deposits = conn.execute("SELECT * FROM deposits WHERE user_id=? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()
    tickets = conn.execute("SELECT * FROM tickets WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    refs_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE referred_by=?", (user["id"],)).fetchone()[0]
    conn.close()
    return render_template_string(
        MAIN_HTML, user=user, services=services, categories=categories,
        orders=orders, deposits=deposits, tickets=tickets, refs_cnt=refs_cnt, cfg=get_cfg()
    )
@app.route("/api/v2", methods=["GET", "POST"])
def api_v2():
    key = request.values.get("key", "")
    act = request.values.get("action", "")
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE api_key=?", (key,)).fetchone()
    if not u:
        conn.close()
        return jsonify({"error": "Invalid API key"}), 401
    if act == "balance":
        conn.close()
        return jsonify({"balance": str(round(u["balance"], 4)), "currency": "USD"})
    if act == "services":
        srvs = conn.execute("SELECT id, name, category, sell_rate, min_qty, max_qty FROM services").fetchall()
        conn.close()
        return jsonify([{"service": s["id"], "name": s["name"], "category": s["category"], "rate": str(s["sell_rate"]), "min": str(s["min_qty"]), "max": str(s["max_qty"])} for s in srvs])
    if act == "add":
        sid = int(request.values.get("service", 0))
        link = request.values.get("link", "")
        qty = int(request.values.get("quantity", 0))
        srv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
        if not srv or not (srv["min_qty"] <= qty <= srv["max_qty"]):
            conn.close()
            return jsonify({"error": "Invalid service or quantity"}), 400
        charge = round((srv["sell_rate"] * qty) / 1000.0, 4)
        if u["balance"] < charge:
            conn.close()
            return jsonify({"error": "Insufficient funds"}), 400
        oid = send_to_provider(srv, link, qty)
        conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, u["id"]))
        conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (u["id"], sid, srv["name"], link, qty, charge, round((srv["cost_rate"]*qty)/1000.0, 4), oid, "En cours", datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit(); conn.close()
        return jsonify({"order": oid})
    conn.close()
    return jsonify({"error": "Unknown action"}), 400
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST" and request.form.get("action") == "admin_login":
        if request.form.get("username") == ADMIN_USER and request.form.get("password") == ADMIN_PASS:
            session["is_admin"] = True
            return redirect(url_for("admin"))
        flash("Identifiants administrateur incorrects.")
    if not session.get("is_admin"):
        return render_template_string(ADMIN_LOGIN_HTML)
    conn = get_db()
    act = request.form.get("action", "")
    if request.method == "POST":
        if act == "withdraw":
            amt = float(request.form.get("amount", 0) or 0)
            if amt > 0:
                cur_w = float(get_cfg().get("withdrawn", "0"))
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('withdrawn',?)", (str(round(cur_w + amt, 2)),))
                conn.commit()
                flash(f"💸 Retrait de ${amt:.2f} enregistré !")
        elif act == "add_provider":
            nom = request.form.get("nom", "").strip()
            url = request.form.get("url", "").strip()
            key = request.form.get("key", "").strip()
            marge = float(request.form.get("marge", 20) or 20)
            if nom and url and key:
                provs = json.loads(get_cfg().get("providers", "{}"))
                provs[nom] = {"url": url, "key": key, "marge": marge}
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('providers',?)", (json.dumps(provs),))
                try:
                    srvs = requests.post(url, data={"key": key, "action": "services"}, timeout=15).json()
                    cnt = 0
                    for s in srvs[:150]:
                        cost = float(s.get("rate", 1))
                        sell = round(cost * (1 + marge / 100.0), 3)
                        cat = str(s.get("category", "Autres"))
                        net = "TikTok" if "tiktok" in cat.lower() else ("Instagram" if "insta" in cat.lower() else ("Facebook" if "face" in cat.lower() else ("YouTube" if "tube" in cat.lower() else "Tout")))
                        conn.execute("INSERT INTO services(network,category,name,provider,api_service_id,cost_rate,sell_rate,min_qty,max_qty) VALUES(?,?,?,?,?,?,?,?,?)",
                                     (net, cat, str(s.get("name", "Service")), nom, str(s.get("service", "")), cost, sell, int(s.get("min", 10)), int(s.get("max", 100000))))
                        cnt += 1
                    flash(f"✅ Fournisseur {nom} ajouté ({cnt} services importés) !")
                except Exception as e:
                    flash(f"⚠️ Fournisseur enregistré, erreur import : {e}")
                conn.commit()
        elif act == "approve_dep":
            did = int(request.form.get("dep_id", 0))
            dep = conn.execute("SELECT * FROM deposits WHERE id=? AND status='En attente'", (did,)).fetchone()
            if dep:
                conn.execute("UPDATE deposits SET status='Validé' WHERE id=?", (did,))
                conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
                u_dep = conn.execute("SELECT referred_by FROM users WHERE id=?", (dep["user_id"],)).fetchone()
                if u_dep and u_dep["referred_by"]:
                    bonus = round(dep["amount_usd"] * 0.05, 4)
                    conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (bonus, u_dep["referred_by"]))
                conn.commit()
                flash("✅ Dépôt validé, solde crédité (+5% parrain appliqué) !")
        elif act == "reject_dep":
            did = int(request.form.get("dep_id", 0))
            conn.execute("UPDATE deposits SET status='Refusé' WHERE id=?", (did,))
            conn.commit()
            flash("❌ Dépôt refusé.")
        elif act == "add_coupon":
            code = request.form.get("code", "").strip().upper()
            amt = float(request.form.get("amount", 0) or 0)
            if code and amt > 0:
                conn.execute("INSERT OR REPLACE INTO coupons(code,amount,max_uses,used) VALUES(?,?,100,0)", (code, amt))
                conn.commit()
                flash(f"🎁 Code promo {code} (+${amt}) créé !")
        elif act == "user_bal":
            uname = request.form.get("username", "").strip()
            amt = float(request.form.get("amount", 0) or 0)
            u = conn.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()
            if u:
                conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (amt, u["id"]))
                conn.commit()
                flash(f"💰 Solde de {uname} ajusté de ${amt:+.2f} !")
            else:
                flash("❌ Utilisateur introuvable.")
        elif act == "reply_ticket":
            tid = int(request.form.get("ticket_id", 0))
            rep = request.form.get("reply", "").strip()
            conn.execute("UPDATE tickets SET reply=?, status='Répondu' WHERE id=?", (rep, tid))
            conn.commit()
            flash("💬 Réponse envoyée au client !")
        elif act == "order_status":
            oid = int(request.form.get("order_id", 0))
            st = request.form.get("status", "Terminé")
            conn.execute("UPDATE orders SET status=? WHERE id=?", (st, oid))
            conn.commit()
            flash("📦 Statut de commande mis à jour !")
        conn.close()
        return redirect(url_for("admin"))
    sales = conn.execute("SELECT COALESCE(SUM(charge),0) FROM orders WHERE status!='Remboursé'").fetchone()[0]
    api_cost = conn.execute("SELECT COALESCE(SUM(provider_cost),0) FROM orders WHERE status!='Remboursé'").fetchone()[0]
    net_profit = round(sales - api_cost, 2)
    withdrawn = float(get_cfg().get("withdrawn", "0"))
    avail = round(max(0, net_profit - withdrawn), 2)
    deps = conn.execute("SELECT * FROM deposits ORDER BY id DESC LIMIT 30").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 30").fetchall()
    tickets = conn.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT 20").fetchall()
    users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    provs = json.loads(get_cfg().get("providers", "{}"))
    conn.close()
    return render_template_string(
        ADMIN_HTML, sales=sales, api_cost=api_cost, net_profit=net_profit,
        avail=avail, deps=deps, orders=orders, tickets=tickets,
        users_cnt=users_cnt, provs=provs, cfg=get_cfg()
    )

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin"))
MAIN_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luka-Boost</title>
<style>
:root{--bg:#f2f4f7;--card:#ffffff;--txt:#111827;--sub:#6b7280;--inp:#f3f4f6;--brd:#e5e7eb}
body.dark{--bg:#0f172a;--card:#1e293b;--txt:#f8fafc;--sub:#94a3b8;--inp:#0f172a;--brd:#334155}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:var(--bg);color:var(--txt);padding-bottom:82px;transition:.2s}
.top{background:#111318;padding:12px 15px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:50}
.brand{background:#fff;color:#111318;font-weight:900;font-size:19px;padding:5px 14px;border-radius:10px;letter-spacing:-.5px;font-style:italic;line-height:1}
.brand span{color:#f59e0b}
.brand small{display:block;font-size:8px;font-style:normal;font-weight:700;color:#6b7280;text-align:right;margin-top:1px}
.toggle{background:#fff;border-radius:20px;padding:3px;display:flex;align-items:center;gap:4px;cursor:pointer;border:none}
.t-moon{background:#1e293b;color:#fff;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-size:12px}
.t-sun{background:#84cc16;color:#fff;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-size:12px}
.ava{width:36px;height:36px;border-radius:50%;background:linear-gradient(135deg,#f59e0b,#ea580c);display:grid;place-items:center;font-weight:bold;color:#fff;border:2px solid #fbbf24}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:12px}
.stat{background:var(--card);padding:12px;border-radius:14px;border:1px solid var(--brd);display:flex;align-items:center;gap:10px;box-shadow:0 2px 6px rgba(0,0,0,.04)}
.stat b{font-size:14px}
.btn-join{background:#22c55e;color:#fff;border:none;padding:5px 10px;border-radius:8px;font-size:12px;font-weight:bold;margin-top:4px;cursor:pointer}
.nets{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0 12px 12px}
.net{background:#111318;color:#fff;padding:11px 6px;border-radius:12px;display:grid;place-items:center;cursor:pointer;border:2px solid transparent;transition:.15s}
.net.act{border-color:#f59e0b;transform:scale(1.03)}
.net svg{width:24px;height:24px}
.box{background:var(--card);margin:0 12px 14px;padding:15px;border-radius:16px;border:1.5px solid #f59e0b;box-shadow:0 4px 12px rgba(0,0,0,.05)}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
.tab1{background:#f59e0b;color:#fff;border:none;padding:10px;border-radius:10px;font-weight:bold;cursor:pointer;font-size:13px}
.tab2{background:transparent;color:#f59e0b;border:1.5px solid #f59e0b;padding:10px;border-radius:10px;font-weight:bold;cursor:pointer;font-size:13px}
label{display:block;font-weight:bold;font-size:13px;margin:10px 0 5px}
input,select,textarea{width:100%;padding:12px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px}
.btn-go{width:100%;background:linear-gradient(90deg,#f59e0b,#ea580c);color:#fff;border:none;padding:14px;border-radius:12px;font-weight:900;font-size:15px;margin-top:14px;cursor:pointer}
.side{position:fixed;top:0;left:-300px;width:285px;height:100%;background:#13161c;color:#fff;z-index:99;padding:15px;transition:.25s;overflow-y:auto}
.side.open{left:0}
.s-card{border:1.5px solid #22c55e;border-radius:14px;padding:16px 12px;text-align:center;margin:14px 0;position:relative;overflow:hidden;background:#1a1e26}
.ribbon{position:absolute;top:14px;right:-28px;background:#22c55e;color:#fff;font-size:10px;font-weight:900;padding:3px 30px;transform:rotate(45deg)}
.s-bal{background:linear-gradient(90deg,#f59e0b,#22c55e);padding:8px;border-radius:10px;font-weight:900;margin-top:8px;font-size:14px}
.s-item{padding:11px 12px;border-radius:10px;margin-bottom:5px;display:flex;align-items:center;gap:10px;font-size:14px;cursor:pointer;color:#e5e7eb}
.s-item:hover{background:#1f242d}
.s-grad{background:linear-gradient(90deg,#f59e0b,#22c55e);font-weight:bold;color:#fff}
.sec{display:none}.sec.act{display:block}
.row-item{padding:10px 0;border-bottom:1px solid var(--brd);font-size:13px}
.badge{padding:2px 8px;border-radius:6px;font-size:11px;font-weight:bold;background:#22c55e;color:#fff}
.wa{position:fixed;bottom:72px;right:15px;background:#22c55e;color:#fff;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:24px;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,.3);z-index:40}
.bnav{position:fixed;bottom:0;left:0;right:0;background:#111318;display:flex;justify-content:space-around;padding:8px 0;font-size:11px;color:#9ca3af;z-index:45}
.bnav div{text-align:center;cursor:pointer}.bnav div.act{color:#f59e0b;font-weight:bold}
</style>
</head>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:0 12px 10px;background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}

<div id="sec-order" class="sec act">
<form method="POST" class="box">
  <input type="hidden" name="action" value="order">
  <div class="tabs">
    <button type="button" class="tab1" onclick="showSec('order')">🛒 Nouvelle commande</button>
    <button type="button" class="tab2" onclick="showSec('funds')">💳 Ajouter des fonds</button>
  </div>
  <input type="text" id="srch" placeholder="🔍 Rechercher un service..." onkeyup="searchSrv()">
  <label>Catégorie</label>
  <select id="cat" onchange="filterCat()">
    <option value="ALL">Toutes les catégories</option>
    {% for c in categories %}<option value="{{ c }}">{{ c }}</option>{% endfor %}
  </select>
  <label>Service</label>
  <select name="service_id" id="srv" onchange="calc()">
    {% for s in services %}<option value="{{ s.id }}" data-net="{{ s.network }}" data-cat="{{ s.category }}" data-rate="{{ s.sell_rate }}" data-min="{{ s.min_qty }}" data-max="{{ s.max_qty }}" data-avg="{{ s.avg_time }}">{{ s.id }} - {{ s.name }} (${{ s.sell_rate }}/1000)</option>{% endfor %}
  </select>
  <label>Average time ⓘ</label>
  <input type="text" id="avg" readonly value="5 - 15 minutes">
  <label>Coller le lien</label>
  <input type="url" name="link" required placeholder="https://...">
  <label>Quantité</label>
  <input type="number" name="quantity" id="qty" value="1000" min="10" oninput="calc()">
  <small id="mm" style="color:var(--sub)">Min: 10 - Max: 1000000</small>
  <label>Frais</label>
  <input type="text" id="frais" readonly value="$ 1.02 (2 907 FC)">
  <button type="submit" class="btn-go">Lancer la Commande</button>
</form>
</div>
<div id="sec-funds" class="sec">
  <div class="box">
    <div class="tabs">
      <button type="button" class="tab2" onclick="showSec('order')">🛒 Nouvelle commande</button>
      <button type="button" class="tab1" onclick="showSec('funds')">💳 Ajouter des fonds</button>
    </div>
    <form method="POST">
      <input type="hidden" name="action" value="deposit">
      <label>Pays & Opérateur Mobile Money</label>
      <select name="country">
        <option>🇨🇩 RD Congo (M-Pesa / Airtel / Orange / Illicocash)</option>
        <option>🇨🇮 Côte d'Ivoire / 🇸🇳 Sénégal (Wave / Orange / MTN)</option>
        <option>🇨🇲 Cameroun / 🇬🇦 Gabon (MTN / Orange / Airtel)</option>
        <option>🇧🇯 Bénin / 🇹🇬 Togo / 🇲🇱 Mali / 🇧🇫 Burkina</option>
      </select>
      <label>Méthode de paiement</label>
      <select name="method">
        <option>M-Pesa (Vodacom RDC)</option><option>Airtel Money</option>
        <option>Orange Money</option><option>Illicocash (Rawbank)</option>
        <option>Wave / MTN Mobile Money</option>
      </select>
      <p style="font-size:12px;color:#22c55e;margin:8px 0">📲 Envoyez au numéro officiel : <b>+{{ cfg.whatsapp }}</b> puis entrez l'ID ci-dessous.</p>
      <label>Votre numéro d'envoi</label>
      <input type="text" name="phone" required placeholder="+243...">
      <label>ID de Transaction (Ref SMS)</label>
      <input type="text" name="tx_id" required placeholder="Ex: MP270102.1545">
      <label>Montant envoyé en USD ($)</label>
      <input type="number" step="0.01" name="amount_usd" required placeholder="Ex: 10">
      <button type="submit" class="btn-go">Confirmer le Dépôt</button>
    </form>
    <hr style="margin:15px 0;border-color:var(--brd)">
    <form method="POST">
      <input type="hidden" name="action" value="coupon">
      <label>🎁 Utiliser un Code Promo</label>
      <input type="text" name="code" required placeholder="Entrez votre code promo">
      <button type="submit" class="btn-go" style="background:#22c55e">Activer le Code</button>
    </form>
  </div>
  <div class="box">
    <h4>📄 Mes Dépôts Récents</h4>
    {% for d in deposits %}<div class="row-item"><b>{{ d.method }}</b> • ${{ d.amount_usd }} • <span class="badge" style="background:{{ '#22c55e' if d.status=='Validé' else '#f59e0b' }}">{{ d.status }}</span><br><small style="color:var(--sub)">Ref: {{ d.tx_id }} | {{ d.created_at }}</small></div>{% else %}<p style="color:var(--sub);font-size:13px;margin-top:6px">Aucun dépôt enregistré.</p>{% endfor %}
  </div>
</div>

<div id="sec-history" class="sec">
  <div class="box">
    <h3>🕒 Historique des commandes</h3>
    {% for o in orders %}<div class="row-item"><b>#{{ o.api_order_id }} - {{ o.service_name }}</b><br><small>Qté: {{ o.quantity }} • Frais: ${{ o.charge }}</small><br><span class="badge">{{ o.status }}</span> <small style="color:var(--sub)">{{ o.created_at }}</small></div>{% else %}<p style="color:var(--sub);font-size:13px;margin-top:8px">Aucune commande pour le moment.</p>{% endfor %}
  </div>
</div>

<div id="sec-services" class="sec">
  <div class="box">
    <h3>📑 Catalogue des Services</h3>
    {% for s in services %}<div class="row-item"><span class="badge">{{ s.id }}</span> <b>{{ s.name }}</b><br><small style="color:var(--sub)">Prix: ${{ s.sell_rate }}/1000 • Min: {{ s.min_qty }} • Max: {{ s.max_qty }}</small></div>{% endfor %}
  </div>
</div>
<div id="sec-mass" class="sec">
  <form method="POST" class="box">
    <input type="hidden" name="action" value="mass_order">
    <h3>📋 Commande de masse</h3>
    <p style="font-size:12px;color:var(--sub);margin:6px 0">Format par ligne : <b>ID_Service | Lien | Quantité</b></p>
    <textarea name="mass_data" rows="6" placeholder="1 | https://tiktok.com | 1000"></textarea>
    <button type="submit" class="btn-go">Lancer toutes les commandes</button>
  </form>
</div>

<div id="sec-support" class="sec">
  <form method="POST" class="box">
    <input type="hidden" name="action" value="ticket">
    <h3>💬 Support & Assistance Client</h3>
    <label>Sujet</label><input type="text" name="subject" required placeholder="Ex: Suivi commande #12">
    <label>Message</label><textarea name="message" rows="3" required placeholder="Décrivez votre demande..."></textarea>
    <button type="submit" class="btn-go">Envoyer le ticket</button>
  </form>
  <div class="box">
    <h4>Mes Tickets</h4>
    {% for t in tickets %}<div class="row-item"><b>{{ t.subject }}</b> <span class="badge">{{ t.status }}</span><br><small>{{ t.message }}</small>{% if t.reply %}<div style="background:var(--inp);padding:6px;border-radius:6px;margin-top:4px;font-size:12px"><b>Admin :</b> {{ t.reply }}</div>{% endif %}</div>{% else %}<p style="color:var(--sub);font-size:13px">Aucun ticket.</p>{% endfor %}
  </div>
</div>

<div id="sec-faq" class="sec">
  <div class="box">
    <h3>❓ Questions Fréquentes (FAQ)</h3>
    <div class="row-item"><b>Comment recharger mon compte ?</b><br><small style="color:var(--sub)">Allez dans Ajouter des fonds, envoyez via M-Pesa, Airtel, Orange ou Illicocash et validez votre ID de transaction.</small></div>
    <div class="row-item"><b>Délai de livraison ?</b><br><small style="color:var(--sub)">La majorité des commandes démarrent entre 1 et 15 minutes automatiquement.</small></div>
  </div>
</div>

<div id="sec-ref" class="sec">
  <div class="box">
    <h3>🤝 Parrainez et gagnez 5 %</h3>
    <p style="font-size:13px;margin:8px 0">Gagnez <b>5 % à vie</b> sur chaque dépôt validé de vos invités !</p>
    <label>Votre lien de parrainage</label>
    <input type="text" readonly value="{{ request.host_url }}register?ref={{ user.id }}">
    <p style="margin-top:10px;font-size:13px">Filleuls inscrits : <b>{{ refs_cnt }}</b></p>
  </div>
</div>

<div id="sec-child" class="sec">
  <form method="POST" class="box">
    <input type="hidden" name="action" value="child_panel">
    <h3>👶 Commander un Panneau Enfant</h3>
    <p style="font-size:12px;color:var(--sub);margin:6px 0">Obtenez votre propre site SMM connecté à Luka-Boost.</p>
    <label>Votre nom de domaine</label><input type="text" name="domain" required placeholder="Ex: monboost.com">
    <button type="submit" class="btn-go">Demander mon panneau</button>
  </form>
</div>

<div id="sec-updates" class="sec"><div class="box"><h3>🔔 Mises à jour</h3><p style="margin-top:8px;font-size:13px">{{ cfg.updates }}</p></div></div>
<div id="sec-api" class="sec"><div class="box"><h3>📡 Documentation API</h3><label>Votre Clé API</label><input type="text" readonly value="{{ user.api_key }}"><p style="font-size:12px;color:var(--sub);margin-top:8px">URL API : <b>{{ request.host_url }}api/v2</b></p></div></div>
<div class="side" id="side">
  <div style="display:flex;justify-content:space-between;align-items:center">
    <div class="brand">Luka-<span>Boost</span><small>Africa Boost</small></div>
    <div onclick="toggleSide()" style="background:#ef4444;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;cursor:pointer;font-weight:bold">✕</div>
  </div>
  <div class="s-card">
    <div class="ribbon">NOUVEAU</div>
    <div class="ava" style="margin:auto;width:54px;height:54px;font-size:18px">{{ user.username[:2]|upper }}</div>
    <h4 style="margin-top:8px">{{ user.username }}</h4>
    <div class="s-bal">$ {{ '%.2f'|format(user.balance) }} ({{ '{:,.0f}'.format(user.balance * (cfg.usd_cdf|float)).replace(',', ' ') }} FC)</div>
  </div>
  <div class="s-item s-grad" onclick="showSec('order');toggleSide()">🛒 Nouvelle commande</div>
  <div class="s-item" onclick="showSec('mass');toggleSide()">📋 Commande de masse</div>
  <div class="s-item" onclick="showSec('history');toggleSide()">🕒 Historique des commandes</div>
  <div class="s-item" onclick="showSec('services');toggleSide()">📑 Services</div>
  <div class="s-item" onclick="showSec('funds');toggleSide()">💰 Ajouter des fonds</div>
  <div class="s-item" onclick="showSec('support');toggleSide()">💬 Support et Assistance Client <span style="background:#f59e0b;color:#000;padding:1px 6px;border-radius:6px;font-size:11px;font-weight:bold">{{ tickets|length }}</span></div>
  <div class="s-item" onclick="showSec('faq');toggleSide()">❓ FAQ</div>
  <div class="s-item s-grad" onclick="document.getElementById('more').style.display=document.getElementById('more').style.display=='none'?'block':'none'">Afficher plus ⌄</div>
  <div id="more">
    <div class="s-item" onclick="showSec('child');toggleSide()">👶 Panneau enfant</div>
    <div class="s-item" onclick="showSec('ref');toggleSide()">🤝 Parrainez et gagnez de l'argent</div>
    <div class="s-item" onclick="showSec('updates');toggleSide()">🔔 Mises à jour</div>
    <div class="s-item" onclick="showSec('api');toggleSide()">📡 API</div>
    <div class="s-item" onclick="location.href='/logout'" style="color:#ef4444">🚪 Déconnexion</div>
  </div>
</div>

<a class="wa" href="https://wa.me{{ cfg.whatsapp }}" target="_blank">💬</a>
<div class="bnav">
  <div class="act" onclick="showSec('order')">🚀<br>Commander</div>
  <div onclick="showSec('funds')">💳<br>Recharger</div>
  <div onclick="showSec('history')">📦<br>Suivi</div>
  <div onclick="showSec('funds')">📄<br>Dépôts</div>
  <div onclick="showSec('ref')">🤝<br>5%</div>
  <div onclick="showSec('support')">👤<br>Aide</div>
</div>

<script>
const RATE={{ cfg.usd_cdf|float }};
function toggleSide(){document.getElementById('side').classList.toggle('open')}
function showSec(id){document.querySelectorAll('.sec').forEach(x=>x.classList.remove('act'));document.getElementById('sec-'+id).classList.add('act');window.scrollTo(0,0)}
function filtre(n,el){
  document.querySelectorAll('.net').forEach(x=>x.classList.remove('act'));el.classList.add('act');
  let s=document.getElementById('srv'),first=-1;
  for(let i=0;i<s.options.length;i++){
    let ok=(n==='Tout'||s.options[i].dataset.net===n);
    s.options[i].style.display=ok?'':'none';
    if(ok&&first===-1)first=i;
  }
  if(first!==-1){s.selectedIndex=first;calc()}
}
function filterCat(){
  let c=document.getElementById('cat').value,s=document.getElementById('srv'),first=-1;
  for(let i=0;i<s.options.length;i++){
    let ok=(c==='ALL'||s.options[i].dataset.cat===c);
    s.options[i].style.display=ok?'':'none';
    if(ok&&first===-1)first=i;
  }
  if(first!==-1){s.selectedIndex=first;calc()}
}
function searchSrv(){
  let q=document.getElementById('srch').value.toLowerCase(),s=document.getElementById('srv'),first=-1;
  for(let i=0;i<s.options.length;i++){
    let ok=s.options[i].text.toLowerCase().includes(q);
    s.options[i].style.display=ok?'':'none';
    if(ok&&first===-1)first=i;
  }
  if(first!==-1){s.selectedIndex=first;calc()}
}
function calc(){
  let s=document.getElementById('srv');if(!s.options.length)return;
  let o=s.options[s.selectedIndex];
  let r=parseFloat(o.dataset.rate)||0,q=parseInt(document.getElementById('qty').value)||0;
  let usd=(r*q/1000).toFixed(2),fc=Math.round(usd*RATE).toLocaleString('fr-FR');
  document.getElementById('frais').value='$ '+usd+' ('+fc+' FC)';
  document.getElementById('mm').innerText='Min: '+o.dataset.min+' - Max: '+o.dataset.max;
  document.getElementById('avg').value=o.dataset.avg||'5 - 15 minutes';
}
calc();
</script>
</body>
</html>"""
AUTH_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luka-Boost • Connexion & Inscription</title>
<style>
:root{--bg:#111318;--card:#181c24;--txt:#ffffff;--sub:#9ca3af;--inp:#111318;--brd:#2d3340}
body.light{--bg:#f2f4f7;--card:#ffffff;--txt:#111827;--sub:#6b7280;--inp:#f3f4f6;--brd:#e5e7eb}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:var(--bg);color:var(--txt);padding-bottom:60px}
.top{background:#111318;padding:14px 16px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #222}
.brand{font-weight:900;font-size:21px;font-style:italic;color:#fff;line-height:1}
.brand span{color:#f59e0b}
.brand small{display:block;font-size:9px;font-style:normal;color:#9ca3af;font-weight:600}
.toggle{background:#1e2430;border:1px solid #333;border-radius:20px;padding:4px 8px;color:#fff;cursor:pointer;font-size:13px}
.hero{margin:14px 12px;padding:18px;border-radius:16px;background:linear-gradient(135deg,#1f2937,#111827);border:1.5px solid #22c55e;text-align:center;color:#fff}
.hero h2{font-size:19px;margin-bottom:6px}
.hero p{font-size:12px;color:#d1d5db}
.card{background:var(--card);margin:0 12px 14px;padding:16px;border-radius:16px;border:1px solid var(--brd)}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:14px}
.tab{padding:10px;border-radius:10px;text-align:center;font-weight:bold;text-decoration:none;font-size:14px;border:1px solid var(--brd);color:var(--txt)}
.tab.act{background:linear-gradient(90deg,#f59e0b,#ea580c);color:#fff;border:none}
label{display:block;font-size:13px;font-weight:bold;margin:10px 0 5px}
input{width:100%;padding:12px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px}
.btn{width:100%;background:linear-gradient(90deg,#f59e0b,#ea580c);color:#fff;border:none;padding:14px;border-radius:12px;font-weight:900;font-size:15px;margin-top:14px;cursor:pointer}
.pills{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:0 12px 12px}
.pill{background:var(--card);border:1px solid var(--brd);padding:8px 4px;border-radius:10px;text-align:center;font-size:11px;font-weight:bold}
.flags{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:10px;text-align:center;font-size:10px}
.flag-c{font-size:22px;display:block;margin-bottom:2px}
.pays{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.pay-b{padding:4px 8px;border-radius:6px;font-size:11px;font-weight:bold;color:#fff}
.wa{position:fixed;bottom:16px;right:16px;background:#22c55e;color:#fff;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:24px;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,.4)}
</style>
</head>
<body>
<div class="top">
  <div class="brand">Luka-<span>Boost</span><small>Africa Boost</small></div>
  <button class="toggle" onclick="document.body.classList.toggle('light')">🌙 / ☀️</button>
</div>

<div class="hero">
  <h2>Propulsez vos réseaux sociaux en Afrique 🚀</h2>
  <p>Abonnés, Likes & Vues instantanés • Paiement Mobile Money RDC & Afrique</p>
</div>

{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:0 12px 10px;background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}

<div class="card">
  <div class="tabs">
    <a href="/login" class="tab {{ 'act' if mode=='login' else '' }}">Connexion</a>
    <a href="/register" class="tab {{ 'act' if mode=='register' else '' }}">Inscription</a>
  </div>
  {% if mode == 'login' %}
  <form method="POST">
    <label>Nom d'utilisateur ou Email</label>
    <input type="text" name="username" required placeholder="Entrez votre identifiant">
    <label>Mot de passe</label>
    <input type="password" name="password" required placeholder="••••••••">
    <button type="submit" class="btn">Se connecter</button>
  </form>
  <p style="text-align:center;font-size:13px;margin-top:12px;color:var(--sub)">Pas encore de compte ? <a href="/register" style="color:#f59e0b;font-weight:bold">S'inscrire</a></p>
  {% else %}
  <form method="POST">
    <input type="hidden" name="ref" value="{{ ref }}">
    <label>Nom d'utilisateur</label>
    <input type="text" name="username" required placeholder="Choisissez un identifiant">
    <label>Adresse Email</label>
    <input type="email" name="email" required placeholder="exemple@gmail.com">
    <label>Numéro WhatsApp</label>
    <input type="text" name="whatsapp" required placeholder="+243 ...">
    <label>Mot de passe</label>
    <input type="password" name="password" required placeholder="••••••••">
    <label>Confirmer le mot de passe</label>
    <input type="password" name="confirm_password" required placeholder="••••••••">
    <div style="margin-top:12px;padding:10px;border:1px solid var(--brd);border-radius:10px;display:flex;align-items:center;gap:10px;font-size:13px">
      <input type="checkbox" required style="width:18px;height:18px"> <span>Je ne suis pas un robot</span>
    </div>
    <button type="submit" class="btn">Créer mon compte</button>
  </form>
  <p style="text-align:center;font-size:13px;margin-top:12px;color:var(--sub)">Déjà un compte ? <a href="/login" style="color:#f59e0b;font-weight:bold">Se connecter</a></p>
  {% endif %}
</div>

<div class="pills">
  <div class="pill">🔥 +50K Commandes</div>
  <div class="pill">⚡ 24/7 Livraison</div>
  <div class="pill">🔒 100% Sécurisé</div>
</div>

<div class="card">
  <b style="font-size:13px">🌍 Pays d'Afrique couverts</b>
  <div class="flags">
    <div><span class="flag-c">🇨🇩</span>RDC</div>
    <div><span class="flag-c">🇨🇮</span>Côte d'Ivoire</div>
    <div><span class="flag-c">🇨🇲</span>Cameroun</div>
    <div><span class="flag-c">🇸🇳</span>Sénégal</div>
    <div><span class="flag-c">🇧🇯</span>Bénin</div>
    <div><span class="flag-c">🇹🇬</span>Togo</div>
    <div><span class="flag-c">🇲🇱</span>Mali</div>
    <div><span class="flag-c">🇧🇫</span>Burkina</div>
    <div><span class="flag-c">🇬🇦</span>Gabon</div>
    <div><span class="flag-c">🇨🇬</span>Congo</div>
  </div>
  <hr style="margin:12px 0;border-color:var(--brd)">
  <b style="font-size:12px;color:var(--sub)">Paiements acceptés :</b>
  <div class="pays">
    <span class="pay-b" style="background:#e60000">M-Pesa</span>
    <span class="pay-b" style="background:#dc2626">Airtel Money</span>
    <span class="pay-b" style="background:#ea580c">Orange Money</span>
    <span class="pay-b" style="background:#ca8a04">Illicocash</span>
    <span class="pay-b" style="background:#0284c7">Wave</span>
    <span class="pay-b" style="background:#eab308;color:#000">MTN Money</span>
  </div>
</div>

<a class="wa" href="https://wa.me{{ cfg.whatsapp }}" target="_blank">💬</a>
</body>
</html>"""
ADMIN_LOGIN_HTML = """<!DOCTYPE html>
<html lang="fr">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luka-Boost • Admin</title>
<style>
body{background:#111318;color:#fff;font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;padding:16px}
.box{background:#181c24;border:1px solid #2d3340;border-radius:16px;padding:22px;width:100%;max-width:380px}
.brand{font-weight:900;font-size:22px;font-style:italic;margin-bottom:14px;text-align:center}
.brand span{color:#f59e0b}
input{width:100%;padding:12px;margin:8px 0 14px;border-radius:10px;border:1px solid #2d3340;background:#111318;color:#fff}
button{width:100%;padding:13px;border:none;border-radius:10px;background:linear-gradient(90deg,#f59e0b,#ea580c);color:#fff;font-weight:900;cursor:pointer}
</style></head>
<body><form method="POST" class="box">
<div class="brand">Luka-<span>Boost</span> <small style="background:#ef4444;font-size:10px;padding:2px 6px;border-radius:6px;font-style:normal">ADMIN</small></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#f59e0b;font-size:13px;margin-bottom:10px">{{ m }}</p>{% endfor %}{% endwith %}
<input type="hidden" name="action" value="admin_login">
<label>Identifiant Admin</label><input type="text" name="username" required>
<label>Mot de passe</label><input type="password" name="password" required>
<button type="submit">Accéder à l'Administration</button>
</form></body></html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luka-Boost • Espace Administration</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:#111318;color:#fff;padding-bottom:40px}
.top{background:#181c24;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #2d3340}
.brand{font-weight:900;font-size:20px;font-style:italic}.brand span{color:#f59e0b}
.badge-adm{background:#ef4444;font-size:10px;padding:2px 6px;border-radius:6px;font-style:normal;margin-left:4px}
.out{background:#ef4444;color:#fff;text-decoration:none;padding:6px 12px;border-radius:8px;font-size:12px;font-weight:bold}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:12px}
.kpi{background:#181c24;border:1px solid #2d3340;border-radius:14px;padding:12px}
.kpi small{color:#9ca3af;font-size:11px;display:block;margin-bottom:4px}
.kpi b{font-size:17px}
.card{background:#181c24;border:1px solid #2d3340;border-radius:14px;padding:14px;margin:0 12px 12px}
.card h3{font-size:15px;margin-bottom:10px}
input,select{width:100%;padding:10px;margin:5px 0 10px;border-radius:8px;border:1px solid #2d3340;background:#111318;color:#fff;font-size:13px}
.btn{width:100%;padding:11px;border:none;border-radius:8px;background:linear-gradient(90deg,#f59e0b,#ea580c);color:#fff;font-weight:bold;cursor:pointer}
.btn-g{background:#22c55e}.btn-r{background:#ef4444}
.row{padding:10px 0;border-bottom:1px solid #2d3340;font-size:13px}
</style></head>
<body>
<div class="top">
  <div class="brand">Luka-<span>Boost</span><span class="badge-adm">ADMIN</span></div>
  <a href="/admin/logout" class="out">Déconnexion ↪</a>
</div>

<div style="padding:12px 14px 0"><small style="color:#9ca3af">Tableau de bord / Admin</small><h3>Espace Administration <span style="color:#22c55e;font-size:12px">• En ligne ({{ users_cnt }} clients)</span></h3></div>

{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:10px 12px 0;background:#22c55e;color:#fff;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}

<div class="grid">
  <div class="kpi"><small>💰 Montant Marché</small><b>$ {{ '%.2f'|format(sales) }}</b></div>
  <div class="kpi"><small>🔌 Coût API</small><b>$ {{ '%.2f'|format(api_cost) }}</b></div>
  <div class="kpi" style="border-color:#22c55e"><small>📈 Revenu Net</small><b style="color:#22c55e">$ {{ '%.2f'|format(net_profit) }}</b></div>
  <div class="kpi"><small>🏦 Retrait Dispo</small><b>$ {{ '%.2f'|format(avail) }}</b></div>
</div>

<div class="card">
  <h3>💸 Retirer mes Revenus</h3>
  <form method="POST">
    <input type="hidden" name="action" value="withdraw">
    <input type="number" step="0.01" name="amount" max="{{ avail }}" required placeholder="Montant en USD ($)">
    <input type="text" name="phone" required placeholder="Numéro de retrait (+243...)">
    <button type="submit" class="btn">Demander le retrait</button>
  </form>
</div>

<div class="card">
  <h3>🔌 Fournisseurs API (Multi-API)</h3>
  <form method="POST">
    <input type="hidden" name="action" value="add_provider">
    <input type="text" name="nom" required placeholder="Nom du fournisseur (ex: Main)">
    <input type="url" name="url" required placeholder="URL API (https://.../api/v2)">
    <input type="text" name="key" required placeholder="Clé API">
    <input type="number" name="marge" value="25" required placeholder="Marge bénéficiaire (%)">
    <button type="submit" class="btn btn-g">Importer & Sync Services</button>
  </form>
  {% for k, v in provs.items() %}<div class="row">✅ <b>{{ k }}</b> — Marge : {{ v.marge }}%</div>{% endfor %}
</div>
<div class="card">
  <h3>💳 Dépôts Mobile Money en attente</h3>
  {% for d in deps %}{% if d.status == 'En attente' %}
  <div class="row">
    <b>{{ d.username }}</b> • {{ d.method }} • <b>${{ d.amount_usd }}</b><br>
    <small style="color:#9ca3af">Tel: {{ d.phone }} | TxID: {{ d.tx_id }}</small>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
      <form method="POST"><input type="hidden" name="action" value="approve_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button class="btn btn-g">✓ Valider</button></form>
      <form method="POST"><input type="hidden" name="action" value="reject_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button class="btn btn-r">✕ Refuser</button></form>
    </div>
  </div>
  {% endif %}{% endfor %}
</div>

<div class="card">
  <h3>🎁 Codes Promo & Solde Client</h3>
  <form method="POST" style="margin-bottom:12px">
    <input type="hidden" name="action" value="add_coupon">
    <input type="text" name="code" required placeholder="Nouveau Code Promo (ex: LUKA5)">
    <input type="number" step="0.01" name="amount" required placeholder="Montant offert en USD ($)">
    <button class="btn">Créer le Code Promo</button>
  </form>
  <form method="POST">
    <input type="hidden" name="action" value="user_bal">
    <input type="text" name="username" required placeholder="Nom d'utilisateur du client">
    <input type="number" step="0.01" name="amount" required placeholder="Montant (+10 ou -5)">
    <button class="btn btn-g">Ajuster le solde</button>
  </form>
</div>

<div class="card">
  <h3>💬 Tickets Support & Commandes</h3>
  {% for t in tickets %}{% if t.status == 'Ouvert' %}
  <div class="row">
    <b>{{ t.username }}</b> : {{ t.subject }}<br><small>{{ t.message }}</small>
    <form method="POST" style="margin-top:6px"><input type="hidden" name="action" value="reply_ticket"><input type="hidden" name="ticket_id" value="{{ t.id }}"><input type="text" name="reply" required placeholder="Votre réponse..."><button class="btn">Répondre</button></form>
  </div>
  {% endif %}{% endfor %}
  {% for o in orders[:10] %}
  <div class="row">
    <b>#{{ o.api_order_id }}</b> • {{ o.service_name }} (Qté: {{ o.quantity }}) — <b>{{ o.status }}</b>
    <form method="POST" style="display:flex;gap:6px;margin-top:6px"><input type="hidden" name="action" value="order_status"><input type="hidden" name="order_id" value="{{ o.id }}"><select name="status"><option>Terminé</option><option>En cours</option><option>Remboursé</option></select><button class="btn" style="width:auto;padding:0 14px">OK</button></form>
  </div>
  {% endfor %}
</div>
</body>
</html>"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
