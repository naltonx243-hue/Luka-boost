import os, json, sqlite3, requests
from flask import Flask, request, session, redirect, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_pro_africa_2026")
DB = "lukaboost.db"

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE,
        whatsapp TEXT, password TEXT, balance REAL DEFAULT 0,
        ref_earnings REAL DEFAULT 0, referred_by INTEGER, is_admin INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT, api_id TEXT, network TEXT,
        name TEXT, rate_usd REAL, min_qty INTEGER DEFAULT 100, max_qty INTEGER DEFAULT 50000
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_name TEXT,
        network TEXT, link TEXT, qty INTEGER, charge_usd REAL,
        api_order_id TEXT, status TEXT DEFAULT 'En cours', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, country TEXT, method TEXT,
        amount_usd REAL, reference TEXT, status TEXT DEFAULT 'En attente',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT);
    """)
    defaults = {
        "fc_rate": "2850", "xof_rate": "615", "api_url": "", "api_key": "", "margin": "30",
        "mpesa": "+243 81 000 0000", "airtel": "+243 99 000 0000",
        "orange": "+243 89 000 0000", "illico": "+243 90 000 0000",
        "wave_mtn": "+225 05 00 00 00 00", "whatsapp_support": "243864636855"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (k, v) VALUES (?, ?)", (k, v))
    if not c.execute("SELECT id FROM users WHERE email='Kenalton'").fetchone():
        c.execute("INSERT INTO users (name, email, whatsapp, password, is_admin) VALUES (?,?,?,?,1)",
                  ("Kenalton Admin", "Kenalton", "+243864636855", generate_password_hash("Km671234")))
    if not c.execute("SELECT id FROM services").fetchone():
        samples = [
            ("101", "TikTok", "Abonnés TikTok Haute Qualité [Garanti]", 1.50, 100, 50000),
            ("102", "TikTok", "Vues TikTok Instantanées [1M/Jour]", 0.25, 100, 1000000),
            ("103", "TikTok", "Likes TikTok Réels & Rapides", 0.60, 50, 50000),
            ("201", "Facebook", "Abonnés Page & Profil Facebook", 1.80, 100, 50000),
            ("202", "Facebook", "Likes Publication Facebook", 0.90, 50, 20000),
            ("301", "Instagram", "Followers Instagram Haute Qualité", 1.40, 100, 100000),
            ("302", "Instagram", "Likes & Vues Reels Instagram", 0.50, 50, 100000),
            ("401", "Telegram", "Membres Canal & Groupe Telegram", 1.20, 100, 50000),
            ("501", "YouTube", "Vues YouTube Haute Rétention", 2.50, 100, 100000),
            ("601", "X", "Abonnés X (Twitter) Actifs", 2.20, 50, 20000),
            ("701", "WhatsApp", "Membres Chaîne WhatsApp Afrique", 3.00, 50, 10000),
            ("801", "Autre", "Écoutes Spotify & Audiomack", 1.60, 500, 100000)
        ]
        c.executemany("INSERT INTO services (api_id, network, name, rate_usd, min_qty, max_qty) VALUES (?,?,?,?,?,?)", samples)
    c.commit()
    c.close()

init_db()

def get_cfg():
    c = db()
    d = {r["k"]: r["v"] for r in c.execute("SELECT k, v FROM settings").fetchall()}
    c.close()
    return d

def cur_user():
    if "uid" not in session: return None
    c = db()
    u = c.execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    c.close()
    return u

HTML = """<!DOCTYPE html>
<html lang="fr" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Luka-Boost | SMM Panel Afrique & RDC</title>
<style>
:root {
  --bg: #f1f5f9; --card: #ffffff; --text: #0f172a; --muted: #64748b;
  --border: #e2e8f0; --primary: #2563eb; --primary-dark: #1d4ed8;
  --accent: #facc15; --green: #16a34a; --warn-bg: #fefce8; --warn-border: #fde047;
  --warn-text: #854d0e; --nav: #ffffff; --shadow: 0 4px 14px rgba(15,23,42,0.06);
}
[data-theme="dark"] {
  --bg: #090d16; --card: #111827; --text: #f8fafc; --muted: #94a3b8;
  --border: #1e293b; --primary: #3b82f6; --primary-dark: #2563eb;
  --accent: #facc15; --green: #22c55e; --warn-bg: #272009; --warn-border: #854d0e;
  --warn-text: #fde047; --nav: #0f172a; --shadow: 0 4px 16px rgba(0,0,0,0.35);
}
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
body { background: var(--bg); color: var(--text); padding-bottom: 92px; transition: background .25s, color .25s; }
.topbar {
  position: sticky; top: 0; z-index: 50; background: var(--card); border-bottom: 1px solid var(--border);
  padding: 10px 14px; display: flex; align-items: center; justify-content: space-between; box-shadow: var(--shadow);
}
.brand { display: flex; align-items: center; gap: 8px; text-decoration: none; }
.logo-box {
  width: 36px; height: 36px; background: #09090b; border: 1.5px solid #facc15;
  border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.brand-txt {
  font-weight: 900; font-size: 20px; font-style: italic; letter-spacing: -0.6px;
  background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
[data-theme="dark"] .brand-txt {
  background: linear-gradient(135deg, #facc15 0%, #60a5fa 100%);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.top-right { display: flex; align-items: center; gap: 7px; }
.solde-box { text-align: right; line-height: 1.15; }
.solde-lbl { font-size: 9px; color: var(--muted); font-weight: 800; letter-spacing: .4px; }
.solde-val { font-size: 13px; font-weight: 900; }
.solde-fc { font-size: 10px; color: var(--green); font-weight: 700; }
.btn-add { background: var(--green); color: #fff; border: none; padding: 7px 10px; border-radius: 9px; font-weight: 800; font-size: 12px; text-decoration: none; white-space: nowrap; }
.theme-toggle {
  background: var(--bg); color: var(--text); border: 1.5px solid var(--border);
  padding: 6px 9px; border-radius: 9px; cursor: pointer; display: flex; align-items: center; gap: 4px; font-size: 11px; font-weight: 800;
}
.container { max-width: 540px; margin: 0 auto; padding: 15px; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 16px; margin-bottom: 14px; box-shadow: var(--shadow); }
.page-title { display: flex; align-items: center; gap: 10px; font-size: 19px; font-weight: 900; margin-bottom: 14px; }
.title-icon { background: var(--primary); color: #fff; width: 38px; height: 38px; border-radius: 11px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.net-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 14px; }
.net-item {
  border: 1.5px solid var(--border); background: var(--bg); border-radius: 13px; padding: 10px 4px;
  text-align: center; cursor: pointer; transition: .18s;
}
.net-item.active { border-color: var(--primary); background: rgba(37,99,235,0.1); transform: translateY(-1px); }
.net-ico { width: 38px; height: 38px; border-radius: 50%; margin: 0 auto 6px; display: flex; align-items: center; justify-content: center; }
.net-name { font-size: 11px; font-weight: 800; }
label { display: block; font-size: 13px; font-weight: 800; margin: 12px 0 6px; }
input, select {
  width: 100%; padding: 12px; border-radius: 11px; border: 1.5px solid var(--border);
  background: var(--bg); color: var(--text); font-size: 14px; outline: none;
}
input:focus, select:focus { border-color: var(--primary); }
.price-summary {
  margin: 14px 0 6px; padding: 12px; border-radius: 12px; background: var(--bg); border: 1px solid var(--border);
  font-weight: 800; font-size: 14px; display: flex; justify-content: space-between; align-items: center;
}
.warn-box {
  background: var(--warn-bg); border: 1px solid var(--warn-border); color: var(--warn-text);
  border-radius: 13px; padding: 13px; font-size: 12px; line-height: 1.55; margin-top: 14px;
}
.btn-main {
  width: 100%; background: linear-gradient(135deg, var(--primary), var(--primary-dark)); color: #fff; border: none; padding: 14px;
  border-radius: 12px; font-size: 15px; font-weight: 800; cursor: pointer; margin-top: 12px; box-shadow: 0 4px 12px rgba(37,99,235,0.28);
}
.btn-green { background: linear-gradient(135deg, #16a34a, #15803d); box-shadow: 0 4px 12px rgba(22,163,74,0.28); }
.bottom-nav {
  position: fixed; bottom: 0; left: 0; right: 0; background: var(--nav); border-top: 1px solid var(--border);
  display: grid; grid-template-columns: repeat(6, 1fr); padding: 7px 2px 9px; z-index: 60; box-shadow: 0 -3px 12px rgba(0,0,0,0.06);
}
.nav-link { text-decoration: none; color: var(--muted); text-align: center; font-size: 10px; font-weight: 700; display: flex; flex-direction: column; align-items: center; gap: 4px; }
.nav-link.active { color: var(--primary); font-weight: 900; }
.pay-card {
  display: flex; align-items: center; gap: 10px; padding: 10px; border-radius: 12px;
  border: 1.5px solid var(--border); background: var(--bg); margin-bottom: 8px;
}
.pay-badge { width: 46px; height: 30px; border-radius: 7px; display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 10px; color: #fff; flex-shrink: 0; }
.ref-banner { background: linear-gradient(135deg, #6d28d9, #2563eb); color: #fff; border-radius: 18px; padding: 18px; margin-bottom: 14px; }
.alert { padding: 12px; border-radius: 11px; margin-bottom: 12px; font-size: 13px; font-weight: 800; background: rgba(37,99,235,0.12); color: var(--primary); border: 1px solid rgba(37,99,235,0.25); }
.hero { text-align: center; padding: 22px 6px; }
.hero h1 { font-size: 27px; font-weight: 900; line-height: 1.2; margin-bottom: 12px; }
.hero span { color: var(--primary); }
.stats-dark { background: #0f172a; color: #fff; border-radius: 18px; padding: 20px; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; text-align: center; margin-top: 15px; }
.footer { text-align: center; padding: 22px 10px 10px; font-size: 12px; color: var(--muted); line-height: 1.7; }
.drawer { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 100; }
.drawer-panel { width: 265px; height: 100%; background: #0f172a; color: #fff; padding: 22px 16px; }
.drawer-panel a { display: flex; align-items: center; gap: 10px; color: #cbd5e1; text-decoration: none; padding: 12px; border-radius: 11px; margin-bottom: 6px; font-weight: 700; font-size: 14px; }
.drawer-panel a.act { background: var(--primary); color: #fff; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th, td { padding: 10px 6px; border-bottom: 1px solid var(--border); text-align: left; }
</style>
</head>
<body>
<div class="topbar">
  <a href="/" class="brand">
    <div class="logo-box">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path d="M13.5 2C13.5 2 18.5 2.5 21 5C23.5 7.5 22 12.5 22 12.5L15.5 19L5 8.5L11.5 2H13.5Z" fill="#FFFFFF"/>
        <path d="M5 8.5L2 11.5L5.5 15L8.5 12" fill="#FACC15"/>
        <path d="M15.5 19L12.5 22L9 18.5L12 15.5" fill="#FACC15"/>
        <circle cx="15.5" cy="8.5" r="2" fill="#09090B"/>
        <path d="M4 16C2.5 17.5 2 21.5 2 21.5C2 21.5 6 21 7.5 19.5" stroke="#FACC15" stroke-width="2" stroke-linecap="round"/>
      </svg>
    </div>
    <span class="brand-txt">Luka-Boost</span>
  </a>
  <div class="top-right">
    {% if user %}
      <div class="solde-box">
        <div class="solde-lbl">SOLDE</div>
        <div class="solde-val">${{ "%.2f"|format(user['balance']) }}</div>
        <div class="solde-fc">{{ "{:,.0f}".format(user['balance'] * rate) }} FC</div>
      </div>
      <a href="/?tab=fonds" class="btn-add">Ajouter +</a>
    {% else %}
      <a href="/login" style="text-decoration:none;color:var(--text);font-weight:800;font-size:13px;">Connexion</a>
      <a href="/register" class="btn-add" style="background:var(--primary);">S'inscrire</a>
    {% endif %}
    <button class="theme-toggle" onclick="toggleTheme()" id="theme-btn" title="Changer le thème">
      <svg id="ico-moon" width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
      <svg id="ico-sun" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#facc15" stroke-width="2.2" style="display:none;"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
      <span id="theme-lbl">Sombre</span>
    </button>
  </div>
</div>

<div class="container">
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}

  {% if not user and page == 'landing' %}
    <div class="hero">
      <h1>Boostez votre présence <span>sur les réseaux sociaux</span></h1>
      <p style="color:var(--muted);font-size:14px;line-height:1.55;margin-bottom:20px;">
        La plateforme SMM N°1 en RDC et en Afrique pour propulser vos comptes TikTok, Instagram, Facebook et YouTube. Paiement 100% Mobile Money Africain.
      </p>
      <a href="/register" class="btn-main" style="display:block;text-decoration:none;">Commencer maintenant</a>
      <a href="/login" class="btn-main" style="display:block;text-decoration:none;background:var(--card);color:var(--text);border:1.5px solid var(--border);box-shadow:none;">Se connecter</a>
    </div>
    <div class="card"><b>⚡ Livraison Instantanée</b><p style="color:var(--muted);font-size:13px;margin-top:4px;">Commandes 100% automatisées avec démarrage en quelques secondes.</p></div>
    <div class="card"><b>🌍 100% Mobile Money Afrique</b><p style="color:var(--muted);font-size:13px;margin-top:4px;">M-Pesa, Airtel Money, Orange Money, Illicocash, Wave, MTN MoMo et Moov Money.</p></div>
    <div class="stats-dark">
      <div><b style="color:#60a5fa;font-size:23px;">1M+</b><div style="font-size:12px;color:#94a3b8;">Commandes</div></div>
      <div><b style="color:#c084fc;font-size:23px;">50k+</b><div style="font-size:12px;color:#94a3b8;">Utilisateurs</div></div>
      <div><b style="color:#4ade80;font-size:23px;">0.2s</b><div style="font-size:12px;color:#94a3b8;">Vitesse</div></div>
      <div><b style="color:#facc15;font-size:23px;">24/7</b><div style="font-size:12px;color:#94a3b8;">Support</div></div>
    </div>

  {% elif page == 'login' %}
    <div class="card">
      <h2 style="margin-bottom:12px;">Connexion Luka-Boost</h2>
      <form method="POST">
        <label>Email ou Identifiant</label><input type="text" name="email" required placeholder="exemple@gmail.com">
        <label>Mot de passe</label><input type="password" name="password" required placeholder="••••••••">
        <button class="btn-main">Se connecter</button>
      </form>
      <p style="text-align:center;margin-top:14px;font-size:13px;">Pas encore de compte ? <a href="/register" style="color:var(--primary);font-weight:700;">S'inscrire</a></p>
    </div>

  {% elif page == 'register' %}
    <div class="card">
      <h2 style="margin-bottom:4px;">Créer un compte gratuit</h2>
      <p style="color:var(--muted);font-size:13px;margin-bottom:12px;">Rejoignez Luka-Boost Afrique</p>
      <form method="POST">
        <label>Prénom</label><input type="text" name="name" required placeholder="Votre prénom">
        <label>Email</label><input type="email" name="email" required placeholder="exemple@gmail.com">
        <label>Numéro WhatsApp</label><input type="text" name="whatsapp" required placeholder="+243...">
        <label>Mot de passe</label><input type="password" name="password" required minlength="6" placeholder="Au moins 6 caractères">
        <button class="btn-main">S'inscrire</button>
      </form>
      <p style="text-align:center;margin-top:14px;font-size:13px;">Déjà inscrit ? <a href="/login" style="color:var(--primary);font-weight:700;">Se connecter</a></p>
    </div>

  {% elif user and tab == 'new' %}
    <div class="page-title">
      <div class="title-icon">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
      </div>
      <span>Nouvelle Commande</span>
    </div>
    <div class="card">
      <div style="font-size:11px;font-weight:800;color:var(--muted);margin-bottom:8px;letter-spacing:.5px;">RÉSEAU SOCIAL</div>
      <div class="net-grid">
        <div class="net-item active" onclick="filterNet('TikTok', this)">
          <div class="net-ico" style="background:#000000;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/></svg>
          </div>
          <div class="net-name">TikTok</div>
        </div>
        <div class="net-item" onclick="filterNet('Facebook', this)">
          <div class="net-ico" style="background:#1877f2;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M15.12 5.32H17V2.14A26.11 26.11 0 0 0 14.26 2c-2.72 0-4.58 1.66-4.58 4.7v2.62H6.61v3.56h3.07V22h3.68v-9.12h3.06l.46-3.56h-3.52V7.05c0-1.05.29-1.73 1.76-1.73z"/></svg>
          </div>
          <div class="net-name">Facebook</div>
        </div>
        <div class="net-item" onclick="filterNet('Instagram', this)">
          <div class="net-ico" style="background:linear-gradient(45deg,#f09433,#e6683c,#dc2743,#cc2366,#bc1888);">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1.2" fill="#fff" stroke="none"/></svg>
          </div>
          <div class="net-name">Instagram</div>
        </div>
        <div class="net-item" onclick="filterNet('Telegram', this)">
          <div class="net-ico" style="background:#0088cc;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M21.5 3.5L2.5 10.8c-1.3.5-1.3 1.3-.2 1.6l4.9 1.5 11.3-7.1c.5-.3 1-.1.6.2l-9.2 8.3-.3 5c.5 0 .7-.2 1-.5l2.4-2.3 5 3.7c.9.5 1.6.2 1.8-.9l3.2-15.1c.3-1.3-.5-1.9-1.5-1.4z"/></svg>
          </div>
          <div class="net-name">Telegram</div>
        </div>
        <div class="net-item" onclick="filterNet('YouTube', this)">
          <div class="net-ico" style="background:#ff0000;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M23 12s0-3.85-.46-5.58a2.78 2.78 0 0 0-1.94-1.96C18.88 4 12 4 12 4s-6.88 0-8.6.46a2.78 2.78 0 0 0-1.94 1.96A29 29 0 0 0 1 12a29 29 0 0 0 .46 5.58 2.78 2.78 0 0 0 1.94 1.96C5.12 20 12 20 12 20s6.88 0 8.6-.46a2.78 2.78 0 0 0 1.94-1.96A29 29 0 0 0 23 12zM9.75 15.02V8.98L15.5 12l-5.75 3.02z"/></svg>
          </div>
          <div class="net-name">YouTube</div>
        </div>
        <div class="net-item" onclick="filterNet('X', this)">
          <div class="net-ico" style="background:#0f172a;">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="#fff"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
          </div>
          <div class="net-name">X</div>
        </div>
        <div class="net-item" onclick="filterNet('WhatsApp', this)">
          <div class="net-ico" style="background:#25d366;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm5.82 14.01c-.24.68-1.41 1.3-1.96 1.38-.5.08-1.14.11-1.84-.11-.42-.14-.97-.32-1.67-.62-2.94-1.27-4.86-4.23-5.01-4.43-.15-.2-1.2-1.59-1.2-3.04 0-1.45.76-2.16 1.03-2.45.27-.29.59-.36.79-.36h.57c.18 0 .42-.07.66.5.24.59.83 2.02.9 2.17.07.15.12.32.02.52-.1.2-.15.32-.29.49-.15.17-.31.38-.44.51-.15.15-.3.31-.13.61.17.29.76 1.25 1.63 2.03 1.12 1 2.06 1.31 2.36 1.46.29.15.46.12.63-.07.17-.2.73-.85.93-1.14.2-.29.39-.24.66-.15.27.1 1.71.81 2 .95.29.15.49.22.56.34.07.12.07.71-.17 1.39z"/></svg>
          </div>
          <div class="net-name">WhatsApp</div>
        </div>
        <div class="net-item" onclick="filterNet('Autre', this)">
          <div class="net-ico" style="background:#475569;">
            <svg width="19" height="19" viewBox="0 0 24 24" fill="#fff"><circle cx="12" cy="12" r="9" fill="none" stroke="#fff" stroke-width="2"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>
          </div>
          <div class="net-name">Autre</div>
        </div>
      </div>

      <form method="POST" action="/order">
        <label>Service & Qualité</label>
        <select name="service_id" id="srv-select" onchange="calcPrice()" required></select>

        <label>Lien</label>
        <input type="url" name="link" required placeholder="https://...">

        <label>Quantité</label>
        <input type="number" name="qty" id="qty-input" oninput="calcPrice()" required placeholder="Entrez la quantité">

        <div class="price-summary">
          <span>Total à payer :</span>
          <span id="total-txt" style="color:var(--primary);">$0.00 (0 FC)</span>
        </div>

        <button class="btn-main">Commander maintenant</button>
      </form>

      <div class="warn-box">
        <b>Remarque importante :</b><br>
        1. Si vous avez déjà commandé des abonnés sur un lien, attendez que la commande précédente soit terminée avant d'en relancer une.<br>
        2. Votre compte doit être <b>public</b> et vous ne devez pas changer le nom d'utilisateur pendant la livraison.<br>
        3. Une qualité élevée garantit des profils réalistes et une meilleure stabilité.
      </div>
    </div>

  {% elif user and tab == 'orders' %}
    <div class="page-title">
      <div class="title-icon">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>
      </div>
      <span>Mes Commandes</span>
    </div>
    <div class="card" style="overflow-x:auto;">
      {% if orders %}
      <table>
        <tr><th>ID</th><th>Service</th><th>Qté</th><th>Coût</th><th>Statut</th></tr>
        {% for o in orders %}
        <tr>
          <td>#{{ o['id'] }}</td>
          <td><b>{{ o['network'] }}</b><br>{{ o['service_name'][:28] }}</td>
          <td>{{ o['qty'] }}</td>
          <td>${{ "%.2f"|format(o['charge_usd']) }}</td>
          <td><span style="color:var(--green);font-weight:800;">{{ o['status'] }}</span></td>
        </tr>
        {% endfor %}
      </table>
      {% else %}
      <p style="text-align:center;color:var(--muted);padding:30px 0;">Aucune commande trouvée.</p>
      {% endif %}
    </div>
  {% elif user and tab == 'fonds' %}
    <div class="page-title">
      <div class="title-icon" style="background:var(--green);">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>
      </div>
      <span>Recharger mon compte</span>
    </div>
    <div class="card">
      <div class="alert" style="text-align:center;">Sélectionnez votre pays africain et votre opérateur Mobile Money 👇</div>
      <form method="POST" action="/deposit">
        <label>Pays Africain</label>
        <select name="country" id="country-sel" onchange="updateAfricaPay()">
          <option value="CD">🇨🇩 RD Congo (USD $ / FC)</option>
          <option value="CI">🇨🇮 Côte d'Ivoire (FCFA)</option>
          <option value="SN">🇸🇳 Sénégal (FCFA)</option>
          <option value="CM">🇨🇲 Cameroun (FCFA)</option>
          <option value="BJ">🇧🇯 Bénin (FCFA)</option>
          <option value="TG">🇹🇬 Togo (FCFA)</option>
          <option value="BF">🇧🇫 Burkina Faso (FCFA)</option>
          <option value="ML">🇲🇱 Mali (FCFA)</option>
          <option value="GA">🇬🇦 Gabon (FCFA)</option>
          <option value="CG">🇨🇬 Congo-Brazzaville (FCFA)</option>
          <option value="GN">🇬🇳 Guinée (GNF)</option>
        </select>

        <div id="africa-logos" style="margin-top:12px;"></div>

        <label>Opérateur Mobile Money</label>
        <select name="method" id="method-sel"></select>

        <label>Montant envoyé (équivalent en USD $)</label>
        <input type="number" step="0.1" min="1" name="amount_usd" id="dep-usd" oninput="calcDepLocal()" required placeholder="Ex: 5">
        <div id="dep-local-hint" style="font-size:12px;color:var(--green);font-weight:800;margin-top:5px;">Équivalent : 0 FC</div>

        <label>ID de transaction / Numéro expéditeur</label>
        <input type="text" name="reference" required placeholder="Ex: MP261231... ou votre numéro">

        <button class="btn-main btn-green">Valider le paiement</button>
      </form>
    </div>

  {% elif user and tab == 'gagner' %}
    <div class="page-title">
      <div class="title-icon" style="background:#7c3aed;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
      </div>
      <span>Gagner de l'argent</span>
    </div>
    <div class="ref-banner">
      <div style="font-size:13px;opacity:.9;">Gains Disponibles</div>
      <div style="font-size:26px;font-weight:900;margin:4px 0;">${{ "%.2f"|format(user['ref_earnings']) }} ({{ "{:,.0f}".format(user['ref_earnings'] * rate) }} FC)</div>
      <div style="color:#fde047;font-weight:800;font-size:13px;margin-bottom:14px;">Gagnez 5% de commission à vie sur vos filleuls !</div>
      <form method="POST" action="/transfer_ref">
        <button class="btn-main" style="background:rgba(255,255,255,0.22);margin-top:0;box-shadow:none;">⇄ Transférer au solde principal</button>
      </form>
    </div>
    <div class="card">
      <b>✨ Comment ça marche ?</b>
      <p style="font-size:13px;color:var(--muted);margin:10px 0;">1. Copiez votre lien unique ci-dessous :<br><input type="text" readonly value="{{ request.host_url }}register?ref={{ user['id'] }}" style="margin-top:6px;"></p>
      <p style="font-size:13px;color:var(--muted);">2. Partagez sur WhatsApp, Facebook ou TikTok.<br>3. Gagnez 5% sur chaque rechargement de vos invités !</p>
    </div>

  {% elif user and tab == 'support' %}
    <div class="page-title">
      <div class="title-icon">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
      </div>
      <span>Support & Assistance</span>
    </div>
    <div class="card" style="text-align:center;padding:24px 16px;">
      <p style="margin-bottom:16px;font-size:14px;line-height:1.5;">Besoin d'aide pour une commande ou un rechargement Mobile Money ? Contactez directement notre équipe officielle :</p>
      <a href="https://wa.me{{ cfg['whatsapp_support'] }}" target="_blank" class="btn-main btn-green" style="display:block;text-decoration:none;">💬 WhatsApp Assistance (+243 864 636 855)</a>
      <p style="margin-top:14px;font-size:13px;color:var(--muted);">Email officiel : <b>Lukaboost01@gmail.com</b></p>
    </div>
  {% endif %}

  <div class="footer">
    © 2026 Luka-Boost. Tous droits réservés.<br>
    Contact : Lukaboost01@gmail.com | WhatsApp : +243 864 636 855
  </div>
</div>

{% if user %}
<div class="bottom-nav">
  <a href="/?tab=new" class="nav-link {% if tab=='new' %}active{% endif %}">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
    <span>Commander</span>
  </a>
  <a href="/?tab=orders" class="nav-link {% if tab=='orders' %}active{% endif %}">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
    <span>Commandes</span>
  </a>
  <a href="/?tab=fonds" class="nav-link {% if tab=='fonds' %}active{% endif %}">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>
    <span>Fonds</span>
  </a>
  <a href="/?tab=gagner" class="nav-link {% if tab=='gagner' %}active{% endif %}">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
    <span>Gagner</span>
  </a>
  <a href="/?tab=support" class="nav-link {% if tab=='support' %}active{% endif %}">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
    <span>Support</span>
  </a>
  <a href="javascript:void(0)" onclick="document.getElementById('drawer').style.display='block'" class="nav-link">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
    <span>Menu</span>
  </a>
</div>

<div id="drawer" class="drawer" onclick="if(event.target===this)this.style.display='none'">
  <div class="drawer-panel">
    <div style="margin-bottom:20px;padding-bottom:15px;border-bottom:1px solid #1e293b;">
      <b style="font-size:16px;">{{ user['name'] }}</b><br><span style="font-size:12px;color:#94a3b8;">{{ user['email'] }}</span>
    </div>
    <a href="/?tab=new">⚡ Nouvelle Commande</a>
    <a href="/?tab=orders">📦 Mes Commandes</a>
    <a href="/?tab=fonds">💳 Recharger Fonds</a>
    <a href="/?tab=gagner">🎁 Affiliation 5%</a>
    <a href="/?tab=support">💬 Support Client</a>
    {% if user['is_admin'] %}<a href="/admin" class="act">⚙️ Espace Admin</a>{% endif %}
    <a href="/logout" style="color:#f87171;margin-top:20px;">🚪 Déconnexion</a>
  </div>
</div>
{% endif %}

<script>
const SERVICES = {{ services_json|safe }};
const RATE_FC = {{ rate }};
const RATE_XOF = {{ cfg['xof_rate'] }};
const NUMS = {
  mpesa: "{{ cfg['mpesa'] }}", airtel: "{{ cfg['airtel'] }}",
  orange: "{{ cfg['orange'] }}", illico: "{{ cfg['illico'] }}", wave: "{{ cfg['wave_mtn'] }}"
};

const AFRICA_PAY = {
  CD: [
    {name: "M-Pesa RDC", badge: "M-PESA", bg: "#e11d48", num: NUMS.mpesa},
    {name: "Airtel Money RDC", badge: "AIRTEL", bg: "#dc2626", num: NUMS.airtel},
    {name: "Orange Money RDC", badge: "ORANGE", bg: "#f97316", num: NUMS.orange},
    {name: "Illicocash RDC", badge: "ILLICO", bg: "#0284c7", num: NUMS.illico}
  ],
  CI: [
    {name: "Wave Côte d'Ivoire", badge: "WAVE", bg: "#0ea5e9", num: NUMS.wave},
    {name: "Orange Money CI", badge: "ORANGE", bg: "#f97316", num: NUMS.wave},
    {name: "MTN MoMo CI", badge: "MTN", bg: "#eab308", num: NUMS.wave},
    {name: "Moov Money CI", badge: "MOOV", bg: "#2563eb", num: NUMS.wave}
  ],
  SN: [
    {name: "Wave Sénégal", badge: "WAVE", bg: "#0ea5e9", num: NUMS.wave},
    {name: "Orange Money SN", badge: "ORANGE", bg: "#f97316", num: NUMS.wave},
    {name: "Free Money SN", badge: "FREE", bg: "#e11d48", num: NUMS.wave}
  ],
  CM: [
    {name: "MTN Mobile Money CM", badge: "MTN", bg: "#eab308", num: NUMS.wave},
    {name: "Orange Money CM", badge: "ORANGE", bg: "#f97316", num: NUMS.wave}
  ],
  BJ: [
    {name: "MTN MoMo Bénin", badge: "MTN", bg: "#eab308", num: NUMS.wave},
    {name: "Moov Money Bénin", badge: "MOOV", bg: "#2563eb", num: NUMS.wave}
  ],
  TG: [
    {name: "Mixx by Yas (TMoney)", badge: "MIXX", bg: "#16a34a", num: NUMS.wave},
    {name: "Moov Money Togo", badge: "MOOV", bg: "#2563eb", num: NUMS.wave}
  ],
  BF: [
    {name: "Orange Money BF", badge: "ORANGE", bg: "#f97316", num: NUMS.wave},
    {name: "Moov Money BF", badge: "MOOV", bg: "#2563eb", num: NUMS.wave},
    {name: "Wave Burkina", badge: "WAVE", bg: "#0ea5e9", num: NUMS.wave}
  ],
  ML: [
    {name: "Orange Money Mali", badge: "ORANGE", bg: "#f97316", num: NUMS.wave},
    {name: "Moov Money Mali", badge: "MOOV", bg: "#2563eb", num: NUMS.wave}
  ],
  GA: [
    {name: "Airtel Money Gabon", badge: "AIRTEL", bg: "#dc2626", num: NUMS.airtel},
    {name: "Moov Money Gabon", badge: "MOOV", bg: "#2563eb", num: NUMS.wave}
  ],
  CG: [
    {name: "MTN MoMo Congo", badge: "MTN", bg: "#eab308", num: NUMS.wave},
    {name: "Airtel Money Congo", badge: "AIRTEL", bg: "#dc2626", num: NUMS.airtel}
  ],
  GN: [
    {name: "Orange Money Guinée", badge: "ORANGE", bg: "#f97316", num: NUMS.wave},
    {name: "MTN MoMo Guinée", badge: "MTN", bg: "#eab308", num: NUMS.wave}
  ]
};

function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem('lb_theme', t);
  const dark = t === 'dark';
  document.getElementById('ico-moon').style.display = dark ? 'none' : 'block';
  document.getElementById('ico-sun').style.display = dark ? 'block' : 'none';
  document.getElementById('theme-lbl').textContent = dark ? 'Jour' : 'Sombre';
}
function toggleTheme() {
  applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}
applyTheme(localStorage.getItem('lb_theme') || 'light');

function filterNet(net, el) {
  document.querySelectorAll('.net-item').forEach(i => i.classList.remove('active'));
  if(el) el.classList.add('active');
  const sel = document.getElementById('srv-select');
  if(!sel) return;
  sel.innerHTML = '';
  SERVICES.filter(s => s.network === net).forEach(s => {
    const opt = document.createElement('option');
    opt.value = s.id;
    opt.dataset.rate = s.rate_usd;
    opt.textContent = `${s.name} — $${s.rate_usd}/1k (${Math.round(s.rate_usd*RATE_FC)} FC)`;
    sel.appendChild(opt);
  });
  calcPrice();
}

function calcPrice() {
  const sel = document.getElementById('srv-select');
  const qty = parseFloat(document.getElementById('qty-input')?.value || 0);
  if(!sel || !sel.selectedOptions.length) return;
  const rate1k = parseFloat(sel.selectedOptions[0].dataset.rate || 0);
  const usd = (qty / 1000) * rate1k;
  const fc = Math.round(usd * RATE_FC);
  document.getElementById('total-txt').textContent = `$${usd.toFixed(2)} (${fc.toLocaleString()} FC)`;
}

function updateAfricaPay() {
  const cSel = document.getElementById('country-sel');
  if(!cSel) return;
  const list = AFRICA_PAY[cSel.value] || AFRICA_PAY.CD;
  const box = document.getElementById('africa-logos');
  const mSel = document.getElementById('method-sel');
  box.innerHTML = '';
  mSel.innerHTML = '';
  list.forEach(p => {
    box.innerHTML += `<div class="pay-card"><div class="pay-badge" style="background:${p.bg};">${p.badge}</div><div style="font-size:12px;"><b>${p.name}</b><br><span style="color:var(--muted);">${p.num}</span></div></div>`;
    const opt = document.createElement('option');
    opt.value = p.name; opt.textContent = p.name;
    mSel.appendChild(opt);
  });
  calcDepLocal();
}

function calcDepLocal() {
  const cSel = document.getElementById('country-sel');
  const usd = parseFloat(document.getElementById('dep-usd')?.value || 0);
  const hint = document.getElementById('dep-local-hint');
  if(!cSel || !hint) return;
  if(cSel.value === 'CD') {
    hint.textContent = `Équivalent RDC : ${Math.round(usd * RATE_FC).toLocaleString()} FC (Taux: 1$ = ${RATE_FC} FC)`;
  } else {
    hint.textContent = `Équivalent Zone CFA : ${Math.round(usd * RATE_XOF).toLocaleString()} FCFA (Taux: 1$ = ${RATE_XOF} FCFA)`;
  }
}

if(document.getElementById('srv-select')) filterNet('TikTok', document.querySelector('.net-item'));
if(document.getElementById('country-sel')) updateAfricaPay();
</script>
</body></html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Admin Luka-Boost</title>
<style>
body{font-family:sans-serif;background:#090d16;color:#f8fafc;padding:15px;max-width:600px;margin:auto;}
.card{background:#111827;border:1px solid #1e293b;padding:16px;border-radius:16px;margin-bottom:15px;}
input,select{width:100%;padding:11px;margin:6px 0 12px;border-radius:9px;border:1px solid #334155;background:#090d16;color:#fff;}
button{background:#2563eb;color:#fff;border:none;padding:12px;border-radius:10px;font-weight:800;cursor:pointer;width:100%;}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:15px;}
.stat{background:#111827;border:1px solid #1e293b;padding:14px;border-radius:14px;text-align:center;}
</style></head><body>
<h2 style="margin-bottom:14px;">🚀 Admin Luka-Boost <a href="/" style="float:right;color:#facc15;font-size:14px;text-decoration:none;">← Retour Site</a></h2>
{% if msg %}<div style="background:#16a34a;padding:11px;border-radius:10px;margin-bottom:12px;font-weight:700;">{{ msg }}</div>{% endif %}
<div class="grid">
  <div class="stat"><b style="font-size:22px;color:#60a5fa;">{{ stats['users'] }}</b><br><small>Clients inscrits</small></div>
  <div class="stat"><b style="font-size:22px;color:#4ade80;">{{ stats['orders'] }}</b><br><small>Commandes totales</small></div>
</div>

<div class="card">
  <h3 style="margin-bottom:10px;">💳 Dépôts Mobile Money en attente</h3>
  {% for d in deposits %}
    <div style="border-bottom:1px solid #1e293b;padding:10px 0;font-size:13px;">
      <b>{{ d['email'] }}</b> — <span style="color:#4ade80;font-weight:800;">${{ d['amount_usd'] }}</span> ({{ d['country'] }} / {{ d['method'] }})<br>Ref: {{ d['reference'] }}
      <form method="POST" action="/admin/approve/{{ d['id'] }}" style="margin-top:8px;">
        <button style="background:#16a34a;padding:8px;">✅ Valider & Créditer le client</button>
      </form>
    </div>
  {% else %}<small style="color:#94a3b8;">Aucun dépôt en attente.</small>{% endfor %}
</div>

<div class="card">
  <h3 style="margin-bottom:10px;">⚙️ Réglages API, Devises & Numéros Afrique</h3>
  <form method="POST" action="/admin/settings">
    <label>Taux 1 USD en Francs Congolais (FC)</label><input name="fc_rate" value="{{ cfg['fc_rate'] }}">
    <label>Taux 1 USD en FCFA (Afrique Ouest/Centrale)</label><input name="xof_rate" value="{{ cfg['xof_rate'] }}">
    <label>Marge bénéficiaire (%)</label><input name="margin" value="{{ cfg['margin'] }}">
    <label>URL API Fournisseur SMM</label><input name="api_url" value="{{ cfg['api_url'] }}" placeholder="https://fournisseur.com">
    <label>Clé API Fournisseur SMM</label><input name="api_key" value="{{ cfg['api_key'] }}">
    <label>Numéro M-Pesa RDC</label><input name="mpesa" value="{{ cfg['mpesa'] }}">
    <label>Numéro Airtel Money RDC</label><input name="airtel" value="{{ cfg['airtel'] }}">
    <label>Numéro Orange Money RDC</label><input name="orange" value="{{ cfg['orange'] }}">
    <label>Numéro Illicocash RDC</label><input name="illico" value="{{ cfg['illico'] }}">
    <label>Numéro Wave / MTN / Orange Afrique</label><input name="wave_mtn" value="{{ cfg['wave_mtn'] }}">
    <label>WhatsApp Support (sans +)</label><input name="whatsapp_support" value="{{ cfg['whatsapp_support'] }}">
    <button>Enregistrer les réglages</button>
  </form>
  <form method="POST" action="/admin/import_api" style="margin-top:10px;">
    <button style="background:#7c3aed;">📥 Importer Services depuis l'API</button>
  </form>
</div>

<div class="card">
  <h3 style="margin-bottom:10px;">➕ Ajouter un Service Manuellement</h3>
  <form method="POST" action="/admin/add_service">
    <select name="network">
      <option>TikTok</option><option>Facebook</option><option>Instagram</option>
      <option>Telegram</option><option>YouTube</option><option>X</option>
      <option>WhatsApp</option><option>Autre</option>
    </select>
    <input name="api_id" placeholder="ID Service API (ex: 105)" required>
    <input name="name" placeholder="Nom du service" required>
    <input name="rate_usd" type="number" step="0.01" placeholder="Prix client pour 1000 ($)" required>
    <button>Ajouter le Service</button>
  </form>
</div>
</body></html>"""

@app.route("/")
def index():
    u = cur_user()
    cfg = get_cfg()
    rate = float(cfg.get("fc_rate", 2850))
    c = db()
    srvs = [dict(r) for r in c.execute("SELECT * FROM services").fetchall()]
    orders = c.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall() if u else []
    c.close()
    tab = request.args.get("tab", "new")
    return render_template_string(HTML, user=u, page="landing", tab=tab, cfg=cfg, rate=rate,
                                  services_json=json.dumps(srvs), orders=orders, msg=request.args.get("msg"))

@app.route("/login", methods=["GET", "POST"])
def login():
    cfg = get_cfg()
    if request.method == "POST":
        c = db()
        u = c.execute("SELECT * FROM users WHERE email=?", (request.form["email"].strip(),)).fetchone()
        c.close()
        if u and check_password_hash(u["password"], request.form["password"]):
            session["uid"] = u["id"]
            return redirect("/admin" if u["is_admin"] else "/")
        return render_template_string(HTML, user=None, page="login", cfg=cfg, rate=2850, services_json="[]", msg="Identifiants incorrects")
    return render_template_string(HTML, user=None, page="login", cfg=cfg, rate=2850, services_json="[]")

@app.route("/register", methods=["GET", "POST"])
def register():
    cfg = get_cfg()
    if request.method == "POST":
        ref = request.args.get("ref")
        c = db()
        try:
            c.execute("INSERT INTO users (name, email, whatsapp, password, referred_by) VALUES (?,?,?,?,?)",
                      (request.form["name"], request.form["email"].strip(), request.form["whatsapp"],
                       generate_password_hash(request.form["password"]), ref))
            c.commit()
            u = c.execute("SELECT id FROM users WHERE email=?", (request.form["email"].strip(),)).fetchone()
            session["uid"] = u["id"]
            c.close()
            return redirect("/")
        except:
            c.close()
            return render_template_string(HTML, user=None, page="register", cfg=cfg, rate=2850, services_json="[]", msg="Cet email est déjà utilisé.")
    return render_template_string(HTML, user=None, page="register", cfg=cfg, rate=2850, services_json="[]")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/order", methods=["POST"])
def order():
    u = cur_user()
    if not u: return redirect("/login")
    c = db()
    srv = c.execute("SELECT * FROM services WHERE id=?", (request.form["service_id"],)).fetchone()
    qty = int(request.form["qty"])
    cost = round((qty / 1000.0) * srv["rate_usd"], 4)
    if u["balance"] < cost:
        c.close()
        return redirect("/?tab=fonds&msg=Solde+insuffisant+veuillez+recharger")
    cfg = get_cfg()
    api_oid = "LOCAL"
    if cfg["api_url"] and cfg["api_key"]:
        try:
            r = requests.post(cfg["api_url"], data={"key": cfg["api_key"], "action": "add", "service": srv["api_id"], "link": request.form["link"], "quantity": qty}, timeout=10).json()
            api_oid = str(r.get("order", "ERR"))
        except:
            pass
    c.execute("UPDATE users SET balance=balance-? WHERE id=?", (cost, u["id"]))
    c.execute("INSERT INTO orders (user_id, service_name, network, link, qty, charge_usd, api_order_id) VALUES (?,?,?,?,?,?,?)",
              (u["id"], srv["name"], srv["network"], request.form["link"], qty, cost, api_oid))
    c.commit()
    c.close()
    return redirect("/?tab=orders&msg=Commande+lancée+avec+succès")

@app.route("/deposit", methods=["POST"])
def deposit():
    u = cur_user()
    if not u: return redirect("/login")
    c = db()
    c.execute("INSERT INTO deposits (user_id, country, method, amount_usd, reference) VALUES (?,?,?,?,?)",
              (u["id"], request.form["country"], request.form["method"], float(request.form["amount_usd"]), request.form["reference"]))
    c.commit()
    c.close()
    return redirect("/?tab=fonds&msg=Demande+envoyée+validation+sous+5+minutes")

@app.route("/transfer_ref", methods=["POST"])
def transfer_ref():
    u = cur_user()
    if u and u["ref_earnings"] > 0:
        c = db()
        c.execute("UPDATE users SET balance=balance+ref_earnings, ref_earnings=0 WHERE id=?", (u["id"],))
        c.commit()
        c.close()
    return redirect("/?tab=gagner&msg=Gains+transférés+vers+votre+solde")

@app.route("/admin")
def admin():
    u = cur_user()
    if not u or not u["is_admin"]: return redirect("/login")
    c = db()
    stats = {"users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0], "orders": c.execute("SELECT COUNT(*) FROM orders").fetchone()[0]}
    deps = c.execute("SELECT d.*, u.email FROM deposits d JOIN users u ON d.user_id=u.id WHERE d.status='En attente'").fetchall()
    c.close()
    return render_template_string(ADMIN_HTML, stats=stats, deposits=deps, cfg=get_cfg(), msg=request.args.get("msg"))

@app.route("/admin/approve/<int:did>", methods=["POST"])
def approve(did):
    u = cur_user()
    if not u or not u["is_admin"]: return redirect("/login")
    c = db()
    d = c.execute("SELECT * FROM deposits WHERE id=?", (did,)).fetchone()
    if d and d["status"] == "En attente":
        c.execute("UPDATE deposits SET status='Validé' WHERE id=?", (did,))
        c.execute("UPDATE users SET balance=balance+? WHERE id=?", (d["amount_usd"], d["user_id"]))
        client = c.execute("SELECT referred_by FROM users WHERE id=?", (d["user_id"],)).fetchone()
        if client and client["referred_by"]:
            bonus = round(d["amount_usd"] * 0.05, 4)
            c.execute("UPDATE users SET ref_earnings=ref_earnings+? WHERE id=?", (bonus, client["referred_by"]))
        c.commit()
    c.close()
    return redirect("/admin?msg=Dépôt+validé+et+solde+crédité")

@app.route("/admin/settings", methods=["POST"])
def save_settings():
    u = cur_user()
    if not u or not u["is_admin"]: return redirect("/login")
    c = db()
    for k, v in request.form.items():
        c.execute("REPLACE INTO settings (k, v) VALUES (?, ?)", (k, v))
    c.commit()
    c.close()
    return redirect("/admin?msg=Réglages+enregistrés")

@app.route("/admin/add_service", methods=["POST"])
def add_service():
    u = cur_user()
    if not u or not u["is_admin"]: return redirect("/login")
    c = db()
    c.execute("INSERT INTO services (api_id, network, name, rate_usd) VALUES (?,?,?,?)",
              (request.form["api_id"], request.form["network"], request.form["name"], float(request.form["rate_usd"])))
    c.commit()
    c.close()
    return redirect("/admin?msg=Service+ajouté")

@app.route("/admin/import_api", methods=["POST"])
def import_api():
    u = cur_user()
    if not u or not u["is_admin"]: return redirect("/login")
    cfg = get_cfg()
    if not cfg["api_url"] or not cfg["api_key"]:
        return redirect("/admin?msg=Configurez+URL+et+Clé+API+d'abord")
    try:
        res = requests.post(cfg["api_url"], data={"key": cfg["api_key"], "action": "services"}, timeout=15).json()
        margin = 1 + (float(cfg.get("margin", 30)) / 100.0)
        c = db()
        for s in res[:60]:
            nm = s.get("name", "")
            net = "Autre"
            for k in ["TikTok", "Facebook", "Instagram", "Telegram", "YouTube", "WhatsApp"]:
                if k.lower() in nm.lower(): net = k; break
            if "twitter" in nm.lower() or " x " in nm.lower(): net = "X"
            price = round(float(s.get("rate", 1)) * margin, 2)
            c.execute("INSERT INTO services (api_id, network, name, rate_usd) VALUES (?,?,?,?)", (str(s["service"]), net, nm, price))
        c.commit()
        c.close()
        return redirect("/admin?msg=Services+importés+avec+succès")
    except:
        return redirect("/admin?msg=Erreur+de+connexion+API")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
