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
    "rose_gold": {"name": "11. Or Rose Clair", "bg": "#fff1f2", "card": "#ffffff", "text": "#4c0519", "muted": "#9f1239", "border": "#fecdd3", "accent": "#e11d48", "btn_txt": "#ffffff"}
}
THEMES.update({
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
})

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
            cat_val = request.form.get("catalog", "TikTok").strip()
            conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat_val,))
            conn.execute("INSERT INTO services (api_service_id, catalog, name, description, cost_rate, sell_rate, min_qty, max_qty, drip_feed) VALUES (?,?,?,?,?,?,?,?,?)",
                         (request.form.get("api_sid", "0"), cat_val, request.form.get("name", "").strip(), request.form.get("description", ""),
                          float(request.form.get("cost_rate", 0)), float(request.form.get("sell_rate", 1)), int(request.form.get("min_qty", 10)), int(request.form.get("max_qty", 100000)), 1 if request.form.get("drip_feed") == "1" else 0))
            conn.commit(); flash("✅ Service ajouté et visible sur le site !", "success")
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
@keyframes pulseGlow{0%,100%{box-shadow:0 0 12px color-mix(in srgb,var(--accent) 25%,transparent)}50%{box-shadow:0 0 24px color-mix(in srgb,var(--accent) 55%,transparent)}}
@keyframes floatAnim{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:radial-gradient(circle at top right,color-mix(in srgb,var(--accent) 14%,var(--bg)),var(--bg) 65%);color:var(--text);padding-bottom:85px;min-height:100vh}
.top{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:color-mix(in srgb,var(--card) 88%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:50}
.brand{display:flex;align-items:center;gap:10px;font-weight:900;font-size:1.25rem;color:var(--accent);animation:floatAnim 3.5s ease-in-out infinite}
.brand img{height:34px;border-radius:8px}
.pill{background:var(--bg);color:var(--accent);padding:6px 12px;border-radius:20px;font-weight:800;font-size:.85rem;border:1px solid var(--accent);animation:pulseGlow 3s infinite}
.container{max-width:650px;margin:0 auto;padding:14px}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px;margin-bottom:14px;box-shadow:0 8px 24px rgba(0,0,0,.2)}
.cats{display:flex;gap:8px;overflow-x:auto;padding-bottom:8px;margin-bottom:10px}
.cat-btn{background:var(--card);border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:20px;white-space:nowrap;cursor:pointer;font-size:.8rem;font-weight:700;transition:.25s}
.cat-btn.active{background:var(--accent);color:var(--btntxt);border-color:var(--accent);transform:scale(1.04)}
label{display:block;font-size:.82rem;color:var(--muted);margin:10px 0 5px;font-weight:600}
select,input{width:100%;padding:12px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text);font-size:.95rem}
.desc-box{margin-top:8px;padding:10px;border-radius:10px;background:var(--bg);border-left:3px solid var(--accent);font-size:.82rem;color:var(--muted)}
.btn-main{width:100%;padding:14px;border:none;border-radius:12px;background:var(--accent);color:var(--btntxt);font-weight:800;font-size:1rem;cursor:pointer;margin-top:14px;animation:pulseGlow 2.8s infinite;transition:.2s}
.tab{display:none}.tab.active{display:block}
.nav{position:fixed;bottom:0;left:0;right:0;background:color-mix(in srgb,var(--card) 94%,transparent);backdrop-filter:blur(10px);border-top:1px solid var(--border);display:grid;grid-template-columns:repeat(6,1fr);padding:6px 2px;z-index:60}
.nav button{background:none;border:none;color:var(--muted);font-size:.66rem;display:flex;flex-direction:column;align-items:center;gap:3px;cursor:pointer;padding:4px}
.nav button.active{color:var(--accent);font-weight:800}
.alert{padding:12px;border-radius:10px;margin-bottom:12px;font-size:.88rem;font-weight:600;background:var(--card);border:1px solid var(--accent);color:var(--accent)}
.wa-float{position:fixed;right:14px;bottom:78px;background:#25D366;color:#fff;padding:10px 14px;border-radius:30px;box-shadow:0 4px 12px rgba(0,0,0,.4);z-index:55;text-decoration:none;font-weight:800;font-size:.82rem;animation:floatAnim 3s infinite}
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
<style>
@keyframes pulseBox{0%,100%{box-shadow:0 0 20px color-mix(in srgb,{{ theme.accent }} 20%,transparent)}50%{box-shadow:0 0 38px color-mix(in srgb,{{ theme.accent }} 45%,transparent)}}
@keyframes floatLogo{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
body{background:radial-gradient(circle at top,color-mix(in srgb,{{ theme.accent }} 18%,{{ theme.bg }}),{{ theme.bg }} 70%);color:{{ theme.text }};font-family:system-ui;display:flex;flex-direction:column;align-items:center;min-height:100vh;padding:24px 16px}
.box{background:{{ theme.card }};border:1px solid {{ theme.border }};border-radius:18px;padding:24px;width:100%;max-width:440px;animation:pulseBox 4s infinite}
.logo-anim{animation:floatLogo 3s ease-in-out infinite;display:inline-block}
input,select{width:100%;padding:12px;margin:8px 0;border-radius:10px;border:1px solid {{ theme.border }};background:{{ theme.bg }};color:{{ theme.text }};box-sizing:border-box}
button{width:100%;padding:13px;border:none;border-radius:10px;background:{{ theme.accent }};color:{{ theme.btn_txt }};font-weight:800;margin-top:10px;cursor:pointer}
.tabs{display:flex;gap:8px;margin-bottom:14px}.tabs button{background:{{ theme.bg }};color:{{ theme.text }};margin:0}.tabs button.act{background:{{ theme.accent }};color:{{ theme.btn_txt }}}
</style></head><body><div class="box">
<div style="text-align:center;margin-bottom:14px" class="logo-anim">{% if cfg.logo_data %}<img src="{{ cfg.logo_data }}" style="height:54px;border-radius:12px"><br>{% endif %}<strong style="font-size:1.5rem;color:{{ theme.accent }}">{{ cfg.site_name }}</strong></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#f87171;text-align:center;font-size:.85rem">{{ m }}</p>{% endfor %}{% endwith %}
<div class="tabs"><button type="button" id="b1" class="act" onclick="sw('login')">Connexion</button><button type="button" id="b2" onclick="sw('register')">Inscription</button></div>
<form method="POST"><input type="hidden" name="action" id="act" value="login"><input name="username" placeholder="Utilisateur" required><div id="regFields" style="display:none"><input type="email" name="email" placeholder="Email"><select name="country">{% for c in countries %}<option value="{{ c.code }}">{{ c.name }}</option>{% endfor %}</select><input name="ref" placeholder="Code parrain"></div><input type="password" name="password" placeholder="Mot de passe" required><button type="submit">Continuer</button></form></div>
<script>function sw(m){document.getElementById('act').value=m;document.getElementById('regFields').style.display=m==='register'?'block':'none';document.getElementById('b1').className=m==='login'?'act':'';document.getElementById('b2').className=m==='register'?'act':'';}</script></body></html>"""
ADMIN_LOGIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin</title><style>body{background:#09090b;color:#fff;font-family:system-ui;display:flex;justify-content:center;align-items:center;height:100vh}form{background:#141418;padding:24px;border-radius:16px;border:1px solid #333;width:320px}input{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #333;background:#000;color:#fff;box-sizing:border-box}button{width:100%;padding:12px;background:#facc15;border:none;border-radius:8px;font-weight:800}</style></head><body><form method="POST"><h3>🔐 Admin {{ cfg.site_name }}</h3><input name="username" placeholder="Identifiant" required><input type="password" name="password" placeholder="Mot de passe" required><button type="submit">Entrer</button></form></body></html>"""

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
<div class="card"><h3>🎨 Identité, Logo Galerie & 22 Styles</h3><form method="POST" enctype="multipart/form-data"><input type="hidden" name="act" value="save_brand"><label>Nom du Site</label><input name="site_name" value="{{ cfg.site_name }}"><label>Logo Galerie</label><input type="file" name="logo_file" accept="image/*"><label style="display:flex;align-items:center;gap:6px"><input type="checkbox" name="clear_logo" value="1" style="width:auto"> Sans logo (Nom uniquement)</label><label>Style (22 Thèmes Animés)</label><select name="theme">{% for k, t in themes.items() %}<option value="{{ k }}" {% if cfg.theme==k %}selected{% endif %}>{{ t.name }}</option>{% endfor %}</select><label>Annonce</label><input name="announcement" value="{{ cfg.announcement }}"><label>WhatsApp (sans +)</label><input name="whatsapp" value="{{ cfg.whatsapp }}"><button type="submit">✨ Appliquer</button></form></div>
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
def inject_landing_sections(r):
    if request.endpoint == "login" and r.content_type and "html" in r.content_type:
        css = '<style>.pro-card{width:100%;max-width:440px;box-sizing:border-box;margin:14px auto;padding:18px;border-radius:18px;text-align:center;background:transparent;border:1px solid rgba(150,150,150,0.3);color:inherit;}.pro-card p:not([style*="background"]),.pro-card li:not([style*="background"]){color:inherit;opacity:0.9;}.pro-links{display:flex;justify-content:center;gap:18px;margin-top:12px}.pro-links a{color:inherit;transition:0.3s;display:inline-flex;align-items:center}.pro-links a:hover{transform:scale(1.15);opacity:0.8}</style>'
        av1 = '<div style="width:45px;height:45px;border-radius:50%;background:#f59e0b;color:#000;font-weight:bold;display:flex;align-items:center;justify-content:center;flex-shrink:0">JM</div>'
        av2 = '<div style="width:45px;height:45px;border-radius:50%;background:#10b981;color:#000;font-weight:bold;display:flex;align-items:center;justify-content:center;flex-shrink:0">AK</div>'
        wa_svg = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>'
        pays_pay = '<div class="pro-card"><h3>🌍 SMM Panel par Pays (Afrique)</h3><ul style="list-style:none;padding:0;text-align:left;font-size:13px;line-height:1.7"><li>🇨🇩 <strong>RD Congo :</strong> Influence massive, vues et abonnés.</li><li>🇨🇬 <strong>Congo-Brazzaville :</strong> Boost rapide créateurs.</li><li>🇨🇮 <strong>Côte d\'Ivoire :</strong> Ciblage communauté ivoirienne.</li><li>🇨🇲 <strong>Cameroun :</strong> Visibilité maximale 237.</li><li>🇸🇳 <strong>Sénégal :</strong> Croissance TikTok & Instagram.</li><li>🇧🇯 <strong>Bénin & 🇹🇬 Togo :</strong> Engagement réel et rapide.</li><li>🇲🇱 <strong>Mali & 🇧🇫 Burkina Faso :</strong> Audience active.</li><li>🇬🇦 <strong>Gabon & 🇬🇳 Guinée :</strong> Services premium 24/7.</li></ul><h3 style="margin-top:18px">💳 Moyens de Paiement Acceptés</h3><div style="background:#fff;color:#e11d48;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px;border:1px solid #ddd">📱 m-pesa</div><div style="background:#dc2626;color:#fff;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">airtel</div><div style="background:#000;color:#f97316;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">🟧 Orange Money</div><div style="background:#38bdf8;color:#000;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">🐧 wave</div><div style="background:#fefce8;color:#ca8a04;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px;border:1px solid #fde047">📱 illicocash</div><div style="background:#facc15;color:#000;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">MTN MoMo</div><div style="background:#fff;color:#1e3a8a;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px;border:1px solid #ddd">VISA</div><div style="background:#111;color:#fff;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">🔴🟠 Mastercard</div><div style="background:#26A17B;color:#fff;padding:10px;border-radius:10px;font-weight:bold;margin-bottom:8px">💵 USDT (TRC20)</div></div>'
        avis_sup = f'<div class="pro-card"><h3>💬 Avis de Nos Clients</h3><div style="display:flex;align-items:center;gap:12px;text-align:left;margin-bottom:14px">{av1}<div><strong>Juma M. — Kinshasa 🇨🇩</strong><div style="color:#f59e0b">★★★★★</div><p style="margin:4px 0 0;font-size:13px">"Service ultra rapide ! Mes vues TikTok et abonnés Instagram sont arrivés en 3 minutes après mon dépôt M-Pesa."</p></div></div><div style="display:flex;align-items:center;gap:12px;text-align:left;margin-bottom:18px">{av2}<div><strong>Amina K. — Abidjan 🇨🇮</strong><div style="color:#f59e0b">★★★★★</div><p style="margin:4px 0 0;font-size:13px">"Meilleur site SMM en Afrique ! Paiement Orange Money facile et le support répond immédiatement."</p></div></div><h3>🎧 Besoin d\'Assistance ?</h3><p style="font-size:13px">Notre équipe est disponible 24h/24 et 7j/7 pour toutes vos commandes.</p><a href="https://wa.me" style="display:inline-flex;align-items:center;justify-content:center;gap:8px;background:#25D366;color:#fff;padding:12px 20px;border-radius:10px;text-decoration:none;font-weight:bold;margin-top:8px">{wa_svg} Contacter sur WhatsApp</a></div>'
        ig = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line></svg>'
        tt = '<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/></svg>'
        fb = '<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>'
        yt = '<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M22.54 6.42a2.78 2.78 0 0 0-1.94-2C18.88 4 12 4 12 4s-6.88 0-8.6.46a2.78 2.78 0 0 0-1.94 2A29 29 0 0 0 1 11.75a29 29 0 0 0 .46 5.33A2.78 2.78 0 0 0 3.4 19c1.72.46 8.6.46 8.6.46s6.88 0 8.6-.46a2.78 2.78 0 0 0 1.94-2 29 29 0 0 0 .46-5.25 29 29 0 0 0-.46-5.33z"/><polygon points="9.75 15.02 15.5 11.75 9.75 8.48 9.75 15.02" fill="currentColor"/></svg>'
        wa = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>'
        tg = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>'
        res_soc = f'<div class="pro-card"><p style="margin:0;font-weight:600">Nos Réseaux Sociaux</p><div class="pro-links"><a href="#">{ig}</a><a href="#">{tt}</a><a href="#">{fb}</a><a href="#">{yt}</a><a href="https://wa.me">{wa}</a><a href="#">{tg}</a></div></div>'
        r.set_data(r.get_data(as_text=True).replace("</body>", f"{css}{pays_pay}{avis_sup}{res_soc}</body>"))
    return r
import requests as req_google

@app.before_request
def verifier_inscription_securite():
    if request.method == "POST":
        email_val = (request.form.get("email") or "").strip()
        if email_val or "confirm_password" in request.form:
            p1 = request.form.get("password") or request.form.get("mdp") or ""
            p2 = request.form.get("confirm_password") or ""
            if p1 != p2:
                return "<script>alert('Erreur : Les deux mots de passe ne sont pas identiques !'); history.back();</script>"
            token = request.form.get("g-recaptcha-response") or ""
            if not token:
                return "<script>alert('Veuillez cocher la case : Je ne suis pas un robot.'); history.back();</script>"
            u_verif = "https://" + "www." + "google." + "com/recaptcha/api/siteverify"
            verif = req_google.post(u_verif, data={"secret": "6Le1BlcuAAAAALR9P5x00TBk0ca1DHFcDeHxkyVT", "response": token}).json()
            if not verif.get("success"):
                return "<script>alert('Échec de la vérification anti-robot. Réessayez.'); history.back();</script>"
@app.after_request
def injecter_champs_inscription(response):
    if response.content_type and "text/html" in response.content_type:
        html = response.get_data(as_text=True)
        u_js = "https://" + "www." + "google." + "com/recaptcha/api.js"
        script_secu = f"""<script src="{u_js}" async defer></script><script>document.addEventListener("DOMContentLoaded",function(){{var f=document.querySelector("form");if(!f)return;f.querySelectorAll("input").forEach(function(i){{if((i.placeholder||"").toLowerCase().includes("parrain")||(i.name||"").toLowerCase().includes("parrain")||(i.name||"").toLowerCase().includes("ref")){{i.style.display="none";i.required=false;}}}});var p=f.querySelector("input[type='password']");var em=f.querySelector("input[name='email'],input[type='email']");if(!p||!em)return;var w=document.createElement("div");w.innerHTML='<input type="password" name="confirm_password" placeholder="Confirmer le mot de passe" style="width:100%;margin:10px 0;padding:12px;border-radius:8px;border:1px solid #333;background:#18181b;color:#fff;"><div class="g-recaptcha" data-sitekey="6Le1BlcuAAAAAFOI_X7mn8PCb9pBWIaH6vMFkaI3" style="margin:10px 0;"></div>';p.parentNode.insertBefore(w,p.nextSibling);function maj(){{var isReg=em.offsetParent!==null;w.style.display=isReg?"block":"none";w.querySelector("input").required=isReg;}}maj();setInterval(maj,200);f.addEventListener("submit",function(e){{if(em.offsetParent!==null){{if(p.value!==w.querySelector("input").value){{e.preventDefault();alert("Les deux mots de passe sont différents !");return false;}}if(!grecaptcha.getResponse()){{e.preventDefault();alert("Veuillez cocher la case : Je ne suis pas un robot.");return false;}}}}}});}});</script>"""
        if "</body>" in html:
            html = html.replace("</body>", script_secu + "</body>")
            response.set_data(html)
    return response
@app.after_request
def cacher_code_parrain(response):
    if response.content_type and "text/html" in response.content_type:
        html = response.get_data(as_text=True)
        if "</body>" in html:
            html = html.replace("</body>", '<script>document.addEventListener("DOMContentLoaded",function(){document.querySelectorAll("input").forEach(function(i){if((i.placeholder||"").toLowerCase().includes("parrain")||(i.name||"").toLowerCase().includes("parrain")||(i.name||"").toLowerCase().includes("ref")){i.style.display="none";i.required=false;}});});</script></body>')
            response.set_data(html)
    return response
import json as json_mf

@app.before_request
def gerer_multi_fournisseurs():
    if not session.get("is_admin") and request.path != "/":
        return
    if session.get("is_admin") and request.method == "POST" and request.form.get("act") == "add_multi_provider":
        conn = get_db()
        nom = (request.form.get("mf_name") or "F1").strip().replace(":", "")
        url = (request.form.get("mf_url") or "").strip()
        key = (request.form.get("mf_key") or "").strip()
        marge = float(request.form.get("mf_margin") or 45)
        row = conn.execute("SELECT value FROM settings WHERE key='multi_providers'").fetchone()
        provs = json_mf.loads(row[0]) if row and row[0] else {}
        provs[nom] = {"url": url, "key": key}
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('multi_providers', ?)", (json_mf.dumps(provs),))
        cnt = 0
        try:
            srvs = req_google.post(url, data={"key": key, "action": "services"}, timeout=15).json()
            for s in srvs[:80]:
                cat = s.get("category") or "Autres"
                conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat,))
                cost = float(s.get("rate") or 1)
                price = round(cost * (1 + marge / 100), 2)
                api_id = f"{nom}:{s.get('service')}"
                conn.execute("INSERT INTO services (catalog, name, description, api_service_id, cost, price, dripfeed) VALUES (?,?,?,?,?,?,?)",
                             (cat, f"[{nom}] {s.get('name')}", s.get("desc") or "", api_id, cost, price, 1 if s.get("dripfeed") else 0))
                cnt += 1
            flash(f"✅ Fournisseur {nom} ajouté ({cnt} services importés) !")
        except Exception as e:
            flash(f"⚠️ Fournisseur {nom} sauvegardé, erreur import: {e}")
        conn.commit(); conn.close()
        return redirect(url_for("admin_panel"))

    if request.path == "/" and request.method == "POST" and session.get("user_id") and request.form.get("service_id"):
        conn = get_db()
        srv = conn.execute("SELECT * FROM services WHERE id=?", (request.form.get("service_id"),)).fetchone()
        if srv and ":" in str(srv["api_service_id"]):
            nom, real_id = str(srv["api_service_id"]).split(":", 1)
            row = conn.execute("SELECT value FROM settings WHERE key='multi_providers'").fetchone()
            provs = json_mf.loads(row[0]) if row and row[0] else {}
            if nom in provs:
                u = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
                qty = int(request.form.get("quantity") or 0)
                total = round((srv["price"] / 1000.0) * qty, 4)
                if u and u["balance"] >= total and qty > 0:
                    api_oid = "LOCAL"
                    try:
                        r = req_google.post(provs[nom]["url"], data={"key": provs[nom]["key"], "action": "add", "service": real_id, "link": request.form.get("link"), "quantity": qty}, timeout=15).json()
                        if r.get("order"): api_oid = str(r["order"])
                    except Exception: pass
                    conn.execute("UPDATE users SET balance = balance - ? WHERE id=?", (total, u["id"]))
                    conn.execute("INSERT INTO orders (user_id, service_name, link, quantity, price, cost, api_order_id, status) VALUES (?,?,?,?,?,?,?,?)",
                                 (u["id"], srv["name"], request.form.get("link"), qty, total, round((srv["cost"]/1000.0)*qty, 4), api_oid, "En cours"))
                    conn.commit(); conn.close()
                    flash(f"✅ Commande envoyée chez {nom} (#{api_oid}) !")
                    return redirect(url_for("index"))
        conn.close()
