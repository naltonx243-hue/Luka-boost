import os, sqlite3, uuid, base64, requests
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, jsonify, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_pro_expert_2027")
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024
DB_PATH = "lukaboost.db"

THEMES = {
    "gold_dark": {"name": "01. Or Royal & Noir", "bg": "#09090b", "card": "#141418", "text": "#f4f4f5", "muted": "#a1a1aa", "border": "#27272a", "accent": "#facc15", "btn_txt": "#000000"},
    "cyber_blue": {"name": "02. Cyber Bleu", "bg": "#060b19", "card": "#0f172a", "text": "#f8fafc", "muted": "#94a3b8", "border": "#1e293b", "accent": "#38bdf8", "btn_txt": "#000000"},
    "emerald_pro": {"name": "03. Émeraude Finance", "bg": "#04120c", "card": "#0b2218", "text": "#ecfdf5", "muted": "#6ee7b7", "border": "#143d2b", "accent": "#10b981", "btn_txt": "#000000"},
    "clean_light": {"name": "04. Blanc Pur & Bleu", "bg": "#f1f5f9", "card": "#ffffff", "text": "#0f172a", "muted": "#475569", "border": "#cbd5e1", "accent": "#2563eb", "btn_txt": "#ffffff"},
    "crimson_night": {"name": "05. Rubis & Carbone", "bg": "#0d0608", "card": "#1a0d11", "text": "#fff1f2", "muted": "#fda4af", "border": "#3b1520", "accent": "#f43f5e", "btn_txt": "#ffffff"},
    "purple_vip": {"name": "06. Violet VIP", "bg": "#0b0614", "card": "#160d26", "text": "#faf5ff", "muted": "#c084fc", "border": "#2e1a4d", "accent": "#a855f7", "btn_txt": "#ffffff"},
    "sunset_orange": {"name": "07. Orange Soleil", "bg": "#0f0905", "card": "#1c120b", "text": "#fff7ed", "muted": "#fdba74", "border": "#3d2514", "accent": "#f97316", "btn_txt": "#000000"},
    "mint_light": {"name": "08. Menthe Clair", "bg": "#ecfdf5", "card": "#ffffff", "text": "#064e3b", "muted": "#047857", "border": "#a7f3d0", "accent": "#059669", "btn_txt": "#ffffff"},
    "neon_lime": {"name": "09. Néon Lime", "bg": "#050805", "card": "#0e140e", "text": "#f7fee7", "muted": "#a3e635", "border": "#1f2e1f", "accent": "#84cc16", "btn_txt": "#000000"},
    "ocean_deep": {"name": "10. Océan Profond", "bg": "#041014", "card": "#0a1f26", "text": "#ecfeff", "muted": "#67e8f9", "border": "#153b47", "accent": "#06b6d4", "btn_txt": "#000000"},
    "rose_gold": {"name": "11. Or Rose Clair", "bg": "#fff1f2", "card": "#ffffff", "text": "#4c0519", "muted": "#9f1239", "border": "#fecdd3", "accent": "#e11d48", "btn_txt": "#ffffff"},
    "slate_minimal": {"name": "12. Ardoise Sobre", "bg": "#111315", "card": "#1a1d21", "text": "#e2e8f0", "muted": "#94a3b8", "border": "#2d3239", "accent": "#e2e8f0", "btn_txt": "#000000"},
    "amber_light": {"name": "13. Crème & Or Clair", "bg": "#fffbeb", "card": "#ffffff", "text": "#451a03", "muted": "#92400e", "border": "#fde68a", "accent": "#d97706", "btn_txt": "#ffffff"},
    "indigo_night": {"name": "14. Indigo Nuit", "bg": "#08081a", "card": "#11112b", "text": "#eef2ff", "muted": "#a5b4fc", "border": "#232352", "accent": "#6366f1", "btn_txt": "#ffffff"},
    "teal_dark": {"name": "15. Turquoise Nuit", "bg": "#041211", "card": "#0b2422", "text": "#f0fdfa", "muted": "#5eead4", "border": "#13423e", "accent": "#14b8a6", "btn_txt": "#000000"},
    "lavender_light": {"name": "16. Lavande Clair", "bg": "#f5f3ff", "card": "#ffffff", "text": "#2e1065", "muted": "#6d28d9", "border": "#ddd6fe", "accent": "#7c3aed", "btn_txt": "#ffffff"},
    "bronze_metal": {"name": "17. Bronze Cuivre", "bg": "#120c08", "card": "#21160f", "text": "#fef3c7", "muted": "#fcd34d", "border": "#422c1e", "accent": "#d97706", "btn_txt": "#ffffff"},
    "pink_cyber": {"name": "18. Rose TikTok", "bg": "#12050d", "card": "#210a18", "text": "#fdf2f8", "muted": "#f472b6", "border": "#421430", "accent": "#ec4899", "btn_txt": "#ffffff"},
    "sky_light": {"name": "19. Ciel Azur Clair", "bg": "#f0f9ff", "card": "#ffffff", "text": "#0c4a6e", "muted": "#0369a1", "border": "#bae6fd", "accent": "#0284c7", "btn_txt": "#ffffff"},
    "forest_dark": {"name": "20. Forêt Équatoriale", "bg": "#071008", "card": "#102112", "text": "#f0fdf4", "muted": "#86efac", "border": "#1e3d22", "accent": "#22c55e", "btn_txt": "#000000"},
    "platinum_light": {"name": "21. Platine Clair", "bg": "#fafafa", "card": "#ffffff", "text": "#171717", "muted": "#525252", "border": "#d4d4d4", "accent": "#171717", "btn_txt": "#ffffff"},
    "magenta_royal": {"name": "22. Magenta Royal", "bg": "#120412", "card": "#210821", "text": "#fdf4ff", "muted": "#e879f9", "border": "#401040", "accent": "#d946ef", "btn_txt": "#ffffff"}
}
AFRICAN_COUNTRIES = [
    {"code": "CD", "name": "RD Congo", "dial": "+243", "curr": "CDF", "rate": 2850, "ops": ["M-Pesa", "Airtel Money", "Orange Money", "Illicocash"]},
    {"code": "CI", "name": "Côte d'Ivoire", "dial": "+225", "curr": "XOF", "rate": 615, "ops": ["Orange Money", "MTN MoMo", "Moov Money", "Wave"]},
    {"code": "SN", "name": "Sénégal", "dial": "+221", "curr": "XOF", "rate": 615, "ops": ["Orange Money", "Wave", "Free Money"]},
    {"code": "CM", "name": "Cameroun", "dial": "+237", "curr": "XAF", "rate": 615, "ops": ["MTN MoMo", "Orange Money"]},
    {"code": "BJ", "name": "Bénin", "dial": "+229", "curr": "XOF", "rate": 615, "ops": ["MTN MoMo", "Moov Money"]},
    {"code": "TG", "name": "Togo", "dial": "+228", "curr": "XOF", "rate": 615, "ops": ["TMoney", "Flooz"]},
    {"code": "BF", "name": "Burkina Faso", "dial": "+226", "curr": "XOF", "rate": 615, "ops": ["Orange Money", "Moov Money"]},
    {"code": "ML", "name": "Mali", "dial": "+223", "curr": "XOF", "rate": 615, "ops": ["Orange Money", "Moov Money"]},
    {"code": "GA", "name": "Gabon", "dial": "+241", "curr": "XAF", "rate": 615, "ops": ["Airtel Money", "Moov Money"]},
    {"code": "CG", "name": "Congo-Brazza", "dial": "+242", "curr": "XAF", "rate": 615, "ops": ["MTN MoMo", "Airtel Money"]},
    {"code": "GN", "name": "Guinée", "dial": "+224", "curr": "GNF", "rate": 8600, "ops": ["Orange Money", "MTN MoMo"]},
    {"code": "KE", "name": "Kenya", "dial": "+254", "curr": "KES", "rate": 130, "ops": ["M-Pesa", "Airtel Money"]},
    {"code": "RW", "name": "Rwanda", "dial": "+250", "curr": "RWF", "rate": 1380, "ops": ["MTN MoMo", "Airtel Money"]},
    {"code": "BI", "name": "Burundi", "dial": "+257", "curr": "BIF", "rate": 2900, "ops": ["Lumicash", "Ecocash"]},
    {"code": "MG", "name": "Madagascar", "dial": "+261", "curr": "MGA", "rate": 4650, "ops": ["MVola", "Orange Money", "Airtel Money"]}
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0, country TEXT DEFAULT "CD", ref_code TEXT, referred_by TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS catalogs (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id TEXT, catalog TEXT, name TEXT, description TEXT DEFAULT "", cost_rate REAL, sell_rate REAL, min_qty INTEGER DEFAULT 10, max_qty INTEGER DEFAULT 100000, drip_feed INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER, service_name TEXT, link TEXT, quantity INTEGER, is_drip INTEGER DEFAULT 0, drip_runs INTEGER DEFAULT 1, drip_interval INTEGER DEFAULT 60, charge REAL, provider_cost REAL DEFAULT 0.0, api_order_id TEXT, status TEXT DEFAULT "En cours", created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS deposits (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_id TEXT UNIQUE, user_id INTEGER, amount_usd REAL, amount_local REAL, currency TEXT, operator TEXT, phone TEXT, method TEXT, status TEXT DEFAULT "En attente", created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS withdrawals (id INTEGER PRIMARY KEY AUTOINCREMENT, amount_usd REAL, destination TEXT, note TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS coupons (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, bonus_usd REAL, max_uses INTEGER DEFAULT 50, used_count INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)')
    defaults = {
        "site_name": "LUKA-BOOST", "logo_data": "", "theme": "gold_dark",
        "announcement": "Bienvenue sur Luka-Boost ! Paiement Mobile Money rapide 24h/24.",
        "admin_user": "Kenalton", "admin_pass": "Km671234",
        "whatsapp": "243864636855", "support_email": "Lukaboost01@gmail.com",
        "usd_cdf": "2850", "profit_margin": "45",
        "api_url": "", "api_key": "", "cinetpay_apikey": "", "cinetpay_site_id": "",
        "manual_numbers": "M-Pesa: +243 81 000 0000 | Airtel: +243 99 000 0000 | Orange: +243 89 000 0000"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (k, v) VALUES (?, ?)", (k, v))

    if c.execute("SELECT COUNT(*) FROM catalogs").fetchone()[0] == 0:
        for cat in ["TikTok", "Instagram", "Facebook", "YouTube", "Telegram", "WhatsApp", "X (Twitter)"]:
            c.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat,))

    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        demos = [
            ("101", "TikTok", "TikTok Vues Rapides", "Démarrage en 0-5 min. Idéal pour rendre vos vidéos virales.", 0.05, 0.25, 100, 1000000, 1),
            ("102", "TikTok", "TikTok Abonnés Haute Qualité", "Profils avec photo. Garantie 30 jours sans perte.", 1.20, 2.50, 50, 50000, 1),
            ("201", "Instagram", "Instagram Followers Garantis", "Livraison progressive possible avec Drip-Feed.", 0.90, 1.95, 50, 100000, 1),
            ("301", "Facebook", "Facebook Abonnés & Likes Page", "Augmente la crédibilité de votre page professionnelle.", 1.10, 2.30, 50, 50000, 0),
            ("401", "YouTube", "YouTube Vues Réelles", "Vues stables compatibles avec la monétisation.", 1.50, 3.10, 100, 100000, 1)
        ]
        c.executemany("INSERT INTO services (api_service_id, catalog, name, description, cost_rate, sell_rate, min_qty, max_qty, drip_feed) VALUES (?,?,?,?,?,?,?,?,?)", demos)
    conn.commit()
    conn.close()

init_db()

def get_cfg():
    conn = get_db()
    rows = conn.execute("SELECT k, v FROM settings").fetchall()
    conn.close()
    return {r["k"]: r["v"] for r in rows}

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user_id" not in session: return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrap

def admin_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if not session.get("is_admin"): return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrap
@app.route("/", methods=["GET", "POST"])
def index():
    if "user_id" not in session: return redirect(url_for("login"))
    conn = get_db(); cfg = get_cfg()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if not user: session.clear(); return redirect(url_for("login"))

    if request.method == "POST":
        sid = request.form.get("service_id"); link = request.form.get("link", "").strip()
        qty = int(request.form.get("quantity", 0))
        use_drip = 1 if request.form.get("use_drip") == "1" else 0
        runs = max(1, int(request.form.get("drip_runs", 1))) if use_drip else 1
        interval = max(5, int(request.form.get("drip_interval", 60))) if use_drip else 0
        srv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
        total_qty = qty * runs
        if srv and link and srv["min_qty"] <= qty <= srv["max_qty"]:
            charge = round((total_qty / 1000.0) * srv["sell_rate"], 4)
            pcost = round((total_qty / 1000.0) * srv["cost_rate"], 4)
            if user["balance"] >= charge:
                api_oid = "MANUEL"
                if cfg.get("api_url") and cfg.get("api_key"):
                    try:
                        payload = {"key": cfg["api_key"], "action": "add", "service": srv["api_service_id"], "link": link, "quantity": qty}
                        if use_drip and srv["drip_feed"] == 1: payload["runs"] = runs; payload["interval"] = interval
                        api_oid = str(requests.post(cfg["api_url"], data=payload, timeout=10).json().get("order", "API_OK"))
                    except Exception: api_oid = "API_ERR"
                conn.execute("UPDATE users SET balance = balance - ? WHERE id=?", (charge, user["id"]))
                conn.execute("INSERT INTO orders (user_id, service_id, service_name, link, quantity, is_drip, drip_runs, drip_interval, charge, provider_cost, api_order_id, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             (user["id"], srv["id"], srv["name"], link, total_qty, use_drip, runs, interval, charge, pcost, api_oid, "En cours", datetime.now().strftime("%d/%m %H:%M")))
                conn.commit(); flash(f"Commande lancée ! Total: {total_qty} (-${charge:.2f})", "success")
            else: flash("Solde insuffisant.", "error")
        else: flash("Vérifiez le lien et les limites Min/Max.", "error")
        conn.close(); return redirect(url_for("index"))

    catalogs = conn.execute("SELECT * FROM catalogs ORDER BY id").fetchall()
    services = conn.execute("SELECT * FROM services ORDER BY catalog, id").fetchall()
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 20", (user["id"],)).fetchall()
    deposits = conn.execute("SELECT * FROM deposits WHERE user_id=? ORDER BY id DESC LIMIT 15", (user["id"],)).fetchall()
    refs = conn.execute("SELECT COUNT(*) as c FROM users WHERE referred_by=?", (user["ref_code"],)).fetchone()["c"]
    conn.close()
    theme = THEMES.get(cfg.get("theme", "gold_dark"), THEMES["gold_dark"])
    return render_template_string(MAIN_HTML, user=user, cfg=cfg, theme=theme, catalogs=catalogs, services=services, orders=orders, deposits=deposits, countries=AFRICAN_COUNTRIES, refs=refs)

@app.route("/redeem", methods=["POST"])
@login_required
def redeem():
    code = request.form.get("coupon_code", "").strip().upper(); conn = get_db()
    cp = conn.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
    if cp and cp["used_count"] < cp["max_uses"]:
        conn.execute("UPDATE coupons SET used_count = used_count + 1 WHERE id=?", (cp["id"],))
        conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (cp["bonus_usd"], session["user_id"]))
        conn.commit(); flash(f"Code promo activé ! +${cp['bonus_usd']:.2f}", "success")
    else: flash("Code promo invalide.", "error")
    conn.close(); return redirect(url_for("index"))
@app.route("/deposit", methods=["POST"])
@login_required
def deposit():
    conn = get_db(); cfg = get_cfg()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    amount_usd = float(request.form.get("amount_usd", 0))
    country_code = request.form.get("country", "CD")
    operator = request.form.get("operator", "M-Pesa")
    phone = request.form.get("phone", "").strip()
    if amount_usd < 1: flash("Minimum 1.00 USD.", "error"); return redirect(url_for("index"))

    c_obj = next((c for c in AFRICAN_COUNTRIES if c["code"] == country_code), AFRICAN_COUNTRIES[0])
    rate = float(cfg.get("usd_cdf", 2850)) if country_code == "CD" else c_obj["rate"]
    amount_local = round(amount_usd * rate)
    if c_obj["curr"] != "CDF": amount_local = int(round(amount_local / 5.0) * 5)
    tx_id = "LB-" + uuid.uuid4().hex[:10].upper()
    base_url = request.url_root.rstrip("/").replace("http://", "https://")

    if cfg.get("cinetpay_apikey") and cfg.get("cinetpay_site_id"):
        payload = {"apikey": cfg["cinetpay_apikey"].strip(), "site_id": cfg["cinetpay_site_id"].strip(), "transaction_id": tx_id, "amount": int(amount_local), "currency": c_obj["curr"], "description": f"Recharge {user['username']}", "notify_url": f"{base_url}/webhook/cinetpay", "return_url": f"{base_url}/", "channels": "MOBILE_MONEY", "customer_name": user["username"], "customer_surname": "VIP", "customer_email": user["email"] or "client@lukaboost.com", "customer_phone_number": phone, "customer_country": country_code, "customer_city": "Kinshasa"}
        try:
            res = requests.post("https://cinetpay.com", json=payload, timeout=15).json()
            if res.get("code") == "201" and res.get("data", {}).get("payment_url"):
                conn.execute("INSERT INTO deposits (tx_id, user_id, amount_usd, amount_local, currency, operator, phone, method, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)", (tx_id, user["id"], amount_usd, amount_local, c_obj["curr"], operator, phone, "CinetPay Auto", "En attente", datetime.now().strftime("%d/%m %H:%M")))
                conn.commit(); conn.close(); return redirect(res["data"]["payment_url"])
        except Exception: pass

    conn.execute("INSERT INTO deposits (tx_id, user_id, amount_usd, amount_local, currency, operator, phone, method, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)", (tx_id, user["id"], amount_usd, amount_local, c_obj["curr"], operator, phone, "Manuel", "En attente", datetime.now().strftime("%d/%m %H:%M")))
    conn.commit(); conn.close()
    flash(f"Dépôt {tx_id} ({amount_local} {c_obj['curr']}) enregistré !", "success")
    return redirect(url_for("index"))

@app.route("/webhook/cinetpay", methods=["GET", "POST"])
def cinetpay_webhook():
    tx_id = request.values.get("cpm_trans_id") or (request.get_json(silent=True) or {}).get("cpm_trans_id")
    if not tx_id: return jsonify({"status": "ignored"}), 200
    cfg = get_cfg(); conn = get_db()
    dep = conn.execute("SELECT * FROM deposits WHERE tx_id=?", (tx_id,)).fetchone()
    if dep and dep["status"] != "Validé":
        try:
            chk = requests.post("https://cinetpay.com", json={"apikey": cfg.get("cinetpay_apikey", ""), "site_id": cfg.get("cinetpay_site_id", ""), "transaction_id": tx_id}, timeout=12).json()
            if chk.get("code") == "00" and chk.get("data", {}).get("status") == "ACCEPTED":
                conn.execute("UPDATE deposits SET status='Validé' WHERE id=?", (dep["id"],))
                conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
                u = conn.execute("SELECT referred_by FROM users WHERE id=?", (dep["user_id"],)).fetchone()
                if u and u["referred_by"]: conn.execute("UPDATE users SET balance = balance + ? WHERE ref_code=?", (round(dep["amount_usd"]*0.05, 4), u["referred_by"]))
                conn.commit()
        except Exception: pass
    conn.close(); return jsonify({"status": "ok"}), 200

@app.route("/login", methods=["GET", "POST"])
def login():
    cfg = get_cfg(); theme = THEMES.get(cfg.get("theme", "gold_dark"), THEMES["gold_dark"])
    if request.method == "POST":
        action = request.form.get("action"); uname = request.form.get("username", "").strip(); pwd = request.form.get("password", "").strip(); conn = get_db()
        if action == "register":
            try:
                conn.execute("INSERT INTO users (username, email, password, balance, country, ref_code, referred_by, created_at) VALUES (?,?,?,?,?,?,?,?)", (uname, request.form.get("email", ""), pwd, 0.0, request.form.get("country", "CD"), "LUKA" + uuid.uuid4().hex[:5].upper(), request.form.get("ref", ""), datetime.now().strftime("%Y-%m-%d")))
                conn.commit(); session["user_id"] = conn.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()["id"]; conn.close(); return redirect(url_for("index"))
            except sqlite3.IntegrityError: flash("Nom déjà pris.", "error")
        else:
            u = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (uname, pwd)).fetchone()
            if u: session["user_id"] = u["id"]; conn.close(); return redirect(url_for("index"))
            flash("Identifiants incorrects.", "error")
        conn.close()
    return render_template_string(AUTH_HTML, countries=AFRICAN_COUNTRIES, cfg=cfg, theme=theme)

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    cfg = get_cfg()
    if request.method == "POST":
        if request.form.get("username") == cfg["admin_user"] and request.form.get("password") == cfg["admin_pass"]:
            session["is_admin"] = True; return redirect(url_for("admin_panel"))
        flash("Accès refusé.", "error")
    return render_template_string(ADMIN_LOGIN_HTML, cfg=cfg)

@app.route("/admin/panel", methods=["GET", "POST"])
@admin_required
def admin_panel():
    conn = get_db(); cfg = get_cfg()
    if request.method == "POST":
        act = request.form.get("act")
        if act == "save_brand":
            for k in ["site_name", "theme", "announcement", "whatsapp", "support_email"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            if request.form.get("clear_logo") == "1": conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('logo_data', '')")
            elif "logo_file" in request.files and request.files["logo_file"].filename:
                f = request.files["logo_file"]; b64 = base64.b64encode(f.read()).decode("utf-8")
                conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('logo_data', ?)", (f"data:{f.mimetype or 'image/png'};base64,{b64}",))
            conn.commit(); flash("✅ Design & Identité mis à jour !", "success")
        elif act == "save_cinetpay":
            for k in ["cinetpay_apikey", "cinetpay_site_id", "usd_cdf", "manual_numbers"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            conn.commit(); flash("✅ CinetPay sauvegardé !", "success")
        elif act == "save_provider":
            for k in ["api_url", "api_key", "profit_margin"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            conn.commit(); flash("✅ API Fournisseur sauvegardée !", "success")
        elif act == "add_catalog":
            cname = request.form.get("cat_name", "").strip()
            if cname: conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cname,)); conn.commit(); flash("Catalogue ajouté !", "success")
        elif act == "add_service":
            conn.execute("INSERT INTO services (api_service_id, catalog, name, description, cost_rate, sell_rate, min_qty, max_qty, drip_feed) VALUES (?,?,?,?,?,?,?,?,?)",
                         (request.form.get("api_sid", "0"), request.form.get("catalog", "TikTok"), request.form.get("name", ""), request.form.get("description", ""),
                          float(request.form.get("cost_rate", 0)), float(request.form.get("sell_rate", 1)), int(request.form.get("min_qty", 10)), int(request.form.get("max_qty", 100000)), 1 if request.form.get("drip_feed") == "1" else 0))
            conn.commit(); flash("✅ Service ajouté !", "success")
        elif act == "edit_service":
            conn.execute("UPDATE services SET sell_rate=?, description=?, drip_feed=? WHERE id=?", (float(request.form.get("sell_rate", 1)), request.form.get("description", ""), 1 if request.form.get("drip_feed") == "1" else 0, request.form.get("sid")))
            conn.commit(); flash("✅ Service modifié !", "success")
        elif act == "del_service":
            conn.execute("DELETE FROM services WHERE id=?", (request.form.get("sid"),)); conn.commit(); flash("Service supprimé.", "success")
        elif act == "import_api":
            if cfg.get("api_url") and cfg.get("api_key"):
                try:
                    srvs = requests.post(cfg["api_url"], data={"key": cfg["api_key"], "action": "services"}, timeout=15).json()
                    margin = 1 + (float(cfg.get("profit_margin", 45)) / 100.0); cnt = 0
                    for s in srvs[:80]:
                        cost = float(s.get("rate", 1.0)); sell = round(cost * margin, 3); cat = str(s.get("category", "Autres"))[:30]
                        conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat,))
                        conn.execute("INSERT INTO services (api_service_id, catalog, name, description, cost_rate, sell_rate, min_qty, max_qty, drip_feed) VALUES (?,?,?,?,?,?,?,?,?)",
                                     (str(s.get("service")), cat, s.get("name", "Service"), f"Importé ({cat})", cost, sell, int(s.get("min", 10)), int(s.get("max", 100000)), 1 if s.get("dripfeed") else 0))
                        cnt += 1
                    conn.commit(); flash(f"✅ {cnt} services importés !", "success")
                except Exception as e: flash(f"Erreur API : {e}", "error")
        elif act == "approve_dep":
            did = request.form.get("dep_id"); dep = conn.execute("SELECT * FROM deposits WHERE id=?", (did,)).fetchone()
            if dep and dep["status"] != "Validé":
                conn.execute("UPDATE deposits SET status='Validé' WHERE id=?", (did,))
                conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
                conn.commit(); flash("Dépôt validé !", "success")
        elif act == "withdraw":
            w_amt = float(request.form.get("w_amount", 0))
            if w_amt > 0:
                conn.execute("INSERT INTO withdrawals (amount_usd, destination, note, created_at) VALUES (?,?,?,?)", (w_amt, request.form.get("w_dest", ""), "Retrait", datetime.now().strftime("%d/%m/%Y %H:%M")))
                conn.commit(); flash(f"💸 Retrait de ${w_amt:.2f} enregistré !", "success")
        elif act == "add_coupon":
            conn.execute("INSERT OR REPLACE INTO coupons (code, bonus_usd, max_uses) VALUES (?,?,?)", (request.form.get("code", "").strip().upper(), float(request.form.get("bonus", 1)), 50))
            conn.commit(); flash("Code promo créé !", "success")
        elif act == "credit_user":
            conn.execute("UPDATE users SET balance = balance + ? WHERE username=?", (float(request.form.get("add_usd", 0)), request.form.get("target_user", "").strip()))
            conn.commit(); flash("Solde client mis à jour.", "success")
        return redirect(url_for("admin_panel"))

    total_collected = conn.execute("SELECT COALESCE(SUM(amount_usd),0) as s FROM deposits WHERE status='Validé'").fetchone()["s"]
    total_sales = conn.execute("SELECT COALESCE(SUM(charge),0) as s FROM orders").fetchone()["s"]
    total_cost = conn.execute("SELECT COALESCE(SUM(provider_cost),0) as s FROM orders").fetchone()["s"]
    total_withdrawn = conn.execute("SELECT COALESCE(SUM(amount_usd),0) as s FROM withdrawals").fetchone()["s"]
    net_profit = round(total_sales - total_cost, 3); avail_profit = round(net_profit - total_withdrawn, 3)
    catalogs = conn.execute("SELECT * FROM catalogs ORDER BY id").fetchall()
    services = conn.execute("SELECT * FROM services ORDER BY id DESC").fetchall()
    deposits = conn.execute("SELECT d.*, u.username FROM deposits d LEFT JOIN users u ON d.user_id=u.id ORDER BY d.id DESC LIMIT 20").fetchall()
    users_cnt = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    conn.close()
    return render_template_string(ADMIN_HTML, cfg=cfg, themes=THEMES, total_collected=total_collected, total_sales=total_sales, total_cost=total_cost, net_profit=net_profit, avail_profit=avail_profit, total_withdrawn=total_withdrawn, catalogs=catalogs, services=services, deposits=deposits, users_cnt=users_cnt)
MAIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ cfg.site_name }} | SMM Panel Pro</title>
<style>
:root{--bg:{{ theme.bg }};--card:{{ theme.card }};--text:{{ theme.text }};--muted:{{ theme.muted }};--border:{{ theme.border }};--accent:{{ theme.accent }};--btntxt:{{ theme.btn_txt }}}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:var(--bg);color:var(--text);padding-bottom:85px}
.top{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:var(--card);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:50}
.brand{display:flex;align-items:center;gap:10px;font-weight:900;font-size:1.25rem;color:var(--accent)}
.brand img{height:34px;border-radius:8px}
.pill{background:var(--bg);color:var(--accent);padding:6px 12px;border-radius:20px;font-weight:800;font-size:.85rem;border:1px solid var(--border)}
.container{max-width:650px;margin:0 auto;padding:14px}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px;margin-bottom:14px}
.cats{display:flex;gap:8px;overflow-x:auto;padding-bottom:8px;margin-bottom:10px}
.cat-btn{background:var(--card);border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:20px;white-space:nowrap;cursor:pointer;font-size:.8rem;font-weight:700}
.cat-btn.active{background:var(--accent);color:var(--btntxt);border-color:var(--accent)}
label{display:block;font-size:.82rem;color:var(--muted);margin:10px 0 5px;font-weight:600}
select,input{width:100%;padding:12px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text);font-size:.95rem}
.desc-box{margin-top:8px;padding:10px;border-radius:10px;background:var(--bg);border-left:3px solid var(--accent);font-size:.82rem;color:var(--muted)}
.btn-main{width:100%;padding:14px;border:none;border-radius:12px;background:var(--accent);color:var(--btntxt);font-weight:800;font-size:1rem;cursor:pointer;margin-top:14px}
.tab{display:none}.tab.active{display:block}
.nav{position:fixed;bottom:0;left:0;right:0;background:var(--card);border-top:1px solid var(--border);display:grid;grid-template-columns:repeat(6,1fr);padding:6px 2px;z-index:60}
.nav button{background:none;border:none;color:var(--muted);font-size:.66rem;display:flex;flex-direction:column;align-items:center;gap:3px;cursor:pointer;padding:4px}
.nav button.active{color:var(--accent);font-weight:800}
.alert{padding:12px;border-radius:10px;margin-bottom:12px;font-size:.88rem;font-weight:600;background:var(--card);border:1px solid var(--accent);color:var(--accent)}
.wa-float{position:fixed;right:14px;bottom:78px;background:#25D366;color:#fff;padding:10px 14px;border-radius:30px;box-shadow:0 4px 12px rgba(0,0,0,.4);z-index:55;text-decoration:none;font-weight:800;font-size:.82rem}
</style></head><body>
<div class="top">
  <div class="brand">{% if cfg.logo_data %}<img src="{{ cfg.logo_data }}">{% endif %}<span>{{ cfg.site_name }}</span></div>
  <div class="pill">${{ '%.2f'|format(user.balance) }} <small>({{ (user.balance * cfg.usd_cdf|float)|int }} FC)</small></div>
</div>
<div class="container">
  {% if cfg.announcement %}<div style="background:var(--card);border:1px solid var(--border);padding:10px;border-radius:12px;margin-bottom:12px;font-size:.82rem;color:var(--muted)">📢 {{ cfg.announcement }}</div>{% endif %}
  {% with msgs = get_flashed_messages() %}{% for m in msgs %}<div class="alert">{{ m }}</div>{% endfor %}{% endwith %}

  <div id="t-order" class="tab active">
    <div class="cats">
      <button type="button" class="cat-btn active" onclick="filterCat('ALL',this)">Tous</button>
      {% for c in catalogs %}<button type="button" class="cat-btn" onclick="filterCat('{{ c.name }}',this)">{{ c.name }}</button>{% endfor %}
    </div>
    <div class="card">
      <h3>Nouvelle Commande</h3>
      <form method="POST">
        <label>Service</label>
        <select name="service_id" id="srvSelect" onchange="calcPrice()">
          {% for s in services %}<option value="{{ s.id }}" data-cat="{{ s.catalog }}" data-rate="{{ s.sell_rate }}" data-min="{{ s.min_qty }}" data-max="{{ s.max_qty }}" data-desc="{{ s.description }}" data-drip="{{ s.drip_feed }}">[{{ s.catalog }}] {{ s.name }} — ${{ '%.2f'|format(s.sell_rate) }}/1k</option>{% endfor %}
        </select>
        <div class="desc-box" id="srvDesc">Sélectionnez un service.</div>
        <label>Lien cible</label><input type="url" name="link" placeholder="https://..." required>
        <label>Quantité (<span id="minmax">Min 10 - Max 100000</span>)</label><input type="number" name="quantity" id="qtyInput" value="1000" oninput="calcPrice()" required>
        <div id="dripSection" style="display:none;margin-top:12px;padding:12px;border:1px dashed var(--accent);border-radius:12px">
          <label style="margin:0;display:flex;align-items:center;gap:8px;color:var(--text)"><input type="checkbox" name="use_drip" id="useDrip" value="1" style="width:auto" onchange="calcPrice()"> 💧 Activer Drip-Feed (Livraison progressive)</label>
          <div id="dripInputs" style="display:none;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
            <div><label>Passages</label><input type="number" name="drip_runs" id="dripRuns" value="2" min="2" oninput="calcPrice()"></div>
            <div><label>Intervalle (min)</label><input type="number" name="drip_interval" value="60" min="5"></div>
          </div>
        </div>
        <div style="margin-top:12px;padding:12px;background:var(--bg);border-radius:10px;display:flex;justify-content:space-between">
          <span style="color:var(--muted)">Total :</span><strong style="color:var(--accent)" id="totalDisplay">$0.00 (0 FC)</strong>
        </div>
        <button class="btn-main" type="submit">Lancer la Commande</button>
      </form>
    </div>
  </div>
  <div id="t-deposit" class="tab">
    <div class="card">
      <h3>Recharger (Mobile Money)</h3>
      <form method="POST" action="/deposit">
        <label>Pays</label><select name="country" id="cSelect" onchange="updateOps()">{% for c in countries %}<option value="{{ c.code }}" data-curr="{{ c.curr }}" data-rate="{{ c.rate }}" data-dial="{{ c.dial }}" data-ops="{{ c.ops|join(',') }}" {% if c.code=='CD' %}selected{% endif %}>{{ c.name }} ({{ c.curr }})</option>{% endfor %}</select>
        <label>Opérateur</label><select name="operator" id="opSelect"></select>
        <label>Numéro Mobile Money</label><input type="tel" name="phone" id="phoneInput" value="+243" required>
        <label>Montant ($ USD)</label><input type="number" step="0.5" min="1" name="amount_usd" id="depUsd" value="5" oninput="calcDep()" required>
        <div style="margin-top:10px;padding:10px;background:var(--bg);border-radius:10px;text-align:center">À payer : <strong style="color:var(--accent)" id="depLocal">14 250 CDF</strong></div>
        <button class="btn-main" type="submit">Payer Maintenant</button>
      </form>
      <p style="margin-top:10px;font-size:.78rem;color:var(--muted)">Numéros manuels : {{ cfg.manual_numbers }}</p>
    </div>
    <div class="card">
      <h4>🎁 Code Promo</h4>
      <form method="POST" action="/redeem" style="display:flex;gap:8px;margin-top:8px"><input name="coupon_code" placeholder="Code" required><button class="btn-main" style="width:auto;margin:0;padding:0 16px">OK</button></form>
    </div>
  </div>

  <div id="t-orders" class="tab"><div class="card"><h3>Mes Commandes</h3>{% for o in orders %}<div style="padding:10px 0;border-bottom:1px solid var(--border);font-size:.85rem"><strong>#{{ o.id }} {{ o.service_name }}</strong><br><span style="color:var(--muted)">Qté: {{ o.quantity }} • ${{ '%.2f'|format(o.charge) }} • {{ o.status }}</span></div>{% else %}<p style="color:var(--muted)">Aucune commande.</p>{% endfor %}</div></div>
  <div id="t-history" class="tab"><div class="card"><h3>Mes Dépôts</h3>{% for d in deposits %}<div style="padding:10px 0;border-bottom:1px solid var(--border);font-size:.85rem"><strong>{{ d.tx_id }}</strong> — ${{ '%.2f'|format(d.amount_usd) }} ({{ d.status }})</div>{% else %}<p style="color:var(--muted)">Aucun dépôt.</p>{% endfor %}</div></div>
  <div id="t-aff" class="tab"><div class="card"><h3>Affiliation 5 %</h3><p style="color:var(--muted);margin:8px 0">Gagnez 5 % sur les dépôts de vos filleuls.</p><input type="text" value="{{ user.ref_code }}" readonly><p style="margin-top:8px">Filleuls : <strong>{{ refs }}</strong></p></div></div>
  <div id="t-acc" class="tab"><div class="card"><h3>Profil & Assistance</h3><p style="margin:8px 0">Utilisateur : <strong>{{ user.username }}</strong></p><a href="https://wa.me{{ cfg.whatsapp }}?text=Bonjour%20{{ cfg.site_name }},%20besoin%20d'aide" target="_blank" class="btn-main" style="display:block;text-align:center;text-decoration:none;background:#25D366;color:#fff">💬 Assistance WhatsApp</a><a href="/logout" style="display:block;text-align:center;margin-top:10px;padding:12px;background:#ef4444;color:#fff;border-radius:10px;text-decoration:none;font-weight:700">Déconnexion</a></div></div>
</div>

<a class="wa-float" href="https://wa.me{{ cfg.whatsapp }}?text=Bonjour%20{{ cfg.site_name }},%20besoin%20d'aide" target="_blank">💬 Aide WhatsApp</a>
<div class="nav">
  <button class="active" onclick="openTab('t-order',this)">🚀<span>Commander</span></button><button onclick="openTab('t-deposit',this)">💳<span>Recharger</span></button><button onclick="openTab('t-orders',this)">📦<span>Suivi</span></button><button onclick="openTab('t-history',this)">🧾<span>Dépôts</span></button><button onclick="openTab('t-aff',this)">🤝<span>5%</span></button><button onclick="openTab('t-acc',this)">👤<span>Aide</span></button>
</div>
<script>
const cdfRate={{ cfg.usd_cdf|float }};
function openTab(id,b){document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));document.querySelectorAll('.nav button').forEach(x=>x.classList.remove('active'));document.getElementById(id).classList.add('active');b.classList.add('active');}
function filterCat(c,el){document.querySelectorAll('.cat-btn').forEach(b=>b.classList.remove('active'));el.classList.add('active');const s=document.getElementById('srvSelect');let f=null;for(let o of s.options){const ok=(c==='ALL'||o.dataset.cat===c);o.style.display=ok?'':'none';if(ok&&!f)f=o;}if(f){s.value=f.value;calcPrice();}}
function calcPrice(){const s=document.getElementById('srvSelect'),o=s.options[s.selectedIndex];if(!o)return;document.getElementById('srvDesc').innerText=o.dataset.desc||"Service garanti.";document.getElementById('minmax').innerText=`Min ${o.dataset.min} - Max ${o.dataset.max}`;const dOk=o.dataset.drip==="1";document.getElementById('dripSection').style.display=dOk?'block':'none';if(!dOk)document.getElementById('useDrip').checked=false;const dOn=document.getElementById('useDrip').checked;document.getElementById('dripInputs').style.display=dOn?'grid':'none';const r=dOn?Math.max(1,parseInt(document.getElementById('dripRuns').value||1)):1;const q=parseInt(document.getElementById('qtyInput').value||0)*r;const u=(q/1000)*parseFloat(o.dataset.rate||0);document.getElementById('totalDisplay').innerText=`$${u.toFixed(2)} (${Math.round(u*cdfRate).toLocaleString()} FC)`;}
function updateOps(){const o=document.getElementById('cSelect').options[document.getElementById('cSelect').selectedIndex];document.getElementById('opSelect').innerHTML=(o.dataset.ops||'').split(',').map(x=>`<option value="${x}">${x}</option>`).join('');document.getElementById('phoneInput').value=o.dataset.dial;calcDep();}
function calcDep(){const o=document.getElementById('cSelect').options[document.getElementById('cSelect').selectedIndex],u=parseFloat(document.getElementById('depUsd').value||0),r=o.value==='CD'?cdfRate:parseFloat(o.dataset.rate||1);document.getElementById('depLocal').innerText=`${Math.round(u*r).toLocaleString()} ${o.dataset.curr}`;}
calcPrice();updateOps();
</script></body></html>"""

AUTH_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{ cfg.site_name }}</title>
<style>body{background:{{ theme.bg }};color:{{ theme.text }};font-family:system-ui;display:flex;justify-content:center;align-items:center;min-height:100vh;padding:16px}.box{background:{{ theme.card }};border:1px solid {{ theme.border }};border-radius:18px;padding:24px;width:100%;max-width:400px}input,select{width:100%;padding:12px;margin:8px 0;border-radius:10px;border:1px solid {{ theme.border }};background:{{ theme.bg }};color:{{ theme.text }}}button{width:100%;padding:13px;border:none;border-radius:10px;background:{{ theme.accent }};color:{{ theme.btn_txt }};font-weight:800;margin-top:10px;cursor:pointer}.tabs{display:flex;gap:8px;margin-bottom:14px}.tabs button{background:{{ theme.bg }};color:{{ theme.text }};margin:0}.tabs button.act{background:{{ theme.accent }};color:{{ theme.btn_txt }}}</style></head><body><div class="box">
<div style="text-align:center;margin-bottom:14px">{% if cfg.logo_data %}<img src="{{ cfg.logo_data }}" style="height:48px;border-radius:10px"><br>{% endif %}<strong style="font-size:1.4rem;color:{{ theme.accent }}">{{ cfg.site_name }}</strong></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#f87171;text-align:center;font-size:.85rem">{{ m }}</p>{% endfor %}{% endwith %}
<div class="tabs"><button type="button" id="b1" class="act" onclick="sw('login')">Connexion</button><button type="button" id="b2" onclick="sw('register')">Inscription</button></div>
<form method="POST"><input type="hidden" name="action" id="act" value="login"><input name="username" placeholder="Utilisateur" required><div id="regFields" style="display:none"><input type="email" name="email" placeholder="Email"><select name="country">{% for c in countries %}<option value="{{ c.code }}">{{ c.name }}</option>{% endfor %}</select><input name="ref" placeholder="Code parrain"></div><input type="password" name="password" placeholder="Mot de passe" required><button type="submit">Continuer</button></form></div>
<script>function sw(m){document.getElementById('act').value=m;document.getElementById('regFields').style.display=m==='register'?'block':'none';document.getElementById('b1').className=m==='login'?'act':'';document.getElementById('b2').className=m==='register'?'act':'';}</script></body></html>"""

