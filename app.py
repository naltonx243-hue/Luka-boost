import os
import sqlite3
import hashlib
import secrets
from datetime import datetime
import requests
from flask import Flask, request, redirect, session, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_rdc_secret_key_2026")
DB_PATH = "lukaboost.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        balance REAL DEFAULT 0.0,
        api_key TEXT,
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        api_service_id INTEGER,
        platform TEXT,
        category TEXT,
        name TEXT,
        rate REAL,
        min_qty INTEGER DEFAULT 10,
        max_qty INTEGER DEFAULT 100000,
        avg_time TEXT DEFAULT '15 minutes'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        service_id INTEGER,
        service_name TEXT,
        link TEXT,
        quantity INTEGER,
        charge REAL,
        status TEXT DEFAULT 'En cours',
        api_order_id TEXT,
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        method TEXT,
        amount_usd REAL,
        amount_fc REAL,
        reference TEXT,
        status TEXT DEFAULT 'En attente',
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject TEXT,
        message TEXT,
        reply TEXT DEFAULT '',
        status TEXT DEFAULT 'Ouvert',
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )""")
    defaults = {
        "site_name": "Luka-Boost",
        "usd_to_fc": "2850",
        "profit_margin": "30",
        "api_url": "",
        "api_key": "",
        "mpesa_num": "+243 81 000 0000",
        "airtel_num": "+243 99 000 0000",
        "orange_num": "+243 89 000 0000",
        "illico_num": "+243 80 000 0000",
        "whatsapp_num": "243824387288"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    c.execute("SELECT COUNT(*) FROM services")
    if c.fetchone()[0] == 0:
        demo_services = [
            (101, "TikTok", "TikTok - Likes [Profils HQ]", "TikTok Likes ~ Haute Qualite & Rapide", 0.85, 10, 500000, "5 minutes"),
            (102, "TikTok", "TikTok - Vues [Ultra Rapide]", "TikTok Vues ~ Instantane (Monetisable)", 0.15, 100, 1000000, "2 minutes"),
            (103, "TikTok", "TikTok - Abonnes [Garanti]", "TikTok Abonnes Reels ~ Recharge 30j", 2.90, 10, 100000, "25 minutes"),
            (201, "Instagram", "Instagram - Abonnes [HQ]", "Instagram Abonnes ~ Profils Actifs", 1.80, 10, 200000, "15 minutes"),
            (202, "Instagram", "Instagram - Likes [Instantane]", "Instagram Likes ~ Demarrage 0-1 min", 0.45, 10, 100000, "3 minutes"),
            (301, "Facebook", "Facebook - Abonnes Page", "Facebook Page Likes + Followers", 2.40, 20, 100000, "30 minutes"),
            (302, "Facebook", "Facebook - Vues Video", "Facebook Vues Reels & Videos", 0.35, 100, 500000, "10 minutes"),
            (401, "YouTube", "YouTube - Vues Haute Retention", "YouTube Vues ~ Securise AdSense", 2.20, 100, 500000, "1 heure"),
            (402, "YouTube", "YouTube - Abonnes", "YouTube Abonnes ~ Sans Chute", 8.50, 10, 50000, "2 heures"),
            (501, "Telegram", "Telegram - Membres Canal", "Telegram Membres Groupe/Canal", 1.60, 50, 200000, "10 minutes"),
            (601, "X", "Twitter (X) - Abonnes", "X Followers ~ Haute Qualite", 3.10, 10, 50000, "20 minutes"),
            (701, "WhatsApp", "WhatsApp - Membres Chaine", "WhatsApp Channel Followers", 4.50, 10, 50000, "30 minutes"),
        ]
        c.executemany(
            "INSERT INTO services (api_service_id, platform, category, name, rate, min_qty, max_qty, avg_time) VALUES (?,?,?,?,?,?,?,?)",
            demo_services
        )
    conn.commit()
    conn.close()

init_db()

def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}

def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return u

BASE_CSS = """
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link href="https://googleapis.com" rel="stylesheet">
<link rel="stylesheet" href="https://cloudflare.com">
<style>
:root {
  --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #64748b;
  --border: #e2e8f0; --green: #22c55e; --grad: linear-gradient(90deg, #f59e0b 0%, #22c55e 100%);
  --input-bg: #f1f5f9;
}
body.dark {
  --bg: #0b0f19; --card: #131a2a; --text: #f8fafc; --muted: #94a3b8;
  --border: #1e293b; --input-bg: #1e293b;
}
* { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
body { background: var(--bg); color: var(--text); transition: .2s; padding-bottom: 40px; }
a { text-decoration: none; color: inherit; }
.container { max-width: 520px; margin: 0 auto; padding: 0 16px; }
.topbar { background: #fff; border-bottom: 1px solid #e2e8f0; padding: 12px 16px; display: flex; align-items: center; justify-content: space-between; position: sticky; top: 0; z-index: 50; }
.topbar.dark-bar { background: #0b0f19; border-bottom: 1px solid #1e293b; color: #fff; }
.brand { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 20px; }
.brand-icon { width: 34px; height: 34px; border-radius: 10px; background: #0f172a; color: #facc15; display: flex; align-items: center; justify-content: center; font-size: 16px; }
.badge-pill { display: inline-flex; align-items: center; gap: 6px; padding: 6px 14px; border-radius: 99px; border: 1px solid #bbf7d0; background: #f0fdf4; color: #166534; font-size: 11px; font-weight: 700; text-transform: uppercase; }
.title-xl { font-size: 28px; font-weight: 800; line-height: 1.2; margin: 14px 0; }
.text-green { color: #22c55e; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 20px; padding: 20px; margin-bottom: 16px; box-shadow: 0 4px 20px rgba(15,23,42,.04); }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; width: 100%; padding: 14px 20px; border-radius: 99px; font-weight: 700; font-size: 15px; border: none; cursor: pointer; }
.btn-green { background: #4ade80; color: #fff; }
.btn-dark { background: #0f172a; color: #fff; }
.btn-grad { background: var(--grad); color: #fff; border-radius: 14px; }
.input-group { margin-bottom: 14px; text-align: left; }
.input-group label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
.input-box { display: flex; align-items: center; background: var(--input-bg); border: 1px solid var(--border); border-radius: 12px; padding: 0 14px; }
.input-box i { color: var(--muted); margin-right: 10px; }
.input-box input, .input-box select, .input-box textarea { width: 100%; border: none; background: transparent; padding: 13px 0; color: var(--text); font-size: 14px; outline: none; }
.stat-box { background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 20px; text-align: center; margin-bottom: 12px; }
.stat-num { font-size: 30px; font-weight: 800; }
.step-num { width: 50px; height: 50px; border-radius: 14px; background: #0f172a; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800; margin: 0 auto 14px; }
.step-num.green { background: #4ade80; }
.plat-icon { width: 50px; height: 50px; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 22px; margin: 0 auto 14px; }
.footer-dark { background: #0b0f19; color: #cbd5e1; padding: 36px 20px; margin-top: 30px; }
.footer-dark h3 { color: #fff; font-size: 18px; margin-bottom: 12px; }
.footer-line { width: 32px; height: 3px; background: #22c55e; border-radius: 4px; margin-bottom: 16px; }
.wa-float { position: fixed; right: 18px; bottom: 20px; width: 54px; height: 54px; border-radius: 50%; background: #22c55e; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 28px; box-shadow: 0 8px 24px rgba(34,197,94,.45); z-index: 99; }
.alert { padding: 12px 16px; border-radius: 12px; font-size: 13px; font-weight: 600; margin-bottom: 14px; background: #dcfce7; color: #166534; }
.alert.err { background: #fee2e2; color: #991b1b; }
.dash-grid-4 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0; }
.mini-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 12px; display: flex; align-items: center; gap: 10px; }
.net-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 16px; }
.net-btn { background: #0f172a; color: #fff; border: 2px solid transparent; border-radius: 12px; padding: 12px 0; text-align: center; font-size: 18px; cursor: pointer; }
.net-btn.active { border-color: #22c55e; background: #1e293b; }
.drawer { position: fixed; inset: 0; background: rgba(0,0,0,.6); z-index: 100; display: none; }
.drawer.open { display: block; }
.drawer-panel { width: 280px; height: 100%; background: #0b0f19; color: #fff; padding: 18px; overflow-y: auto; }
.drawer-link { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; color: #cbd5e1; font-size: 14px; font-weight: 600; margin-bottom: 4px; }
.drawer-link.active { background: var(--grad); color: #fff; }
.pay-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.pay-card { background: #fff; color: #0f172a; border-radius: 16px; padding: 16px; text-align: center; position: relative; cursor: pointer; border: 2px solid transparent; }
.pay-card.selected { border-color: #22c55e; }
.pay-tag { position: absolute; top: 8px; right: 8px; font-size: 9px; font-weight: 800; color: #0284c7; background: #e0f2fe; padding: 2px 6px; border-radius: 6px; }
</style>
"""

HOME_HTML = """<!DOCTYPE html><html lang="fr"><head><title>{{ s.site_name }} - Panel SMM RDC & Afrique</title>""" + BASE_CSS + """</head><body>
<div class="topbar">
  <a href="/" class="brand"><div class="brand-icon"><i class="fa-solid fa-rocket"></i></div><span>Luka-<span class="text-green">Boost</span></span></a>
  <div>
    {% if user %}
      <a href="/dashboard" class="btn btn-green" style="padding:8px 16px;font-size:13px;">Tableau de bord</a>
    {% else %}
      <a href="/register" class="btn btn-dark" style="padding:8px 16px;font-size:13px;">S'inscrire</a>
    {% endif %}
  </div>
</div>

<div class="container" style="text-align:center;padding-top:28px;">
  {% if msg %}<div class="alert {{ 'err' if err else '' }}">{{ msg }}</div>{% endif %}
  <div class="badge-pill"><i class="fa-solid fa-shield-halved text-green"></i> PANEL SECURISE ET FIABLE</div>
  <h1 class="title-xl">Fournisseur SMM Panel <span class="text-green">Fiable & Ultra-Rapide</span></h1>
  <p style="color:var(--muted);font-size:14px;line-height:1.6;margin-bottom:20px;">
    {{ s.site_name }} est la solution professionnelle ideale pour propulser votre presence sur les reseaux sociaux en RDC et en Afrique.
  </p>
  <div style="text-align:left;max-width:340px;margin:0 auto 22px;font-size:13px;display:flex;flex-direction:column;gap:10px;">
    <div><i class="fa-solid fa-circle-check text-green"></i> Services Premium et Actifs</div>
    <div><i class="fa-solid fa-tag" style="color:#f59e0b;"></i> Des tarifs exceptionnels des 0.001$/K</div>
    <div><i class="fa-solid fa-bolt" style="color:#eab308;"></i> Demarrage Automatique et Instantane</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:12px;margin-bottom:28px;">
    <a href="/register" class="btn btn-green">Creer un Compte</a>
    <a href="/services-public" class="btn btn-dark">Voir Nos Services</a>
  </div>

  <div class="card" id="login">
    <h2 style="font-size:22px;font-weight:800;margin-bottom:4px;">Espace Client</h2>
    <p style="color:var(--muted);font-size:13px;margin-bottom:18px;">Connectez-vous a votre tableau de bord</p>
    <form method="POST" action="/login">
      <div class="input-group">
        <div class="input-box"><i class="fa-solid fa-user"></i><input type="text" name="username" placeholder="Nom d'utilisateur ou Email" required></div>
      </div>
      <div class="input-group">
        <div class="input-box"><i class="fa-solid fa-lock"></i><input type="password" name="password" placeholder="Mot de passe" required></div>
      </div>
      <button type="submit" class="btn btn-green" style="border-radius:14px;">Se Connecter</button>
    </form>
    <p style="margin-top:14px;font-size:13px;color:var(--muted);">Pas encore de compte ? <a href="/register" class="text-green" style="font-weight:700;">S'inscrire</a></p>
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-chart-line text-green"></i> NOTRE CROISSANCE</div>
    <h2 class="title-xl">Une Evolution <span class="text-green">Constante</span></h2>
    <div class="stat-box"><div class="stat-num">25,400+</div><div style="font-size:12px;font-weight:700;color:var(--muted);">UTILISATEURS ACTIFS</div></div>
    <div class="stat-box"><div class="stat-num" style="color:#f59e0b;">4,850+</div><div style="font-size:12px;font-weight:700;color:var(--muted);">SERVICES ACTIFS</div></div>
    <div class="stat-box"><div class="stat-num">1,524,300+</div><div style="font-size:12px;font-weight:700;color:var(--muted);">COMMANDES TRAITEES</div></div>
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-layer-group text-green"></i> RESEAUX SOCIAUX</div>
    <h2 class="title-xl">Solutions Pour <span class="text-green">Toutes Les Plateformes</span></h2>
    {% for p in platforms %}
    <div class="card">
      <div class="plat-icon" style="background:{{ p.bg }};color:{{ p.color }};"><i class="{{ p.icon }}"></i></div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:8px;">{{ p.title }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ p.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-shoe-prints text-green"></i> PROCESSUS SIMPLE</div>
    <h2 class="title-xl">Comment Ca <span class="text-green">Marche</span></h2>
    {% for st in steps %}
    <div class="card">
      <div class="step-num {{ 'green' if st.num == '4' else '' }}">{{ st.num }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:8px;">{{ st.title }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ st.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-star text-green"></i> NOS ATOUTS</div>
    <h2 class="title-xl">Pourquoi Choisir <span class="text-green">Notre Panel ?</span></h2>
    {% for at in atouts %}
    <div class="card">
      <div class="plat-icon" style="background:#dcfce7;color:#16a34a;"><i class="{{ at.icon }}"></i></div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:8px;">{{ at.title }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ at.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-location-dot text-green"></i> SERVICES GEOLOCALISES</div>
    <h2 class="title-xl">Developpez Votre <span class="text-green">Portee Mondiale</span></h2>
    {% for c in countries %}
    <div class="card">
      <div style="font-size:32px;font-weight:800;margin-bottom:10px;color:#22c55e;">{{ c.flag }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:6px;">SMM Panel {{ c.name }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ c.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill"><i class="fa-solid fa-credit-card text-green"></i> PAIEMENT FLEXIBLE</div>
    <h2 class="title-xl">Methodes de Paiement <span class="text-green">Securisees</span></h2>
    {% for pm in payments %}
    <div class="card">
      <div class="plat-icon" style="background:{{ pm.bg }};color:{{ pm.color }};"><i class="{{ pm.icon }}"></i></div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:4px;">{{ pm.name }}</h3>
      <p style="color:var(--muted);font-size:13px;">{{ pm.sub }}</p>
    </div>
    {% endfor %}
  </div>

  <div class="card" style="margin-top:24px;">
    <div class="badge-pill"><i class="fa-solid fa-headset text-green"></i> SUPPORT CLIENT</div>
    <h2 class="title-xl">Besoin <span class="text-green">d'Assistance ?</span></h2>
    <p style="color:var(--muted);font-size:13px;margin-bottom:16px;">Notre equipe est disponible 24h/24 et 7j/7 sur WhatsApp pour vos recharges Mobile Money RDC et commandes.</p>
    <a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="btn btn-green" style="border-radius:14px;">Contacter le Support</a>
  </div>

  <div style="margin-top:28px;text-align:left;">
    <div style="text-align:center;margin-bottom:16px;"><div class="badge-pill"><i class="fa-solid fa-circle-question text-green"></i> FAQ</div></div>
    {% for f in faqs %}
    <details class="card" style="padding:16px;">
      <summary style="font-weight:700;font-size:14px;cursor:pointer;">{{ f.q }}</summary>
      <p style="color:var(--muted);font-size:13px;margin-top:10px;line-height:1.5;">{{ f.a }}</p>
    </details>
    {% endfor %}
  </div>
</div>

<footer class="footer-dark">
  <div class="container">
    <h3>{{ s.site_name }}<span class="text-green">.</span></h3>
    <p style="font-size:13px;line-height:1.6;margin-bottom:18px;">Le Panel SMM le plus rapide, abordable et fiable en RDC et en Afrique. Boostez vos reseaux sociaux 24h/24.</p>
    <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;margin-bottom:22px;">
      <div><i class="fa-solid fa-phone" style="color:#f59e0b;margin-right:8px;"></i> +{{ s.whatsapp_num }}</div>
      <div><i class="fa-solid fa-location-dot" style="color:#f59e0b;margin-right:8px;"></i> Congo Kinshasa (RDC)</div>
    </div>
    <h3>Liens Rapides</h3><div class="footer-line"></div>
    <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;margin-bottom:22px;">
      <a href="/">Accueil</a>
      <a href="/services-public">Services</a>
      <a href="/register">S'inscrire</a>
      <a href="/admin">Administration</a>
    </div>
    <p style="text-align:center;font-size:12px;color:#64748b;border-top:1px solid #1e293b;padding-top:18px;">Copyright 2026 © {{ s.site_name }}. Tous droits reserves.</p>
  </div>
</footer>
<a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="wa-float"><i class="fa-brands fa-whatsapp"></i></a>
</body></html>"""

REGISTER_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Inscription - {{ s.site_name }}</title>""" + BASE_CSS + """</head><body>
<div class="topbar">
  <a href="/" class="brand"><div class="brand-icon"><i class="fa-solid fa-rocket"></i></div><span>Luka-<span class="text-green">Boost</span></span></a>
  <a href="/" style="font-size:13px;font-weight:700;">Connexion</a>
</div>
<div class="container" style="padding-top:24px;">
  <h1 style="font-size:26px;font-weight:800;margin-bottom:16px;">S'inscrire maintenant</h1>
  {% if msg %}<div class="alert err">{{ msg }}</div>{% endif %}
  <form method="POST" class="card">
    <div class="input-group"><label>Nom d'utilisateur</label><div class="input-box"><i class="fa-solid fa-user"></i><input type="text" name="username" required></div></div>
    <div class="input-group"><label>E-mail</label><div class="input-box"><i class="fa-solid fa-envelope"></i><input type="email" name="email" required></div></div>
    <div class="input-group"><label>Mot de passe</label><div class="input-box"><i class="fa-solid fa-lock"></i><input type="password" name="password" required></div></div>
    <div class="input-group"><label>Confirmer le mot de passe</label><div class="input-box"><i class="fa-solid fa-lock"></i><input type="password" name="confirm" required></div></div>
    <button type="submit" class="btn btn-grad">S'inscrire</button>
  </form>
</div></body></html>"""

DASH_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Dashboard - {{ s.site_name }}</title>""" + BASE_CSS + """</head><body>
<div class="topbar dark-bar">
  <div style="display:flex;align-items:center;gap:12px;">
    <button onclick="document.getElementById('drawer').classList.add('open')" style="background:none;border:none;color:#fff;font-size:22px;cursor:pointer;"><i class="fa-solid fa-bars"></i></button>
    <a href="/dashboard" class="brand"><div class="brand-icon" style="background:#facc15;color:#0f172a;"><i class="fa-solid fa-rocket"></i></div><span>Luka-<span class="text-green">Boost</span></span></a>
  </div>
  <div>
    <button onclick="document.body.classList.toggle('dark')" style="background:#1e293b;border:none;color:#facc15;padding:7px 11px;border-radius:99px;cursor:pointer;"><i class="fa-solid fa-moon"></i> / <i class="fa-solid fa-sun"></i></button>
  </div>
</div>

<div class="drawer" id="drawer" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="drawer-panel">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
      <span style="font-weight:800;font-size:18px;">Luka-<span class="text-green">Boost</span></span>
      <button onclick="document.getElementById('drawer').classList.remove('open')" style="background:#ef4444;border:none;color:#fff;width:30px;height:30px;border-radius:50%;"><i class="fa-solid fa-xmark"></i></button>
    </div>
    <div style="background:#131a2a;border:1px solid #22c55e;border-radius:16px;padding:16px;text-align:center;margin-bottom:16px;">
      <div style="width:56px;height:56px;border-radius:50%;background:var(--grad);margin:0 auto 8px;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;">{{ user.username[0]|upper }}</div>
      <div style="font-weight:800;margin-bottom:8px;">{{ user.username }}</div>
      <div style="background:var(--grad);padding:6px 12px;border-radius:99px;font-weight:800;font-size:14px;">$ {{ "%.2f"|format(user.balance) }} ({{ "{:,.0f}".format(user.balance * (s.usd_to_fc|float)) }} FC)</div>
    </div>
    <a href="/dashboard?tab=order" class="drawer-link {{ 'active' if tab=='order' else '' }}"><i class="fa-solid fa-cart-shopping"></i> Nouvelle commande</a>
    <a href="/dashboard?tab=orders" class="drawer-link {{ 'active' if tab=='orders' else '' }}"><i class="fa-solid fa-clock-rotate-left"></i> Historique commandes</a>
    <a href="/dashboard?tab=funds" class="drawer-link {{ 'active' if tab=='funds' else '' }}"><i class="fa-solid fa-wallet"></i> Ajouter des fonds</a>
    <a href="/dashboard?tab=services" class="drawer-link {{ 'active' if tab=='services' else '' }}"><i class="fa-solid fa-list"></i> Tous les services</a>
    <a href="/dashboard?tab=support" class="drawer-link {{ 'active' if tab=='support' else '' }}"><i class="fa-solid fa-headset"></i> Support Client</a>
    <a href="/logout" class="drawer-link" style="color:#f87171;margin-top:16px;"><i class="fa-solid fa-right-from-bracket"></i> Deconnexion</a>
  </div>
</div>

<div class="container">
  {% if msg %}<div class="alert {{ 'err' if err else '' }}" style="margin-top:14px;">{{ msg }}</div>{% endif %}

  <div class="dash-grid-4">
    <div class="mini-card">
      <div style="width:36px;height:36px;border-radius:10px;background:#ffedd5;color:#f97316;display:flex;align-items:center;justify-content:center;"><i class="fa-solid fa-user"></i></div>
      <div><div style="font-size:11px;color:var(--muted);">Utilisateur</div><div style="font-weight:800;font-size:14px;">{{ user.username }}</div></div>
    </div>
    <div class="mini-card">
      <div style="width:36px;height:36px;border-radius:10px;background:#dcfce7;color:#16a34a;display:flex;align-items:center;justify-content:center;"><i class="fa-solid fa-sack-dollar"></i></div>
      <div><div style="font-size:11px;color:var(--muted);">Solde</div><div style="font-weight:800;font-size:14px;">$ {{ "%.2f"|format(user.balance) }}</div><div style="font-size:10px;color:#22c55e;font-weight:700;">{{ "{:,.0f}".format(user.balance * (s.usd_to_fc|float)) }} FC</div></div>
    </div>
    <div class="mini-card">
      <div style="width:36px;height:36px;border-radius:10px;background:#fef3c7;color:#d97706;display:flex;align-items:center;justify-content:center;"><i class="fa-solid fa-bag-shopping"></i></div>
      <div><div style="font-size:11px;color:var(--muted);">Commandes</div><div style="font-weight:800;font-size:14px;">{{ order_count }}</div></div>
    </div>
    <div class="mini-card">
      <div style="width:36px;height:36px;border-radius:10px;background:#fce7f3;color:#db2777;display:flex;align-items:center;justify-content:center;"><i class="fa-solid fa-bullhorn"></i></div>
      <div><div style="font-size:11px;color:var(--muted);">Annonce</div><a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" style="display:inline-block;background:#22c55e;color:#fff;font-size:11px;font-weight:700;padding:3px 10px;border-radius:6px;margin-top:2px;">Rejoindre</a></div>
    </div>
  </div>

  {% if tab == 'order' %}
  <div class="net-grid">
    <div class="net-btn active" onclick="filterPlat('ALL', this)"><i class="fa-solid fa-layer-group"></i></div>
    <div class="net-btn" onclick="filterPlat('TikTok', this)"><i class="fa-brands fa-tiktok"></i></div>
    <div class="net-btn" onclick="filterPlat('Instagram', this)"><i class="fa-brands fa-instagram" style="color:#ec4899;"></i></div>
    <div class="net-btn" onclick="filterPlat('Facebook', this)"><i class="fa-brands fa-facebook" style="color:#3b82f6;"></i></div>
    <div class="net-btn" onclick="filterPlat('YouTube', this)"><i class="fa-brands fa-youtube" style="color:#ef4444;"></i></div>
    <div class="net-btn" onclick="filterPlat('X', this)"><i class="fa-brands fa-twitter" style="color:#38bdf8;"></i></div>
    <div class="net-btn" onclick="filterPlat('Telegram', this)"><i class="fa-brands fa-telegram" style="color:#0ea5e9;"></i></div>
    <div class="net-btn" onclick="filterPlat('WhatsApp', this)"><i class="fa-brands fa-whatsapp" style="color:#22c55e;"></i></div>
  </div>

  <div class="card">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px;">
      <a href="/dashboard?tab=order" class="btn" style="background:#f59e0b;color:#fff;border-radius:12px;padding:10px;font-size:13px;"><i class="fa-solid fa-cart-plus"></i> Nouvelle commande</a>
      <a href="/dashboard?tab=funds" class="btn" style="background:var(--input-bg);color:#f59e0b;border:1px solid #f59e0b;border-radius:12px;padding:10px;font-size:13px;"><i class="fa-solid fa-wallet"></i> Ajouter des fonds</a>
    </div>

    <form method="POST" action="/order">
      <div class="input-group">
        <label>Rechercher un service</label>
        <div class="input-box"><i class="fa-solid fa-magnifying-glass"></i><input type="text" id="searchBox" onkeyup="searchServices()" placeholder="Ex: TikTok vues, Instagram..."></div>
      </div>
      <div class="input-group">
        <label>Service</label>
        <div class="input-box">
          <select name="service_id" id="serviceSelect" onchange="calcPrice()" required>
            {% for sv in services %}
            <option value="{{ sv.id }}" data-plat="{{ sv.platform }}" data-rate="{{ sv.rate }}" data-min="{{ sv.min_qty }}" data-max="{{ sv.max_qty }}" data-avg="{{ sv.avg_time }}">
              #{{ sv.id }} - {{ sv.name }} (${{ "%.2f"|format(sv.rate) }}/1000)
            </option>
            {% endfor %}
          </select>
        </div>
      </div>
      <div class="input-group">
        <label>Temps moyen</label>
        <div class="input-box"><i class="fa-regular fa-clock"></i><input type="text" id="avgTime" readonly value="15 minutes"></div>
      </div>
      <div class="input-group">
        <label>Lien (Link)</label>
        <div class="input-box"><i class="fa-solid fa-link"></i><input type="url" name="link" placeholder="https://..." required></div>
      </div>
      <div class="input-group">
        <label>Quantite</label>
        <div class="input-box"><i class="fa-solid fa-hashtag"></i><input type="number" name="quantity" id="qtyInput" oninput="calcPrice()" value="1000" min="10" required></div>
        <div id="minMaxText" style="font-size:11px;color:var(--muted);margin-top:4px;">Min: 10 - Max: 100000</div>
      </div>
      <div class="input-group">
        <label>Frais totaux (USD & Francs Congolais)</label>
        <div class="input-box" style="justify-content:space-between;padding:12px 14px;font-weight:800;">
          <span id="priceUsd">$ 0.00</span>
          <span id="priceFc" style="color:#22c55e;">0 FC</span>
        </div>
      </div>
      <button type="submit" class="btn btn-grad">Soumettre la commande</button>
    </form>
  </div>

  {% elif tab == 'funds' %}
  <div class="card" style="background:#0b0f19;color:#fff;">
    <div style="display:flex;gap:8px;margin-bottom:16px;">
      <span style="background:#fff;color:#0f172a;padding:8px 14px;border-radius:10px;font-weight:800;font-size:13px;"><i class="fa-solid fa-mobile-screen"></i> Mobile Money RDC</span>
    </div>
    <p style="font-size:12px;font-weight:800;margin-bottom:12px;">PAIEMENT RDC & CARTE (M-PESA, ORANGE, AIRTEL, ILLICOCASH)</p>
    <div class="pay-grid">
      <div class="pay-card selected" onclick="selectPay('M-Pesa Vodacom RDC', '{{ s.mpesa_num }}', this)">
        <span class="pay-tag">RDC</span>
        <div style="width:42px;height:42px;border-radius:10px;background:#ef4444;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;margin:0 auto 8px;">M</div>
        <div style="font-weight:800;font-size:14px;">M-Pesa</div>
        <div style="font-size:11px;color:#64748b;">Vodacom RDC</div>
      </div>
      <div class="pay-card" onclick="selectPay('Orange Money RDC', '{{ s.orange_num }}', this)">
        <span class="pay-tag">RDC</span>
        <div style="width:42px;height:42px;border-radius:10px;background:#f97316;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;margin:0 auto 8px;">OM</div>
        <div style="font-weight:800;font-size:14px;">Orange Money</div>
        <div style="font-size:11px;color:#64748b;">Orange RDC</div>
      </div>
      <div class="pay-card" onclick="selectPay('Airtel Money RDC', '{{ s.airtel_num }}', this)">
        <span class="pay-tag">RDC</span>
        <div style="width:42px;height:42px;border-radius:10px;background:#dc2626;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;margin:0 auto 8px;">A</div>
        <div style="font-weight:800;font-size:14px;">Airtel Money</div>
        <div style="font-size:11px;color:#64748b;">Airtel RDC</div>
      </div>
      <div class="pay-card" onclick="selectPay('Illicocash Rawbank RDC', '{{ s.illico_num }}', this)">
        <span class="pay-tag">RDC</span>
        <div style="width:42px;height:42px;border-radius:10px;background:#2563eb;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;margin:0 auto 8px;"><i class="fa-solid fa-wallet"></i></div>
        <div style="font-weight:800;font-size:14px;">Illicocash</div>
        <div style="font-size:11px;color:#64748b;">Rawbank RDC</div>
      </div>
    </div>

    <div style="background:#131a2a;border:1px solid #1e293b;border-radius:14px;padding:14px;margin-top:16px;">
      <div style="font-size:12px;color:#94a3b8;">Envoyez votre depot au numero :</div>
      <div id="payNumber" style="font-size:18px;font-weight:800;color:#22c55e;margin:4px 0;">{{ s.mpesa_num }}</div>
      <div style="font-size:11px;color:#cbd5e1;">Taux du jour : 1 USD = {{ s.usd_to_fc }} FC</div>
    </div>

    <form method="POST" action="/deposit" style="margin-top:14px;">
      <input type="hidden" name="method" id="payMethodInput" value="M-Pesa Vodacom RDC">
      <div class="input-group">
        <label style="color:#fff;">Montant en USD (\$)</label>
        <div class="input-box" style="background:#1e293b;border-color:#334155;"><input type="number" step="0.5" min="1" name="amount_usd" id="depUsd" oninput="calcDep()" value="5" style="color:#fff;" required></div>
        <div id="depFcInfo" style="font-size:12px;color:#22c55e;margin-top:4px;font-weight:700;">Equivalent a payer : 14,250 FC</div>
      </div>
      <div class="input-group">
        <label style="color:#fff;">ID Transaction / Numero expediteur</label>
        <div class="input-box" style="background:#1e293b;border-color:#334155;"><input type="text" name="reference" placeholder="Ex: MP261230... ou votre numero" style="color:#fff;" required></div>
      </div>
      <button type="submit" class="btn btn-grad">Confirmer le depot</button>
    </form>
  </div>

  {% elif tab == 'orders' %}
  <div class="card">
    <h3 style="font-weight:800;margin-bottom:12px;">Historique de mes commandes</h3>
    {% for o in orders %}
    <div style="border-bottom:1px solid var(--border);padding:12px 0;font-size:13px;">
      <div style="display:flex;justify-content:space-between;font-weight:700;">
        <span>#{{ o.id }} - {{ o.service_name }}</span>
        <span style="color:#22c55e;">${{ "%.2f"|format(o.charge) }}</span>
      </div>
      <div style="color:var(--muted);font-size:12px;margin:4px 0;">Qte: {{ o.quantity }} - Statut: <strong>{{ o.status }}</strong></div>
    </div>
    {% else %}<p style="color:var(--muted);font-size:13px;">Aucune commande pour le moment.</p>{% endfor %}
  </div>

  {% elif tab == 'services' %}
  <div class="card">
    <h3 style="font-weight:800;margin-bottom:12px;">Liste des Services ({{ services|length }})</h3>
    {% for sv in services %}
    <div style="border-bottom:1px solid var(--border);padding:10px 0;font-size:13px;">
      <div style="font-weight:700;">#{{ sv.id }} [{{ sv.platform }}] {{ sv.name }}</div>
      <div style="color:#22c55e;font-weight:700;">${{ "%.2f"|format(sv.rate) }} / 1000 ({{ "{:,.0f}".format(sv.rate * (s.usd_to_fc|float)) }} FC)</div>
    </div>
    {% endfor %}
  </div>

  {% elif tab == 'support' %}
  <div class="card">
    <h3 style="font-weight:800;margin-bottom:12px;">Ouvrir un Ticket Support</h3>
    <form method="POST" action="/ticket">
      <div class="input-group"><label>Sujet</label><div class="input-box"><input type="text" name="subject" placeholder="Probleme commande ou depot" required></div></div>
      <div class="input-group"><label>Message</label><div class="input-box"><textarea name="message" rows="3" required></textarea></div></div>
      <button type="submit" class="btn btn-green">Envoyer au support</button>
    </form>
  </div>
  {% endif %}
</div>

<a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="wa-float"><i class="fa-brands fa-whatsapp"></i></a>
<script>
const rateFc = {{ s.usd_to_fc|float }};
function calcPrice() {
  const sel = document.getElementById('serviceSelect');
  if(!sel) return;
  const opt = sel.options[sel.selectedIndex];
  const rate = parseFloat(opt.dataset.rate || 0);
  const qty = parseInt(document.getElementById('qtyInput').value || 0);
  const usd = (rate * qty) / 1000;
  document.getElementById('priceUsd').innerText = '$ ' + usd.toFixed(3);
  document.getElementById('priceFc').innerText = Math.round(usd * rateFc).toLocaleString() + ' FC';
  document.getElementById('avgTime').value = opt.dataset.avg || '15 minutes';
  document.getElementById('minMaxText').innerText = 'Min: ' + opt.dataset.min + ' - Max: ' + opt.dataset.max;
}
function filterPlat(plat, el) {
  document.querySelectorAll('.net-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
  const sel = document.getElementById('serviceSelect');
  let firstVisible = -1;
  for(let i=0; i<sel.options.length; i++) {
    const show = (plat === 'ALL' || sel.options[i].dataset.plat === plat);
    sel.options[i].style.display = show ? '' : 'none';
    if(show && firstVisible === -1) firstVisible = i;
  }
  if(firstVisible !== -1) { sel.selectedIndex = firstVisible; calcPrice(); }
}
function searchServices() {
  const q = document.getElementById('searchBox').value.toLowerCase();
  const sel = document.getElementById('serviceSelect');
  for(let i=0; i<sel.options.length; i++) {
    sel.options[i].style.display = sel.options[i].text.toLowerCase().includes(q) ? '' : 'none';
  }
}
function selectPay(method, num, el) {
  document.querySelectorAll('.pay-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
  document.getElementById('payMethodInput').value = method;
  document.getElementById('payNumber').innerText = num;
}
function calcDep() {
  const u = parseFloat(document.getElementById('depUsd').value || 0);
  document.getElementById('depFcInfo').innerText = 'Equivalent a payer : ' + Math.round(u * rateFc).toLocaleString() + ' FC';
}
calcPrice();
</script></body></html>"""

ADMIN_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Admin - {{ s.site_name }}</title>""" + BASE_CSS + """</head>
<body style="background:#0b0f19;color:#fff;">
<div class="container" style="padding-top:24px;">
  {% if not is_admin %}
  <div class="card" style="background:rgba(30,41,59,.85);border-color:#334155;color:#fff;margin-top:60px;">
    <h2 style="text-align:center;margin-bottom:16px;">Admin <span class="text-green">Luka-Boost</span></h2>
    {% if msg %}<div class="alert err">{{ msg }}</div>{% endif %}
    <form method="POST" action="/admin">
      <div class="input-group"><label style="color:#cbd5e1;">Identifiant</label><div class="input-box" style="background:#0f172a;"><input type="text" name="user" required style="color:#fff;"></div></div>
      <div class="input-group"><label style="color:#cbd5e1;">Mot de passe</label><div class="input-box" style="background:#0f172a;"><input type="password" name="pass" required style="color:#fff;"></div></div>
      <button type="submit" class="btn btn-grad">Connexion Admin</button>
    </form>
  </div>
  {% else %}
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
    <h2>Panel <span class="text-green">Admin</span></h2>
    <a href="/admin/logout" style="color:#f87171;font-weight:700;font-size:13px;">Quitter</a>
  </div>
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}

  <div class="dash-grid-4">
    <div class="stat-box" style="background:#1e3a8a;border:none;"><div class="stat-num">{{ stats.users }}</div><div style="font-size:11px;">Total Users</div></div>
    <div class="stat-box" style="background:#065f46;border:none;"><div class="stat-num">{{ stats.orders }}</div><div style="font-size:11px;">Total Orders</div></div>
    <div class="stat-box" style="background:#7f1d1d;border:none;"><div class="stat-num">{{ stats.pending_dep }}</div><div style="font-size:11px;">Depots en attente</div></div>
    <div class="stat-box" style="background:#78350f;border:none;"><div class="stat-num">{{ stats.services }}</div><div style="font-size:11px;">Services</div></div>
  </div>

  <div class="card" style="background:#131a2a;border-color:#1e293b;color:#fff;">
    <h3 style="margin-bottom:12px;color:#22c55e;">Validation Depots Mobile Money RDC</h3>
    {% for d in deposits %}
    <div style="border-bottom:1px solid #1e293b;padding:10px 0;font-size:13px;">
      <div><strong>{{ d.username }}</strong> - {{ d.method }} - <strong>${{ "%.2f"|format(d.amount_usd) }}</strong> ({{ "{:,.0f}".format(d.amount_fc) }} FC)</div>
      <div style="color:#94a3b8;font-size:12px;">Ref: {{ d.reference }} - Statut: {{ d.status }}</div>
      {% if d.status == 'En attente' %}
      <div style="display:flex;gap:8px;margin-top:8px;">
        <a href="/admin/approve_deposit/{{ d.id }}" style="background:#22c55e;color:#fff;padding:5px 12px;border-radius:8px;font-weight:700;font-size:12px;">Valider + Crediter</a>
        <a href="/admin/reject_deposit/{{ d.id }}" style="background:#ef4444;color:#fff;padding:5px 12px;border-radius:8px;font-weight:700;font-size:12px;">Refuser</a>
      </div>
      {% endif %}
    </div>
    {% else %}<p style="color:#94a3b8;font-size:13px;">Aucun depot.</p>{% endfor %}
  </div>

  <form method="POST" action="/admin/settings" class="card" style="background:#131a2a;border-color:#1e293b;color:#fff;">
    <h3 style="margin-bottom:12px;color:#f59e0b;">Reglages API, Taux FC & Numeros RDC</h3>
    <div class="input-group"><label style="color:#cbd5e1;">URL API Fournisseur</label><div class="input-box" style="background:#0f172a;"><input type="text" name="api_url" value="{{ s.api_url }}" placeholder="https://fournisseur.com" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Cle API Fournisseur</label><div class="input-box" style="background:#0f172a;"><input type="text" name="api_key" value="{{ s.api_key }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Marge beneficiaire (%)</label><div class="input-box" style="background:#0f172a;"><input type="number" name="profit_margin" value="{{ s.profit_margin }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Taux 1 USD en Francs Congolais (FC)</label><div class="input-box" style="background:#0f172a;"><input type="number" name="usd_to_fc" value="{{ s.usd_to_fc }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Numero M-Pesa RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="mpesa_num" value="{{ s.mpesa_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Numero Airtel Money RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="airtel_num" value="{{ s.airtel_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Numero Orange Money RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="orange_num" value="{{ s.orange_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Numero Illicocash RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="illico_num" value="{{ s.illico_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Numero WhatsApp Support (sans +)</label><div class="input-box" style="background:#0f172a;"><input type="text" name="whatsapp_num" value="{{ s.whatsapp_num }}" style="color:#fff;"></div></div>
    <button type="submit" class="btn btn-grad">Enregistrer les reglages</button>
  </form>

  <div class="card" style="background:#131a2a;border-color:#1e293b;color:#fff;">
    <h3 style="margin-bottom:10px;">Importer les services via API</h3>
    <a href="/admin/import_services" class="btn btn-green" style="border-radius:12px;">Importer automatiquement les services API</a>
  </div>
  {% endif %}
</div></body></html>"""

@app.route("/")
def index():
    platforms = [
        {"icon": "fa-brands fa-instagram", "bg": "#fce7f3", "color": "#db2777", "title": "Croissance Instagram", "desc": "Augmentez votre nombre d'abonnes, generez plus de likes et boostez les vues de vos Reels."},
        {"icon": "fa-brands fa-facebook", "bg": "#dbeafe", "color": "#2563eb", "title": "Engagement Facebook", "desc": "Developpez votre page professionnelle avec des abonnes, likes et vues video reels."},
        {"icon": "fa-brands fa-youtube", "bg": "#fee2e2", "color": "#dc2626", "title": "Autorite YouTube", "desc": "Faites decoller votre chaine avec de vrais abonnes et des vues a haute retention."},
        {"icon": "fa-brands fa-tiktok", "bg": "#f1f5f9", "color": "#0f172a", "title": "Viralite TikTok", "desc": "Dominez l'algorithme For You. Propulsez vos videos avec des milliers de vues et likes."},
        {"icon": "fa-brands fa-twitter", "bg": "#e0f2fe", "color": "#0284c7", "title": "Influence Twitter (X)", "desc": "Achetez des retweets, des likes et des abonnes pour donner plus de poids a votre marque."},
        {"icon": "fa-brands fa-whatsapp", "bg": "#dcfce7", "color": "#16a34a", "title": "Marketing WhatsApp", "desc": "Optimisez vos chaines et groupes WhatsApp avec des membres actifs."},
    ]
    steps = [
        {"num": "1", "title": "Inscription Rapide", "desc": "Creez votre compte gratuitement en une seconde. Tableau de bord securise."},
        {"num": "2", "title": "Recharge de Solde", "desc": "Deposez facilement via M-Pesa, Airtel Money, Orange Money, Illicocash ou Crypto."},
        {"num": "3", "title": "Passer une Commande", "desc": "Choisissez un service SMM, collez le lien de votre publication et confirmez."},
        {"num": "4", "title": "Resultats Immediats", "desc": "Profitez de services livres a temps et regardez vos chiffres augmenter."},
    ]
    atouts = [
        {"icon": "fa-solid fa-shield-halved", "title": "Sans Mot de Passe", "desc": "Aucun acces a votre compte n'est requis. Seul votre lien public suffit."},
        {"icon": "fa-solid fa-code", "title": "API Performante", "desc": "Prise en charge API complete pour les revendeurs et agences."},
        {"icon": "fa-solid fa-headset", "title": "Support 24/7", "desc": "Notre equipe d'assistance dediee repond a toutes vos questions sur WhatsApp."},
        {"icon": "fa-solid fa-gauge-high", "title": "Tableau de Bord Intuitif", "desc": "Suivez vos commandes et conversions USD/FC en temps reel."},
        {"icon": "fa-solid fa-tags", "title": "Tarifs Imbattables", "desc": "Prix directs fournisseur accessibles a tous les budgets en RDC."},
        {"icon": "fa-solid fa-truck-fast", "title": "Livraison Express", "desc": "Traitement automatise en quelques secondes apres validation."},
    ]
    countries = [
        {"flag": "CD", "name": "RD Congo", "desc": "Influence massive, vues et followers cibles pour une visibilite rapide en Republique Democratique du Congo."},
        {"flag": "CI", "name": "Cote d'Ivoire", "desc": "Ciblage precis pour influencer la communaute ivoirienne."},
        