@app.after_request
def injecter_bloc_multi_fournisseurs(response):
    if "/admin/panel" in request.path and response.content_type and "text/html" in response.content_type:
        html = response.get_data(as_text=True)
        bloc = """<div style="background:#18181b;border:2px solid #3b82f6;border-radius:14px;padding:16px;margin:16px auto;max-width:650px;color:#fff;"><h3 style="margin-bottom:10px;color:#60a5fa;">🌐 Multi-Fournisseurs (Illimité : F1, F2, F3, F4...)</h3><form method="POST"><input type="hidden" name="act" value="add_multi_provider"><label>Nom court du fournisseur (ex: F1, F2, F3, F4)</label><input name="mf_name" placeholder="F1" required style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><label>URL API</label><input name="mf_url" placeholder="https://fournisseur.com" required style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><label>Clé API</label><input name="mf_key" required style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><label>Marge (%)</label><input name="mf_margin" value="45" type="number" style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><button type="submit" style="width:100%;padding:12px;margin-top:8px;background:#2563eb;color:#fff;font-weight:bold;border:none;border-radius:8px;cursor:pointer;">➕ Ajouter Fournisseur & Importer Services</button></form></div>"""
        if "</body>" in html:
            html = html.replace("</body>", bloc + "</body>")
            response.set_data(html)
    return response