ADMIN_LOGIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin</title><style>body{background:#09090b;color:#fff;font-family:system-ui;display:flex;justify-content:center;align-items:center;height:100vh}form{background:#141418;padding:24px;border-radius:16px;border:1px solid #333;width:320px}input{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #333;background:#000;color:#fff}button{width:100%;padding:12px;background:#facc15;border:none;border-radius:8px;font-weight:800}</style></head><body><form method="POST"><h3>🔐 Admin {{ cfg.site_name }}</h3><input name="username" placeholder="Identifiant" required><input type="password" name="password" placeholder="Mot de passe" required><button type="submit">Entrer</button></form></body></html>"""
ADMIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin Pro</title>
<style>*{box-sizing:border-box;font-family:system-ui}body{background:#09090b;color:#f4f4f5;padding:12px;max-width:900px;margin:0 auto;padding-bottom:50px}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:14px}.kpi{padding:14px;border-radius:14px;background:#141418;border:1px solid #27272a}.kpi small{color:#a1a1aa;font-size:.75rem;display:block}.kpi strong{font-size:1.25rem;display:block;margin-top:4px}.card{background:#141418;border:1px solid #27272a;border-radius:14px;padding:16px;margin-bottom:14px}label{display:block;font-size:.8rem;color:#a1a1aa;margin-top:8px}input,select,textarea{width:100%;padding:10px;margin:4px 0 8px;border-radius:8px;border:1px solid #333;background:#09090b;color:#fff}button{padding:10px 14px;border:none;border-radius:8px;background:#facc15;color:#000;font-weight:800;cursor:pointer}.srv-item{padding:10px;background:#09090b;border:1px solid #27272a;border-radius:10px;margin-bottom:8px}</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px"><h2>👑 Admin — {{ cfg.site_name }}</h2><a href="/" style="color:#facc15;font-weight:700">Site →</a></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="background:#143d2b;color:#4ade80;padding:10px;border-radius:8px;margin-bottom:10px">{{ m }}</div>{% endfor %}{% endwith %}

<div class="grid">
  <div class="kpi"><small>💰 Montant Marché</small><strong style="color:#60a5fa">${{ '%.2f'|format(total_collected) }}</strong><small>{{ (total_collected * cfg.usd_cdf|float)|int }} FC</small></div>
  <div class="kpi"><small>🏭 Coût API</small><strong style="color:#fb923c">${{ '%.2f'|format(total_cost) }}</strong><small>Ventes : ${{ '%.2f'|format(total_sales) }}</small></div>
  <div class="kpi"><small>💎 Revenu Net</small><strong style="color:#4ade80">${{ '%.2f'|format(net_profit) }}</strong><small>{{ (net_profit * cfg.usd_cdf|float)|int }} FC</small></div>
  <div class="kpi"><small>🏦 Retrait Dispo</small><strong style="color:#facc15">${{ '%.2f'|format(avail_profit) }}</strong><small>Retiré : ${{ '%.2f'|format(total_withdrawn) }}</small></div>
</div>

<div class="card"><h3>💸 Retirer mes Revenus</h3><form method="POST"><input type="hidden" name="act" value="withdraw"><input type="number" step="0.01" name="w_amount" placeholder="Montant USD" required><input name="w_dest" placeholder="M-Pesa +243..." required><button type="submit">Retirer</button></form></div>

<div class="card"><h3>🎨 Identité, Logo Galerie & 22 Styles</h3><form method="POST" enctype="multipart/form-data"><input type="hidden" name="act" value="save_brand"><label>Nom du Site</label><input name="site_name" value="{{ cfg.site_name }}"><label>Logo Galerie</label><input type="file" name="logo_file" accept="image/*"><label style="display:flex;align-items:center;gap:6px"><input type="checkbox" name="clear_logo" value="1" style="width:auto"> Sans logo (Nom uniquement)</label><label>Style (22 Thèmes)</label><select name="theme">{% for k, t in themes.items() %}<option value="{{ k }}" {% if cfg.theme==k %}selected{% endif %}>{{ t.name }}</option>{% endfor %}</select><label>Annonce</label><input name="announcement" value="{{ cfg.announcement }}"><label>WhatsApp (sans +)</label><input name="whatsapp" value="{{ cfg.whatsapp }}"><button type="submit">✨ Appliquer</button></form></div>

<div class="card" style="border-color:#22c55e"><h3>💳 Paiement Auto (CinetPay)</h3><form method="POST"><input type="hidden" name="act" value="save_cinetpay"><label>API Key</label><input name="cinetpay_apikey" value="{{ cfg.cinetpay_apikey }}"><label>Site ID</label><input name="cinetpay_site_id" value="{{ cfg.cinetpay_site_id }}"><label>Taux 1$ FC</label><input name="usd_cdf" value="{{ cfg.usd_cdf }}"><label>Numéros Manuels</label><input name="manual_numbers" value="{{ cfg.manual_numbers }}"><button type="submit" style="background:#22c55e;color:#fff">💾 Sauvegarder CinetPay</button></form></div>

<div class="card" style="border-color:#3b82f6"><h3>🏭 API Fournisseur</h3><form method="POST"><input type="hidden" name="act" value="save_provider"><label>URL API</label><input name="api_url" value="{{ cfg.api_url }}"><label>Clé API</label><input name="api_key" value="{{ cfg.api_key }}"><label>Marge (%)</label><input name="profit_margin" value="{{ cfg.profit_margin }}"><button type="submit" style="background:#3b82f6;color:#fff">💾 Sauvegarder API</button></form><form method="POST" style="margin-top:8px"><input type="hidden" name="act" value="import_api"><button type="submit">📥 Importer Services (+{{ cfg.profit_margin }}%)</button></form></div>

<div class="card"><h3>📚 Catalogues, Services, Description & Drip-Feed</h3>
  <form method="POST" style="display:flex;gap:8px;margin-bottom:10px"><input type="hidden" name="act" value="add_catalog"><input name="cat_name" placeholder="Nouveau catalogue" required style="margin:0"><button type="submit">+ Cat</button></form>
  <form method="POST"><input type="hidden" name="act" value="add_service"><label>Catalogue</label><select name="catalog">{% for c in catalogs %}<option value="{{ c.name }}">{{ c.name }}</option>{% endfor %}</select><label>Nom Service</label><input name="name" required><label>Description</label><textarea name="description" rows="2"></textarea><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px"><div><label>ID API</label><input name="api_sid" value="101"></div><div><label>Coût $</label><input type="number" step="0.001" name="cost_rate" value="0.50"></div><div><label>Vente $</label><input type="number" step="0.001" name="sell_rate" value="1.20" required></div></div><label style="display:flex;align-items:center;gap:8px;color:#facc15"><input type="checkbox" name="drip_feed" value="1" style="width:auto"> 💧 Option Drip-Feed</label><button type="submit">Ajouter Service</button></form>
  {% for s in services %}<div class="srv-item"><form method="POST"><input type="hidden" name="act" value="edit_service"><input type="hidden" name="sid" value="{{ s.id }}"><strong>[{{ s.catalog }}] {{ s.name }}</strong><label>Prix $</label><input type="number" step="0.001" name="sell_rate" value="{{ s.sell_rate }}"><label>Description</label><input name="description" value="{{ s.description }}"><label style="margin:0;display:flex;align-items:center;gap:6px"><input type="checkbox" name="drip_feed" value="1" {% if s.drip_feed==1 %}checked{% endif %} style="width:auto"> Drip-Feed</label><button type="submit" style="margin-top:6px">Modifier</button></form><form method="POST" style="margin-top:4px"><input type="hidden" name="act" value="del_service"><input type="hidden" name="sid" value="{{ s.id }}"><button type="submit" style="background:#ef4444;color:#fff;padding:5px 10px;font-size:.75rem">Supprimer</button></form></div>{% endfor %}
</div>

<div class="card"><h3>🎁 Promo & Solde</h3><form method="POST" style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-bottom:8px"><input type="hidden" name="act" value="add_coupon"><input name="code" placeholder="Code" required><input type="number" step="0.1" name="bonus" placeholder="$" required><button type="submit">Créer</button></form><form method="POST" style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px"><input type="hidden" name="act" value="credit_user"><input name="target_user" placeholder="Pseudo" required><input type="number" step="0.01" name="add_usd" placeholder="$" required><button type="submit">OK</button></form></div>

<div class="card"><h3>🧾 Dépôts ({{ users_cnt }} membres)</h3>{% for d in deposits %}<div style="padding:6px 0;border-bottom:1px solid #222;display:flex;justify-content:space-between;font-size:.82rem"><span><strong>{{ d.username }}</strong> • ${{ d.amount_usd }} ({{ d.operator }}) — {{ d.status }}</span>{% if d.status != 'Validé' %}<form method="POST" style="margin:0"><input type="hidden" name="act" value="approve_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button type="submit" style="background:#22c55e;color:#fff;padding:4px 8px">Valider</button></form>{% endif %}</div>{% endfor %}</div>
</body></html>"""
    
@app.after_request
def pro_avis_support(r):
    if r.content_type and "html" in r.content_type:
        av1 = '<div style="width:45px;height:45px;border-radius:50%;background:linear-gradient(135deg,#FFD700,#FF8C00);color:#000;font-weight:bold;display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0">JM</div>'
        av2 = '<div style="width:45px;height:45px;border-radius:50%;background:linear-gradient(135deg,#00C853,#1DE9B6);color:#000;font-weight:bold;display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0">AK</div>'
        wa_svg = '<svg width="20" height="20" viewBox="0 0 24 24" fill="#fff"><path d="M12.03 2C6.5 2 2.02 6.48 2.02 12c0 1.77.46 3.49 1.34 5L2 22l5.15-1.35c1.47.8 3.13 1.22 4.88 1.22h.01c5.52 0 10-4.48 10-10 0-2.67-1.04-5.18-2.93-7.07A9.93 9.93 0 0 0 12.03 2zm5.82 14.13c-.24.68-1.41 1.3-1.96 1.38-.52.08-1.18.11-1.9-.12-.44-.14-1-.33-1.72-.64-3.03-1.31-5-4.36-5.15-4.56-.15-.2-1.23-1.64-1.23-3.12 0-1.48.78-2.21 1.05-2.51.28-.3.6-.38.8-.38.2 0 .4 0 .58.01.18.01.43-.07.67.51.25.6.84 2.05.91 2.2.08.15.13.33.03.53-.1.2-.15.33-.3.5-.15.18-.32.39-.45.53-.15.15-.31.31-.13.61.18.3.78 1.29 1.68 2.09 1.16 1.03 2.13 1.35 2.43 1.5.3.15.48.13.65-.08.18-.2.75-.88.95-1.18.2-.3.4-.25.68-.15.28.1 1.75.83 2.05.98.3.15.5.23.58.35.07.13.07.73-.17 1.41z"/></svg>'
        h = f'<div class="pro-card"><h3>💬 Avis de Nos Clients</h3><div class="box-item" style="text-align:left;margin-bottom:10px"><div style="display:flex;align-items:center;gap:10px">{av1}<div><b>Juma M. — Kinshasa 🇨🇩</b><br><span style="color:#FFD700">★★★★★</span></div></div><p style="font-size:13px;color:#ccc;margin:8px 0 0"><i>"Service ultra rapide ! Mes vues TikTok et abonnés Instagram sont arrivés en 3 minutes après mon dépôt M-Pesa."</i></p></div><div class="box-item" style="text-align:left"><div style="display:flex;align-items:center;gap:10px">{av2}<div><b>Amina K. — Abidjan 🇨🇮</b><br><span style="color:#FFD700">★★★★★</span></div></div><p style="font-size:13px;color:#ccc;margin:8px 0 0"><i>"Meilleur site SMM en Afrique ! Paiement Orange Money facile et le support répond immédiatement."</i></p></div><hr style="border-color:#2a2a2a"><h3>🎧 Besoin d\'Assistance ?</h3><p style="font-size:13px;color:#ccc">Notre équipe est disponible 24h/24 et 7j/7 pour toutes vos commandes.</p><a href="https://wa.me" style="display:inline-flex;align-items:center;gap:8px;background:#25D366;color:#fff;padding:12px 22px;border-radius:8px;text-decoration:none;font-weight:bold">{wa_svg} Contacter sur WhatsApp</a></div>'
        r.set_data(r.get_data(as_text=True).replace("</body>", h + "</body>"))
    return r
P1_HTML = ""
@app.after_request
def pay_part1(r):
    global P1_HTML
    if r.content_type and "html" in r.content_type:
        mp = '<div style="background:#fff;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="24" height="28" viewBox="0 0 28 32"><rect x="6" y="2" width="16" height="28" rx="3" fill="none" stroke="#E60000" stroke-width="2.5"/><circle cx="14" cy="26" r="1.2" fill="#E60000"/><path d="M2 15c6 1 14-2 22-8l2 7c-7 5-15 6-24 1z" fill="#5CB85C"/></svg><b style="color:#E60000;font-size:15px;letter-spacing:-0.5px">m-pesa</b></div>'
        ai = '<div style="background:#E60000;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:7px"><svg width="26" height="24" viewBox="0 0 100 90"><path d="M25 32C15 24 22 6 52 6c26 0 42 18 38 44-3 20-22 34-40 34-14 0-22-9-19-20 2-8 11-12 19-9 5 2 7 7 4 11-2 3-6 3-7 1 6 3 14-1 15-8 1-8-6-15-16-15-13 0-23 11-22 24 1 15 15 25 31 24 22-2 39-20 38-43C92 22 72 4 46 6 26 8 15 20 25 32z" fill="#fff"/></svg><b style="color:#fff;font-size:16px;letter-spacing:-0.5px">airtel</b></div>'
        om = '<div style="background:#111;border:1px solid #FF7900;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="22" height="22" viewBox="0 0 24 24"><rect width="24" height="24" rx="3" fill="#FF7900"/><path d="M5 17h14v2H5z" fill="#fff"/></svg><b style="color:#fff;font-size:13px">Orange <span style="color:#FF7900">Money</span></b></div>'
        wv = '<div style="background:#1DC8F5;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="24" height="24" viewBox="0 0 24 24"><path d="M12 2c-3.5 0-6 3-6 7.5 0 3.5 1.5 6.5 1 9.5h10c-.5-3 1-6 1-9.5C18 5 15.5 2 12 2z" fill="#111"/><ellipse cx="12" cy="13" rx="3.5" ry="5" fill="#fff"/><circle cx="10.5" cy="7.5" r="1" fill="#fff"/><circle cx="13.5" cy="7.5" r="1" fill="#fff"/><path d="M10.5 9.5L12 11l1.5-1.5z" fill="#FF9800"/></svg><b style="color:#000;font-size:15px">wave</b></div>'
        P1_HTML = mp + ai + om + wv
    return r

@app.after_request
def pro_pays_paiements(r):
    if r.content_type and "html" in r.content_type:
        il = '<div style="background:#fff;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="24" height="26" viewBox="0 0 28 30"><rect x="4" y="2" width="16" height="25" rx="3" fill="#FDB813"/><rect x="6" y="5" width="12" height="17" rx="1.5" fill="#fff"/><circle cx="10" cy="10" r="1.2" fill="#FDB813"/><circle cx="14" cy="10" r="1.2" fill="#FDB813"/><path d="M9.5 13.5c1.5 2 3.5 2 5 0" stroke="#FDB813" stroke-width="1.5" fill="none" stroke-linecap="round"/><path d="M20 12c2-2 4-1 4 1s-2 3-4 2" stroke="#FDB813" stroke-width="2" fill="none" stroke-linecap="round"/></svg><b style="color:#555;font-size:13px">illico<span style="color:#888;font-weight:normal">cash</span></b></div>'
        mt = '<div style="background:#FFCC00;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="34" height="20" viewBox="0 0 40 22"><ellipse cx="20" cy="11" rx="18" ry="9" fill="none" stroke="#000" stroke-width="2"/><text x="20" y="14.5" font-size="9" font-weight="900" text-anchor="middle" fill="#000">MTN</text></svg><b style="color:#000;font-size:13px">MoMo</b></div>'
        vs = '<div style="background:#fff;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center"><svg width="54" height="18" viewBox="0 0 60 20"><text x="30" y="16" font-size="18" font-weight="900" font-style="italic" text-anchor="middle" fill="#1A1F71">VISA</text><polygon points="6,3 14,3 11,8" fill="#F7B600"/></svg></div>'
        mc = '<div style="background:#1c1c1c;border:1px solid #333;padding:10px;border-radius:10px;display:flex;align-items:center;justify-content:center;gap:6px"><svg width="32" height="20" viewBox="0 0 36 22"><circle cx="13" cy="11" r="9" fill="#EB001B"/><circle cx="23" cy="11" r="9" fill="#F79E1B" fill-opacity="0.88"/></svg><b style="color:#fff;font-size:12px">Mastercard</b></div>'
        us = '<div style="background:#26A17B;padding:10px;border-radius:10px;grid-column:span 2;display:flex;align-items:center;justify-content:center;gap:8px"><svg width="24" height="24" viewBox="0 0 24 24"><polygon points="12,2 22,8 12,22 2,8" fill="#fff"/><path d="M7 8h10v2h-4v7h-2v-7H7V8z" fill="#26A17B"/></svg><b style="color:#fff;font-size:14px">USDT Tether (TRC20 / BEP20)</b></div>'
        h = f'<div class="pro-card"><h3>🌍 SMM Panel par Pays (Afrique)</h3><p style="font-size:13px;color:#ccc;text-align:left;line-height:1.7">🇨🇩 <b>RD Congo :</b> Influence massive, vues et abonnés.<br>🇨🇬 <b>Congo-Brazzaville :</b> Boost rapide créateurs.<br>🇨🇮 <b>Côte d\'Ivoire :</b> Ciblage communauté ivoirienne.<br>🇨🇲 <b>Cameroun :</b> Visibilité maximale 237.<br>🇸🇳 <b>Sénégal :</b> Croissance TikTok & Instagram.<br>🇧🇯 <b>Bénin & 🇹🇬 Togo :</b> Engagement réel et rapide.<br>🇲🇱 <b>Mali & 🇧🇫 Burkina Faso :</b> Audience active.<br>🇬🇦 <b>Gabon & 🇬🇳 Guinée :</b> Services premium 24/7.</p><hr style="border-color:#2a2a2a"><h3>💳 Moyens de Paiement Acceptés</h3><div class="grid-2">{P1_HTML}{il}{mt}{vs}{mc}{us}</div></div>'
        r.set_data(r.get_data(as_text=True).replace("</body>", h + "</body>"))
    return r





@app.after_request
def pro_reseaux(r):
    if r.content_type and "html" in r.content_type:
         css = '<style>body{display:flex!important;flex-direction:column!important;align-items:center!important;padding:15px!important;height:auto!important}.pro-card{width:100%;max-width:430px;background:rgba(128,128,128,0.12);backdrop-filter:blur(10px);border:1px solid rgba(128,128,128,0.25);border-radius:14px;padding:20px;margin-top:16px;text-align:center;box-sizing:border-box;color:inherit}.pro-card p,.pro-card small{color:inherit!important;opacity:0.85}.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}.box-item{background:rgba(128,128,128,0.1);padding:12px;border-radius:10px;border:1px solid rgba(128,128,128,0.2)}</style>'
          ig = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#E4405F"><path d="M12 2.16c3.2 0 3.58.01 4.85.07 3.25.15 4.77 1.69 4.92 4.92.06 1.27.07 1.65.07 4.85 0 3.2-.01 3.58-.07 4.85-.15 3.23-1.66 4.77-4.92 4.92-1.27.06-1.64.07-4.85.07-3.2 0-3.58-.01-4.85-.07-3.26-.15-4.77-1.7-4.92-4.92-.06-1.27-.07-1.64-.07-4.85 0-3.2.01-3.58.07-4.85C2.38 3.92 3.9 2.38 7.15 2.23 8.42 2.17 8.8 2.16 12 2.16zm0 3.68a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32zm0 10.16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm6.4-11.84a1.44 1.44 0 1 0 0 2.88 1.44 1.44 0 0 0 0-2.88z"/></svg>'
        tt = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#fff"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/></svg>'
        fb = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#1877F2"><path d="M22 12c0-5.52-4.48-10-10-10S2 6.48 2 12c0 4.84 3.44 8.87 8 9.8V15H8v-3h2V9.5C10 7.57 11.57 6 13.5 6H16v3h-2c-.55 0-1 .45-1 1v2h3v3h-3v6.95c5.05-.5 9-4.76 9-9.95z"/></svg>'
        yt = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#FF0000"><path d="M23.5 6.19a3.02 3.02 0 0 0-2.12-2.14C19.5 3.5 12 3.5 12 3.5s-7.5 0-9.38.55A3.02 3.02 0 0 0 .5 6.19C0 8.07 0 12 0 12s0 3.93.5 5.81a3.02 3.02 0 0 0 2.12 2.14c1.88.55 9.38.55 9.38.55s7.5 0 9.38-.55a3.02 3.02 0 0 0 2.12-2.14C24 15.93 24 12 24 12s0-3.93-.5-5.81zM9.55 15.57V8.43L15.82 12l-6.27 3.57z"/></svg>'
        wa = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#25D366"><path d="M12.03 2C6.5 2 2.02 6.48 2.02 12c0 1.77.46 3.49 1.34 5L2 22l5.15-1.35c1.47.8 3.13 1.22 4.88 1.22h.01c5.52 0 10-4.48 10-10 0-2.67-1.04-5.18-2.93-7.07A9.93 9.93 0 0 0 12.03 2zm5.82 14.13c-.24.68-1.41 1.3-1.96 1.38-.52.08-1.18.11-1.9-.12-.44-.14-1-.33-1.72-.64-3.03-1.31-5-4.36-5.15-4.56-.15-.2-1.23-1.64-1.23-3.12 0-1.48.78-2.21 1.05-2.51.28-.3.6-.38.8-.38.2 0 .4 0 .58.01.18.01.43-.07.67.51.25.6.84 2.05.91 2.2.08.15.13.33.03.53-.1.2-.15.33-.3.5-.15.18-.32.39-.45.53-.15.15-.31.31-.13.61.18.3.78 1.29 1.68 2.09 1.16 1.03 2.13 1.35 2.43 1.5.3.15.48.13.65-.08.18-.2.75-.88.95-1.18.2-.3.4-.25.68-.15.28.1 1.75.83 2.05.98.3.15.5.23.58.35.07.13.07.73-.17 1.41z"/></svg>'
        tg = '<svg width="28" height="28" viewBox="0 0 24 24" fill="#26A5E4"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69.01-.03.01-.14-.07-.2-.08-.06-.19-.04-.27-.02-.12.02-1.96 1.25-5.54 3.69-.52.36-1 .53-1.42.52-.47-.01-1.37-.26-2.03-.48-.82-.27-1.47-.42-1.42-.88.03-.24.37-.49 1.02-.75 3.98-1.73 6.64-2.87 7.97-3.43 3.79-1.58 4.58-1.85 5.09-1.86.11 0 .37.03.54.17.14.12.18.28.2.45-.01.07-.01.14-.02.2z"/></svg>'
        h = f'{css}<div class="pro-card"><span style="background:#FFD700;color:#000;padding:4px 12px;border-radius:15px;font-size:12px"><b>⭐ NOS ATOUTS</b></span><h2>Pourquoi Choisir Luka-Boost ?</h2><p style="color:#ccc;font-size:13px">La plateforme N°1 en RDC et en Afrique pour booster votre audience avec livraison instantanée et prix compétitifs.</p><div class="grid-2"><div class="box-item"><h3 style="color:#FFD700;margin:0">25,400+</h3><small>Clients Actifs</small></div><div class="box-item"><h3 style="color:#FFD700;margin:0">1.5M+</h3><small>Commandes</small></div></div><h3 style="margin-top:20px">🚀 Tous Nos Réseaux Sociaux</h3><div class="grid-2"><div class="box-item">{ig}<br><b>Instagram</b><br><small style="color:#aaa">Abonnés, Likes, Reels</small></div><div class="box-item">{tt}<br><b>TikTok</b><br><small style="color:#aaa">Vues, Abonnés, J\'aime</small></div><div class="box-item">{fb}<br><b>Facebook</b><br><small style="color:#aaa">Pages, Profils, Vidéos</small></div><div class="box-item">{yt}<br><b>YouTube</b><br><small style="color:#aaa">Vues, Abonnés, Heures</small></div><div class="box-item">{wa}<br><b>WhatsApp</b><br><small style="color:#aaa">Chaînes & Membres</small></div><div class="box-item">{tg}<br><b>Telegram</b><br><small style="color:#aaa">Membres & Vues Post</small></div></div></div>'
        r.set_data(r.get_data(as_text=True).replace("</body>", h + "</body>"))
    return r


  
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
