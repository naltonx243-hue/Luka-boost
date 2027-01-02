import os, re, time, sqlite3, json, secrets, requests
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)  # URLs https derrière un hébergeur
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_saas_2027_master_key")
DB_PATH = os.environ.get("DB_PATH", "lukaboost.db")
DEFAULT_ADMIN_USER = os.environ.get("ADMIN_USER", "Kenalton")
DEFAULT_ADMIN_PASS = os.environ.get("ADMIN_PASS", "Km671234")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT,
        whatsapp TEXT, password TEXT, pin_code TEXT DEFAULT '1234',
        balance REAL DEFAULT 0, api_key TEXT, referred_by INTEGER, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS services(
        id INTEGER PRIMARY KEY AUTOINCREMENT, network TEXT, category TEXT, name TEXT,
        provider TEXT DEFAULT 'Main', api_service_id TEXT, cost_rate REAL DEFAULT 0,
        sell_rate REAL DEFAULT 1, min_qty INTEGER DEFAULT 10, max_qty INTEGER DEFAULT 100000,
        avg_time TEXT DEFAULT '5 - 15 minutes')""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER,
        service_name TEXT, link TEXT, quantity INTEGER, charge REAL, provider_cost REAL,
        api_order_id TEXT, status TEXT DEFAULT 'En cours', panel_slug TEXT DEFAULT '',
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS deposits(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        method TEXT, country TEXT, phone TEXT, tx_id TEXT, amount_usd REAL,
        status TEXT DEFAULT 'En attente', panel_slug TEXT DEFAULT '', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS coupons(
        code TEXT PRIMARY KEY, amount REAL, max_uses INTEGER DEFAULT 100, used INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        subject TEXT, message TEXT, reply TEXT DEFAULT '', status TEXT DEFAULT 'Ouvert', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS child_panels(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        slug TEXT UNIQUE, site_name TEXT, domain TEXT, theme TEXT DEFAULT 'obsidian_gold',
        margin REAL DEFAULT 30, currency TEXT DEFAULT 'CDF', admin_pass TEXT, admin_pin TEXT DEFAULT '1234',
        withdrawn REAL DEFAULT 0, expires_at TEXT, domain_expires TEXT, status TEXT DEFAULT 'Actif', created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS domain_orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT,
        domain_name TEXT, price_usd REAL DEFAULT 15.0, cost_usd REAL DEFAULT 10.0,
        status TEXT DEFAULT 'Actif (1 An)', expires_at TEXT, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS coupon_uses(
        code TEXT, user_id INTEGER, PRIMARY KEY(code, user_id))""")
    # Migration des bases existantes
    cols = [r["name"] for r in c.execute("PRAGMA table_info(orders)").fetchall()]
    if "provider" not in cols:
        c.execute("ALTER TABLE orders ADD COLUMN provider TEXT DEFAULT ''")
        c.execute("UPDATE orders SET provider=COALESCE((SELECT provider FROM services WHERE services.id=orders.service_id),'')")
    if "checked_at" not in cols:
        c.execute("ALTER TABLE orders ADD COLUMN checked_at TEXT DEFAULT ''")
    defaults = {
        "admin_user": DEFAULT_ADMIN_USER, "admin_pass": DEFAULT_ADMIN_PASS, "admin_pin": "2430",
        "site_theme": "obsidian_gold", "usd_cdf": "2850", "usd_xof": "615",
        "usd_ghs": "15.5", "usd_kes": "129", "usd_ngn": "1550",
        "whatsapp": "243864636855", "email": "Lukaboost01@gmail.com",
        "momo_info": "M-Pesa / Airtel / Orange / Illicocash : +243864636855",
        "announcement": "Bienvenue sur Luka-Boost ! Paiements Mobile Money RDC & Afrique 24/7.",
        "providers": "{}", "gateways": "{}", "withdrawn": "0",
        "updates": "2027-01-02 : Luka-Boost v3.0 SaaS & Multi-Devises Afrique en ligne !"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", (k, v))
    seeded = c.execute("SELECT 1 FROM settings WHERE k='seeded'").fetchone()
    if not seeded and c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        demo = [
            ("TikTok", "TikTok - Likes [ Profils HQ - DRC ]", "TikTok Likes ~ Bot Account", "Main", "43922", 0.50, 1.02, 10, 1000000, "5 minutes"),
            ("TikTok", "TikTok - Abonnés Réels Afrique", "TikTok Followers HQ Rapide", "Main", "43923", 1.80, 3.50, 50, 50000, "15 minutes"),
            ("Instagram", "Instagram - Abonnés Profils VIP", "Instagram Followers Garantis 30j", "Main", "10210", 1.20, 2.40, 50, 100000, "10 minutes"),
            ("Facebook", "Facebook - Abonnés Page & Profil", "Facebook Page Likes + Followers", "Main", "20415", 1.50, 2.90, 100, 50000, "20 minutes"),
            ("YouTube", "YouTube - Vues Monétisables", "YouTube Views Haute Rétention", "Main", "30112", 1.40, 2.80, 100, 500000, "30 minutes")
        ]
        c.executemany("INSERT INTO services(network,category,name,provider,api_service_id,cost_rate,sell_rate,min_qty,max_qty,avg_time) VALUES(?,?,?,?,?,?,?,?,?,?)", demo)
    c.execute("INSERT OR IGNORE INTO settings(k,v) VALUES('seeded','1')")
    conn.commit(); conn.close()

init_db()
THEMES = {
    "obsidian_gold": ("Obsidienne & Or Cinétique", "#0a0d12", "#f59e0b", "#10b981", "none"),
    "noel": ("🎄 Noël Féerique Animé", "#0d1a14", "#ef4444", "#22c55e", "snow"),
    "kinshasa": ("🇨🇩 Kinshasa Émeraude & Or", "#071713", "#10b981", "#fbbf24", "none"),
    "cyber_violet": ("🌌 Nébuleuse Cyber Violet", "#120924", "#a855f7", "#ec4899", "none"),
    "magma": ("🔥 Magma Volcanique", "#1a0907", "#f97316", "#ef4444", "none"),
    "ocean": ("🌊 Océan Saphir Vivant", "#071324", "#0ea5e9", "#38bdf8", "none"),
    "diamond": ("💎 Diamant & Platine", "#111827", "#e2e8f0", "#38bdf8", "none"),
    "electric": ("⚡ Éclair Électrique Néon", "#090d1f", "#3b82f6", "#eab308", "none"),
    "sunset": ("🌅 Coucher de Soleil Africain", "#1c0d14", "#fb7185", "#f59e0b", "none"),
    "emerald": ("🍀 Forêt Émeraude Luxe", "#061812", "#34d399", "#059669", "none"),
    "royal": ("👑 Royal Gold VIP", "#141007", "#fbbf24", "#d97706", "none"),
    "galaxy": ("🚀 Galaxie Étoilée", "#050714", "#818cf8", "#c084fc", "snow"),
    "sakura": ("🌸 Sakura Rose Néon", "#1c0a17", "#f472b6", "#fb7185", "none"),
    "arctic": ("❄️ Hiver Arctique Glacé", "#081826", "#7dd3fc", "#bae6fd", "snow"),
    "dragon": ("🐉 Dragon Rouge Impérial", "#1a0608", "#dc2626", "#f59e0b", "none"),
    "tropic": ("🌴 Tropique Citron & Menthe", "#081c15", "#84cc16", "#2dd4bf", "none"),
    "carbon": ("🖤 Carbone Furtif & Rouge", "#0c0c0e", "#ef4444", "#71717a", "none"),
    "amethyst": ("🔮 Améthyste Mystique", "#140b24", "#c084fc", "#8b5cf6", "none"),
    "sahara": ("☀️ Sahara Soleil d'Or", "#1c1306", "#f59e0b", "#ea580c", "none"),
    "newyear": ("🎆 Nouvel An Feux d'Artifice", "#0b0a1f", "#facc15", "#ec4899", "snow")
}
def get_cfg():
    conn = get_db()
    rows = conn.execute("SELECT k, v FROM settings").fetchall()
    conn.close()
    return {r["k"]: r["v"] for r in rows}

def get_rate_info(cur, cfg):
    rates = {
        "CDF": (float(cfg.get("usd_cdf", 2850)), "FC"),
        "XOF": (float(cfg.get("usd_xof", 615)), "FCFA"),
        "GHS": (float(cfg.get("usd_ghs", 15.5)), "GHS"),
        "KES": (float(cfg.get("usd_kes", 129)), "KES"),
        "NGN": (float(cfg.get("usd_ngn", 1550)), "NGN")
    }
    return rates.get(cur, (float(cfg.get("usd_cdf", 2850)), "FC"))

NETWORKS = ["TikTok", "Instagram", "Facebook", "YouTube", "X", "Spotify", "Telegram", "LinkedIn", "Discord", "Tout"]
NET_PATTERNS = [("TikTok", r"tik ?tok"), ("Instagram", r"insta"), ("Facebook", r"facebook|\bfb\b"),
                ("YouTube", r"you ?tube"), ("X", r"twitter|^x\b"), ("Spotify", r"spotify"),
                ("Telegram", r"telegram"), ("LinkedIn", r"linked ?in"), ("Discord", r"discord")]

def detect_network(text):
    for net, pat in NET_PATTERNS:
        if re.search(pat, text.lower()):
            return net
    return "Tout"

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def to_float(v, default=0.0):
    try:
        x = float(str(v).replace(",", ".").strip())
        return x if -1e12 < x < 1e12 else default
    except (ValueError, TypeError):
        return default

def get_gateways(cfg):
    return {k: v for k, v in json.loads(cfg.get("gateways", "{}")).items() if v.get("active")}

def is_flutterwave(name, gw):
    return "flutterwave" in (name + " " + gw.get("url", "")).lower()

def credit_deposit(conn, dep_id):
    """Valide un dépôt une seule fois et applique le bonus parrain de 5 %."""
    cur = conn.execute("UPDATE deposits SET status='Validé' WHERE id=? AND status='En attente' AND panel_slug=''", (dep_id,))
    if cur.rowcount != 1:
        return False
    dep = conn.execute("SELECT * FROM deposits WHERE id=?", (dep_id,)).fetchone()
    conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
    u = conn.execute("SELECT referred_by FROM users WHERE id=?", (dep["user_id"],)).fetchone()
    if u and u["referred_by"]:
        conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (round(dep["amount_usd"] * 0.05, 4), u["referred_by"]))
    return True

def sync_order_statuses(conn, cfg):
    """Interroge les fournisseurs (action=status) pour les commandes En cours."""
    provs = json.loads(cfg.get("providers", "{}"))
    rows = conn.execute("SELECT * FROM orders WHERE status='En cours' AND api_order_id NOT LIKE 'LB-%' ORDER BY checked_at ASC, id ASC").fetchall()
    res = {"checked": 0, "done": 0, "refunded": 0, "partial": 0, "errors": 0, "left": 0}
    start = time.time()
    for i, o in enumerate(rows):
        if time.time() - start > 20:  # évite le timeout de l'hébergeur
            res["left"] = len(rows) - i
            break
        conn.execute("UPDATE orders SET checked_at=? WHERE id=?", (datetime.now().isoformat(), o["id"]))
        conn.commit()
        p = provs.get(o["provider"])
        if not p or not p.get("url") or not p.get("key"):
            res["errors"] += 1
            continue
        try:
            data = requests.post(p["url"], data={"key": p["key"], "action": "status", "order": o["api_order_id"]}, timeout=8).json()
            st = str(data["status"]).strip().lower()
        except Exception:
            res["errors"] += 1
            continue
        res["checked"] += 1
        # Commande d'un Child Panel : le revendeur a payé provider_cost, pas charge
        paid = o["provider_cost"] if o["panel_slug"] else o["charge"]
        if st == "completed":
            cur = conn.execute("UPDATE orders SET status='Terminé' WHERE id=? AND status='En cours'", (o["id"],))
            res["done"] += cur.rowcount
        elif st in ("canceled", "cancelled", "refunded"):
            cur = conn.execute("UPDATE orders SET status='Remboursé' WHERE id=? AND status='En cours'", (o["id"],))
            if cur.rowcount:
                conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (paid, o["user_id"]))
                res["refunded"] += 1
        elif st == "partial":
            remains = to_float(data.get("remains"), -1)
            if not (0 <= remains <= o["quantity"]) or not o["quantity"]:
                res["errors"] += 1
                continue
            ratio = remains / o["quantity"]
            cur = conn.execute("UPDATE orders SET status='Partiel', charge=?, provider_cost=? WHERE id=? AND status='En cours'",
                               (round(o["charge"] * (1 - ratio), 4), round(o["provider_cost"] * (1 - ratio), 4), o["id"]))
            if cur.rowcount:
                conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (round(paid * ratio, 4), o["user_id"]))
                res["partial"] += 1
        conn.commit()
    return res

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
        if isinstance(r, dict) and r.get("error") and not r.get("order"):
            return None  # refus explicite : le client ne doit pas être débité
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
        flash("❌ Identifiant ou mot de passe incorrect.")
    cfg = get_cfg()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    return render_template_string(AUTH_HTML, mode="login", cfg=cfg, th=th, ref=request.args.get("ref", ""))
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        e = request.form.get("email", "").strip()
        w = request.form.get("whatsapp", "").strip()
        pin = request.form.get("pin_code", "1234").strip()
        p1 = request.form.get("password", "")
        p2 = request.form.get("confirm_password", "")
        ref = request.form.get("ref", "").strip()
        if not u or not e or not p1 or len(pin) != 4 or not pin.isdigit():
            flash("⚠️ Remplissez tous les champs (Code PIN secret de 4 chiffres requis).")
        elif p1 != p2:
            flash("❌ Les mots de passe ne correspondent pas.")
        else:
            conn = get_db()
            try:
                ref_id = int(ref) if ref.isdigit() else None
                conn.execute(
                    "INSERT INTO users(username,email,whatsapp,password,pin_code,api_key,referred_by,created_at) VALUES(?,?,?,?,?,?,?,?)",
                    (u, e, w, generate_password_hash(p1), pin, secrets.token_hex(16), ref_id, datetime.now().strftime("%Y-%m-%d %H:%M"))
                )
                conn.commit()
                user = conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()
                session["user_id"] = user["id"]
                conn.close()
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                conn.close()
                flash("❌ Ce nom d'utilisateur est déjà pris.")
    cfg = get_cfg()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    return render_template_string(AUTH_HTML, mode="register", cfg=cfg, th=th, ref=request.args.get("ref", ""))
@app.route("/reset", methods=["GET", "POST"])
def reset_pass():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        pin = request.form.get("pin_code", "").strip()
        p1 = request.form.get("new_password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE (username=? OR email=?) AND pin_code=?", (u, u, pin)).fetchone()
        if user and len(p1) >= 4:
            conn.execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(p1), user["id"]))
            conn.commit(); conn.close()
            flash("✅ Mot de passe réinitialisé avec succès ! Connectez-vous.")
            return redirect(url_for("login"))
        conn.close()
        flash("❌ Identifiant ou Code PIN de récupération à 4 chiffres incorrect.")
    cfg = get_cfg()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    return render_template_string(AUTH_HTML, mode="reset", cfg=cfg, th=th, ref="")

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
                    if oid is None:
                        flash("❌ Le fournisseur a refusé la commande. Aucun montant débité.")
                    else:
                        conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, user["id"]))
                        conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at,provider) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                     (user["id"], sid, srv["name"], link, qty, charge, pcost, oid, "En cours", now_str(), srv["provider"]))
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
                            if oid is None:
                                continue
                            conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, user["id"]))
                            conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at,provider) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                         (user["id"], sid, srv["name"], link, qty, charge, pcost, oid, "En cours", now_str(), srv["provider"]))
                            conn.commit()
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
        elif act == "auto_pay":
            gcfg = get_cfg()
            gws = get_gateways(gcfg)
            gname = request.form.get("gateway", "")
            gw = gws.get(gname)
            amt = round(to_float(request.form.get("amount_usd")), 2)
            if not gw or amt < 1:
                flash("⚠️ Passerelle indisponible ou montant inférieur à $1.")
            else:
                ref = f"LBP-{secrets.token_hex(8)}"
                conn.execute("INSERT INTO deposits(user_id,username,method,country,phone,tx_id,amount_usd,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                             (user["id"], user["username"], f"AUTO:{gname}", "", "", ref, amt, "En attente", now_str()))
                conn.commit()
                back = url_for("payment_return", ref=ref, _external=True)
                customer = {"email": user["email"], "name": user["username"], "phonenumber": user["whatsapp"]}
                link = None
                try:
                    headers = {"Authorization": f"Bearer {gw['key']}"}
                    if is_flutterwave(gname, gw):
                        r = requests.post("https://api.flutterwave.com/v3/payments", headers=headers, timeout=15, json={
                            "tx_ref": ref, "amount": amt, "currency": "USD", "redirect_url": back,
                            "customer": customer, "customizations": {"title": "Luka-Boost"}}).json()
                        link = (r.get("data") or {}).get("link")
                    else:
                        # Format générique : à adapter à la documentation de votre passerelle
                        r = requests.post(gw["url"], headers=headers, timeout=15, json={
                            "amount": amt, "currency": "USD", "reference": ref, "site_id": gw.get("site_id", ""),
                            "return_url": back, "customer": customer}).json()
                        d = r.get("data") if isinstance(r.get("data"), dict) else r
                        link = d.get("payment_url") or d.get("checkout_url") or d.get("redirect_url") or d.get("link") or d.get("url")
                except Exception:
                    link = None
                if link and str(link).startswith("https://"):
                    conn.close()
                    return redirect(link)
                conn.execute("UPDATE deposits SET status='Échec' WHERE tx_id=? AND status='En attente'", (ref,))
                conn.commit()
                flash("❌ La passerelle n'a pas pu créer le paiement. Utilisez le dépôt manuel ci-dessous.")
        elif act == "coupon":
            code = request.form.get("code", "").strip().upper()
            cp = conn.execute("SELECT * FROM coupons WHERE code=? AND used < max_uses", (code,)).fetchone()
            used_by_me = conn.execute("SELECT 1 FROM coupon_uses WHERE code=? AND user_id=?", (code, user["id"])).fetchone()
            if cp and used_by_me:
                flash("❌ Vous avez déjà utilisé ce code promo.")
            elif cp:
                conn.execute("INSERT INTO coupon_uses(code,user_id) VALUES(?,?)", (code, user["id"]))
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
        elif act == "buy_domain":
            dom = request.form.get("domain_name", "").strip().lower()
            if dom and "." in dom and user["balance"] >= 15:
                exp = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
                conn.execute("UPDATE users SET balance=balance-15 WHERE id=?", (user["id"],))
                conn.execute("INSERT INTO domain_orders(user_id,username,domain_name,price_usd,cost_usd,status,expires_at,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (user["id"], user["username"], dom, 15.0, 10.0, "Actif (1 An)", exp, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (user["id"], 0, "Achat Nom de Domaine (1 An)", dom, 1, 15.0, 10.0, f"DOM-{secrets.token_hex(2).upper()}", "Terminé", datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                flash(f"🌐 Domaine {dom} réservé pour 1 an (15$ débités) !")
            else:
                flash("❌ Solde insuffisant (15$ requis) ou nom de domaine invalide.")
        elif act == "child_panel":
            sname = request.form.get("site_name", "").strip()
            slug = "".join(c for c in sname.lower() if c.isalnum())
            dom = request.form.get("domain", "").strip().lower()
            theme = request.form.get("theme", "obsidian_gold")
            margin = float(request.form.get("margin", 30) or 30)
            cur = request.form.get("currency", "CDF")
            apass = request.form.get("admin_pass", "").strip()
            apin = request.form.get("admin_pin", "1234").strip()
            if sname and slug and len(apass) >= 4 and len(apin) == 4 and user["balance"] >= 5:
                try:
                    exp = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
                    conn.execute("UPDATE users SET balance=balance-5 WHERE id=?", (user["id"],))
                    conn.execute("INSERT INTO child_panels(user_id,username,slug,site_name,domain,theme,margin,currency,admin_pass,admin_pin,expires_at,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                 (user["id"], user["username"], slug, sname, dom, theme, margin, cur, generate_password_hash(apass), apin, exp, datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                 (user["id"], 0, f"Création Site SMM : {sname} (1 Mois)", f"/p/{slug}", 1, 5.0, 0.0, f"SITE-{secrets.token_hex(2).upper()}", "Terminé", datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.commit()
                    flash(f"🚀 Site {sname} créé ! Accès : /p/{slug} (Admin : /p/{slug}/admin)")
                except sqlite3.IntegrityError:
                    flash("❌ Ce nom de site est déjà utilisé. Choisissez un autre nom.")
            else:
                flash("⚠️ Solde minimum 5$, mot de passe (4+ car.) et Code PIN (4 chiffres) requis.")
        conn.close()
        return redirect(url_for("index"))
    services = conn.execute("SELECT * FROM services ORDER BY id ASC").fetchall()
    categories = sorted(list(set(s["category"] for s in services)))
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? AND panel_slug='' ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    deposits = conn.execute("SELECT * FROM deposits WHERE user_id=? AND panel_slug='' ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()
    tickets = conn.execute("SELECT * FROM tickets WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    my_panels = conn.execute("SELECT * FROM child_panels WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    my_domains = conn.execute("SELECT * FROM domain_orders WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    refs_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE referred_by=?", (user["id"],)).fetchone()[0]
    cfg = get_cfg()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    conn.close()
    nets = {s["id"]: s["network"] if s["network"] != "Tout" else detect_network(f"{s['category']} {s['name']}") for s in services}
    return render_template_string(
        MAIN_HTML, nets=nets, gateways=list(get_gateways(cfg)), user=user, services=services, categories=categories,
        orders=orders, deposits=deposits, tickets=tickets, my_panels=my_panels,
        my_domains=my_domains, refs_cnt=refs_cnt, cfg=cfg, th=th, themes=THEMES
    )
@app.route("/p/<slug>", methods=["GET", "POST"])
def child_site(slug):
    conn = get_db()
    panel = conn.execute("SELECT * FROM child_panels WHERE slug=?", (slug.lower(),)).fetchone()
    if not panel:
        conn.close()
        return "Site introuvable.", 404
    owner = conn.execute("SELECT * FROM users WHERE id=?", (panel["user_id"],)).fetchone()
    cfg = get_cfg()
    rate_val, cur_sym = get_rate_info(panel["currency"], cfg)
    if request.method == "POST":
        act = request.form.get("action", "")
        if act == "child_order":
            sid = int(request.form.get("service_id", 0))
            link = request.form.get("link", "").strip()
            qty = int(request.form.get("quantity", 0))
            srv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
            if srv and link and srv["min_qty"] <= qty <= srv["max_qty"]:
                base_cost = round((srv["sell_rate"] * qty) / 1000.0, 4)
                client_price = round(base_cost * (1 + panel["margin"] / 100.0), 4)
                if owner and owner["balance"] >= base_cost:
                    oid = send_to_provider(srv, link, qty)
                    if oid is None:
                        flash("❌ Le fournisseur a refusé la commande. Aucun montant débité.")
                    else:
                        conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (base_cost, owner["id"]))
                        conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,panel_slug,created_at,provider) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                     (owner["id"], sid, srv["name"], link, qty, client_price, base_cost, oid, "En cours", panel["slug"], now_str(), srv["provider"]))
                        conn.commit()
                        flash(f"✅ Commande #{oid} lancée avec succès !")
                else:
                    flash("⚠️ Service temporairement indisponible (Solde revendeur insuffisant).")
        elif act == "child_dep":
            cname = request.form.get("client_name", "").strip()
            method = request.form.get("method", "Mobile Money")
            phone = request.form.get("phone", "").strip()
            tx_id = request.form.get("tx_id", "").strip()
            amt = float(request.form.get("amount_usd", 0) or 0)
            if cname and amt >= 1 and tx_id:
                conn.execute("INSERT INTO deposits(user_id,username,method,country,phone,tx_id,amount_usd,status,panel_slug,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (panel["user_id"], cname, method, panel["currency"], phone, tx_id, amt, "En attente", panel["slug"], datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                flash("✅ Paiement envoyé ! En attente de confirmation par l'administrateur du site.")
        conn.close()
        return redirect(url_for("child_site", slug=panel["slug"]))
    services = conn.execute("SELECT * FROM services ORDER BY id ASC").fetchall()
    orders = conn.execute("SELECT * FROM orders WHERE panel_slug=? ORDER BY id DESC LIMIT 30", (panel["slug"],)).fetchall()
    th = THEMES.get(panel["theme"], THEMES["obsidian_gold"])
    conn.close()
    return render_template_string(CHILD_SITE_HTML, panel=panel, services=services, orders=orders, cfg=cfg, th=th, rate_val=rate_val, cur_sym=cur_sym)
@app.route("/p/<slug>/admin", methods=["GET", "POST"])
def child_admin(slug):
    conn = get_db()
    panel = conn.execute("SELECT * FROM child_panels WHERE slug=?", (slug.lower(),)).fetchone()
    if not panel:
        conn.close()
        return "Site introuvable.", 404
    sess_key = f"cadmin_{panel['slug']}"
    if request.method == "POST":
        act = request.form.get("action", "")
        if act == "login":
            if check_password_hash(panel["admin_pass"], request.form.get("password", "")):
                session[sess_key] = True
                conn.close()
                return redirect(url_for("child_admin", slug=panel["slug"]))
            flash("❌ Mot de passe incorrect.")
        elif act == "reset_pass":
            pin = request.form.get("pin_code", "").strip()
            np = request.form.get("new_password", "").strip()
            if pin == panel["admin_pin"] and len(np) >= 4:
                conn.execute("UPDATE child_panels SET admin_pass=? WHERE id=?", (generate_password_hash(np), panel["id"]))
                conn.commit(); conn.close()
                flash("✅ Mot de passe Admin réinitialisé !")
                return redirect(url_for("child_admin", slug=panel["slug"]))
            flash("❌ Code PIN de récupération incorrect.")
        elif session.get(sess_key):
            if act == "update_style":
                th_new = request.form.get("theme", "obsidian_gold")
                m_new = float(request.form.get("margin", panel["margin"]) or 30)
                c_new = request.form.get("currency", panel["currency"])
                conn.execute("UPDATE child_panels SET theme=?, margin=?, currency=? WHERE id=?", (th_new, m_new, c_new, panel["id"]))
                conn.commit()
                flash("🎨 Thème et paramètres mis à jour !")
            elif act == "withdraw":
                amt = float(request.form.get("amount", 0) or 0)
                phone = request.form.get("phone", "").strip()
                op = request.form.get("operator", "Mobile Money")
                if amt >= 1 and phone:
                    conn.execute("UPDATE child_panels SET withdrawn=withdrawn+? WHERE id=?", (amt, panel["id"]))
                    conn.execute("INSERT INTO tickets(user_id,username,subject,message,created_at) VALUES(?,?,?,?,?)",
                                 (panel["user_id"], panel["username"], f"Retrait Créateur ({panel['site_name']})", f"Montant: ${amt} | Opérateur: {op} | Numéro: {phone}", datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.commit()
                    flash(f"💸 Demande de retrait de ${amt:.2f} envoyée vers {phone} ({op}) !")
            elif act == "renew_site":
                owner = conn.execute("SELECT * FROM users WHERE id=?", (panel["user_id"],)).fetchone()
                if owner and owner["balance"] >= 5:
                    new_exp = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
                    conn.execute("UPDATE users SET balance=balance-5 WHERE id=?", (owner["id"],))
                    conn.execute("UPDATE child_panels SET expires_at=?, status='Actif' WHERE id=?", (new_exp, panel["id"]))
                    conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                 (owner["id"], 0, f"Renouvellement Site {panel['site_name']} (1 Mois)", f"/p/{panel['slug']}", 1, 5.0, 0.0, f"REN-{secrets.token_hex(2).upper()}", "Terminé", datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.commit()
                    flash("✅ Abonnement prolongé de 30 jours (5$ débités) !")
                else:
                    flash("❌ Solde Luka-Boost insuffisant (5$ requis).")
            elif act == "approve_cdep":
                did = int(request.form.get("dep_id", 0))
                conn.execute("UPDATE deposits SET status='Validé' WHERE id=? AND panel_slug=?", (did, panel["slug"]))
                conn.commit()
                flash("✅ Dépôt client confirmé !")
        conn.close()
        return redirect(url_for("child_admin", slug=panel["slug"]))
    cfg = get_cfg()
    th = THEMES.get(panel["theme"], THEMES["obsidian_gold"])
    if not session.get(sess_key):
        conn.close()
        return render_template_string(CHILD_ADMIN_LOGIN_HTML, panel=panel, th=th)
    sales = conn.execute("SELECT COALESCE(SUM(charge),0) FROM orders WHERE panel_slug=? AND status!='Remboursé'", (panel["slug"],)).fetchone()[0]
    costs = conn.execute("SELECT COALESCE(SUM(provider_cost),0) FROM orders WHERE panel_slug=? AND status!='Remboursé'", (panel["slug"],)).fetchone()[0]
    profit = round(sales - costs, 2)
    avail = round(max(0, profit - panel["withdrawn"]), 2)
    rate_val, cur_sym = get_rate_info(panel["currency"], cfg)
    orders = conn.execute("SELECT * FROM orders WHERE panel_slug=? ORDER BY id DESC LIMIT 30", (panel["slug"],)).fetchall()
    deps = conn.execute("SELECT * FROM deposits WHERE panel_slug=? ORDER BY id DESC LIMIT 20", (panel["slug"],)).fetchall()
    ten_themes = dict(list(THEMES.items())[:10])
    conn.close()
    return render_template_string(CHILD_ADMIN_HTML, panel=panel, sales=sales, costs=costs, profit=profit, avail=avail, rate_val=rate_val, cur_sym=cur_sym, orders=orders, deps=deps, th=th, themes=ten_themes)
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
        if oid is None:
            conn.close()
            return jsonify({"error": "Order refused by provider"}), 400
        conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (charge, u["id"]))
        conn.execute("INSERT INTO orders(user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at,provider) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (u["id"], sid, srv["name"], link, qty, charge, round((srv["cost_rate"]*qty)/1000.0, 4), oid, "En cours", now_str(), srv["provider"]))
        conn.commit(); conn.close()
        return jsonify({"order": oid})
    conn.close()
    return jsonify({"error": "Unknown action"}), 400
@app.route("/admin", methods=["GET", "POST"])
def admin():
    cfg = get_cfg()
    conn = get_db()
    if request.method == "POST":
        act = request.form.get("action", "")
        if act == "admin_login":
            if request.form.get("username") == cfg.get("admin_user") and request.form.get("password") == cfg.get("admin_pass"):
                session["is_admin"] = True
                conn.close()
                return redirect(url_for("admin"))
            flash("❌ Identifiants administrateur incorrects.")
        elif act == "admin_reset":
            pin = request.form.get("admin_pin", "").strip()
            np = request.form.get("new_pass", "").strip()
            if pin == cfg.get("admin_pin", "2430") and len(np) >= 4:
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('admin_pass',?)", (np,))
                conn.commit(); conn.close()
                flash("✅ Mot de passe Super-Admin réinitialisé !")
                return redirect(url_for("admin"))
            flash("❌ Code PIN Maître incorrect.")
    if not session.get("is_admin"):
        conn.close()
        return render_template_string(ADMIN_LOGIN_HTML)
    if request.method == "POST":
        act = request.form.get("action", "")
        if act == "withdraw":
            amt = float(request.form.get("amount", 0) or 0)
            if amt > 0:
                cur_w = float(cfg.get("withdrawn", "0"))
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('withdrawn',?)", (str(round(cur_w + amt, 2)),))
                conn.commit()
                flash(f"💸 Retrait de ${amt:.2f} enregistré !")
        elif act == "save_config":
            for k in ["site_theme", "admin_user", "admin_pass", "admin_pin", "usd_cdf", "usd_xof", "usd_ghs", "usd_kes", "usd_ngn", "whatsapp", "momo_info", "announcement"]:
                v = request.form.get(k, "").strip()
                if v:
                    conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)", (k, v))
            conn.commit()
            flash("🎨 Thème, sécurité et paramètres enregistrés !")
        elif act == "add_provider":
            nom = request.form.get("nom", "").strip()
            url = request.form.get("url", "").strip()
            key = request.form.get("key", "").strip()
            marge = float(request.form.get("marge", 25) or 25)
            if nom and url and key:
                provs = json.loads(cfg.get("providers", "{}"))
                provs[nom] = {"url": url, "key": key, "marge": marge}
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('providers',?)", (json.dumps(provs),))
                try:
                    srvs = requests.post(url, data={"key": key, "action": "services"}, timeout=15).json()
                    cnt = 0
                    for s in srvs[:150]:
                        cost = float(s.get("rate", 1))
                        sell = round(cost * (1 + marge / 100.0), 3)
                        cat = str(s.get("category", "Autres"))
                        net = detect_network(f"{cat} {s.get('name', '')}")
                        conn.execute("INSERT INTO services(network,category,name,provider,api_service_id,cost_rate,sell_rate,min_qty,max_qty) VALUES(?,?,?,?,?,?,?,?,?)",
                                     (net, cat, str(s.get("name", "Service")), nom, str(s.get("service", "")), cost, sell, int(s.get("min", 10)), int(s.get("max", 100000))))
                        cnt += 1
                    flash(f"✅ Fournisseur {nom} ajouté ({cnt} services importés) !")
                except Exception as e:
                    flash(f"⚠️ Fournisseur enregistré, erreur import : {e}")
                conn.commit()
        elif act == "add_gateway":
            gname = request.form.get("gname", "").strip()
            gurl = request.form.get("gurl", "").strip()
            gkey = request.form.get("gkey", "").strip()
            gsite = request.form.get("gsite", "").strip()
            if gname and gurl and gkey:
                gws = json.loads(cfg.get("gateways", "{}"))
                gws[gname] = {"url": gurl, "key": gkey, "site_id": gsite, "active": True}
                conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('gateways',?)", (json.dumps(gws),))
                conn.commit()
                flash(f"⚡ Passerelle de paiement {gname} activée !")
        elif act == "approve_dep":
            did = int(request.form.get("dep_id", 0))
            if credit_deposit(conn, did):
                conn.commit()
                flash("✅ Dépôt validé, solde crédité (+5% parrain appliqué) !")
        elif act == "reject_dep":
            did = int(request.form.get("dep_id", 0))
            conn.execute("UPDATE deposits SET status='Refusé' WHERE id=? AND status='En attente'", (did,))
            conn.commit()
            flash("❌ Dépôt refusé.")
        elif act == "add_coupon":
            code = request.form.get("code", "").strip().upper()
            amt = float(request.form.get("amount", 0) or 0)
            if code and amt > 0:
                conn.execute("DELETE FROM coupon_uses WHERE code=?", (code,))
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
            ord_row = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
            if not ord_row or ord_row["status"] == "Remboursé":
                flash("⚠️ Commande introuvable ou déjà remboursée.")
            else:
                if st == "Remboursé":
                    paid = ord_row["provider_cost"] if ord_row["panel_slug"] else ord_row["charge"]
                    conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (paid, ord_row["user_id"]))
                conn.execute("UPDATE orders SET status=? WHERE id=?", (st, oid))
                conn.commit()
                flash("📦 Statut de commande mis à jour !")
        elif act == "sync_status":
            r = sync_order_statuses(conn, cfg)
            flash(f"🔄 {r['checked']} vérifiée(s) : {r['done']} terminée(s), {r['refunded']} remboursée(s), {r['partial']} partielle(s), {r['errors']} erreur(s), {r['left']} restante(s).")
        elif act in ("add_service", "edit_service"):
            f = request.form
            name = f.get("name", "").strip()
            sell = to_float(f.get("sell_rate"), -1)
            mn, mx = int(to_float(f.get("min_qty"))), int(to_float(f.get("max_qty")))
            if not name or sell <= 0 or mn < 1 or mx < mn:
                flash("⚠️ Vérifiez le nom, le prix (> 0) et Min/Max.")
            elif act == "edit_service":
                sid = int(to_float(f.get("service_id")))
                conn.execute("UPDATE services SET name=?, sell_rate=?, min_qty=?, max_qty=? WHERE id=?", (name, sell, mn, mx, sid))
                conn.commit()
                flash(f"✅ Service #{sid} mis à jour !")
            else:
                net = f.get("network") if f.get("network") in NETWORKS else "Tout"
                cat = f.get("category", "").strip() or net
                conn.execute("INSERT INTO services(network,category,name,provider,api_service_id,cost_rate,sell_rate,min_qty,max_qty,avg_time) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (net, cat, name, "Manuel", "", max(0, to_float(f.get("cost_rate"))), sell, mn, mx, f.get("avg_time", "").strip() or "5 - 15 minutes"))
                conn.commit()
                flash(f"✅ Service manuel « {name} » ajouté !")
        elif act == "delete_service":
            conn.execute("DELETE FROM services WHERE id=?", (int(to_float(request.form.get("service_id"))),))
            conn.commit()
            flash("🗑️ Service supprimé.")
        elif act == "client_bal":
            uid = int(to_float(request.form.get("user_id")))
            amt = round(to_float(request.form.get("amount")), 4)
            op = request.form.get("op")
            if amt <= 0 or op not in ("credit", "debit"):
                flash("⚠️ Saisissez un montant positif.")
            else:
                delta = amt if op == "credit" else -amt
                cur = conn.execute("UPDATE users SET balance=balance+? WHERE id=? AND balance+?>=0", (delta, uid, delta))
                conn.commit()
                flash(f"💰 Solde ajusté de ${delta:+.2f} !" if cur.rowcount else "❌ Solde insuffisant pour ce débit.")
        elif act == "delete_coupon":
            code = request.form.get("code", "")
            conn.execute("DELETE FROM coupons WHERE code=?", (code,))
            conn.execute("DELETE FROM coupon_uses WHERE code=?", (code,))
            conn.commit()
            flash(f"🗑️ Code {code} supprimé.")
        conn.close()
        return redirect(url_for("admin"))
    sales = conn.execute("SELECT COALESCE(SUM(charge),0) FROM orders WHERE status!='Remboursé' AND panel_slug=''").fetchone()[0]
    api_cost = conn.execute("SELECT COALESCE(SUM(provider_cost),0) FROM orders WHERE status!='Remboursé' AND panel_slug=''").fetchone()[0]
    net_profit = round(sales - api_cost, 2)
    withdrawn = float(cfg.get("withdrawn", "0"))
    avail = round(max(0, net_profit - withdrawn), 2)
    deps = conn.execute("SELECT * FROM deposits WHERE panel_slug='' ORDER BY id DESC LIMIT 30").fetchall()
    orders = conn.execute("SELECT * FROM orders WHERE panel_slug='' ORDER BY id DESC LIMIT 30").fetchall()
    tickets = conn.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT 20").fetchall()
    panels = conn.execute("SELECT * FROM child_panels ORDER BY id DESC LIMIT 20").fetchall()
    domains = conn.execute("SELECT * FROM domain_orders ORDER BY id DESC LIMIT 20").fetchall()
    users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    provs = json.loads(cfg.get("providers", "{}"))
    gws = json.loads(cfg.get("gateways", "{}"))
    services = conn.execute("SELECT * FROM services ORDER BY id ASC").fetchall()
    clients = conn.execute("SELECT id, username, email, whatsapp, balance, created_at FROM users ORDER BY id DESC").fetchall()
    coupons = conn.execute("SELECT * FROM coupons WHERE used < max_uses ORDER BY code").fetchall()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    conn.close()
    return render_template_string(
        ADMIN_HTML, sales=sales, api_cost=api_cost, net_profit=net_profit,
        avail=avail, deps=deps, orders=orders, tickets=tickets, panels=panels,
        domains=domains, users_cnt=users_cnt, provs=provs, gws=gws, cfg=cfg, th=th, themes=THEMES,
        services=services, clients=clients, coupons=coupons, networks=NETWORKS
    )

@app.route("/payment/return/<ref>")
@login_required
def payment_return(ref):
    conn = get_db()
    dep = conn.execute("SELECT * FROM deposits WHERE tx_id=? AND user_id=? AND method LIKE 'AUTO:%'", (ref, session["user_id"])).fetchone()
    if not dep:
        flash("❌ Paiement introuvable.")
    elif dep["status"] == "Validé":
        flash("✅ Ce paiement a déjà été crédité.")
    else:
        gname = dep["method"][5:]
        gw = get_gateways(get_cfg()).get(gname)
        ok = False
        if gw and is_flutterwave(gname, gw):
            try:
                r = requests.get("https://api.flutterwave.com/v3/transactions/verify_by_reference",
                                 params={"tx_ref": ref}, headers={"Authorization": f"Bearer {gw['key']}"}, timeout=15).json()
                d = r.get("data") or {}
                ok = (r.get("status") == "success" and d.get("status") == "successful" and d.get("tx_ref") == ref
                      and d.get("currency") == "USD" and float(d.get("amount", 0)) >= dep["amount_usd"])
            except Exception:
                ok = False
        if ok and credit_deposit(conn, dep["id"]):
            conn.commit()
            flash(f"✅ Paiement confirmé : +${dep['amount_usd']:.2f} crédités !")
        else:
            flash("⏳ Paiement pas encore confirmé. Il reste en attente de vérification.")
    conn.close()
    return redirect(url_for("index"))

@app.route("/cgu")
def cgu():
    cfg = get_cfg()
    th = THEMES.get(cfg.get("site_theme", "obsidian_gold"), THEMES["obsidian_gold"])
    return render_template_string(CGU_HTML, cfg=cfg, th=th)

CGU_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Luka-Boost • Conditions Générales d'Utilisation</title>
<style>body{background:{{ th[1] }};color:#f8fafc;font-family:system-ui,sans-serif;margin:0;padding:16px;line-height:1.6}
.box{max-width:680px;margin:auto;background:rgba(255,255,255,.05);border:1.5px solid {{ th[2] }};border-radius:16px;padding:20px}
h2{margin:0 0 6px}h4{margin:18px 0 4px;color:{{ th[2] }}}p{margin:0;font-size:14px}a{color:{{ th[2] }};font-weight:bold}</style></head><body><div class="box">
<h2>Conditions Générales d'Utilisation</h2><p>En créant un compte ou en passant commande sur Luka-Boost, vous acceptez les présentes conditions.</p>
<h4>1. Service</h4><p>Luka-Boost propose des services de promotion sur les réseaux sociaux. Nous ne sommes affiliés à aucun de ces réseaux. Vous restez responsable du respect de leurs règles ; les risques de restriction ou de suppression de compte sont à votre charge.</p>
<h4>2. Compte</h4><p>Vous devez fournir des informations exactes et garder secrets votre mot de passe, votre code PIN et votre clé API.</p>
<h4>3. Commandes</h4><p>Vérifiez le lien avant de valider et laissez le compte visé public. Les délais indiqués sont des estimations. Évitez deux commandes simultanées sur le même lien.</p>
<h4>4. Paiements et remboursements</h4><p>Les fonds ajoutés constituent un solde utilisable sur le site et ne sont pas retirables. Une commande annulée est remboursée sur ce solde ; une commande partielle l'est pour la quantité non livrée. Les baisses après livraison ne sont pas remboursées, sauf garantie indiquée sur le service.</p>
<h4>5. Usage interdit</h4><p>Sont interdits la fraude, les faux reçus de paiement, les contenus illégaux et toute tentative d'abus du système. Le compte concerné peut être suspendu.</p>
<h4>6. Données personnelles</h4><p>Vos nom d'utilisateur, e-mail, numéro et historique servent à fournir le service et le support. Les informations nécessaires sont transmises au fournisseur de la commande et à la passerelle de paiement.</p>
<h4>7. Contact</h4><p>E-mail : {{ cfg.email }} • WhatsApp : +{{ cfg.whatsapp }}</p>
<p style="margin-top:18px"><a href="/">← Retour au site</a></p></div></body></html>"""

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
:root{--bg:{{ th[1] }};--card:rgba(255,255,255,.04);--txt:#f8fafc;--sub:#94a3b8;--inp:rgba(0,0,0,.35);--brd:rgba(255,255,255,.12);--c1:{{ th[2] }};--c2:{{ th[3] }}}
body.light{--bg:#f2f4f7;--card:#ffffff;--txt:#111827;--sub:#6b7280;--inp:#f3f4f6;--brd:#e5e7eb}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:var(--bg);color:var(--txt);padding-bottom:82px;transition:.25s;overflow-x:hidden}
@keyframes glowSpin{0%{box-shadow:0 0 8px var(--c1),inset 0 0 6px var(--c2);border-color:var(--c1)}50%{box-shadow:0 0 18px var(--c2),inset 0 0 10px var(--c1);border-color:var(--c2)}100%{box-shadow:0 0 8px var(--c1),inset 0 0 6px var(--c2);border-color:var(--c1)}}
@keyframes shine{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
.top{background:rgba(10,13,18,.92);backdrop-filter:blur(10px);padding:12px 15px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:50;border-bottom:1px solid var(--brd)}
.brand{font-weight:900;font-size:19px;padding:6px 14px;border-radius:12px;border:1.5px solid var(--c1);animation:glowSpin 3s infinite linear;color:#fff;letter-spacing:-.4px}
.brand span{color:var(--c1)}
.toggle{background:rgba(255,255,255,.1);border:1px solid var(--brd);border-radius:20px;padding:4px 9px;color:#fff;cursor:pointer;font-size:13px}
.ava{width:36px;height:36px;border-radius:50%;background:linear-gradient(135deg,var(--c1),var(--c2));display:grid;place-items:center;font-weight:bold;color:#fff}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:12px}
.stat{background:var(--card);padding:12px;border-radius:14px;border:1px solid var(--brd);display:flex;align-items:center;gap:10px}
.stat b{font-size:13px}
.btn-join{background:var(--c2);color:#fff;border:none;padding:4px 9px;border-radius:8px;font-size:11px;font-weight:bold;margin-top:3px;cursor:pointer}
.flags{display:flex;gap:10px;overflow-x:auto;padding:4px 12px 10px;scrollbar-width:none}
.flg{text-align:center;font-size:10px;color:var(--sub);flex-shrink:0}
.flg span{font-size:22px;display:block}
.nets{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0 12px 12px}
.net{background:var(--card);padding:11px 6px;border-radius:12px;display:grid;place-items:center;cursor:pointer;border:1.5px solid var(--brd);transition:.15s}
.net.act{border-color:var(--c1);box-shadow:0 0 12px var(--c1);transform:scale(1.03)}
.net svg{width:24px;height:24px}
.box{background:var(--card);margin:0 12px 14px;padding:15px;border-radius:16px;border:1.5px solid var(--c1)}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
.tab1{background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:none;padding:10px;border-radius:10px;font-weight:bold;cursor:pointer;font-size:13px}
.tab2{background:transparent;color:var(--c1);border:1.5px solid var(--c1);padding:10px;border-radius:10px;font-weight:bold;cursor:pointer;font-size:13px}
label{display:block;font-weight:bold;font-size:13px;margin:10px 0 5px}
input,select,textarea{width:100%;padding:12px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px}
.btn-go{width:100%;background:linear-gradient(270deg,var(--c1),var(--c2),var(--c1));background-size:200% 200%;animation:shine 4s ease infinite;color:#fff;border:none;padding:14px;border-radius:12px;font-weight:900;font-size:15px;margin-top:14px;cursor:pointer}
.side{position:fixed;top:0;left:-300px;width:285px;height:100%;background:#0d1117;color:#fff;z-index:99;padding:15px;transition:.25s;overflow-y:auto;border-right:1px solid var(--brd)}
.side.open{left:0}
.s-card{border:1.5px solid var(--c2);border-radius:14px;padding:16px 12px;text-align:center;margin:14px 0;position:relative;overflow:hidden;background:rgba(255,255,255,.04)}
.ribbon{position:absolute;top:14px;right:-28px;background:var(--c2);color:#fff;font-size:10px;font-weight:900;padding:3px 30px;transform:rotate(45deg)}
.s-bal{background:linear-gradient(90deg,var(--c1),var(--c2));padding:8px;border-radius:10px;font-weight:900;margin-top:8px;font-size:14px}
.s-item{padding:11px 12px;border-radius:10px;margin-bottom:5px;display:flex;align-items:center;gap:10px;font-size:14px;cursor:pointer;color:#e5e7eb}
.s-item:hover{background:rgba(255,255,255,.08)}
.s-grad{background:linear-gradient(90deg,var(--c1),var(--c2));font-weight:bold;color:#fff}
.sec{display:none}.sec.act{display:block}
.row-item{padding:10px 0;border-bottom:1px solid var(--brd);font-size:13px}
.badge{padding:2px 8px;border-radius:6px;font-size:11px;font-weight:bold;background:var(--c2);color:#fff}
.wa{position:fixed;bottom:72px;right:15px;background:#22c55e;color:#fff;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:24px;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,.4);z-index:40}
.bnav{position:fixed;bottom:0;left:0;right:0;background:rgba(10,13,18,.95);border-top:1px solid var(--brd);display:flex;justify-content:space-around;padding:8px 0;font-size:11px;color:#94a3b8;z-index:45}
.bnav div{text-align:center;cursor:pointer}.bnav div.act{color:var(--c1);font-weight:bold}
@keyframes fall{0%{transform:translateY(-10vh)}100%{transform:translateY(110vh)}}
.snow{position:fixed;top:-20px;color:#fff;font-size:14px;pointer-events:none;z-index:80;animation:fall linear infinite}
</style>
</head>
<body>
{% if th[4] == 'snow' %}<div class="snow" style="left:10%;animation-duration:6s">❄️</div><div class="snow" style="left:30%;animation-duration:8s">✨</div><div class="snow" style="left:55%;animation-duration:5s">❄️</div><div class="snow" style="left:75%;animation-duration:7s">✨</div><div class="snow" style="left:90%;animation-duration:6s">❄️</div>{% endif %}
<div class="top">
  <div onclick="toggleSide()" style="color:#fff;font-size:24px;cursor:pointer">☰</div>
  <div class="brand">Luka-<span>Boost</span></div>
  <button class="toggle" onclick="document.body.classList.toggle('light')">🌙 / ☀️</button>
  <div class="ava" onclick="showSec('order')">{{ user.username[:2]|upper }}</div>
</div>

<div class="grid2">
  <div class="stat"><div>👤</div><div><small style="color:var(--sub)">Nom d'utilisateur</small><br><b>{{ user.username }}</b></div></div>
  <div class="stat"><div>💵</div><div><small style="color:var(--sub)">Solde</small><br><b>$ {{ '%.2f'|format(user.balance) }} ({{ '{:,.0f}'.format(user.balance * (cfg.usd_cdf|float)).replace(',', ' ') }} FC)</b></div></div>
  <div class="stat"><div>📦</div><div><small style="color:var(--sub)">Commandes</small><br><b>{{ orders|length }}</b></div></div>
  <div class="stat"><div>📢</div><div><small style="color:var(--sub)">Annonce</small><br><button class="btn-join" onclick="alert('{{ cfg.announcement }}')">Rejoindre →</button></div></div>
</div>

<div class="flags">
  <div class="flg"><span>🇨🇩</span>RDC</div><div class="flg"><span>🇨🇮</span>CIV</div><div class="flg"><span>🇨🇲</span>CMR</div>
  <div class="flg"><span>🇸🇳</span>SEN</div><div class="flg"><span>🇧🇯</span>BEN</div><div class="flg"><span>🇹🇬</span>TGO</div>
  <div class="flg"><span>🇲🇱</span>MLI</div><div class="flg"><span>🇧🇫</span>BFA</div><div class="flg"><span>🇬🇦</span>GAB</div>
  <div class="flg"><span>🇨🇬</span>COG</div><div class="flg"><span>🇬🇭</span>GHA</div><div class="flg"><span>🇰🇪</span>KEN</div>
</div>

<div class="nets">
  <div class="net" onclick="filtre('Instagram',this)"><svg viewBox="0 0 24 24" fill="none" stroke="#e1306c" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1.5" fill="#e1306c"/></svg></div>
  <div class="net" onclick="filtre('Facebook',this)"><svg viewBox="0 0 24 24" fill="#1877f2"><path d="M12 2a10 10 0 0 0-1.5 19.9v-7H8v-3h2.5V9.5c0-2.5 1.5-3.9 3.8-3.9 1.1 0 2.2.2 2.2.2v2.4h-1.2c-1.2 0-1.6.8-1.6 1.6v1.9H16l-.4 3h-2.3v7A10 10 0 0 0 12 2z"/></svg></div>
  <div class="net" onclick="filtre('YouTube',this)"><svg viewBox="0 0 24 24" fill="#ff0000"><path d="M23 7s-.2-1.6-.9-2.3c-.9-.9-1.9-.9-2.4-1C16.4 3.5 12 3.5 12 3.5s-4.4 0-7.7.2c-.5.1-1.5.1-2.4 1C1.2 5.4 1 7 1 7S.8 8.9.8 10.8v1.8c0 1.9.2 3.8.2 3.8s.2 1.6.9 2.3c.9.9 2.1.9 2.6 1 1.9.2 7.5.2 7.5.2s4.4 0 7.7-.2c.5-.1 1.5-.1 2.4-1 .7-.7.9-2.3.9-2.3s.2-1.9.2-3.8v-1.8C23.2 8.9 23 7 23 7zM9.7 14.8V8.4l6.2 3.2-6.2 3.2z"/></svg></div>
  <div class="net" onclick="filtre('X',this)"><svg viewBox="0 0 24 24" fill="#ffffff"><path d="M18.2 2.25h3.5l-7.6 8.7 9 11.8h-7l-5.5-7.2-6.3 7.2H.8l8.1-9.3L.3 2.25h7.2l5 6.6 5.7-6.6z"/></svg></div>
  <div class="net" onclick="filtre('Spotify',this)"><svg viewBox="0 0 24 24" fill="#1db954"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm4.6 14.4c-.2.3-.6.4-.9.2-2.5-1.5-5.6-1.9-9.3-1-.4.1-.7-.2-.8-.5-.1-.4.2-.7.5-.8 4-.9 7.5-.5 10.3 1.2.3.2.4.6.2.9zm1.2-2.7c-.2.4-.7.5-1.1.3-2.8-1.7-7.1-2.2-10.4-1.2-.4.1-.9-.1-1-.5-.1-.4.1-.9.5-1 3.8-1.2 8.5-.6 11.7 1.3.4.2.5.7.3 1.1zm.1-2.8C14.5 8.9 9 8.7 5.8 9.7c-.5.2-1.1-.1-1.2-.6-.2-.5.1-1.1.6-1.2 3.7-1.1 9.8-.9 13.7 1.4.5.3.6.9.3 1.4-.3.4-.9.6-1.3.2z"/></svg></div>
  <div class="net" onclick="filtre('TikTok',this)"><svg viewBox="0 0 24 24" fill="#ff0050"><path d="M19.6 6.7a4.8 4.8 0 0 1-3.8-4.2V2h-3.4v13.7a2.9 2.9 0 1 1-2-2.8V9.4a6.3 6.3 0 1 0 5.4 6.3V8.8a8.2 8.2 0 0 0 4.8 1.5V6.9c-.3 0-.7-.1-1-.2z"/></svg></div>
  <div class="net" onclick="filtre('Telegram',this)"><svg viewBox="0 0 24 24" fill="#26a5e4"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm4.6 6.8-1.6 7.5c-.1.5-.4.7-.9.4l-2.5-1.8-1.2 1.2c-.1.1-.3.3-.6.3l.2-2.6 4.7-4.2c.2-.2 0-.3-.3-.1l-5.8 3.6-2.5-.8c-.5-.2-.5-.5.1-.8l9.8-3.8c.5-.2.9.1.7.7z"/></svg></div>
  <div class="net" onclick="filtre('LinkedIn',this)"><svg viewBox="0 0 24 24" fill="#0a66c2"><path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z"/></svg></div>
  <div class="net" onclick="filtre('Discord',this)"><svg viewBox="0 0 24 24" fill="#5865f2"><path d="M20.3 4.4A19.8 19.8 0 0 0 15.4 3l-.2.5a18.3 18.3 0 0 1 4.4 2.2 14.6 14.6 0 0 0-15.2 0A18.3 18.3 0 0 1 8.8 3.5L8.6 3a19.8 19.8 0 0 0-4.9 1.4C.6 9-.2 13.5.2 18a20 20 0 0 0 6 3l.8-1.3a13 13 0 0 1-2-.9l.5-.4a14.3 14.3 0 0 0 13 0l.5.4a13 13 0 0 1-2 .9l.8 1.3a20 20 0 0 0 6-3c.5-5.1-.8-9.5-3.5-13.6zM8.5 15.2c-1.1 0-2-1-2-2.2s.9-2.2 2-2.2 2 1 2 2.2-.9 2.2-2 2.2zm7 0c-1.1 0-2-1-2-2.2s.9-2.2 2-2.2 2 1 2 2.2-.9 2.2-2 2.2z"/></svg></div>
  <div class="net act" onclick="filtre('Tout',this)"><svg viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg></div>
  <div class="net" onclick="filtre('Tout',this)"><svg viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2"><path d="M15 4V2m0 14v-2M8 9h2m10 0h2M17.8 11.8 19 13M17.8 6.2 19 5M3 21l9-9M12.2 6.2 11 5"/></svg></div>
  <div class="net" onclick="filtre('Tout',this)"><svg viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg></div>
</div>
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
    {% for s in services %}<option value="{{ s.id }}" data-net="{{ nets[s.id] }}" data-cat="{{ s.category }}" data-rate="{{ s.sell_rate }}" data-min="{{ s.min_qty }}" data-max="{{ s.max_qty }}" data-avg="{{ s.avg_time }}">{{ s.id }} - {{ s.name }} (${{ s.sell_rate }}/1000)</option>{% endfor %}
  </select>
  <label>Average time ⓘ</label>
  <input type="text" id="avg" readonly value="5 - 15 minutes">
  <label>Coller le lien</label>
  <input type="url" name="link" required placeholder="https://...">
  <label>Quantité</label>
  <div style="display:flex;gap:8px"><input type="number" name="quantity" id="qty" value="1000" min="10" oninput="calc()"><button type="button" class="tab2" onclick="maxQty()" style="padding:0 18px">Max</button></div>
  <small id="mm" style="color:var(--sub)">Min: 10 - Max: 1000000</small>
  <label>Frais</label>
  <input type="text" id="frais" readonly value="$ 1.02 (2 907 FC)">
  <button type="submit" class="btn-go" id="btn-order">Lancer la Commande</button>
</form>
</div>
<div id="sec-funds" class="sec">
  <div class="box">
    <div class="tabs">
      <button type="button" class="tab2" onclick="showSec('order')">🛒 Nouvelle commande</button>
      <button type="button" class="tab1" onclick="showSec('funds')">💳 Ajouter des fonds</button>
    </div>
    {% if gateways %}
    <form method="POST">
      <input type="hidden" name="action" value="auto_pay">
      <label>⚡ Paiement automatique</label>
      <select name="gateway">{% for g in gateways %}<option value="{{ g }}">{{ g }}</option>{% endfor %}</select>
      <label>Montant en USD ($)</label><input type="number" step="0.01" min="1" name="amount_usd" required placeholder="Ex: 10">
      <button type="submit" class="btn-go">Payer maintenant</button>
      <p style="font-size:12px;color:var(--sub);margin-top:6px">En payant, vous acceptez les <a href="/cgu" style="color:var(--c1)">CGU</a>.</p>
    </form>
    <hr style="margin:15px 0;border-color:var(--brd)">
    <p style="font-size:13px;font-weight:bold">Ou dépôt manuel</p>
    {% endif %}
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
      <p style="font-size:12px;color:#22c55e;margin:8px 0">📲 {{ cfg.momo_info }}</p>
      <label>Votre numéro d'envoi</label><input type="text" name="phone" required placeholder="+243...">
      <label>ID de Transaction (Ref SMS)</label><input type="text" name="tx_id" required placeholder="Ex: MP270102.1545">
      <label>Montant envoyé en USD ($)</label><input type="number" step="0.01" name="amount_usd" required placeholder="Ex: 10">
      <button type="submit" class="btn-go">Confirmer le Dépôt</button>
    </form>
    <hr style="margin:15px 0;border-color:var(--brd)">
    <form method="POST">
      <input type="hidden" name="action" value="coupon">
      <label>🎁 Utiliser un Code Promo</label>
      <input type="text" name="code" required placeholder="Entrez votre code promo">
      <button type="submit" class="btn-go">Activer le Code</button>
    </form>
  </div>
  <div class="box">
    <h4>📄 Mes Dépôts Récents</h4>
    {% for d in deposits %}<div class="row-item"><b>{{ d.method }}</b> • ${{ d.amount_usd }} • <span class="badge">{{ d.status }}</span><br><small style="color:var(--sub)">Ref: {{ d.tx_id }} | {{ d.created_at }}</small>{% if d.method.startswith('AUTO:') and d.status == 'En attente' %}<br><a href="/payment/return/{{ d.tx_id }}" style="color:var(--c1);font-weight:bold">Vérifier le paiement</a>{% endif %}</div>{% else %}<p style="color:var(--sub);font-size:13px;margin-top:6px">Aucun dépôt enregistré.</p>{% endfor %}
  </div>
</div>

<div id="sec-history" class="sec"><div class="box"><h3>🕒 Historique des commandes</h3>{% for o in orders %}<div class="row-item"><b>#{{ o.api_order_id }} - {{ o.service_name }}</b><br><small>Qté: {{ o.quantity }} • Frais: ${{ o.charge }}</small><br><span class="badge">{{ o.status }}</span></div>{% else %}<p style="color:var(--sub);font-size:13px;margin-top:8px">Aucune commande.</p>{% endfor %}</div></div>
<div id="sec-services" class="sec"><div class="box"><h3>📑 Catalogue des Services</h3>{% for s in services %}<div class="row-item"><span class="badge">{{ s.id }}</span> <b>{{ s.name }}</b><br><small style="color:var(--sub)">${{ s.sell_rate }}/1000 • Min: {{ s.min_qty }} • Max: {{ s.max_qty }}</small></div>{% endfor %}</div></div>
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

<div id="sec-faq" class="sec"><div class="box"><h3>❓ FAQ</h3><div class="row-item"><b>Comment recharger ?</b><br><small style="color:var(--sub)">Allez dans Ajouter des fonds et validez votre ID de transaction Mobile Money.</small></div></div></div>
<div id="sec-ref" class="sec"><div class="box"><h3>🤝 Parrainez et gagnez 5 %</h3><p style="font-size:13px;margin:8px 0">Gagnez <b>5 % à vie</b> sur chaque dépôt validé de vos invités !</p><input type="text" readonly value="{{ request.host_url }}register?ref={{ user.id }}"><p style="margin-top:10px;font-size:13px">Filleuls inscrits : <b>{{ refs_cnt }}</b></p></div></div>
<div id="sec-updates" class="sec"><div class="box"><h3>🔔 Mises à jour</h3><p style="margin-top:8px;font-size:13px">{{ cfg.updates }}</p></div></div>
<div id="sec-api" class="sec"><div class="box"><h3>📡 Documentation API</h3><label>Votre Clé API</label><input type="text" readonly value="{{ user.api_key }}"><p style="font-size:12px;color:var(--sub);margin-top:8px">URL API : <b>{{ request.host_url }}api/v2</b></p></div></div>
<div id="sec-child" class="sec">
  <form method="POST" class="box">
    <input type="hidden" name="action" value="child_panel">
    <h3>🚀 Créer mon Site SMM Professionnel (5 $/mois)</h3>
    <p style="font-size:12px;color:var(--sub);margin:6px 0">Obtenez votre propre site avec votre nom, votre espace Admin et vos retraits Mobile Money Afrique.</p>
    <label>Nom de votre site</label><input type="text" name="site_name" required placeholder="Ex: Kin-Boost">
    <label>Choisir votre Style / Thème Animé</label>
    <select name="theme">
      {% for tk, tv in themes.items() %}{% if loop.index <= 10 %}<option value="{{ tk }}">{{ tv[0] }}</option>{% endif %}{% endfor %}
    </select>
    <label>Votre devise principale</label>
    <select name="currency">
      <option value="CDF">🇨🇩 Franc Congolais (FC)</option>
      <option value="XOF">🌍 Franc CFA (FCFA)</option>
      <option value="GHS">🇬🇭 Cedi Ghanéen (GHS)</option>
      <option value="KES">🇰🇪 Shilling Kenyan (KES)</option>
      <option value="NGN">🇳🇬 Naira Nigérian (NGN)</option>
    </select>
    <label>Votre marge bénéficiaire (%)</label><input type="number" name="margin" value="35" min="5" max="300">
    <label>Mot de passe de votre Admin</label><input type="password" name="admin_pass" required placeholder="Minimum 4 caractères">
    <label>Code PIN de récupération (4 chiffres)</label><input type="text" name="admin_pin" maxlength="4" pattern="[0-9]{4}" required placeholder="Ex: 2430">
    <label>Nom de domaine (optionnel)</label><input type="text" name="domain" placeholder="Laissez vide pour lien gratuit">
    <button type="submit" class="btn-go">Payer 5 $ et Créer mon Site</button>
  </form>

  <form method="POST" class="box">
    <input type="hidden" name="action" value="buy_domain">
    <h3>🌐 Acheter un Nom de Domaine (15 $/an)</h3>
    <p style="font-size:12px;color:var(--sub);margin:6px 0">Réservez votre propre adresse <b>.com / .net / .org</b> valable 1 an (renouvelable chaque année).</p>
    <label>Nom de domaine souhaité</label><input type="text" name="domain_name" required placeholder="Ex: monboost.com">
    <button type="submit" class="btn-go">Acheter le Domaine (15 $/an)</button>
  </form>

  <div class="box">
    <h4>📱 Mes Sites & Domaines Actifs</h4>
    {% for p in my_panels %}<div class="row-item"><b>{{ p.site_name }}</b> • Expire : {{ p.expires_at }}<br><a href="/p/{{ p.slug }}" target="_blank" style="color:var(--c1);font-weight:bold">Ouvrir mon site</a> | <a href="/p/{{ p.slug }}/admin" target="_blank" style="color:var(--c2);font-weight:bold">Mon Admin</a></div>{% endfor %}
    {% for d in my_domains %}<div class="row-item">🌐 <b>{{ d.domain_name }}</b> • {{ d.status }} (Expire : {{ d.expires_at }})</div>{% endfor %}
  </div>
</div>
<div class="side" id="side">
  <div style="display:flex;justify-content:space-between;align-items:center">
    <div class="brand">Luka-<span>Boost</span></div>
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
  <div class="s-item" onclick="showSec('support');toggleSide()">💬 Support et Assistance Client <span style="background:var(--c1);color:#000;padding:1px 6px;border-radius:6px;font-size:11px;font-weight:bold">{{ tickets|length }}</span></div>
  <div class="s-item" onclick="showSec('faq');toggleSide()">❓ FAQ</div>
  <div class="s-item s-grad" onclick="document.getElementById('more').style.display=document.getElementById('more').style.display=='none'?'block':'none'">Afficher plus ⌄</div>
  <div id="more">
    <div class="s-item" onclick="showSec('child');toggleSide()">🚀 Créer mon Site (5$) / Domaine</div>
    <div class="s-item" onclick="showSec('ref');toggleSide()">🤝 Parrainez et gagnez de l'argent</div>
    <div class="s-item" onclick="showSec('updates');toggleSide()">🔔 Mises à jour</div>
    <div class="s-item" onclick="showSec('api');toggleSide()">📡 API</div>
    <div class="s-item" onclick="location.href='/cgu'">📜 Conditions (CGU)</div>
    <div class="s-item" onclick="location.href='/logout'" style="color:#ef4444">🚪 Déconnexion</div>
  </div>
</div>

<a class="wa" href="https://wa.me/{{ cfg.whatsapp }}" target="_blank">💬</a>
<div class="bnav">
  <div class="act" onclick="showSec('order')">🚀<br>Commander</div>
  <div onclick="showSec('funds')">💳<br>Recharger</div>
  <div onclick="showSec('history')">📦<br>Suivi</div>
  <div onclick="showSec('child')">🌐<br>Mon Site 5$</div>
  <div onclick="showSec('ref')">🤝<br>5%</div>
  <div onclick="showSec('support')">👤<br>Aide</div>
</div>

<script>
const RATE={{ cfg.usd_cdf|float }};
function toggleSide(){document.getElementById('side').classList.toggle('open')}
function showSec(id){document.querySelectorAll('.sec').forEach(x=>x.classList.remove('act'));document.getElementById('sec-'+id).classList.add('act');window.scrollTo(0,0)}
const BAL={{ user.balance|tojson }};
const SEL=document.getElementById('srv');
const OPTS=Array.from(SEL.options).map(o=>o.cloneNode(true));
let NET='Tout';
function inNet(o){return NET==='Tout'||o.dataset.net===NET}
function renderCats(){let c=document.getElementById('cat');c.innerHTML='';c.add(new Option('Toutes les catégories','ALL'));[...new Set(OPTS.filter(inNet).map(o=>o.dataset.cat))].sort().forEach(x=>c.add(new Option(x,x)))}
function renderSrv(){let c=document.getElementById('cat').value,q=document.getElementById('srch').value.toLowerCase();let list=OPTS.filter(o=>inNet(o)&&(c==='ALL'||o.dataset.cat===c)&&o.text.toLowerCase().includes(q));SEL.innerHTML='';list.forEach(o=>SEL.add(o.cloneNode(true)));if(!list.length)SEL.add(new Option('Aucun service disponible',''));SEL.selectedIndex=0;document.getElementById('btn-order').disabled=!list.length;calc()}
function filtre(n,el){document.querySelectorAll('.net').forEach(x=>x.classList.remove('act'));el.classList.add('act');NET=n;document.getElementById('srch').value='';renderCats();renderSrv()}
function filterCat(){renderSrv()}
function searchSrv(){renderSrv()}
function current(){let o=SEL.options[SEL.selectedIndex];return o&&o.value?o:null}
function calc(){let o=current(),qi=document.getElementById('qty'),mm=document.getElementById('mm');if(!o){document.getElementById('frais').value='';mm.innerText='';return}let r=parseFloat(o.dataset.rate)||0,q=parseInt(qi.value)||0;let usd=(r*q/1000).toFixed(2),fc=Math.round(usd*RATE).toLocaleString('fr-FR');qi.min=o.dataset.min;qi.max=o.dataset.max;document.getElementById('frais').value='$ '+usd+' ('+fc+' FC)';mm.innerText='Min: '+o.dataset.min+' - Max: '+o.dataset.max;document.getElementById('avg').value=o.dataset.avg||'5 - 15 minutes'}
function maxQty(){let o=current();if(!o)return;let r=parseFloat(o.dataset.rate)||0,mn=parseInt(o.dataset.min),mx=parseInt(o.dataset.max);let q=r>0?Math.min(mx,Math.floor(BAL*1000/r)+1):mx;while(q>0&&Math.round(r*q/1000*10000)/10000>BAL)q--;if(q<mn){alert('Solde insuffisant pour le minimum de '+mn+' (environ $'+(r*mn/1000).toFixed(2)+').');return}document.getElementById('qty').value=q;calc()}
calc();
</script>
</body>
</html>"""
AUTH_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luka-Boost • Accueil</title>
<style>
:root{--bg:{{ th[1] }};--card:rgba(255,255,255,.04);--txt:#ffffff;--sub:#94a3b8;--inp:rgba(0,0,0,.35);--brd:rgba(255,255,255,.12);--c1:{{ th[2] }};--c2:{{ th[3] }}}
body.light{--bg:#f2f4f7;--card:#ffffff;--txt:#111827;--sub:#6b7280;--inp:#f3f4f6;--brd:#e5e7eb}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:var(--bg);color:var(--txt);padding-bottom:60px}
@keyframes glowSpin{0%{box-shadow:0 0 8px var(--c1);border-color:var(--c1)}50%{box-shadow:0 0 18px var(--c2);border-color:var(--c2)}100%{box-shadow:0 0 8px var(--c1);border-color:var(--c1)}}
.top{background:rgba(10,13,18,.92);padding:14px 16px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--brd)}
.brand{font-weight:900;font-size:20px;padding:6px 14px;border-radius:12px;border:1.5px solid var(--c1);animation:glowSpin 3s infinite;color:#fff}.brand span{color:var(--c1)}
.toggle{background:rgba(255,255,255,.1);border:1px solid var(--brd);border-radius:20px;padding:4px 9px;color:#fff;cursor:pointer}
.hero{margin:14px 12px;padding:18px;border-radius:16px;background:var(--card);border:1.5px solid var(--c2);text-align:center}
.card{background:var(--card);margin:0 12px 14px;padding:16px;border-radius:16px;border:1px solid var(--brd)}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:14px}
.tab{padding:10px;border-radius:10px;text-align:center;font-weight:bold;text-decoration:none;font-size:14px;border:1px solid var(--brd);color:var(--txt)}
.tab.act{background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:none}
label{display:block;font-size:13px;font-weight:bold;margin:10px 0 5px}
input{width:100%;padding:12px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:var(--txt);font-size:14px}
.btn{width:100%;background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:none;padding:14px;border-radius:12px;font-weight:900;font-size:15px;margin-top:14px;cursor:pointer}
.flags{display:flex;gap:8px;overflow-x:auto;margin-top:10px;text-align:center;font-size:10px}
.wa{position:fixed;bottom:16px;right:16px;background:#22c55e;color:#fff;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:24px;text-decoration:none}
</style></head>
<body>
<div class="top"><div class="brand">Luka-<span>Boost</span></div><button class="toggle" onclick="document.body.classList.toggle('light')">🌙 / ☀️</button></div>
<div class="hero"><h2>Propulsez vos réseaux sociaux en Afrique 🚀</h2><p style="font-size:12px;color:var(--sub);margin-top:6px">Abonnés, Likes & Vues instantanés • Mobile Money RDC & Afrique</p></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:0 12px 10px;background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}
<div class="card">
  <div class="tabs"><a href="/login" class="tab {{ 'act' if mode=='login' else '' }}">Connexion</a><a href="/register" class="tab {{ 'act' if mode=='register' else '' }}">Inscription</a></div>
  {% if mode == 'login' %}
  <form method="POST">
    <label>Nom d'utilisateur ou Email</label><input type="text" name="username" required placeholder="Votre identifiant">
    <label>Mot de passe</label><input type="password" name="password" required placeholder="••••••••">
    <div style="text-align:right;margin-top:6px"><a href="/reset" style="color:var(--c1);font-size:12px">Mot de passe oublié ?</a></div>
    <button type="submit" class="btn">Se connecter</button>
  </form>
  {% elif mode == 'register' %}
  <form method="POST">
    <input type="hidden" name="ref" value="{{ ref }}">
    <label>Nom d'utilisateur</label><input type="text" name="username" required placeholder="Identifiant">
    <label>Adresse Email</label><input type="email" name="email" required placeholder="exemple@gmail.com">
    <label>Numéro WhatsApp</label><input type="text" name="whatsapp" required placeholder="+243 ...">
    <label>Code PIN de récupération (4 chiffres)</label><input type="text" name="pin_code" maxlength="4" pattern="[0-9]{4}" required placeholder="Ex: 2430 (pour récupérer votre compte)">
    <label>Mot de passe</label><input type="password" name="password" required placeholder="••••••••">
    <label>Confirmer le mot de passe</label><input type="password" name="confirm_password" required placeholder="••••••••">
    <p style="font-size:12px;color:var(--sub);margin-top:10px">En créant un compte, vous acceptez les <a href="/cgu" target="_blank" style="color:var(--c1)">Conditions Générales d'Utilisation</a>.</p>
    <button type="submit" class="btn">Créer mon compte</button>
  </form>
  {% else %}
  <form method="POST">
    <h4>🔑 Réinitialiser mon mot de passe</h4>
    <label>Nom d'utilisateur ou Email</label><input type="text" name="username" required>
    <label>Code PIN secret à 4 chiffres</label><input type="text" name="pin_code" maxlength="4" pattern="[0-9]{4}" required placeholder="Ex: 2430">
    <label>Nouveau mot de passe</label><input type="password" name="new_password" required placeholder="••••••••">
    <button type="submit" class="btn">Changer mon mot de passe</button>
  </form>
  {% endif %}
</div>
<div class="card">
  <b style="font-size:13px">🌍 Pays d'Afrique couverts</b>
  <div class="flags"><div>🇨🇩<br>RDC</div><div>🇨🇮<br>CIV</div><div>🇨🇲<br>CMR</div><div>🇸🇳<br>SEN</div><div>🇧🇯<br>BEN</div><div>🇹🇬<br>TGO</div><div>🇲🇱<br>MLI</div><div>🇧🇫<br>BFA</div><div>🇬🇦<br>GAB</div><div>🇨🇬<br>COG</div></div>
</div>
<a class="wa" href="https://wa.me/{{ cfg.whatsapp }}" target="_blank">💬</a>
</body></html>"""
CHILD_SITE_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ panel.site_name }}</title>
<style>
:root{--bg:{{ th[1] }};--card:rgba(255,255,255,.05);--txt:#fff;--sub:#94a3b8;--inp:rgba(0,0,0,.35);--brd:rgba(255,255,255,.12);--c1:{{ th[2] }};--c2:{{ th[3] }}}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}body{background:var(--bg);color:var(--txt);padding-bottom:40px}
.top{background:rgba(10,13,18,.92);padding:14px 16px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--brd)}
.brand{font-weight:900;font-size:19px;padding:5px 12px;border-radius:10px;border:1.5px solid var(--c1);color:#fff}
.box{background:var(--card);margin:12px;padding:15px;border-radius:15px;border:1.5px solid var(--c1)}
label{display:block;font-weight:bold;font-size:13px;margin:10px 0 5px}input,select{width:100%;padding:12px;border-radius:10px;border:1px solid var(--brd);background:var(--inp);color:#fff;font-size:14px}
.btn{width:100%;background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;border:none;padding:14px;border-radius:12px;font-weight:900;margin-top:14px;cursor:pointer}
</style></head><body>
<div class="top"><div class="brand">{{ panel.site_name }}</div><a href="/p/{{ panel.slug }}/admin" style="color:var(--c1);font-size:12px;font-weight:bold;text-decoration:none">Admin ⚙</a></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:10px 12px 0;background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}
<form method="POST" class="box">
  <input type="hidden" name="action" value="child_order">
  <h3>🚀 Nouvelle Commande</h3>
  <label>Service</label><select name="service_id">{% for s in services %}<option value="{{ s.id }}">{{ s.name }} (${{ '%.2f'|format(s.sell_rate * (1 + panel.margin/100)) }}/1000)</option>{% endfor %}</select>
  <label>Coller le lien</label><input type="url" name="link" required placeholder="https://...">
  <label>Quantité</label><input type="number" name="quantity" value="1000" min="10" required>
  <button type="submit" class="btn">Commander maintenant</button>
</form>
<form method="POST" class="box">
  <input type="hidden" name="action" value="child_dep">
  <h3>💳 Signaler un Paiement Mobile Money</h3>
  <label>Votre Nom / Pseudo</label><input type="text" name="client_name" required>
  <label>Opérateur</label><input type="text" name="method" placeholder="M-Pesa, Airtel, Orange, Wave..." required>
  <label>Numéro d'envoi</label><input type="text" name="phone" required>
  <label>ID Transaction SMS</label><input type="text" name="tx_id" required>
  <label>Montant en USD ($)</label><input type="number" step="0.01" name="amount_usd" required>
  <button type="submit" class="btn">Envoyer la preuve</button>
</form>
</body></html>"""

CHILD_ADMIN_LOGIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Admin • {{ panel.site_name }}</title>
<style>body{background:#0a0d12;color:#fff;font-family:system-ui,sans-serif;padding:16px}.box{background:#151a23;border:1px solid #2d3340;border-radius:14px;padding:18px;max-width:380px;margin:20px auto}input{width:100%;padding:11px;margin:6px 0 12px;border-radius:8px;border:1px solid #333;background:#0a0d12;color:#fff}button{width:100%;padding:12px;border:none;border-radius:8px;background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff;font-weight:bold;cursor:pointer}</style></head>
<body><form method="POST" class="box"><input type="hidden" name="action" value="login"><h3>🔐 Admin {{ panel.site_name }}</h3>{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#f59e0b;font-size:13px">{{ m }}</p>{% endfor %}{% endwith %}<label>Mot de passe Admin</label><input type="password" name="password" required><button type="submit">Connexion</button></form>
<form method="POST" class="box"><input type="hidden" name="action" value="reset_pass"><h4>🔑 Mot de passe oublié ?</h4><label>Code PIN (4 chiffres)</label><input type="text" name="pin_code" maxlength="4" required><label>Nouveau mot de passe</label><input type="password" name="new_password" required><button type="submit">Réinitialiser</button></form></body></html>"""
CHILD_ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Admin • {{ panel.site_name }}</title>
<style>
:root{--bg:{{ th[1] }};--card:rgba(255,255,255,.05);--txt:#fff;--brd:rgba(255,255,255,.12);--c1:{{ th[2] }};--c2:{{ th[3] }}}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}body{background:var(--bg);color:var(--txt);padding:12px 12px 40px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}.kpi{background:var(--card);border:1px solid var(--brd);padding:12px;border-radius:12px}
.card{background:var(--card);border:1px solid var(--brd);padding:14px;border-radius:14px;margin-bottom:12px}
input,select{width:100%;padding:10px;margin:5px 0 10px;border-radius:8px;border:1px solid var(--brd);background:rgba(0,0,0,.4);color:#fff}
.btn{width:100%;padding:11px;border:none;border-radius:8px;background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;font-weight:bold;cursor:pointer}
.row{padding:8px 0;border-bottom:1px solid var(--brd);font-size:13px}
</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px"><h3>⚙ Admin {{ panel.site_name }}</h3><a href="/p/{{ panel.slug }}" style="color:var(--c1);font-size:13px">Voir mon site →</a></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="background:#22c55e;color:#fff;padding:10px;border-radius:10px;margin-bottom:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}
<div class="grid">
  <div class="kpi"><small>Ventes Totales</small><br><b>${{ '%.2f'|format(sales) }}</b></div>
  <div class="kpi"><small>Bénéfice Net</small><br><b style="color:#22c55e">${{ '%.2f'|format(profit) }} ({{ '{:,.0f}'.format(profit * rate_val).replace(',', ' ') }} {{ cur_sym }})</b></div>
  <div class="kpi"><small>Retrait Dispo</small><br><b>${{ '%.2f'|format(avail) }}</b></div>
  <div class="kpi"><small>Abonnement (5$/mois)</small><br><b>Expire : {{ panel.expires_at }}</b></div>
</div>
<form method="POST" class="card">
  <input type="hidden" name="action" value="withdraw">
  <h4>💸 Retirer mes Gains Mobile Money Afrique</h4>
  <p style="font-size:12px;color:#94a3b8;margin:4px 0">Conversion auto : <b>1 $ = {{ rate_val }} {{ cur_sym }}</b></p>
  <input type="number" step="0.01" name="amount" max="{{ avail }}" required placeholder="Montant en USD ($)">
  <select name="operator"><option>M-Pesa (RDC)</option><option>Airtel Money</option><option>Orange Money</option><option>Illicocash</option><option>Wave</option><option>MTN Mobile Money</option><option>Moov Money</option></select>
  <input type="text" name="phone" required placeholder="Votre numéro africain (+243, +225, +237...)">
  <button type="submit" class="btn">Demander le retrait</button>
</form>
<form method="POST" class="card">
  <input type="hidden" name="action" value="update_style">
  <h4>🎨 Changer mon Thème (10 Styles Animés) & Marge</h4>
  <select name="theme">{% for tk, tv in themes.items() %}<option value="{{ tk }}" {{ 'selected' if panel.theme==tk else '' }}>{{ tv[0] }}</option>{% endfor %}</select>
  <select name="currency"><option value="CDF" {{ 'selected' if panel.currency=='CDF' else '' }}>Franc Congolais (FC)</option><option value="XOF" {{ 'selected' if panel.currency=='XOF' else '' }}>Franc CFA (FCFA)</option><option value="GHS" {{ 'selected' if panel.currency=='GHS' else '' }}>Cedi (GHS)</option><option value="KES" {{ 'selected' if panel.currency=='KES' else '' }}>Shilling (KES)</option><option value="NGN" {{ 'selected' if panel.currency=='NGN' else '' }}>Naira (NGN)</option></select>
  <input type="number" name="margin" value="{{ panel.margin }}" placeholder="Marge (%)">
  <button type="submit" class="btn">Enregistrer le style</button>
</form>
<form method="POST" class="card"><input type="hidden" name="action" value="renew_site"><button type="submit" class="btn">🔄 Renouveler l'abonnement 1 Mois (5 $)</button></form>
<div class="card"><h4>💳 Paiements clients reçus</h4>{% for d in deps %}<div class="row"><b>{{ d.username }}</b> • {{ d.method }} • ${{ d.amount_usd }} ({{ d.tx_id }}) • <b>{{ d.status }}</b>{% if d.status=='En attente' %}<form method="POST" style="margin-top:4px"><input type="hidden" name="action" value="approve_cdep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button class="btn">Valider</button></form>{% endif %}</div>{% endfor %}</div>
</body></html>"""
ADMIN_LOGIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Luka-Boost • Admin</title>
<style>body{background:#0a0d12;color:#fff;font-family:system-ui,sans-serif;padding:16px}.box{background:#151a23;border:1px solid #2d3340;border-radius:16px;padding:20px;max-width:380px;margin:18px auto}input{width:100%;padding:12px;margin:6px 0 12px;border-radius:10px;border:1px solid #333;background:#0a0d12;color:#fff}button{width:100%;padding:13px;border:none;border-radius:10px;background:linear-gradient(90deg,#f59e0b,#10b981);color:#fff;font-weight:900;cursor:pointer}</style></head>
<body><form method="POST" class="box"><input type="hidden" name="action" value="admin_login"><h3>Luka-Boost <span style="background:#ef4444;font-size:10px;padding:2px 6px;border-radius:6px">ADMIN</span></h3>{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#f59e0b;font-size:13px;margin:8px 0">{{ m }}</p>{% endfor %}{% endwith %}<label>Identifiant Admin</label><input type="text" name="username" required><label>Mot de passe</label><input type="password" name="password" required><button type="submit">Accéder à l'Administration</button></form>
<form method="POST" class="box"><input type="hidden" name="action" value="admin_reset"><h4>🔑 Mot de passe Admin oublié ?</h4><label>Code PIN Maître</label><input type="text" name="admin_pin" maxlength="4" required><label>Nouveau mot de passe</label><input type="password" name="new_pass" required><button type="submit">Réinitialiser le mot de passe</button></form></body></html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Luka-Boost • Super Admin</title>
<style>
:root{--bg:{{ th[1] }};--card:rgba(255,255,255,.05);--txt:#fff;--brd:rgba(255,255,255,.12);--c1:{{ th[2] }};--c2:{{ th[3] }}}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}body{background:var(--bg);color:var(--txt);padding-bottom:40px}
.top{background:rgba(10,13,18,.92);padding:14px 16px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--brd)}
.brand{font-weight:900;font-size:19px;padding:5px 12px;border-radius:10px;border:1.5px solid var(--c1)}.brand span{color:var(--c1)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:12px}.kpi{background:var(--card);border:1px solid var(--brd);border-radius:14px;padding:12px}
.card{background:var(--card);border:1px solid var(--brd);border-radius:14px;padding:14px;margin:0 12px 12px}
input,select{width:100%;padding:10px;margin:5px 0 10px;border-radius:8px;border:1px solid var(--brd);background:rgba(0,0,0,.4);color:#fff;font-size:13px}
.btn{width:100%;padding:11px;border:none;border-radius:8px;background:linear-gradient(90deg,var(--c1),var(--c2));color:#fff;font-weight:bold;cursor:pointer}
.btn-g{background:#22c55e}.btn-r{background:#ef4444}.row{padding:9px 0;border-bottom:1px solid var(--brd);font-size:13px}
</style></head><body>
<div class="top"><div class="brand">Luka-<span>Boost</span> <small style="background:#ef4444;font-size:10px;padding:2px 6px;border-radius:6px">ADMIN</small></div><a href="/admin/logout" style="background:#ef4444;color:#fff;text-decoration:none;padding:6px 12px;border-radius:8px;font-size:12px;font-weight:bold">Déconnexion</a></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="margin:10px 12px 0;background:#22c55e;color:#fff;padding:10px;border-radius:10px;font-size:13px;font-weight:bold">{{ m }}</div>{% endfor %}{% endwith %}
<div class="grid">
  <div class="kpi"><small>💰 Montant Marché</small><br><b>$ {{ '%.2f'|format(sales) }}</b></div>
  <div class="kpi"><small>🔌 Coût API</small><br><b>$ {{ '%.2f'|format(api_cost) }}</b></div>
  <div class="kpi" style="border-color:#22c55e"><small>📈 Revenu Net</small><br><b style="color:#22c55e">$ {{ '%.2f'|format(net_profit) }}</b></div>
  <div class="kpi"><small>🏦 Retrait Dispo ({{ users_cnt }} clients)</small><br><b>$ {{ '%.2f'|format(avail) }}</b></div>
</div>
<div class="card">
  <h3>💸 Retirer mes Revenus</h3>
  <form method="POST"><input type="hidden" name="action" value="withdraw"><input type="number" step="0.01" name="amount" max="{{ avail }}" required placeholder="Montant en USD ($)"><input type="text" name="phone" required placeholder="Numéro de retrait (+243...)"><button type="submit" class="btn">Demander le retrait</button></form>
</div>

<div class="card">
  <h3>🎨 20 Thèmes Animés, Sécurité Admin & Devises</h3>
  <form method="POST">
    <input type="hidden" name="action" value="save_config">
    <label>Thème Animé du Site (20 Styles)</label>
    <select name="site_theme">{% for tk, tv in themes.items() %}<option value="{{ tk }}" {{ 'selected' if cfg.site_theme==tk else '' }}>{{ tv[0] }}</option>{% endfor %}</select>
    <input type="text" name="admin_user" value="{{ cfg.admin_user }}" placeholder="Identifiant Admin">
    <input type="text" name="admin_pass" value="{{ cfg.admin_pass }}" placeholder="Nouveau mot de passe Admin">
    <input type="text" name="admin_pin" value="{{ cfg.admin_pin }}" maxlength="4" placeholder="Code PIN Maître (4 chiffres)">
    <input type="text" name="usd_cdf" value="{{ cfg.usd_cdf }}" placeholder="1 $ en FC (ex: 2850)">
    <input type="text" name="usd_xof" value="{{ cfg.usd_xof }}" placeholder="1 $ en FCFA (ex: 615)">
    <input type="text" name="whatsapp" value="{{ cfg.whatsapp }}" placeholder="WhatsApp Support (243...)">
    <input type="text" name="momo_info" value="{{ cfg.momo_info }}" placeholder="Infos Mobile Money">
    <input type="text" name="announcement" value="{{ cfg.announcement }}" placeholder="Message d'annonce">
    <button type="submit" class="btn btn-g">Enregistrer tout</button>
  </form>
</div>

<div class="card">
  <h3>🔌 Multi-Fournisseurs API & ⚡ Paiements Auto Libres</h3>
  <form method="POST" style="margin-bottom:12px">
    <input type="hidden" name="action" value="add_provider">
    <input type="text" name="nom" required placeholder="Nom du fournisseur SMM">
    <input type="url" name="url" required placeholder="URL API (https://.../api/v2)">
    <input type="text" name="key" required placeholder="Clé API Fournisseur">
    <input type="number" name="marge" value="25" required placeholder="Marge (%)">
    <button type="submit" class="btn">Ajouter Fournisseur & Importer</button>
  </form>
  {% for k, v in provs.items() %}<div class="row">✅ Fournisseur : <b>{{ k }}</b> (Marge {{ v.marge }}%)</div>{% endfor %}
  <hr style="margin:10px 0;border-color:var(--brd)">
  <form method="POST">
    <input type="hidden" name="action" value="add_gateway">
    <input type="text" name="gname" required placeholder="Passerelle Paiement (PawaPay, Flutterwave, MoneyFusion...)">
    <input type="url" name="gurl" required placeholder="URL API Paiement">
    <input type="text" name="gkey" required placeholder="Clé API / Token Secret">
    <input type="text" name="gsite" placeholder="Site ID / Merchant ID">
    <button type="submit" class="btn btn-g">Activer Passerelle Auto</button>
  </form>
  {% for k, v in gws.items() %}<div class="row">⚡ Passerelle Auto : <b>{{ k }}</b> (Actif)</div>{% endfor %}
</div>

<div class="card">
  <h3>🌐 Sites Créés (5$/mois) & Domaines (15$/an)</h3>
  {% for p in panels %}<div class="row">🚀 <b>{{ p.site_name }}</b> (/p/{{ p.slug }}) par {{ p.username }} • Expire: {{ p.expires_at }}</div>{% endfor %}
  {% for d in domains %}<div class="row">🌐 Domaine <b>{{ d.domain_name }}</b> par {{ d.username }} • +5$ bénéfice • Expire: {{ d.expires_at }}</div>{% endfor %}
</div>

<div class="card">
  <h3>💳 Dépôts Mobile Money en attente</h3>
  {% for d in deps %}{% if d.status == 'En attente' %}
  <div class="row">
    <b>{{ d.username }}</b> • {{ d.method }} • <b>${{ d.amount_usd }}</b>{% if d.method.startswith('AUTO:') %} <small style="color:#f59e0b">⚠️ paiement non confirmé : vérifiez chez la passerelle</small>{% endif %}<br><small>Tel: {{ d.phone }} | TxID: {{ d.tx_id }}</small>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px">
      <form method="POST"><input type="hidden" name="action" value="approve_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button class="btn btn-g">✓ Valider</button></form>
      <form method="POST"><input type="hidden" name="action" value="reject_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button class="btn btn-r">✕ Refuser</button></form>
    </div>
  </div>
  {% endif %}{% endfor %}
</div>

<div class="card">
  <h3>🎁 Codes Promo, Soldes, Tickets & Commandes</h3>
  <form method="POST" style="margin-bottom:10px"><input type="hidden" name="action" value="add_coupon"><input type="text" name="code" required placeholder="Code Promo"><input type="number" step="0.01" name="amount" required placeholder="Montant ($)"><button class="btn">Créer Code</button></form>
  <form method="POST" style="margin-bottom:10px"><input type="hidden" name="action" value="user_bal"><input type="text" name="username" required placeholder="Client"><input type="number" step="0.01" name="amount" required placeholder="Montant (+ ou -)"><button class="btn btn-g">Ajuster Solde</button></form>
  {% for t in tickets %}{% if t.status == 'Ouvert' %}<div class="row"><b>{{ t.username }}</b> : {{ t.subject }}<br><small>{{ t.message }}</small><form method="POST" style="margin-top:5px"><input type="hidden" name="action" value="reply_ticket"><input type="hidden" name="ticket_id" value="{{ t.id }}"><input type="text" name="reply" required placeholder="Réponse..."><button class="btn">Répondre</button></form></div>{% endif %}{% endfor %}
  {% for o in orders[:10] %}<div class="row"><b>#{{ o.api_order_id }}</b> • {{ o.service_name }} ({{ o.quantity }}) — <b>{{ o.status }}</b><form method="POST" style="display:flex;gap:6px;margin-top:5px"><input type="hidden" name="action" value="order_status"><input type="hidden" name="order_id" value="{{ o.id }}"><select name="status"><option>Terminé</option><option>En cours</option><option>Remboursé</option></select><button class="btn" style="width:auto;padding:0 12px">OK</button></form></div>{% endfor %}
</div>

<div class="card">
  <h3>🔄 Statuts API</h3>
  <p style="font-size:12px;color:#94a3b8;margin:6px 0">Vérifie les commandes En cours chez vos fournisseurs. Les commandes annulées sont remboursées.</p>
  <form method="POST"><input type="hidden" name="action" value="sync_status"><button class="btn">Actualiser les statuts</button></form>
</div>

<div class="card">
  <h3>🧩 Services ({{ services|length }})</h3>
  <details style="margin:8px 0"><summary style="cursor:pointer;font-weight:bold">➕ Ajouter un service manuel</summary>
    <form method="POST" style="margin-top:8px"><input type="hidden" name="action" value="add_service">
      <label>Réseau</label><select name="network">{% for n in networks %}<option value="{{ n }}">{{ 'Autre' if n=='Tout' else n }}</option>{% endfor %}</select>
      <label>Catégorie</label><input type="text" name="category" required>
      <label>Nom du service</label><input type="text" name="name" required>
      <label>Prix de vente ($ / 1000)</label><input type="number" step="any" min="0" name="sell_rate" required>
      <label>Votre coût ($ / 1000)</label><input type="number" step="any" min="0" name="cost_rate" value="0">
      <label>Min</label><input type="number" min="1" name="min_qty" value="10" required>
      <label>Max</label><input type="number" min="1" name="max_qty" value="10000" required>
      <label>Délai moyen</label><input type="text" name="avg_time" value="5 - 15 minutes">
      <button class="btn btn-g">Ajouter</button>
    </form>
  </details>
  <input type="text" placeholder="🔍 Chercher un service..." oninput="flt(this,'.srv-item')">
  {% for s in services %}<details class="row srv-item"><summary style="cursor:pointer">#{{ s.id }} <b>{{ s.name }}</b> • ${{ s.sell_rate }} • {{ s.provider }}</summary>
    <form method="POST" style="margin-top:8px"><input type="hidden" name="action" value="edit_service"><input type="hidden" name="service_id" value="{{ s.id }}">
      <label>Nom</label><input type="text" name="name" value="{{ s.name }}" required>
      <label>Prix de vente ($ / 1000)</label><input type="number" step="any" min="0" name="sell_rate" value="{{ s.sell_rate }}" required>
      <label>Min</label><input type="number" min="1" name="min_qty" value="{{ s.min_qty }}" required>
      <label>Max</label><input type="number" min="1" name="max_qty" value="{{ s.max_qty }}" required>
      <button class="btn btn-g">Enregistrer</button>
    </form>
    <form method="POST" style="margin-top:6px" onsubmit="return confirm('Supprimer ce service ?')"><input type="hidden" name="action" value="delete_service"><input type="hidden" name="service_id" value="{{ s.id }}"><button class="btn btn-r">Supprimer</button></form>
  </details>{% endfor %}
</div>

<div class="card">
  <h3>👥 Clients ({{ clients|length }})</h3>
  <input type="text" placeholder="🔍 Chercher un client..." oninput="flt(this,'.cli-item')">
  {% for c in clients %}<div class="row cli-item"><b>{{ c.username }}</b> • <b style="color:#22c55e">${{ '%.2f'|format(c.balance) }}</b><br><small>{{ c.email }} | {{ c.whatsapp }} | Inscrit le {{ c.created_at }}</small>
    <form method="POST" style="display:flex;gap:6px;margin-top:5px"><input type="hidden" name="action" value="client_bal"><input type="hidden" name="user_id" value="{{ c.id }}"><input type="number" step="0.01" min="0.01" name="amount" required placeholder="Montant $" style="margin:0"><button class="btn btn-g" name="op" value="credit" style="width:auto;padding:0 12px">Créditer</button><button class="btn btn-r" name="op" value="debit" style="width:auto;padding:0 12px">Débiter</button></form>
  </div>{% else %}<div class="row">Aucun client inscrit.</div>{% endfor %}
</div>

<div class="card">
  <h3>🎟️ Codes promo actifs</h3>
  {% for c in coupons %}<div class="row" style="display:flex;justify-content:space-between;align-items:center;gap:8px"><span><b>{{ c.code }}</b> • ${{ c.amount }} • {{ c.used }}/{{ c.max_uses }} utilisés</span>
    <form method="POST" onsubmit="return confirm('Supprimer ce code ?')"><input type="hidden" name="action" value="delete_coupon"><input type="hidden" name="code" value="{{ c.code }}"><button class="btn btn-r" style="width:auto;padding:6px 12px">Supprimer</button></form></div>
  {% else %}<div class="row">Aucun code actif.</div>{% endfor %}
</div>
<script>function flt(i,sel){const q=i.value.toLowerCase();document.querySelectorAll(sel).forEach(e=>e.style.display=e.textContent.toLowerCase().includes(q)?'':'none')}</script>
</body></html>"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
  