@app.before_request
def gerer_mot_de_passe_admin():
    try:
        if session.get("is_admin") and request.method == "POST" and request.form.get("act") == "change_admin_pass":
            p1 = (request.form.get("new_admin_pass") or "").strip()
            p2 = (request.form.get("confirm_admin_pass") or "").strip()
            new_user = (request.form.get("new_admin_user") or "").strip()
            if len(p1) < 4 or p1 != p2:
                flash("⚠️ Mot de passe trop court (min 4) ou différent.")
                return redirect(url_for("admin_panel"))
            conn = get_db()
            cols = [c[1] for c in conn.execute("PRAGMA table_info(settings)").fetchall()]
            k_col, v_col = (cols[0], cols[1]) if len(cols) >= 2 else ("key", "value")
            conn.execute(f"INSERT OR REPLACE INTO settings ({k_col}, {v_col}) VALUES ('admin_pass', ?)", (p1,))
            if new_user:
                conn.execute(f"INSERT OR REPLACE INTO settings ({k_col}, {v_col}) VALUES ('admin_user', ?)", (new_user,))
            conn.commit(); conn.close()
            flash("✅ Mot de passe Admin mis à jour !")
            return redirect(url_for("admin_panel"))
        if request.path == "/admin" and request.method == "POST":
            cfg = get_cfg()
            saved_pass = cfg.get("admin_pass")
            if saved_pass:
                saved_user = cfg.get("admin_user") or "Kenalton"
                if (request.form.get("username") or "").strip() == saved_user and (request.form.get("password") or "").strip() == saved_pass:
                    session["is_admin"] = True
                    return redirect(url_for("admin_panel"))
                flash("Identifiants admin incorrects.", "error")
                return redirect(url_for("admin_login"))
    except Exception:
        pass

