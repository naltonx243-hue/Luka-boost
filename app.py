import os, sqlite3, uuid, base64, requests
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, jsonify, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_legend_pro_2027")
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024
DB_PATH = "lukaboost.db"

THEMES = {
    "emerald_pro": {"name": "01. Émeraude Pro (Défaut)", "bg": "#f8fafc", "card": "#ffffff", "text": "#0f172a", "muted": "#475569", "border": "#e2e8f0", "accent": "#10b981", "btn_txt": "#ffffff"},
    "gold_dark": {"name": "02. Or Royal & Noir", "bg": "#09090b", "card": "#141418", "text": "#f4f4f5", "muted": "#a1a1aa", "border": "#27272a", "accent": "#facc15", "btn_txt": "#000000"},
    "cyber_blue": {"name": "03. Cyber Bleu", "bg": "#060b19", "card": "#0f172a", "text": "#f8fafc", "muted": "#94a3b8", "border": "#1e293b", "accent": "#38bdf8", "btn_txt": "#000000"},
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
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0, spent REAL DEFAULT 0.0, country TEXT DEFAULT "CD", ref_code TEXT, referred_by TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS catalogs (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, hidden INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id TEXT, catalog TEXT, name TEXT, description TEXT DEFAULT "", avg_time TEXT DEFAULT "15 minutes", speed TEXT DEFAULT "Rapide", cost_rate REAL, sell_rate REAL, min_qty INTEGER DEFAULT 10, max_qty INTEGER DEFAULT 100000, drip_feed INTEGER DEFAULT 0, refill_days INTEGER DEFAULT 0, cancel_btn INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER, service_name TEXT, link TEXT, quantity INTEGER, is_drip INTEGER DEFAULT 0, drip_runs INTEGER DEFAULT 1, drip_interval INTEGER DEFAULT 60, charge REAL, provider_cost REAL DEFAULT 0.0, api_order_id TEXT, status TEXT DEFAULT "En cours", created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS deposits (id INTEGER PRIMARY KEY AUTOINCREMENT, tx_id TEXT UNIQUE, user_id INTEGER, amount_usd REAL, amount_local REAL, currency TEXT, operator TEXT, phone TEXT, method TEXT, status TEXT DEFAULT "En attente", created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, subject TEXT, message TEXT, reply TEXT DEFAULT "", status TEXT DEFAULT "Ouvert", created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS withdrawals (id INTEGER PRIMARY KEY AUTOINCREMENT, amount_usd REAL, destination TEXT, note TEXT, created_at TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS coupons (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, bonus_usd REAL, max_uses INTEGER DEFAULT 50, used_count INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)')
    defaults = {
        "site_name": "LUKA-BOOST", "logo_data": "", "theme": "emerald_pro",
        "announcement": "Bienvenue sur Luka-Boost ! Paiement Mobile Money direct 24h/24.",
        "community_link": "https://wa.me",
        "admin_user": "Kenalton", "admin_pass": "Km671234",
        "whatsapp": "243864636855", "support_email": "Lukaboost01@gmail.com",
        "usd_cdf": "2850", "profit_margin": "45", "maintenance": "0",
        "rank_bronze": "50", "rank_silver": "250", "rank_gold": "1000", "rank_reseller": "2500",
        "custom_css": "", "custom_js": "",
        "api_url": "", "api_key": "", "cinetpay_apikey": "", "cinetpay_site_id": "",
        "manual_numbers": "M-Pesa: +243 81 000 0000 | Airtel: +243 99 000 0000 | Orange: +243 89 000 0000"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (k, v) VALUES (?, ?)", (k, v))
    if c.execute("SELECT COUNT(*) FROM catalogs").fetchone()[0] == 0:
        for cat in ["TikTok", "Instagram", "Facebook", "YouTube", "Telegram", "WhatsApp", "Twitter (X)", "Spotify"]:
            c.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat,))
    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        demos = [
            ("101", "TikTok", "TikTok Vues Rapides [For You]", "Démarrage instantané 0-5 min. Idéal pour la viralité.", "5 minutes", "Ultra Rapide", 0.05, 0.25, 100, 1000000, 1, 30, 0),
            ("102", "TikTok", "TikTok Abonnés Haute Qualité", "Profils réels avec photo. Garantie 30 jours.", "18 minutes", "Rapide", 1.20, 2.50, 50, 50000, 1, 30, 1),
            ("201", "Instagram", "Instagram Followers Garantis", "Livraison progressive possible via Drip-Feed.", "12 minutes", "Rapide", 0.90, 1.95, 50, 100000, 1, 60, 1),
            ("301", "Facebook", "Facebook Abonnés & Likes Page", "Augmente la crédibilité de votre page pro.", "25 minutes", "Moyen", 1.10, 2.30, 50, 50000, 0, 30, 0),
            ("401", "YouTube", "YouTube Vues Haute Rétention", "Compatible monétisation YouTube.", "40 minutes", "Stable", 1.50, 3.10, 100, 100000, 1, 90, 0)
        ]
        c.executemany("INSERT INTO services (api_service_id, catalog, name, description, avg_time, speed, cost_rate, sell_rate, min_qty, max_qty, drip_feed, refill_days, cancel_btn) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", demos)
    conn.commit()
    conn.close()

init_db()
def get_cfg():
    conn = get_db()
    rows = conn.execute("SELECT k, v FROM settings").fetchall()
    conn.close()
    return {r["k"]: r["v"] for r in rows}

def get_user_rank(spent, cfg):
    s = float(spent or 0)
    if s >= float(cfg.get("rank_reseller", 2500)): return "RESELLER 👑"
    if s >= float(cfg.get("rank_gold", 1000)): return "GOLD ⭐"
    if s >= float(cfg.get("rank_silver", 250)): return "SILVER 💎"
    if s >= float(cfg.get("rank_bronze", 50)): return "BRONZE 🥉"
    return "NOUVEAU"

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
    if cfg.get("maintenance") == "1" and not session.get("is_admin"):
        return "<h2 style='text-align:center;margin-top:20vh;font-family:sans-serif'>🛠️ Maintenance en cours sur Luka-Boost. Revenez dans quelques minutes !</h2>"
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if not user: session.clear(); return redirect(url_for("login"))
    if request.method == "POST":
        act = request.form.get("form_type", "single")
        if act == "mass":
            lines = request.form.get("mass_lines", "").strip().splitlines()
            ok_cnt = 0
            for ln in lines:
                parts = [p.strip() for p in ln.split("|")]
                if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
                    srv = conn.execute("SELECT * FROM services WHERE id=?", (int(parts[0]),)).fetchone()
                    qty = int(parts[2])
                    if srv and srv["min_qty"] <= qty <= srv["max_qty"]:
                        charge = round((qty / 1000.0) * srv["sell_rate"], 4)
                        u_now = conn.execute("SELECT balance FROM users WHERE id=?", (user["id"],)).fetchone()
                        if u_now["balance"] >= charge:
                            conn.execute("UPDATE users SET balance=balance-?, spent=spent+? WHERE id=?", (charge, charge, user["id"]))
                            conn.execute("INSERT INTO orders (user_id,service_id,service_name,link,quantity,charge,provider_cost,api_order_id,status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                                         (user["id"], srv["id"], srv["name"], parts[1], qty, charge, round((qty/1000.0)*srv["cost_rate"], 4), "MASSE", "En cours", datetime.now().strftime("%d/%m %H:%M")))
                            ok_cnt += 1
            conn.commit(); flash(f"✅ {ok_cnt} commande(s) de masse lancée(s) !", "success")
        else:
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
                    conn.execute("UPDATE users SET balance=balance-?, spent=spent+? WHERE id=?", (charge, charge, user["id"]))
                    conn.execute("INSERT INTO orders (user_id,service_id,service_name,link,quantity,is_drip,drip_runs,drip_interval,charge,provider_cost,api_order_id,status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                 (user["id"], srv["id"], srv["name"], link, total_qty, use_drip, runs, interval, charge, pcost, api_oid, "En cours", datetime.now().strftime("%d/%m %H:%M")))
                    conn.commit(); flash(f"✅ Commande lancée ! Total: {total_qty} (-${charge:.2f})", "success")
                else: flash("❌ Solde insuffisant. Veuillez recharger.", "error")
            else: flash("❌ Vérifiez le lien et les limites Min/Max.", "error")
        conn.close(); return redirect(url_for("index"))
    catalogs = conn.execute("SELECT * FROM catalogs WHERE hidden=0 ORDER BY id").fetchall()
    services = conn.execute("SELECT * FROM services ORDER BY catalog, id").fetchall()
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()
    deposits = conn.execute("SELECT * FROM deposits WHERE user_id=? ORDER BY id DESC LIMIT 20", (user["id"],)).fetchall()
    tickets = conn.execute("SELECT * FROM tickets WHERE user_id=? ORDER BY id DESC LIMIT 15", (user["id"],)).fetchall()
    refs = conn.execute("SELECT COUNT(*) as c FROM users WHERE referred_by=?", (user["ref_code"],)).fetchone()["c"]
    conn.close()
    theme = THEMES.get(cfg.get("theme", "emerald_pro"), THEMES["emerald_pro"])
    rank = get_user_rank(user["spent"], cfg)
    return render_template_string(MAIN_HTML, user=user, rank=rank, cfg=cfg, theme=theme, catalogs=catalogs, services=services, orders=orders, deposits=deposits, tickets=tickets, countries=AFRICAN_COUNTRIES, refs=refs)

@app.route("/ticket", methods=["POST"])
@login_required
def create_ticket():
    subj = request.form.get("subject", "").strip(); msg = request.form.get("message", "").strip()
    if subj and msg:
        conn = get_db()
        conn.execute("INSERT INTO tickets (user_id, subject, message, status, created_at) VALUES (?,?,?,?,?)",
                     (session["user_id"], subj, msg, "Ouvert", datetime.now().strftime("%d/%m %H:%M")))
        conn.commit(); conn.close(); flash("✅ Ticket envoyé au support !", "success")
    return redirect(url_for("index"))

@app.route("/redeem", methods=["POST"])
@login_required
def redeem():
    code = request.form.get("coupon_code", "").strip().upper(); conn = get_db()
    cp = conn.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
    if cp and cp["used_count"] < cp["max_uses"]:
        conn.execute("UPDATE coupons SET used_count = used_count + 1 WHERE id=?", (cp["id"],))
        conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (cp["bonus_usd"], session["user_id"]))
        conn.commit(); flash(f"🎉 Code promo activé ! +${cp['bonus_usd']:.2f}", "success")
    else: flash("❌ Code promo invalide ou expiré.", "error")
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
    flash(f"✅ Dépôt {tx_id} ({amount_local} {c_obj['curr']}) enregistré !", "success")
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
    cfg = get_cfg(); theme = THEMES.get(cfg.get("theme", "emerald_pro"), THEMES["emerald_pro"])
    if request.method == "POST":
        action = request.form.get("action"); uname = request.form.get("username", "").strip(); pwd = request.form.get("password", "").strip(); conn = get_db()
        if action == "register":
            try:
                conn.execute("INSERT INTO users (username, email, password, balance, spent, country, ref_code, referred_by, created_at) VALUES (?,?,?,?,?,?,?,?,?)", (uname, request.form.get("email", ""), pwd, 0.0, 0.0, request.form.get("country", "CD"), "LUKA" + uuid.uuid4().hex[:5].upper(), request.form.get("ref", ""), datetime.now().strftime("%Y-%m-%d")))
                conn.commit(); session["user_id"] = conn.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()["id"]; conn.close(); return redirect(url_for("index"))
            except sqlite3.IntegrityError: flash("Ce nom d'utilisateur est déjà pris.", "error")
        else:
            u = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (uname, pwd)).fetchone()
            if u: session["user_id"] = u["id"]; conn.close(); return redirect(url_for("index"))
            flash("Identifiants incorrects.", "error")
        conn.close()
    conn = get_db()
    services = conn.execute("SELECT * FROM services ORDER BY catalog, id").fetchall()
    conn.close()
    return render_template_string(AUTH_HTML, countries=AFRICAN_COUNTRIES, cfg=cfg, theme=theme, services=services)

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
            for k in ["site_name", "theme", "announcement", "community_link", "whatsapp", "support_email", "maintenance", "rank_bronze", "rank_silver", "rank_gold", "rank_reseller", "custom_css", "custom_js"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            if request.form.get("clear_logo") == "1": conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('logo_data', '')")
            elif "logo_file" in request.files and request.files["logo_file"].filename:
                f = request.files["logo_file"]; b64 = base64.b64encode(f.read()).decode("utf-8")
                conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('logo_data', ?)", (f"data:{f.mimetype or 'image/png'};base64,{b64}",))
            conn.commit(); flash("✅ Identité, Thème & Paramètres sauvegardés !", "success")
        elif act == "save_cinetpay":
            for k in ["cinetpay_apikey", "cinetpay_site_id", "usd_cdf", "manual_numbers"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            conn.commit(); flash("✅ CinetPay & Taux sauvegardés !", "success")
        elif act == "save_provider":
            for k in ["api_url", "api_key", "profit_margin"]:
                if k in request.form: conn.execute("INSERT OR REPLACE INTO settings (k, v) VALUES (?, ?)", (k, request.form[k].strip()))
            conn.commit(); flash("✅ API Fournisseur enregistrée !", "success")
        elif act == "add_catalog":
            cname = request.form.get("cat_name", "").strip()
            if cname: conn.execute("INSERT OR IGNORE INTO catalogs (name, hidden) VALUES (?, ?)", (cname, 1 if request.form.get("hidden") == "1" else 0)); conn.commit(); flash("✅ Catégorie ajoutée !", "success")
        elif act == "add_service":
            cat_val = request.form.get("catalog", "TikTok").strip()
            conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat_val,))
            conn.execute("INSERT INTO services (api_service_id, catalog, name, description, avg_time, speed, cost_rate, sell_rate, min_qty, max_qty, drip_feed, refill_days, cancel_btn) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (request.form.get("api_sid", "101"), cat_val, request.form.get("name", "").strip(), request.form.get("description", ""), request.form.get("avg_time", "15 minutes"), request.form.get("speed", "Rapide"),
                          float(request.form.get("cost_rate", 0)), float(request.form.get("sell_rate", 1)), int(request.form.get("min_qty", 10)), int(request.form.get("max_qty", 100000)),
                          1 if request.form.get("drip_feed") == "1" else 0, int(request.form.get("refill_days", 0)), 1 if request.form.get("cancel_btn") == "1" else 0))
            conn.commit(); flash("✅ Service ajouté et publié en direct !", "success")
        elif act == "edit_service":
            conn.execute("UPDATE services SET sell_rate=?, description=?, avg_time=?, drip_feed=?, refill_days=?, cancel_btn=? WHERE id=?",
                         (float(request.form.get("sell_rate", 1)), request.form.get("description", ""), request.form.get("avg_time", "15 minutes"),
                          1 if request.form.get("drip_feed") == "1" else 0, int(request.form.get("refill_days", 0)), 1 if request.form.get("cancel_btn") == "1" else 0, request.form.get("sid")))
            conn.commit(); flash("✅ Service mis à jour !", "success")
        elif act == "del_service":
            conn.execute("DELETE FROM services WHERE id=?", (request.form.get("sid"),)); conn.commit(); flash("Service supprimé.", "success")
        elif act == "bulk_margin":
            m = 1 + (float(request.form.get("new_margin", 45)) / 100.0)
            conn.execute("UPDATE services SET sell_rate = ROUND(cost_rate * ?, 3) WHERE cost_rate > 0", (m,))
            conn.commit(); flash(f"✅ Tous les prix recalculés avec +{request.form.get('new_margin')}% !", "success")
        elif act == "import_api":
            if cfg.get("api_url") and cfg.get("api_key"):
                try:
                    srvs = requests.post(cfg["api_url"], data={"key": cfg["api_key"], "action": "services"}, timeout=15).json()
                    margin = 1 + (float(cfg.get("profit_margin", 45)) / 100.0); cnt = 0
                    for s in srvs[:80]:
                        cost = float(s.get("rate", 1.0)); sell = round(cost * margin, 3); cat = str(s.get("category", "Autres"))[:30]
                        conn.execute("INSERT OR IGNORE INTO catalogs (name) VALUES (?)", (cat,))
                        conn.execute("INSERT INTO services (api_service_id, catalog, name, description, cost_rate, sell_rate, min_qty, max_qty, drip_feed, refill_days) VALUES (?,?,?,?,?,?,?,?,?,?)",
                                     (str(s.get("service")), cat, s.get("name", "Service"), f"Importé ({cat})", cost, sell, int(s.get("min", 10)), int(s.get("max", 100000)), 1 if s.get("dripfeed") else 0, 30 if s.get("refill") else 0))
                        cnt += 1
                    conn.commit(); flash(f"✅ {cnt} services importés avec succès !", "success")
                except Exception as e: flash(f"Erreur API : {e}", "error")
        elif act == "approve_dep":
            did = request.form.get("dep_id"); dep = conn.execute("SELECT * FROM deposits WHERE id=?", (did,)).fetchone()
            if dep and dep["status"] != "Validé":
                conn.execute("UPDATE deposits SET status='Validé' WHERE id=?", (did,))
                conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
                conn.commit(); flash("✅ Dépôt validé et crédité !", "success")
        elif act == "reply_ticket":
            conn.execute("UPDATE tickets SET reply=?, status='Répondu' WHERE id=?", (request.form.get("reply", ""), request.form.get("tid")))
            conn.commit(); flash("✅ Réponse envoyée au client !", "success")
        elif act == "withdraw":
            w_amt = float(request.form.get("w_amount", 0))
            if w_amt > 0:
                conn.execute("INSERT INTO withdrawals (amount_usd, destination, note, created_at) VALUES (?,?,?,?)", (w_amt, request.form.get("w_dest", ""), "Retrait", datetime.now().strftime("%d/%m/%Y %H:%M")))
                conn.commit(); flash(f"💸 Retrait de ${w_amt:.2f} enregistré !", "success")
        elif act == "add_coupon":
            conn.execute("INSERT OR REPLACE INTO coupons (code, bonus_usd, max_uses) VALUES (?,?,?)", (request.form.get("code", "").strip().upper(), float(request.form.get("bonus", 1)), 50))
            conn.commit(); flash("✅ Code promo créé !", "success")
        elif act == "credit_user":
            conn.execute("UPDATE users SET balance = balance + ? WHERE username=?", (float(request.form.get("add_usd", 0)), request.form.get("target_user", "").strip()))
            conn.commit(); flash("✅ Solde client mis à jour.", "success")
        return redirect(url_for("admin_panel"))
    total_collected = conn.execute("SELECT COALESCE(SUM(amount_usd),0) as s FROM deposits WHERE status='Validé'").fetchone()["s"]
    total_sales = conn.execute("SELECT COALESCE(SUM(charge),0) as s FROM orders").fetchone()["s"]
    total_cost = conn.execute("SELECT COALESCE(SUM(provider_cost),0) as s FROM orders").fetchone()["s"]
    total_withdrawn = conn.execute("SELECT COALESCE(SUM(amount_usd),0) as s FROM withdrawals").fetchone()["s"]
    net_profit = round(total_sales - total_cost, 3); avail_profit = round(net_profit - total_withdrawn, 3)
    catalogs = conn.execute("SELECT * FROM catalogs ORDER BY id").fetchall()
    services = conn.execute("SELECT * FROM services ORDER BY id DESC").fetchall()
    deposits = conn.execute("SELECT d.*, u.username FROM deposits d LEFT JOIN users u ON d.user_id=u.id ORDER BY d.id DESC LIMIT 20").fetchall()
    tickets = conn.execute("SELECT t.*, u.username FROM tickets t LEFT JOIN users u ON t.user_id=u.id ORDER BY t.id DESC LIMIT 15").fetchall()
    users_cnt = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    orders_cnt = conn.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]
    conn.close()
    return render_template_string(ADMIN_HTML, cfg=cfg, themes=THEMES, total_collected=total_collected, total_sales=total_sales, total_cost=total_cost, net_profit=net_profit, avail_profit=avail_profit, total_withdrawn=total_withdrawn, catalogs=catalogs, services=services, deposits=deposits, tickets=tickets, users_cnt=users_cnt, orders_cnt=orders_cnt)
MAIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ cfg.site_name }} | Tableau de Bord</title>
<style>
:root{--bg:{{ theme.bg }};--card:{{ theme.card }};--text:{{ theme.text }};--muted:{{ theme.muted }};--border:{{ theme.border }};--accent:{{ theme.accent }};--btntxt:{{ theme.btn_txt }}}
body.light-override{--bg:#f8fafc;--card:#ffffff;--text:#0f172a;--muted:#475569;--border:#e2e8f0}
body.dark-override{--bg:#09090b;--card:#141418;--text:#f4f4f5;--muted:#a1a1aa;--border:#27272a}
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:var(--bg);color:var(--text);padding-bottom:40px;min-height:100vh;transition:.25s}
.topbar{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:var(--card);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:80}
.menu-btn{background:none;border:none;color:var(--text);font-size:1.6rem;cursor:pointer;padding:2px 6px}
.brand{display:flex;align-items:center;gap:8px;font-weight:900;font-size:1.2rem;color:var(--accent)}
.brand img{height:32px;border-radius:8px}
.top-right{display:flex;align-items:center;gap:10px}
.mode-pill{display:flex;align-items:center;gap:6px;background:linear-gradient(90deg,#1e293b,#22c55e);padding:4px 8px;border-radius:20px;cursor:pointer;border:none;color:#fff;font-size:.8rem}
.avatar-badge{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,#f59e0b,#10b981);color:#fff;font-weight:900;display:flex;align-items:center;justify-content:center;font-size:.9rem}
.sidebar{position:fixed;top:0;left:-290px;width:280px;height:100vh;background:#111317;color:#f4f4f5;z-index:120;transition:.3s;padding:16px;overflow-y:auto;box-shadow:4px 0 25px rgba(0,0,0,.6)}
.sidebar.open{left:0}
.overlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:110}
.overlay.open{display:block}
.prof-box{border:1px solid #27272a;border-radius:16px;padding:16px;text-align:center;position:relative;overflow:hidden;margin-bottom:14px;background:#181a20}
.rank-ribbon{position:absolute;top:12px;right:-28px;background:#22c55e;color:#000;font-weight:900;font-size:.65rem;padding:3px 30px;transform:rotate(45deg)}
.bal-bar{margin-top:10px;padding:10px;border-radius:10px;background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff;font-weight:900;font-size:1.05rem}
.s-item{display:flex;align-items:center;gap:10px;width:100%;padding:11px 12px;border:none;background:none;color:#e2e8f0;font-size:.9rem;font-weight:600;border-radius:10px;cursor:pointer;text-align:left;margin-bottom:4px;text-decoration:none}
.s-item.active,.s-item:hover{background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff;font-weight:800}
.container{max-width:650px;margin:0 auto;padding:14px}
.kpi-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}
.kpi-box{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:12px;display:flex;align-items:center;gap:10px}
.kpi-ico{width:38px;height:38px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.2rem;background:color-mix(in srgb,var(--accent) 15%,transparent)}
.net-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:14px}
.net-btn{background:#14171d;border:2px solid transparent;border-radius:12px;padding:10px 4px;color:#fff;font-size:.7rem;font-weight:700;display:flex;flex-direction:column;align-items:center;gap:4px;cursor:pointer}
.net-btn.active{border-color:#22c55e;background:#1e293b}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px;margin-bottom:14px}
.sub-tabs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
.sub-tabs button{padding:11px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text);font-weight:800;cursor:pointer}
.sub-tabs button.act{background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff;border:none}
label{display:block;font-size:.82rem;color:var(--muted);margin:10px 0 5px;font-weight:700}
select,input,textarea{width:100%;padding:12px;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text);font-size:.95rem}
.btn-grad{width:100%;padding:14px;border:none;border-radius:12px;background:linear-gradient(90deg,#f59e0b,#22c55e);color:#fff;font-weight:900;font-size:1rem;cursor:pointer;margin-top:14px}
.tab{display:none}.tab.active{display:block}
.pay-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.pay-tile{background:#fff;color:#0f172a;border:2px solid #e2e8f0;border-radius:14px;padding:14px 10px;text-align:center;cursor:pointer;position:relative;transition:.2s}
.pay-tile.sel{border-color:#22c55e;box-shadow:0 0 0 3px rgba(34,197,94,.2)}
.pay-tag{position:absolute;top:6px;right:6px;background:#dcfce7;color:#15803d;font-size:.6rem;font-weight:800;padding:2px 6px;border-radius:6px}
.wa-float{position:fixed;right:14px;bottom:18px;background:#25D366;color:#fff;width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(0,0,0,.4);z-index:90;text-decoration:none;font-size:1.5rem}
</style>{{ cfg.custom_css|safe }}</head><body>
<div class="overlay" id="ov" onclick="toggleMenu()"></div>
<aside class="sidebar" id="sb">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
    <strong style="color:#22c55e;font-size:1.1rem">{{ cfg.site_name }}</strong>
    <button onclick="toggleMenu()" style="background:#ef4444;color:#fff;border:none;width:28px;height:28px;border-radius:50%;font-weight:900">✕</button>
  </div>
  <div class="prof-box">
    <div class="rank-ribbon">{{ rank }}</div>
    <div class="avatar-badge" style="width:56px;height:56px;font-size:1.4rem;margin:0 auto 8px">{{ user.username[:1]|upper }}</div>
    <strong>{{ user.username }}</strong>
    <div class="bal-bar">${{ '%.2f'|format(user.balance) }}</div>
  </div>
  <button class="s-item active" onclick="goTab('t-order',this)">🛒 Nouvelle commande</button>
  <button class="s-item" onclick="goTab('t-mass',this)">📋 Commande de masse</button>
  <button class="s-item" onclick="goTab('t-orders',this)">🕒 Historique commandes</button>
  <button class="s-item" onclick="goTab('t-services',this)">📦 Liste des Services</button>
  <button class="s-item" onclick="goTab('t-deposit',this)">💳 Ajouter des fonds</button>
  <button class="s-item" onclick="goTab('t-tickets',this)">🎧 Support & Tickets ({{ tickets|length }})</button>
  <button class="s-item" onclick="goTab('t-aff',this)">🤝 Parrainez & Gagnez 5%</button>
  <button class="s-item" onclick="goTab('t-api',this)">📡 API Revendeur</button>
  <a class="s-item" href="/logout" style="color:#f87171;margin-top:10px">🚪 Déconnexion</a>
</aside>

<div class="topbar">
  <div style="display:flex;align-items:center;gap:8px">
    <button class="menu-btn" onclick="toggleMenu()">☰</button>
    <div class="brand">{% if cfg.logo_data %}<img src="{{ cfg.logo_data }}">{% endif %}<span>{{ cfg.site_name }}</span></div>
  </div>
  <div class="top-right">
    <button class="mode-pill" onclick="toggleMode()">🌙 ☀️</button>
    <div class="avatar-badge">{{ user.username[:1]|upper }}</div>
  </div>
</div>

<div class="container">
  {% with msgs = get_flashed_messages() %}{% for m in msgs %}<div class="card" style="border-color:#22c55e;color:#22c55e;font-weight:800;padding:12px">{{ m }}</div>{% endfor %}{% endwith %}

  <div class="kpi-grid">
    <div class="kpi-box"><div class="kpi-ico">👤</div><div><small style="color:var(--muted)">Utilisateur</small><br><strong>{{ user.username }}</strong></div></div>
    <div class="kpi-box"><div class="kpi-ico">💰</div><div><small style="color:var(--muted)">Solde</small><br><strong>${{ '%.2f'|format(user.balance) }}</strong></div></div>
    <div class="kpi-box"><div class="kpi-ico">📦</div><div><small style="color:var(--muted)">Commandes</small><br><strong>{{ orders|length }}</strong></div></div>
    <div class="kpi-box"><div class="kpi-ico">📢</div><div><small style="color:var(--muted)">Annonce</small><br><a href="{{ cfg.community_link }}" target="_blank" style="background:#22c55e;color:#fff;padding:3px 10px;border-radius:6px;font-size:.75rem;text-decoration:none;font-weight:800">Rejoindre →</a></div></div>
  </div>

  <div class="net-grid">
    <button class="net-btn active" onclick="pickNet('ALL',this)">🌐<span>Tous</span></button>
    <button class="net-btn" onclick="pickNet('TikTok',this)">🎵<span>TikTok</span></button>
    <button class="net-btn" onclick="pickNet('Instagram',this)">📸<span>Instagram</span></button>
    <button class="net-btn" onclick="pickNet('Facebook',this)">📘<span>Facebook</span></button>
    <button class="net-btn" onclick="pickNet('YouTube',this)">▶️<span>YouTube</span></button>
    <button class="net-btn" onclick="pickNet('Telegram',this)">✈️<span>Telegram</span></button>
    <button class="net-btn" onclick="pickNet('WhatsApp',this)">💬<span>WhatsApp</span></button>
    <button class="net-btn" onclick="pickNet('Twitter (X)',this)">🐦<span>Twitter</span></button>
  </div>

  <div id="t-order" class="tab active">
    <div class="card">
      <div class="sub-tabs">
        <button type="button" class="act">🛒 Nouvelle commande</button>
        <button type="button" onclick="goTab('t-deposit')">💳 Ajouter des fonds</button>
      </div>
      <input type="text" id="srvSearch" placeholder="🔍 Rechercher un service..." oninput="searchSrv()" style="margin-bottom:8px">
      <form method="POST">
        <input type="hidden" name="form_type" value="single">
        <label>Service</label>
        <select name="service_id" id="srvSelect" onchange="calcPrice()">
          {% for s in services %}<option value="{{ s.id }}" data-cat="{{ s.catalog }}" data-rate="{{ s.sell_rate }}" data-min="{{ s.min_qty }}" data-max="{{ s.max_qty }}" data-desc="{{ s.description }}" data-avg="{{ s.avg_time }}" data-drip="{{ s.drip_feed }}">[#{{ s.id }}] {{ s.name }} — ${{ '%.2f'|format(s.sell_rate) }}/1k</option>{% endfor %}
        </select>
        <label>Temps moyen (Average time)</label>
        <input type="text" id="avgBox" value="15 minutes" readonly style="opacity:.8">
        <div id="srvDesc" style="margin-top:8px;padding:10px;border-radius:10px;background:var(--bg);border-left:3px solid #22c55e;font-size:.82rem;color:var(--muted)"></div>
        <label>Lien (Link)</label><input type="url" name="link" placeholder="https://..." required>
        <label>Quantité (<span id="minmax">Min 10 - Max 100000</span>)</label><input type="number" name="quantity" id="qtyInput" value="1000" oninput="calcPrice()" required>
        <div id="dripSection" style="display:none;margin-top:10px;padding:10px;border:1px dashed #22c55e;border-radius:10px">
          <label style="margin:0;display:flex;align-items:center;gap:8px"><input type="checkbox" name="use_drip" id="useDrip" value="1" style="width:auto" onchange="calcPrice()"> 💧 Activer Drip-Feed</label>
          <div id="dripInputs" style="display:none;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
            <div><label>Passages</label><input type="number" name="drip_runs" id="dripRuns" value="2" min="2" oninput="calcPrice()"></div>
            <div><label>Intervalle (min)</label><input type="number" name="drip_interval" value="60" min="5"></div>
          </div>
        </div>
        <label>Frais</label>
        <input type="text" id="totalDisplay" value="$ 0.00 (0 FC)" readonly style="font-weight:900;color:#22c55e">
        <button class="btn-grad" type="submit">Soumettre</button>
      </form>
    </div>
  </div>
  <div id="t-deposit" class="tab">
    <div class="card">
      <h3>⚡ Mobile Money Direct USSD Push (RDC & Afrique)</h3>
      <div class="pay-grid">
        <div class="pay-tile sel" onclick="pickOp('CD','M-Pesa',this)"><span class="pay-tag">DIRECT</span><strong style="color:#e11d48;font-size:1.1rem">M-Pesa</strong><br><small>Vodacom RDC</small></div>
        <div class="pay-tile" onclick="pickOp('CD','Airtel Money',this)"><span class="pay-tag">DIRECT</span><strong style="color:#dc2626;font-size:1.1rem">Airtel Money</strong><br><small>Airtel RDC</small></div>
        <div class="pay-tile" onclick="pickOp('CD','Orange Money',this)"><span class="pay-tag">DIRECT</span><strong style="color:#f97316;font-size:1.1rem">Orange Money</strong><br><small>Orange RDC</small></div>
        <div class="pay-tile" onclick="pickOp('CD','Illicocash',this)"><span class="pay-tag">DIRECT</span><strong style="color:#ca8a04;font-size:1.1rem">Illicocash</strong><br><small>Rawbank RDC</small></div>
        <div class="pay-tile" onclick="pickOp('CI','MTN MoMo',this)"><span class="pay-tag">AFRIQUE</span><strong style="color:#eab308;font-size:1.1rem">MTN MoMo</strong><br><small>Direct USSD Push</small></div>
        <div class="pay-tile" onclick="pickOp('CI','Wave',this)"><span class="pay-tag">AFRIQUE</span><strong style="color:#0284c7;font-size:1.1rem">Wave</strong><br><small>Sans frais</small></div>
      </div>
      <form method="POST" action="/deposit" style="margin-top:12px">
        <label>Pays</label><select name="country" id="cSelect" onchange="updateOps()">{% for c in countries %}<option value="{{ c.code }}" data-curr="{{ c.curr }}" data-rate="{{ c.rate }}" data-dial="{{ c.dial }}" data-ops="{{ c.ops|join(',') }}" {% if c.code=='CD' %}selected{% endif %}>{{ c.name }} ({{ c.curr }})</option>{% endfor %}</select>
        <label>Opérateur</label><select name="operator" id="opSelect"></select>
        <label>Numéro Mobile Money</label><input type="tel" name="phone" id="phoneInput" value="+243" required>
        <label>Montant ($ USD)</label><input type="number" step="0.5" min="1" name="amount_usd" id="depUsd" value="5" oninput="calcDep()" required>
        <div style="margin-top:10px;padding:10px;background:var(--bg);border-radius:10px;text-align:center">Total à payer : <strong style="color:#22c55e" id="depLocal">14 250 CDF</strong></div>
        <button class="btn-grad" type="submit">Payer Maintenant</button>
      </form>
      <p style="margin-top:10px;font-size:.78rem;color:var(--muted)">Numéros manuels : {{ cfg.manual_numbers }}</p>
      <form method="POST" action="/redeem" style="display:flex;gap:8px;margin-top:12px"><input name="coupon_code" placeholder="🎁 Code Promo" required><button class="btn-grad" style="width:auto;margin:0;padding:0 16px">OK</button></form>
    </div>
    <div class="card"><h4>Historique des Dépôts</h4>{% for d in deposits %}<div style="padding:8px 0;border-bottom:1px solid var(--border);font-size:.84rem"><strong>{{ d.tx_id }}</strong> — ${{ '%.2f'|format(d.amount_usd) }} ({{ d.operator }}) • <strong>{{ d.status }}</strong></div>{% else %}<p style="color:var(--muted)">Aucun dépôt.</p>{% endfor %}</div>
  </div>

  <div id="t-mass" class="tab"><div class="card"><h3>📋 Commande de Masse</h3><p style="font-size:.82rem;color:var(--muted);margin:6px 0">Format : <code>ID_Service | Lien | Quantité</code> (1 par ligne)</p><form method="POST"><input type="hidden" name="form_type" value="mass"><textarea name="mass_lines" rows="6" placeholder="1 | https://tiktok.com... | 1000" required></textarea><button class="btn-grad" type="submit">Lancer Toutes les Commandes</button></form></div></div>
  <div id="t-orders" class="tab"><div class="card"><h3>🕒 Historique des Commandes</h3>{% for o in orders %}<div style="padding:10px 0;border-bottom:1px solid var(--border);font-size:.85rem"><strong>#{{ o.id }} {{ o.service_name }}</strong><br><span style="color:var(--muted)">Qté: {{ o.quantity }} • ${{ '%.2f'|format(o.charge) }} • <strong>{{ o.status }}</strong></span></div>{% else %}<p style="color:var(--muted)">Aucune commande.</p>{% endfor %}</div></div>
  <div id="t-services" class="tab"><div class="card"><h3>📦 Catalogue Complet des Services</h3>{% for s in services %}<div style="padding:10px 0;border-bottom:1px solid var(--border);font-size:.84rem"><strong>[#{{ s.id }}] {{ s.name }}</strong> <span style="background:#dcfce7;color:#15803d;padding:2px 6px;border-radius:6px;font-size:.72rem">${{ '%.2f'|format(s.sell_rate) }}/1k</span><br><small style="color:var(--muted)">{{ s.catalog }} • Min {{ s.min_qty }} - Max {{ s.max_qty }} • ⏱️ {{ s.avg_time }}</small></div>{% endfor %}</div></div>
  <div id="t-tickets" class="tab"><div class="card"><h3>🎧 Support & Assistance Client</h3><form method="POST" action="/ticket"><label>Sujet</label><input name="subject" placeholder="Ex: Problème commande #12" required><label>Message</label><textarea name="message" rows="3" required></textarea><button class="btn-grad" type="submit">Envoyer le Ticket</button></form>{% for t in tickets %}<div style="margin-top:10px;padding:10px;background:var(--bg);border-radius:10px;font-size:.84rem"><strong>{{ t.subject }}</strong> ({{ t.status }})<p>{{ t.message }}</p>{% if t.reply %}<p style="color:#22c55e;margin-top:4px"><strong>Admin :</strong> {{ t.reply }}</p>{% endif %}</div>{% endfor %}</div></div>
  <div id="t-aff" class="tab"><div class="card"><h3>🤝 Parrainez & Gagnez 5 %</h3><p style="color:var(--muted);margin:8px 0">Partagez votre code et recevez 5 % sur chaque dépôt de vos filleuls.</p><input type="text" value="{{ user.ref_code }}" readonly><p style="margin-top:8px">Filleuls inscrits : <strong>{{ refs }}</strong></p></div></div>
  <div id="t-api" class="tab"><div class="card"><h3>📡 Documentation API Revendeur</h3><p style="font-size:.84rem;color:var(--muted);margin:8px 0">Connectez votre propre panneau SMM à {{ cfg.site_name }}.</p><input value="{{ request.url_root }}api/v2" readonly></div></div>
</div>

<a class="wa-float" href="https://wa.me{{ cfg.whatsapp }}?text=Bonjour%20{{ cfg.site_name }}" target="_blank">💬</a>
<script>
const cdfRate={{ cfg.usd_cdf|float }};
function toggleMenu(){document.getElementById('sb').classList.toggle('open');document.getElementById('ov').classList.toggle('open');}
function toggleMode(){document.body.classList.toggle('dark-override');}
function goTab(id,btn){document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));document.getElementById(id).classList.add('active');if(btn){document.querySelectorAll('.s-item').forEach(x=>x.classList.remove('active'));btn.classList.add('active');}if(document.getElementById('sb').classList.contains('open'))toggleMenu();}
function pickNet(cat,el){document.querySelectorAll('.net-btn').forEach(b=>b.classList.remove('active'));el.classList.add('active');const s=document.getElementById('srvSelect');let f=null;for(let o of s.options){const ok=(cat==='ALL'||o.dataset.cat===cat);o.style.display=ok?'':'none';if(ok&&!f)f=o;}if(f){s.value=f.value;calcPrice();}}
function searchSrv(){const q=document.getElementById('srvSearch').value.toLowerCase(),s=document.getElementById('srvSelect');let f=null;for(let o of s.options){const ok=o.text.toLowerCase().includes(q);o.style.display=ok?'':'none';if(ok&&!f)f=o;}if(f){s.value=f.value;calcPrice();}}
function calcPrice(){const s=document.getElementById('srvSelect'),o=s.options[s.selectedIndex];if(!o)return;document.getElementById('srvDesc').innerText=o.dataset.desc||"Service garanti.";document.getElementById('avgBox').value=o.dataset.avg||"15 minutes";document.getElementById('minmax').innerText=`Min ${o.dataset.min} - Max ${o.dataset.max}`;const dOk=o.dataset.drip==="1";document.getElementById('dripSection').style.display=dOk?'block':'none';if(!dOk)document.getElementById('useDrip').checked=false;const dOn=document.getElementById('useDrip').checked;document.getElementById('dripInputs').style.display=dOn?'grid':'none';const r=dOn?Math.max(1,parseInt(document.getElementById('dripRuns').value||1)):1;const q=parseInt(document.getElementById('qtyInput').value||0)*r;const u=(q/1000)*parseFloat(o.dataset.rate||0);document.getElementById('totalDisplay').value=`$ ${u.toFixed(2)} (${Math.round(u*cdfRate).toLocaleString()} FC)`;}
function pickOp(cc,op,el){
  document.querySelectorAll('.pay-tile').forEach(x=>x.classList.remove('sel'));
  el.classList.add('sel');
  document.getElementById('cSelect').value=cc;
  updateOps();
  document.getElementById('opSelect').value=op;
}
function updateOps(){
  const o=document.getElementById('cSelect').options[document.getElementById('cSelect').selectedIndex];
  document.getElementById('opSelect').innerHTML=(o.dataset.ops||'').split(',').map(x=>`<option value="${x}">${x}</option>`).join('');
  document.getElementById('phoneInput').value=o.dataset.dial;
  calcDep();
}
function calcDep(){
  const o=document.getElementById('cSelect').options[document.getElementById('cSelect').selectedIndex];
  const u=parseFloat(document.getElementById('depUsd').value||0);
  const r=o.value==='CD'?cdfRate:parseFloat(o.dataset.rate||1);
  document.getElementById('depLocal').innerText=`${Math.round(u*r).toLocaleString()} ${o.dataset.curr}`;
}
calcPrice();updateOps();
</script>{{ cfg.custom_js|safe }}</body></html>"""
AUTH_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ cfg.site_name }} | Fournisseur SMM Panel Fiable & Ultra-Rapide</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif}
body{background:#f8fafc;color:#0f172a;line-height:1.5}
.nav-top{background:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e2e8f0;position:sticky;top:0;z-index:50}
.brand{display:flex;align-items:center;gap:8px;font-weight:900;font-size:1.3rem;color:#0f172a}
.brand img{height:34px;border-radius:8px}
.wrap{max-width:540px;margin:0 auto;padding:18px 16px}
.pill-badge{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid #dcfce7;color:#15803d;padding:6px 14px;border-radius:30px;font-size:.75rem;font-weight:800;margin-bottom:14px;box-shadow:0 2px 8px rgba(0,0,0,.04)}
.hero-title{font-size:2rem;font-weight:900;line-height:1.15;margin-bottom:12px}
.hero-title span{color:#22c55e}
.hero-sub{color:#475569;font-size:.95rem;margin-bottom:16px}
.perk{display:flex;align-items:center;gap:10px;font-weight:700;font-size:.9rem;margin-bottom:10px}
.btn-green{display:block;width:100%;padding:15px;border:none;border-radius:30px;background:#4ade80;color:#fff;font-weight:900;font-size:1rem;text-align:center;text-decoration:none;cursor:pointer;margin-bottom:10px}
.btn-dark{display:block;width:100%;padding:15px;border:none;border-radius:30px;background:#0f172a;color:#fff;font-weight:800;font-size:1rem;text-align:center;text-decoration:none;margin-bottom:20px}
.auth-card{background:#fff;border:1px solid #e2e8f0;border-radius:22px;padding:24px;box-shadow:0 10px 30px rgba(0,0,0,.06);margin-bottom:24px}
.auth-card h2{text-align:center;font-size:1.6rem;margin-bottom:4px}
.auth-card p.sub{text-align:center;color:#64748b;font-size:.88rem;margin-bottom:16px}
input,select{width:100%;padding:13px 14px;margin:6px 0 12px;border-radius:12px;border:1px solid #e2e8f0;background:#f1f5f9;color:#0f172a;font-size:.95rem}
.app-box{background:#0f172a;color:#fff;border-radius:24px;padding:26px 20px;text-align:center;margin-bottom:24px}
.stat-card{background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:22px;text-align:center;margin-bottom:12px}
.stat-card strong{font-size:2rem;font-weight:900;display:block}
.feat-card{background:#fff;border:1px solid #e2e8f0;border-radius:20px;padding:22px 18px;text-align:center;margin-bottom:14px}
.ico-sq{width:54px;height:54px;border-radius:16px;margin:0 auto 12px;display:flex;align-items:center;justify-content:center;font-size:1.6rem}
.faq-item{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:14px 16px;margin-bottom:10px}
.faq-item summary{font-weight:800;cursor:pointer;list-style:none;display:flex;justify-content:space-between}
.faq-item p{margin-top:8px;font-size:.86rem;color:#475569}
.footer{background:#090c10;color:#cbd5e1;padding:32px 18px 80px;margin-top:24px}
.footer h3{color:#fff;font-size:1.2rem;margin-bottom:10px;border-bottom:2px solid #22c55e;display:inline-block;padding-bottom:4px}
.footer ul{list-style:none;margin-bottom:20px}.footer li{margin:8px 0;font-size:.9rem}
.wa-float{position:fixed;right:14px;bottom:18px;background:#25D366;color:#fff;width:54px;height:54px;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(0,0,0,.4);z-index:90;text-decoration:none;font-size:1.6rem}
</style>{{ cfg.custom_css|safe }}</head><body>
<div class="nav-top">
  <div class="brand">{% if cfg.logo_data %}<img src="{{ cfg.logo_data }}">{% endif %}<span>{{ cfg.site_name }}</span></div>
  <a href="#authBox" onclick="sw('login')" style="background:#22c55e;color:#fff;padding:7px 14px;border-radius:20px;text-decoration:none;font-weight:800;font-size:.82rem">Connexion</a>
</div>
<div class="wrap">
  <div style="text-align:center">
    <span class="pill-badge">🛡️ PANEL SÉCURISÉ ET FIABLE</span>
    <h1 class="hero-title">Fournisseur SMM Panel <span>Fiable & Ultra-Rapide</span></h1>
    <p class="hero-sub">{{ cfg.site_name }} est la solution professionnelle idéale pour propulser votre présence sur les réseaux sociaux en Afrique et dans le monde.</p>
  </div>
  <div class="perk">✅ Services Premium et Actifs</div>
  <div class="perk">🏷️ Des tarifs exceptionnels dès 0.001$/K</div>
  <div class="perk" style="margin-bottom:18px">⚡ Démarrage Automatique et Instantané</div>
  <a href="#authBox" onclick="sw('register')" class="btn-green">Créer un Compte</a>
  <a href="#servicesList" class="btn-dark">Voir Nos Services</a>
  <div class="auth-card" id="authBox">
    <h2 id="authTitle">Espace Client</h2>
    <p class="sub" id="authSub">Connectez-vous à votre tableau de bord</p>
    {% with msgs = get_flashed_messages() %}{% for m in msgs %}<p style="color:#ef4444;text-align:center;font-weight:700;margin-bottom:10px">{{ m }}</p>{% endfor %}{% endwith %}
    <form method="POST" onsubmit="return checkReg()">
      <input type="hidden" name="action" id="act" value="login">
      <div style="display:flex;align-items:center;gap:8px;background:#f1f5f9;border-radius:12px;padding:4px 10px;margin-bottom:10px">
        <span style="background:#fef3c7;padding:8px;border-radius:8px">👤</span>
        <input name="username" placeholder="Nom d'utilisateur" required style="border:none;margin:0;background:transparent">
      </div>
      <div id="regFields" style="display:none">
        <div style="display:flex;align-items:center;gap:8px;background:#f1f5f9;border-radius:12px;padding:4px 10px;margin-bottom:10px">
          <span style="background:#ffedd5;padding:8px;border-radius:8px">✉️</span>
          <input type="email" name="email" placeholder="E-mail" style="border:none;margin:0;background:transparent">
        </div>
        <select name="country" style="margin-bottom:10px">{% for c in countries %}<option value="{{ c.code }}">{{ c.name }}</option>{% endfor %}</select>
        <input name="ref" placeholder="🎁 Code parrain (optionnel)" style="margin-bottom:10px">
      </div>
      <div style="display:flex;align-items:center;gap:8px;background:#f1f5f9;border-radius:12px;padding:4px 10px;margin-bottom:10px">
        <span style="background:#fef9c3;padding:8px;border-radius:8px">🔒</span>
        <input type="password" name="password" id="pwd1" placeholder="Mot de passe" required style="border:none;margin:0;background:transparent">
      </div>
      <div id="regConfirm" style="display:none">
        <div style="display:flex;align-items:center;gap:8px;background:#f1f5f9;border-radius:12px;padding:4px 10px;margin-bottom:10px">
          <span style="background:#dcfce7;padding:8px;border-radius:8px">🔐</span>
          <input type="password" id="pwd2" placeholder="Confirmer le mot de passe" style="border:none;margin:0;background:transparent">
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:.82rem;color:#475569;margin-bottom:12px"><input type="checkbox" id="cgu" style="width:auto;margin:0"> J'accepte les termes et conditions</label>
      </div>
      <button type="submit" class="btn-green" style="border-radius:25px;background:linear-gradient(90deg,#f59e0b,#22c55e)" id="authBtn">Se Connecter</button>
    </form>
    <p style="text-align:center;font-size:.9rem;margin-top:12px" id="swTxt">Pas encore de compte ? <a href="#authBox" onclick="sw('register')" style="color:#2563eb;font-weight:900">S'inscrire</a></p>
  </div>
  <div class="app-box">
    <span class="pill-badge" style="background:#fff;color:#0f172a">🤖 APPLICATION ANDROID</span>
    <h2 style="font-size:1.7rem;margin:10px 0">Téléchargez l'application <span style="color:#4ade80">{{ cfg.site_name }}</span></h2>
    <p style="color:#94a3b8;font-size:.9rem;margin-bottom:16px">Installez notre application sur votre téléphone et passez vos commandes en un clic 24h/24.</p>
    <a href="#authBox" class="btn-green" style="margin:0">📲 Installer sur Android</a>
  </div>
  <div style="text-align:center;margin-bottom:14px"><h2 style="font-size:1.7rem">Une Évolution <span style="color:#4ade80">Constante</span></h2></div>
  <div class="stat-card"><strong>25,400+</strong><small style="color:#64748b;font-weight:800">UTILISATEURS ACTIFS</small></div>
  <div class="stat-card"><strong style="color:#f59e0b">4,850+</strong><small style="color:#64748b;font-weight:800">SERVICES ACTIFS</small></div>
  <div class="stat-card" style="margin-bottom:24px"><strong>1,524,300+</strong><small style="color:#64748b;font-weight:800">COMMANDES TRAITÉES</small></div>
  <div style="text-align:center"><span class="pill-badge">📚 RÉSEAUX SOCIAUX</span><h2 style="font-size:1.6rem;margin-bottom:14px">Solutions Pour <span style="color:#4ade80">Toutes Les Plateformes</span></h2></div>
  <div class="feat-card"><div class="ico-sq" style="background:#fce7f3">📸</div><h3>Croissance Instagram</h3><p style="color:#64748b;font-size:.88rem">Augmentez vos abonnés, likes et vues Reels pour améliorer votre preuve sociale.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#dbeafe">📘</div><h3>Engagement Facebook</h3><p style="color:#64748b;font-size:.88rem">Développez votre page professionnelle avec des abonnés et likes réels.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#fee2e2">▶️</div><h3>Autorité YouTube</h3><p style="color:#64748b;font-size:.88rem">Décollez votre chaîne et atteignez rapidement les critères de monétisation.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#f1f5f9">🎵</div><h3>Viralité TikTok</h3><p style="color:#64748b;font-size:.88rem">Propulsez vos vidéos dans l'algorithme For You en quelques minutes.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#dcfce7">💬</div><h3>Marketing WhatsApp</h3><p style="color:#64748b;font-size:.88rem">Attirez plus de membres réels sur vos chaînes et groupes WhatsApp.</p></div>
  <div style="text-align:center;margin-top:20px"><span class="pill-badge">👣 PROCESSUS SIMPLE</span><h2 style="font-size:1.6rem;margin-bottom:14px">Comment Ça <span style="color:#4ade80">Marche</span></h2></div>
  <div class="feat-card"><div class="ico-sq" style="background:#0f172a;color:#fff;font-weight:900">1</div><h3>Inscription Rapide</h3><p style="color:#64748b;font-size:.88rem">Créez votre compte gratuitement en quelques secondes.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#0f172a;color:#fff;font-weight:900">2</div><h3>Recharge de Solde</h3><p style="color:#64748b;font-size:.88rem">Déposez par Mobile Money (M-Pesa, Airtel, Orange, Wave) ou Crypto.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#0f172a;color:#fff;font-weight:900">3</div><h3>Passer une Commande</h3><p style="color:#64748b;font-size:.88rem">Choisissez votre service, collez le lien et validez en un clic.</p></div>
  <div class="feat-card"><div class="ico-sq" style="background:#4ade80;color:#fff;font-weight:900">4</div><h3>Résultats Immédiats</h3><p style="color:#64748b;font-size:.88rem">Regardez vos vues et abonnés augmenter instantanément.</p></div>
  <div style="text-align:center;margin-top:20px"><span class="pill-badge">📍 SERVICES GÉOLOCALISÉS</span><h2 style="font-size:1.6rem;margin-bottom:14px">SMM Panel <span style="color:#4ade80">Afrique</span></h2></div>
  <div class="feat-card"><div style="font-size:2.4rem">🇨🇩</div><h3>SMM Panel RD Congo</h3><p style="color:#64748b;font-size:.88rem">Influence massive, vues et followers ciblés en République Démocratique du Congo.</p></div>
  <div class="feat-card"><div style="font-size:2.4rem">🇨🇲</div><h3>SMM Panel Cameroun</h3><p style="color:#64748b;font-size:.88rem">Augmentez votre portée auprès du public camerounais avec nos services garantis.</p></div>
  <div class="feat-card"><div style="font-size:2.4rem">🇸🇳</div><h3>SMM Panel Sénégal</h3><p style="color:#64748b;font-size:.88rem">Engagement réel et croissance rapide sur le marché numérique sénégalais.</p></div>
  <div class="feat-card"><div style="font-size:2.4rem">🇨🇮</div><h3>SMM Panel Côte d'Ivoire</h3><p style="color:#64748b;font-size:.88rem">Ciblage précis pour influenceurs et e-commerçants ivoiriens.</p></div>
  <div style="text-align:center;margin-top:20px"><span class="pill-badge">💳 PAIEMENTS SÉCURISÉS</span><h2 style="font-size:1.6rem;margin-bottom:14px">Moyens de <span style="color:#4ade80">Paiement</span></h2></div>
  <div class="feat-card"><strong style="color:#e11d48;font-size:1.3rem">📱 M-Pesa Vodacom</strong><p style="color:#64748b;font-size:.85rem">Transfert mobile instantané</p></div>
  <div class="feat-card"><strong style="color:#dc2626;font-size:1.3rem">🔴 Airtel Money</strong><p style="color:#64748b;font-size:.85rem">Recharge directe par mobile</p></div>
  <div class="feat-card"><strong style="color:#f97316;font-size:1.3rem">🟧 Orange Money</strong><p style="color:#64748b;font-size:.85rem">Paiement simple et local</p></div>
  <div class="feat-card"><strong style="color:#eab308;font-size:1.3rem">🟡 MTN Mobile Money</strong><p style="color:#64748b;font-size:.85rem">Fiable partout en Afrique</p></div>
  <div class="feat-card"><strong style="color:#0284c7;font-size:1.3rem">🐧 Wave & Moov Money</strong><p style="color:#64748b;font-size:.85rem">Paiement instantané</p></div>
  <div class="feat-card"><strong style="color:#1e3a8a;font-size:1.3rem">💳 Visa / Mastercard & Crypto</strong><p style="color:#64748b;font-size:.85rem">Paiement international 100 % sécurisé</p></div>
  <div id="servicesList" class="feat-card" style="text-align:left"><h3 style="text-align:center;margin-bottom:10px">📋 Aperçu de Nos Tarifs</h3>{% for s in services[:8] %}<div style="padding:8px 0;border-bottom:1px solid #f1f5f9;font-size:.84rem;display:flex;justify-content:space-between"><span><strong>[{{ s.catalog }}]</strong> {{ s.name }}</span><strong style="color:#15803d">${{ '%.2f'|format(s.sell_rate) }}/1k</strong></div>{% endfor %}</div>
  <div style="text-align:center;margin-top:20px"><span class="pill-badge">❓ FAQ</span><h2 style="font-size:1.6rem;margin-bottom:14px">Foire Aux <span style="color:#4ade80">Questions</span></h2></div>
  <details class="faq-item"><summary>Qu'est-ce qu'un panel SMM ? <span>⌄</span></summary><p>C'est une plateforme automatisée permettant d'acheter des vues, abonnés, likes et partages sur TikTok, Instagram, Facebook et YouTube à prix grossiste.</p></details>
  <details class="faq-item"><summary>Les services sont-ils sécurisés ? <span>⌄</span></summary><p>Oui à 100 %. Nous ne demandons jamais votre mot de passe, uniquement le lien public de votre profil ou vidéo.</p></details>
  <details class="faq-item"><summary>Comment fonctionne la garantie de recharge ? <span>⌄</span></summary><p>Les services avec garantie (Refill) sont automatiquement rechargés gratuitement en cas de baisse pendant la période indiquée.</p></details>
  <div class="feat-card" style="margin-top:18px"><span class="pill-badge">🎧 SUPPORT CLIENT</span><h2>Besoin d'<span style="color:#4ade80">Assistance ?</span></h2><p style="color:#64748b;font-size:.9rem;margin:10px 0 16px">Notre équipe est disponible 24h/24 et 7j/7 pour vous accompagner.</p><a href="https://wa.me{{ cfg.whatsapp }}" target="_blank" class="btn-green" style="margin:0">Contacter le Support →</a></div>
</div>
<footer class="footer"><div style="max-width:540px;margin:0 auto"><h2 style="color:#fff;font-size:1.6rem;margin-bottom:8px">{{ cfg.site_name }}<span style="color:#22c55e">.</span></h2><p style="font-size:.9rem;margin-bottom:16px">Le Panel SMM le plus rapide, abordable et performant en Afrique. Boostez vos réseaux sociaux 24h/24.</p><p style="margin-bottom:8px">✉️ {{ cfg.support_email }}</p><p style="margin-bottom:8px">📞 +{{ cfg.whatsapp }}</p><p style="margin-bottom:20px">📍 Congo Kinshasa</p><h3>Liens Rapides</h3><ul><li><a href="#" style="color:#cbd5e1;text-decoration:none">Accueil</a></li><li><a href="#servicesList" style="color:#cbd5e1;text-decoration:none">Services</a></li><li><a href="#authBox" style="color:#cbd5e1;text-decoration:none">Connexion / Inscription</a></li></ul><div style="background:#11161d;padding:16px;border-radius:14px;text-align:center;font-size:.82rem">Copyright 2027 © {{ cfg.site_name }} - Tous droits réservés.</div></div></footer>
<a class="wa-float" href="https://wa.me{{ cfg.whatsapp }}" target="_blank">💬</a>
<script>
function sw(m){
  const isR=(m==='register');
  document.getElementById('act').value=m;
  document.getElementById('regFields').style.display=isR?'block':'none';
  document.getElementById('regConfirm').style.display=isR?'block':'none';
  document.getElementById('authTitle').innerText=isR?'S\'inscrire maintenant':'Espace Client';
  document.getElementById('authSub').innerText=isR?'Créez votre compte Luka-Boost en 10 secondes':'Connectez-vous à votre tableau de bord';
  document.getElementById('authBtn').innerText=isR?'S\'inscrire':'Se Connecter';
  document.getElementById('swTxt').innerHTML=isR?'Vous avez déjà un compte ? <a href="#authBox" onclick="sw(\'login\')" style="color:#2563eb;font-weight:900">Connexion</a>':'Pas encore de compte ? <a href="#authBox" onclick="sw(\'register\')" style="color:#2563eb;font-weight:900">S\'inscrire</a>';
}
function checkReg(){
  if(document.getElementById('act').value==='register'){
    if(document.getElementById('pwd1').value!==document.getElementById('pwd2').value){alert('Les mots de passe ne correspondent pas.');return false;}
    if(!document.getElementById('cgu').checked){alert('Veuillez accepter les termes et conditions.');return false;}
  }
  return true;
}
</script>{{ cfg.custom_js|safe }}</body></html>"""
ADMIN_LOGIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin</title><style>body{background:#09090b;color:#fff;font-family:system-ui;display:flex;justify-content:center;align-items:center;height:100vh}form{background:#141418;padding:24px;border-radius:16px;border:1px solid #333;width:320px}input{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #333;background:#000;color:#fff;box-sizing:border-box}button{width:100%;padding:12px;background:#22c55e;color:#fff;border:none;border-radius:8px;font-weight:800}</style></head><body><form method="POST"><h3>🔐 Admin {{ cfg.site_name }}</h3><input name="username" placeholder="Identifiant" required><input type="password" name="password" placeholder="Mot de passe" required><button type="submit">Entrer</button></form></body></html>"""

ADMIN_HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin Pro</title>
<style>*{box-sizing:border-box;font-family:system-ui}body{background:#f1f5f9;color:#0f172a;padding:12px;max-width:900px;margin:0 auto;padding-bottom:50px}.kpi-row{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}.kpi{background:#fff;border:2px solid #e2e8f0;border-radius:14px;padding:14px;display:flex;justify-content:space-between;align-items:center}.kpi strong{font-size:1.3rem}.card{background:#fff;border:1px solid #cbd5e1;border-radius:14px;padding:16px;margin-bottom:14px}.blk-yellow{background:#fefce8;border-color:#facc15}.blk-purple{background:#faf5ff;border-color:#c084fc}.blk-green{background:#f0fdf4;border-color:#4ade80}label{display:block;font-size:.8rem;color:#475569;margin-top:8px;font-weight:700}input,select,textarea{width:100%;padding:10px;margin:4px 0 8px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;color:#0f172a}button{padding:10px 14px;border:none;border-radius:8px;background:#2563eb;color:#fff;font-weight:800;cursor:pointer}.srv-item{padding:10px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;margin-bottom:8px}</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;background:#fff;padding:12px 16px;border-radius:14px"><h2>👑 Admin Dashboard — {{ cfg.site_name }}</h2><a href="/" style="background:#22c55e;color:#fff;padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:800">Voir le Site →</a></div>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div style="background:#dcfce7;color:#15803d;padding:12px;border-radius:10px;margin-bottom:12px;font-weight:800">{{ m }}</div>{% endfor %}{% endwith %}
<div class="kpi-row">
  <div class="kpi" style="border-color:#818cf8"><div><small>👥 Total Users</small><br><strong>{{ users_cnt }}</strong></div><span style="font-size:1.8rem">👥</span></div>
  <div class="kpi" style="border-color:#38bdf8"><div><small>📦 Total Orders</small><br><strong>{{ orders_cnt }}</strong></div><span style="font-size:1.8rem">🛒</span></div>
  <div class="kpi" style="border-color:#4ade80"><div><small>💎 Revenu Net</small><br><strong style="color:#15803d">${{ '%.2f'|format(net_profit) }}</strong></div><span style="font-size:1.8rem">💰</span></div>
  <div class="kpi" style="border-color:#facc15"><div><small>🏦 Retrait Dispo</small><br><strong style="color:#ca8a04">${{ '%.2f'|format(avail_profit) }}</strong></div><span style="font-size:1.8rem">💳</span></div>
</div>
<div class="card"><h3>💸 Retirer mes Revenus (Collecté : ${{ '%.2f'|format(total_collected) }} | Coût API : ${{ '%.2f'|format(total_cost) }})</h3><form method="POST"><input type="hidden" name="act" value="withdraw"><input type="number" step="0.01" name="w_amount" placeholder="Montant USD" required><input name="w_dest" placeholder="M-Pesa +243..." required><button type="submit" style="background:#16a34a">Enregistrer Retrait</button></form></div>
<form method="POST" enctype="multipart/form-data">
  <input type="hidden" name="act" value="save_brand">
  <div class="card blk-yellow"><h3>🎨 Identité, Logo, Thème & Maintenance</h3><label>Nom du Site</label><input name="site_name" value="{{ cfg.site_name }}"><label>Logo Galerie</label><input type="file" name="logo_file" accept="image/*"><label style="display:flex;align-items:center;gap:6px"><input type="checkbox" name="clear_logo" value="1" style="width:auto"> Sans logo</label><label>Thème (22 Styles)</label><select name="theme">{% for k, t in themes.items() %}<option value="{{ k }}" {% if cfg.theme==k %}selected{% endif %}>{{ t.name }}</option>{% endfor %}</select><label>Mode Maintenance</label><select name="maintenance"><option value="0" {% if cfg.maintenance=='0' %}selected{% endif %}>Inactif (Site en ligne)</option><option value="1" {% if cfg.maintenance=='1' %}selected{% endif %}>Actif (Maintenance)</option></select><label>WhatsApp (sans +)</label><input name="whatsapp" value="{{ cfg.whatsapp }}"><label>Lien Communauté</label><input name="community_link" value="{{ cfg.community_link }}"><button type="submit" style="width:100%;background:#16a34a;margin-top:8px">✨ Appliquer le Thème & Identité</button></div>
  <div class="card blk-purple"><h3>👑 Rangs VIP (Dépenses requises en $)</h3><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div><label>Bronze ($)</label><input name="rank_bronze" value="{{ cfg.rank_bronze }}"></div><div><label>Silver ($)</label><input name="rank_silver" value="{{ cfg.rank_silver }}"></div><div><label>Gold ($)</label><input name="rank_gold" value="{{ cfg.rank_gold }}"></div><div><label>Reseller ($)</label><input name="rank_reseller" value="{{ cfg.rank_reseller }}"></div></div></div>
  <div class="card blk-green"><h3>💻 Header & Footer Codes (CSS / JS Personnalisés)</h3><label>Header CSS</label><textarea name="custom_css" rows="2">{{ cfg.custom_css }}</textarea><label>Footer Script JS</label><textarea name="custom_js" rows="2">{{ cfg.custom_js }}</textarea><button type="submit" style="width:100%;background:#16a34a">💾 Update All Settings</button></div>
</form>
<div class="card"><h3>💳 Paiement Auto (CinetPay) & Taux</h3><form method="POST"><input type="hidden" name="act" value="save_cinetpay"><label>API Key</label><input name="cinetpay_apikey" value="{{ cfg.cinetpay_apikey }}"><label>Site ID</label><input name="cinetpay_site_id" value="{{ cfg.cinetpay_site_id }}"><label>Taux 1$ en FC</label><input name="usd_cdf" value="{{ cfg.usd_cdf }}"><label>Numéros Manuels</label><input name="manual_numbers" value="{{ cfg.manual_numbers }}"><button type="submit" style="background:#16a34a">💾 Sauvegarder CinetPay</button></form></div>
<div class="card"><h3>🏭 Fournisseur API & Mise à Jour Prix</h3><form method="POST"><input type="hidden" name="act" value="save_provider"><label>URL API</label><input name="api_url" value="{{ cfg.api_url }}"><label>Clé API</label><input name="api_key" value="{{ cfg.api_key }}"><label>Marge (%)</label><input name="profit_margin" value="{{ cfg.profit_margin }}"><button type="submit">💾 Sauvegarder API</button></form><div style="display:flex;gap:8px;margin-top:8px"><form method="POST" style="margin:0"><input type="hidden" name="act" value="import_api"><button type="submit" style="background:#0f172a">📥 Importer Services</button></form><form method="POST" style="display:flex;gap:4px;margin:0"><input type="hidden" name="act" value="bulk_margin"><input name="new_margin" value="45" style="width:70px;margin:0"><button type="submit" style="background:#f59e0b;color:#000">🔄 Marge %</button></form></div></div>
<div class="card"><h3>📚 Gestion des Services (Drip-Feed, Refill, Cancel)</h3>
  <form method="POST" style="display:flex;gap:8px;margin-bottom:10px"><input type="hidden" name="act" value="add_catalog"><input name="cat_name" placeholder="Nouvelle catégorie" required style="margin:0"><button type="submit">+ Catégorie</button></form>
  <form method="POST"><input type="hidden" name="act" value="add_service"><label>Catégorie</label><select name="catalog">{% for c in catalogs %}<option value="{{ c.name }}">{{ c.name }}</option>{% endfor %}</select><label>Nom Service</label><input name="name" required><label>Description</label><textarea name="description" rows="2"></textarea><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px"><div><label>ID API</label><input name="api_sid" value="101"></div><div><label>Coût $</label><input type="number" step="0.001" name="cost_rate" value="0.50"></div><div><label>Vente $/1k</label><input type="number" step="0.001" name="sell_rate" value="1.20" required></div></div><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px"><div><label>Temps moyen</label><input name="avg_time" value="15 minutes"></div><div><label>Refill (jours)</label><input type="number" name="refill_days" value="30"></div><div><label>Vitesse</label><input name="speed" value="Rapide"></div></div><div style="display:flex;gap:14px;margin:8px 0"><label style="margin:0;display:flex;align-items:center;gap:6px"><input type="checkbox" name="drip_feed" value="1" style="width:auto"> 💧 Drip-Feed</label><label style="margin:0;display:flex;align-items:center;gap:6px"><input type="checkbox" name="cancel_btn" value="1" style="width:auto"> ❌ Bouton Cancel</label></div><button type="submit" style="background:#16a34a">Ajouter Service</button></form>
  <hr style="margin:14px 0">{% for s in services %}<div class="srv-item"><form method="POST"><input type="hidden" name="act" value="edit_service"><input type="hidden" name="sid" value="{{ s.id }}"><strong>[#{{ s.id }} - {{ s.catalog }}] {{ s.name }}</strong><div style="display:grid;grid-template-columns:1fr 1fr;gap:6px"><div><label>Prix $/1k</label><input type="number" step="0.001" name="sell_rate" value="{{ s.sell_rate }}"></div><div><label>Temps moyen</label><input name="avg_time" value="{{ s.avg_time }}"></div></div><label>Description</label><input name="description" value="{{ s.description }}"><button type="submit">Modifier</button></form><form method="POST" style="margin-top:4px"><input type="hidden" name="act" value="del_service"><input type="hidden" name="sid" value="{{ s.id }}"><button type="submit" style="background:#ef4444;padding:5px 10px;font-size:.75rem">Supprimer</button></form></div>{% endfor %}
</div>
<div class="card"><h3>🎧 Tickets Support Clients ({{ tickets|length }})</h3>{% for t in tickets %}<div class="srv-item"><strong>{{ t.username }} — {{ t.subject }}</strong> ({{ t.status }})<p style="font-size:.85rem;margin:4px 0">{{ t.message }}</p><form method="POST" style="display:flex;gap:6px"><input type="hidden" name="act" value="reply_ticket"><input type="hidden" name="tid" value="{{ t.id }}"><input name="reply" value="{{ t.reply }}" placeholder="Réponse..." style="margin:0"><button type="submit">Répondre</button></form></div>{% endfor %}</div>
<div class="card"><h3>🎁 Coupons & Dépôts</h3><form method="POST" style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-bottom:10px"><input type="hidden" name="act" value="add_coupon"><input name="code" placeholder="Code" required><input type="number" step="0.1" name="bonus" placeholder="$" required><button type="submit">Créer</button></form><form method="POST" style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-bottom:12px"><input type="hidden" name="act" value="credit_user"><input name="target_user" placeholder="Pseudo" required><input type="number" step="0.01" name="add_usd" placeholder="$" required><button type="submit">Créditer</button></form>{% for d in deposits %}<div style="padding:6px 0;border-bottom:1px solid #e2e8f0;display:flex;justify-content:space-between;font-size:.82rem"><span><strong>{{ d.username }}</strong> • ${{ d.amount_usd }} ({{ d.operator }}) — {{ d.status }}</span>{% if d.status != 'Validé' %}<form method="POST" style="margin:0"><input type="hidden" name="act" value="approve_dep"><input type="hidden" name="dep_id" value="{{ d.id }}"><button type="submit" style="background:#16a34a;padding:4px 8px">Valider</button></form>{% endif %}</div>{% endfor %}</div>
</body></html>"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