@app.after_request
def injecter_bloc_mdp_admin(response):
    if "/admin/panel" in request.path and response.content_type and "text/html" in response.content_type:
        html = response.get_data(as_text=True)
        bloc = """<div style="background:#18181b;border:2px solid #eab308;border-radius:14px;padding:16px;margin:16px auto 80px auto;max-width:650px;color:#fff;"><h3 style="margin-bottom:10px;color:#facc15;">🔐 Sécurité : Modifier le mot de passe Admin</h3><form method="POST"><input type="hidden" name="act" value="change_admin_pass"><label>Nouvel identifiant (laisser vide pour garder l'actuel)</label><input name="new_admin_user" placeholder="Ex: Kenalton" style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><label>Nouveau mot de passe Admin</label><input type="password" name="new_admin_pass" required style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><label>Confirmer le nouveau mot de passe</label><input type="password" name="confirm_admin_pass" required style="width:100%;padding:10px;margin:6px 0;border-radius:8px;background:#09090b;color:#fff;border:1px solid #333;"><button type="submit" style="width:100%;padding:12px;margin-top:8px;background:#eab308;color:#000;font-weight:bold;border:none;border-radius:8px;cursor:pointer;">🔒 Enregistrer le nouveau mot de passe</button></form></div>"""
        if "</body>" in html:
            html = html.replace("</body>", bloc + "</body>")
            response.set_data(html)
    return response
@app.after_request
def style_expert_viraldigboost(response):
    if request.path == "/" and session.get("user_id") and response.content_type and "text/html" in response.content_type:
        html = response.get_data(as_text=True)
        vdb_css = """<style>
        body{background:#f4f5f7!important;color:#111827!important;font-family:system-ui,-apple-system,sans-serif!important;padding-bottom:85px!important}
        body.vdb-dark{background:#0b0f19!important;color:#f8fafc!important}
        .vdb-hid{display:none!important}
        .vdb-nav{background:#111318;color:#fff;padding:10px 14px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:9999;box-shadow:0 2px 10px rgba(0,0,0,.3)}
        .vdb-brand{font-weight:900;font-size:19px;letter-spacing:.5px;color:#fff;display:flex;align-items:center;gap:6px}
        .vdb-brand span{color:#f59e0b}
        .vdb-toggle{background:#232732;border:none;border-radius:20px;padding:4px 8px;display:flex;align-items:center;gap:6px;cursor:pointer}
        .vdb-cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:12px;max-width:560px;margin:auto}
        .vdb-c{background:#fff;border-radius:14px;padding:12px;display:flex;align-items:center;gap:10px;box-shadow:0 2px 6px rgba(0,0,0,.05)}
        body.vdb-dark .vdb-c{background:#161b26;color:#fff}
        .vdb-ico{width:36px;height:36px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0}
        .vdb-nets{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0 12px 12px;max-width:560px;margin:auto}
        .vdb-nb{background:#181b22;border:1px solid #262a34;border-radius:10px;height:44px;display:flex;align-items:center;justify-content:center;cursor:pointer;transition:.2s}
        .vdb-nb.act{border-color:#f59e0b;box-shadow:0 0 0 2px rgba(245,158,11,.3)}
        .vdb-box{background:#fff;border-radius:16px;padding:14px;margin:0 12px;max-width:536px;box-shadow:0 2px 10px rgba(0,0,0,.05)}
        body.vdb-dark .vdb-box{background:#161b26;color:#fff}
        .vdb-tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
        .vdb-t1{background:linear-gradient(90deg,#f59e0b,#eab308);color:#fff;border:none;border-radius:10px;padding:10px;font-weight:700;font-size:13px}
        .vdb-t2{background:transparent;color:#d97706;border:1px solid #f59e0b;border-radius:10px;padding:10px;font-weight:700;font-size:13px;text-decoration:none;text-align:center}
        .vdb-inp{width:100%;padding:12px;border-radius:10px;border:none;background:#eff1f5;color:#111;font-size:14px;margin-bottom:12px;box-sizing:border-box}
        body.vdb-dark .vdb-inp{background:#0f131c;color:#fff;border:1px solid #2a303d}
        .vdb-lbl{font-weight:700;font-size:13px;margin-bottom:6px;display:block}
        #vdb-side{position:fixed;top:0;left:-290px;width:275px;height:100%;background:#111318;color:#fff;z-index:10001;transition:.3s;padding:16px;overflow-y:auto;box-shadow:5px 0 20px rgba(0,0,0,.6)}
        #vdb-side a{display:flex;align-items:center;gap:10px;color:#e5e7eb;padding:11px 12px;text-decoration:none;border-radius:10px;font-size:14px;font-weight:600;margin-bottom:3px}
        #vdb-side a.on{background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff}
        a[href*="wa.me"]{position:fixed!important;bottom:76px!important;right:14px!important;width:48px!important;height:48px!important;border-radius:50%!important;padding:0!important;display:flex!important;align-items:center!important;justify-content:center!important;font-size:0!important;background:#25d366!important;box-shadow:0 4px 12px rgba(37,211,102,.4)!important;z-index:9990!important}
        a[href*="wa.me"]::before{content:"💬";font-size:22px!important}
        </style>"""
        vdb_body = """<div id="vdb-side"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;"><b style="font-size:18px;color:#f59e0b;">🚀 LUKA-BOOST</b><button onclick="document.getElementById('vdb-side').style.left='-290px'" style="background:#ef4444;color:#fff;border:none;border-radius:50%;width:28px;height:28px;font-weight:bold;">✕</button></div><div style="border:1px solid #22c55e;border-radius:14px;padding:12px;text-align:center;margin-bottom:14px;background:#181b22;"><div style="width:58px;height:58px;border-radius:50%;background:linear-gradient(135deg,#f59e0b,#22c55e);margin:0 auto 8px;display:flex;align-items:center;justify-content:center;font-size:26px;">👤</div><div id="vdb-s-user" style="font-weight:800;margin-bottom:8px;">Client</div><div id="vdb-s-bal" style="background:linear-gradient(90deg,#f59e0b,#22c55e);padding:6px;border-radius:8px;font-weight:800;">$ 0.00</div></div><a href="/" class="on">🛒 Nouvelle commande</a><a href="#suivi" onclick="document.getElementById('vdb-side').style.left='-290px'">🕒 Historique des commandes</a><a href="#recharger" onclick="document.getElementById('vdb-side').style.left='-290px'">💰 Ajouter des fonds</a><a href="https://wa.me">💬 Support et Assistance</a><a href="#faq" onclick="document.getElementById('vdb-side').style.left='-290px'">❓ FAQ</a></div>"""
        vdb_js = """<script>document.addEventListener("DOMContentLoaded",function(){var oldTop=document.querySelector("header,nav,.navbar,.top-bar");if(oldTop)oldTop.classList.add("vdb-hid");var balTxt="$0.00";document.querySelectorAll("div,span,b").forEach(function(el){if(el.children.length===0&&el.textContent.includes("$")&&el.textContent.includes("FC")){balTxt=el.textContent.trim();if(el.parentElement)el.parentElement.classList.add("vdb-hid");}});var nav=document.createElement("div");nav.className="vdb-nav";nav.innerHTML='<button onclick="document.getElementById(\\'vdb-side\\').style.left=\\'0\\'" style="background:none;border:none;color:#fff;font-size:24px;">☰</button><div class="vdb-brand">🚀 <span>Luka</span>Boost</div><div style="display:flex;align-items:center;gap:8px;"><button class="vdb-toggle" onclick="document.body.classList.toggle(\\'vdb-dark\\')">🌙 <span style="background:#84cc16;border-radius:50%;padding:2px 4px;font-size:11px;">☀️</span></button><div style="width:32px;height:32px;border-radius:50%;background:#f59e0b;display:flex;align-items:center;justify-content:center;font-weight:bold;color:#000;">👤</div></div>';document.body.prepend(nav);document.getElementById("vdb-s-bal").textContent=balTxt;var svgs=[['instagram','<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E1306C" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1.5" fill="#E1306C"/></svg>'],['facebook','<svg width="20" height="20" viewBox="0 0 24 24" fill="#1877F2"><circle cx="12" cy="12" r="10"/><path d="M15 8h-2c-.6 0-1 .4-1 1v2h3l-.5 3H12v6H9v-6H7v-3h2V9c0-2.2 1.8-4 4-4h2v3z" fill="#fff"/></svg>'],['youtube','<svg width="22" height="22" viewBox="0 0 24 24" fill="#FF0000"><rect x="2" y="5" width="20" height="14" rx="4"/><polygon points="10,9 16,12 10,15" fill="#fff"/></svg>'],['twitter','<svg width="20" height="20" viewBox="0 0 24 24" fill="#1DA1F2"><path d="M22 5.8c-.7.3-1.5.5-2.4.6.9-.5 1.5-1.3 1.8-2.2-.8.5-1.7.8-2.6 1-.8-.8-1.9-1.3-3-1.3-2.3 0-4.1 1.8-4.1 4.1 0 .3 0 .6.1.9-3.4-.2-6.4-1.8-8.4-4.3-.4.6-.6 1.3-.6 2.1 0 1.4.7 2.7 1.8 3.4-.7 0-1.3-.2-1.9-.5v.1c0 2 1.4 3.6 3.3 4-.3.1-.7.1-1.1.1-.3 0-.5 0-.8-.1.5 1.6 2 2.8 3.8 2.8-1.4 1.1-3.2 1.8-5.1 1.8-.3 0-.7 0-1-.1 1.8 1.2 4 1.8 6.3 1.8 7.5 0 11.7-6.3 11.7-11.7v-.5c.8-.6 1.5-1.3 2-2.1z"/></svg>'],['spotify','<svg width="20" height="20" viewBox="0 0 24 24" fill="#1DB954"><circle cx="12" cy="12" r="10"/><path d="M7 10c3.5-1 7.5-.8 10.5.8M7.5 13c2.8-.8 6-.6 8.5.7M8 15.8c2.2-.6 4.6-.4 6.5.5" stroke="#000" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>'],['tiktok','<svg width="20" height="20" viewBox="0 0 24 24" fill="#ff0050"><path d="M16 3v9.5a4.5 4.5 0 1 1-4-4.47V11a1.5 1.5 0 1 0 1 1.41V3h3a4 4 0 0 0 4 4v3a7 7 0 0 1-4-1.29z"/></svg>'],['telegram','<svg width="20" height="20" viewBox="0 0 24 24" fill="#26A5E4"><circle cx="12" cy="12" r="10"/><path d="M17 8l-2 9-4-3-2 2v-3l6-5-7 4-2-1 10-3z" fill="#fff"/></svg>'],['linkedin','<svg width="20" height="20" viewBox="0 0 24 24" fill="#0A66C2"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 11v5M8 8v.01M12 16v-5c0-1.1.9-2 2-2s2 .9 2 2v5" stroke="#fff" stroke-width="2" fill="none"/></svg>'],['discord','<svg width="20" height="20" viewBox="0 0 24 24" fill="#5865F2"><rect x="3" y="5" width="18" height="14" rx="4"/><circle cx="9" cy="12" r="1.5" fill="#fff"/><circle cx="15" cy="12" r="1.5" fill="#fff"/></svg>'],['','<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>']];var netsHtml=svgs.map(function(s,i){return '<button type="button" class="vdb-nb'+(i===9?' act':'')+'" onclick="setVDBNet(\\''+s[0]+'\\',this)">'+s[1]+'</button>';}).join('');var wrap=document.createElement("div");wrap.innerHTML='<div class="vdb-cards"><div class="vdb-c"><div class="vdb-ico" style="background:#ffedd5;color:#ea580c;">👤</div><div><small style="color:#6b7280;font-size:11px;">Nom d\\'utilisateur</small><div style="font-weight:800;font-size:13px;">Client VIP</div></div></div><div class="vdb-c"><div class="vdb-ico" style="background:#dcfce7;color:#16a34a;">💵</div><div><small style="color:#6b7280;font-size:11px;">Solde</small><div style="font-weight:800;font-size:13px;">'+balTxt+'</div></div></div><div class="vdb-c"><div class="vdb-ico" style="background:#fef3c7;color:#d97706;">📦</div><div><small style="color:#6b7280;font-size:11px;">Commandes</small><div style="font-weight:800;font-size:13px;">Actif</div></div></div><div class="vdb-c"><div class="vdb-ico" style="background:#fce7f3;color:#db2777;">📢</div><div><small style="color:#6b7280;font-size:11px;">Annonce</small><a href="https://wa.me" style="display:inline-block;background:#22c55e;color:#fff;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;text-decoration:none;margin-top:2px;">Rejoindre →</a></div></div></div><div class="vdb-nets">'+netsHtml+'</div>';nav.after(wrap);var f=document.querySelector("form");if(f){var sel=f.querySelector("select");if(sel){var box=document.createElement("div");box.className="vdb-box";box.innerHTML='<div class="vdb-tabs"><button type="button" class="vdb-t1">🛒 Nouvelle commande</button><a href="#recharger" class="vdb-t2">💳 Ajouter des fonds</a></div><input id="vdb-q" class="vdb-inp" placeholder="🔍 Rechercher un service..."><label class="vdb-lbl">Catégorie</label><select id="vdb-cat" class="vdb-inp"></select><label class="vdb-lbl">Service</label>';f.parentNode.insertBefore(box,f);box.appendChild(f);var catSel=document.getElementById("vdb-cat");var cats=["Toutes les catégories"];Array.from(sel.options).forEach(function(o){var m=o.textContent.match(/\\[(.*?)\\]/);if(m&&cats.indexOf(m[1])===-1)cats.push(m[1]);});cats.forEach(function(c){var opt=document.createElement("option");opt.value=c;opt.textContent=c;catSel.appendChild(opt);});window.setVDBNet=function(net,btn){document.querySelectorAll(".vdb-nb").forEach(function(b){b.classList.remove("act");});if(btn)btn.classList.add("act");document.getElementById("vdb-q").value=net;filtrerAll();};function filtrerAll(){var q=document.getElementById("vdb-q").value.toLowerCase();var c=catSel.value.toLowerCase();var first=null;Array.from(sel.options).forEach(function(o){var t=o.textContent.toLowerCase();var ok=(!q||t.includes(q))&&(c==="toutes les catégories"||t.includes("["+c+"]"));o.style.display=ok?"":"none";if(ok&&!first)first=o;});if(first)sel.value=first.value;}catSel.addEventListener("change",filtrerAll);document.getElementById("vdb-q").addEventListener("input",filtrerAll);}}});</script>"""
        if "</head>" in html and "</body>" in html:
            html = html.replace("</head>", vdb_css + "</head>").replace("</body>", vdb_body + vdb_js + "</body>")
            response.set_data(html)
    return response





if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
  