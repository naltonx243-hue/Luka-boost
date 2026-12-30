import os
import sqlite3
import requests
from datetime import datetime
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_ultra_secret_key_2026_rdc")
DB_PATH = os.environ.get("DB_PATH", "lukaboost.db")

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "admin123")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        balance REAL DEFAULT 0.0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        api_service_id TEXT,
        platform TEXT NOT NULL,
        category TEXT NOT NULL,
        name TEXT NOT NULL,
        rate REAL NOT NULL,
        min_qty INTEGER DEFAULT 10,
        max_qty INTEGER DEFAULT 1000000,
        avg_time TEXT DEFAULT 'Instantané - 15 min',
        description TEXT DEFAULT 'Service haute qualité, démarrage rapide sans mot de passe.'
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        service_id INTEGER NOT NULL,
        service_name TEXT NOT NULL,
        link TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        charge REAL NOT NULL,
        api_order_id TEXT,
        status TEXT DEFAULT 'En cours',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        method TEXT NOT NULL,
        amount_usd REAL NOT NULL,
        amount_fc REAL NOT NULL,
        reference TEXT NOT NULL,
        status TEXT DEFAULT 'En attente',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        reply TEXT DEFAULT '',
        status TEXT DEFAULT 'Ouvert',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        bonus_percent REAL DEFAULT 10.0,
        active INTEGER DEFAULT 1
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )''')

    defaults = {
        "site_name": "Luka-Boost",
        "site_tagline": "AfricaBoost RDC",
        "usd_to_fc": "2850",
        "api_url": "https://example.com",
        "api_key": "",
        "profit_margin": "35",
        "whatsapp_number": "+243824387288",
        "support_email": "support@lukaboost.com",
        "mpesa_num": "+243 81 000 0000 (Luka-Boost RDC)",
        "orange_num": "+243 89 000 0000 (Luka-Boost RDC)",
        "airtel_num": "+243 99 000 0000 (Luka-Boost RDC)",
        "illicocash_num": "00012-0000000000-00 (Rawbank RDC)",
        "usdt_address": "TYourTronTRC20WalletAddressHere2026",
        "announcement": "Rejoignez notre canal WhatsApp officiel pour les promos flash RDC !"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    c.execute("SELECT COUNT(*) FROM services")
    if c.fetchone()[0] == 0:
        sample_services = [
            ("1001", "TikTok", "TikTok - Likes [ Profils HQ - Fonctionne ]", "43922 TikTok Likes ~ Haute Qualité [Instantané]", 0.45, 10, 1000000, "5 minutes"),
            ("1002", "TikTok", "TikTok - Vues [ Ultra Rapide ]", "43925 TikTok Vues ~ Viral For You [100K/Jour]", 0.12, 100, 5000000, "2 minutes"),
            ("1003", "TikTok", "TikTok - Abonnés [ Réels & Stables ]", "43930 TikTok Followers ~ Garantie 30 Jours", 1.85, 10, 500000, "15 minutes"),
            ("2001", "Instagram", "Instagram - Abonnés [ HQ + Garantie ]", "10412 Instagram Followers ~ Profils Réels [Garantie 30j]", 1.20, 10, 500000, "10 minutes"),
            ("2002", "Instagram", "Instagram - Likes & Vues Reels", "10418 Instagram Likes ~ Démarrage Instantané", 0.35, 10, 200000, "3 minutes"),
            ("3001", "Facebook", "Facebook - Followers Page & Profil", "20510 Facebook Page Likes + Followers [Monétisation]", 1.60, 50, 500000, "20 minutes"),
            ("3002", "Facebook", "Facebook - Likes Post & Vues Vidéo", "20515 Facebook Post Likes ~ Rapide", 0.55, 20, 100000, "8 minutes"),
            ("4001", "YouTube", "YouTube - Vues Haute Rétention", "30102 YouTube Vues ~ Monétisable & Stable", 1.90, 100, 1000000, "30 minutes"),
            ("4002", "YouTube", "YouTube - Abonnés Chaîne", "30108 YouTube Abonnés ~ Sans Perte", 4.50, 50, 100000, "1 heure"),
            ("5001", "Telegram", "Telegram - Membres Canal & Groupe", "50201 Telegram Membres ~ Sans Chute", 1.10, 50, 500000, "6 minutes"),
            ("6001", "Twitter", "Twitter (X) - Abonnés & Likes", "60301 X (Twitter) Followers HQ", 2.10, 20, 200000, "15 minutes"),
            ("7001", "WhatsApp", "WhatsApp - Abonnés Chaîne Officielle", "70401 WhatsApp Channel Followers ~ Afrique & Monde", 3.20, 20, 100000, "12 minutes"),
            ("8001", "Spotify", "Spotify - Écoutes & Abonnés Artiste", "80501 Spotify Plays Premium", 1.40, 100, 1000000, "25 minutes"),
        ]
        c.executemany(
            "INSERT INTO services (api_service_id, platform, category, name, rate, min_qty, max_qty, avg_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            sample_services
        )

    conn.commit()
    conn.close()


init_db()


def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("home") + "#login-box")
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


BASE_HEAD = """
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ settings.site_name }} — Panel SMM #1 en RDC</title>
  <link href="https://googleapis.com" rel="stylesheet">
  <link rel="stylesheet" href="https://cloudflare.com">
  <style>
    :root {
      --bg-page: #f4f7f5;
      --bg-card: #ffffff;
      --text-main: #0f172a;
      --text-muted: #64748b;
      --green: #4ade80;
      --green-dark: #22c55e;
      --green-soft: #dcfce7;
      --orange: #f59e0b;
      --border: #e2e8f0;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
    body { background: var(--bg-page); color: var(--text-main); line-height: 1.5; }
    a { text-decoration: none; color: inherit; }

    /* Brand Logo SVG + Text */
    .brand-logo { display: inline-flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.35rem; }
    .brand-icon { width: 38px; height: 38px; border-radius: 50%; background: #0f172a; display: flex; align-items: center; justify-content: center; border: 2px solid #f59e0b; color: #facc15; font-size: 1.1rem; }
    .brand-sub { display: block; font-size: 0.65rem; font-weight: 700; color: #f59e0b; letter-spacing: 0.5px; margin-top: -4px; text-align: right; }

    /* Top Navbar Public */
    .pub-nav { position: sticky; top: 0; z-index: 90; background: rgba(255,255,255,0.95); backdrop-filter: blur(8px); padding: 14px 20px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }
    .nav-actions { display: flex; gap: 10px; align-items: center; }
    .btn-pill { padding: 12px 26px; border-radius: 999px; font-weight: 700; font-size: 0.95rem; border: none; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 8px; transition: 0.2s; }
    .btn-green { background: var(--green); color: #ffffff; box-shadow: 0 8px 20px rgba(74, 222, 128, 0.35); }
    .btn-green:hover { background: var(--green-dark); transform: translateY(-1px); }
    .btn-dark { background: #0f172a; color: #ffffff; }
    .btn-dark:hover { background: #1e293b; }

    /* Sections */
    .container { max-width: 680px; margin: 0 auto; padding: 0 18px; }
    .section { padding: 48px 0; text-align: center; }
    .badge-pill { display: inline-flex; align-items: center; gap: 8px; background: #ffffff; border: 1.5px solid #bbf7d0; padding: 7px 18px; border-radius: 999px; font-size: 0.75rem; font-weight: 800; letter-spacing: 0.6px; color: #0f172a; margin-bottom: 18px; text-transform: uppercase; }
    .badge-pill i { color: var(--green-dark); font-size: 0.95rem; }
    h1.hero-title { font-size: 2.15rem; font-weight: 800; line-height: 1.2; margin-bottom: 16px; }
    h2.sec-title { font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-bottom: 14px; }
    .text-green { color: var(--green-dark); }
    .lead-text { color: var(--text-muted); font-size: 0.98rem; margin-bottom: 24px; }

    .hero-checks { list-style: none; text-align: left; max-width: 380px; margin: 0 auto 28px; display: flex; flex-direction: column; gap: 12px; font-weight: 700; font-size: 0.92rem; }
    .hero-checks li { display: flex; align-items: center; gap: 10px; }

    /* Cards */
    .card { background: #ffffff; border-radius: 22px; padding: 28px 22px; box-shadow: 0 10px 30px rgba(15, 23, 42, 0.04); border: 1px solid var(--border); margin-bottom: 18px; transition: 0.2s; }
    .card:hover { border-color: var(--green); }
    .card-soft-green { background: #f0fdf4; border-color: #bbf7d0; }
    .card-soft-amber { background: #fffbeb; border-color: #fde68a; }

    /* Inputs */
    .input-group { position: relative; margin-bottom: 14px; text-align: left; }
    .input-field { width: 100%; padding: 15px 16px 15px 44px; border-radius: 14px; border: 1px solid var(--border); background: #f1f5f9; font-size: 0.95rem; color: var(--text-main); outline: none; }
    .input-field:focus { border-color: var(--green-dark); background: #ffffff; }
    .input-icon { position: absolute; left: 16px; top: 50%; transform: translateY(-50%); color: #64748b; }

    /* Stats */
    .stat-num { font-size: 2.3rem; font-weight: 800; color: #0f172a; }
    .stat-num.amber { color: #f59e0b; }
    .stat-label { font-size: 0.78rem; font-weight: 800; letter-spacing: 1px; color: var(--text-muted); margin-top: 4px; text-transform: uppercase; }

    /* Step Boxes */
    .step-badge { width: 58px; height: 58px; border-radius: 16px; background: #0f172a; color: #ffffff; font-size: 1.4rem; font-weight: 800; display: flex; align-items: center; justify-content: center; margin: 0 auto 18px; transform: rotate(-4deg); }
    .step-badge.green { background: var(--green-dark); transform: rotate(0deg); }

    /* Icon Boxes */
    .icon-sq { width: 56px; height: 56px; border-radius: 16px; display: flex; align-items: center; justify-content: center; margin: 0 auto 16px; font-size: 1.4rem; }

    /* Flags */
    .flag-box { font-size: 2.8rem; margin-bottom: 10px; line-height: 1; }

    /* Payment Logos Grid */
    .pay-badge-box { display: inline-flex; align-items: center; justify-content: center; padding: 10px 18px; border-radius: 12px; font-weight: 800; font-size: 1rem; margin-bottom: 12px; }

    /* FAQ Accordion */
    .faq-item { background: #ffffff; border-radius: 16px; border: 1px solid var(--border); margin-bottom: 12px; text-align: left; overflow: hidden; }
    .faq-q { padding: 18px 20px; font-weight: 700; font-size: 0.98rem; display: flex; justify-content: space-between; align-items: center; cursor: pointer; }
    .faq-a { padding: 0 20px 18px; color: var(--text-muted); font-size: 0.9rem; display: none; }
    .faq-item.open .faq-a { display: block; }

    /* Dark Footer */
    .dark-footer { background: #0b0f17; color: #f8fafc; padding: 50px 20px 30px; text-align: center; margin-top: 30px; }
    .footer-contact { display: flex; flex-direction: column; gap: 14px; max-width: 340px; margin: 24px auto; text-align: left; }
    .footer-contact-row { display: flex; align-items: center; gap: 14px; font-size: 0.92rem; color: #cbd5e1; }
    .footer-ico { width: 38px; height: 38px; border-radius: 10px; background: #1e293b; color: #f59e0b; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
    .social-row { display: flex; justify-content: center; gap: 12px; margin: 24px 0; }
    .social-btn { width: 44px; height: 44px; border-radius: 12px; background: #1e293b; display: flex; align-items: center; justify-content: center; font-size: 1.2rem; }
    .footer-links h4 { font-size: 1.15rem; font-weight: 800; margin: 26px 0 12px; position: relative; display: inline-block; }
    .footer-links h4::after { content: ''; display: block; width: 36px; height: 3px; background: var(--green-dark); margin: 6px auto 0; border-radius: 2px; }
    .footer-links ul { list-style: none; display: flex; flex-direction: column; gap: 10px; color: #94a3b8; font-size: 0.92rem; }

    /* Floating WhatsApp */
    .wa-float { position: fixed; bottom: 20px; right: 18px; z-index: 999; width: 56px; height: 56px; border-radius: 50%; background: #22c55e; color: #ffffff; display: flex; align-items: center; justify-content: center; font-size: 1.7rem; box-shadow: 0 8px 25px rgba(34, 197, 94, 0.45); }

    /* Flash alerts */
    .alert { padding: 14px 18px; border-radius: 14px; margin: 14px auto; max-width: 640px; font-weight: 600; font-size: 0.9rem; background: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .alert.error { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
  </style>
</head>
<body>
"""

HOME_TEMPLATE = BASE_HEAD + """
<nav class="pub-nav">
  <a href="/" class="brand-logo">
    <div class="brand-icon"><i class="fa-solid fa-rocket"></i></div>
    <div>
      <span>{{ settings.site_name }}</span>
      <span class="brand-sub">{{ settings.site_tagline }}</span>
    </div>
  </a>
  <div class="nav-actions">
    <a href="/register" class="btn-pill btn-green" style="padding: 9px 18px; font-size: 0.85rem;">S'inscrire</a>
  </div>
</nav>

{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    <div class="container">
      {% for cat, msg in messages %}
        <div class="alert {{ 'error' if cat == 'error' else '' }}">{{ msg }}</div>
      {% endfor %}
    </div>
  {% endif %}
{% endwith %}

<div class="container">
  <!-- HERO SECTION -->
  <section class="section" style="padding-bottom: 24px;">
    <div class="badge-pill"><i class="fa-solid fa-shield-halved"></i> PANEL SÉCURISÉ ET FIABLE</div>
    <h1 class="hero-title">Fournisseur SMM Panel <span class="text-green">Fiable & Ultra-Rapide</span></h1>
    <p class="lead-text">
      {{ settings.site_name }} est la solution professionnelle idéale en RDC et en Afrique pour propulser votre présence sur les réseaux sociaux. Paiement Mobile Money RDC (M-Pesa, Airtel, Orange, Illicocash) et tarification en USD $ et FC.
    </p>
    <ul class="hero-checks">
      <li><i class="fa-solid fa-circle-check text-green"></i> Services Premium et Actifs</li>
      <li><i class="fa-solid fa-tag" style="color:#f59e0b;"></i> Des tarifs exceptionnels dès 0.12$/K</li>
      <li><i class="fa-solid fa-bolt" style="color:#eab308;"></i> Démarrage Automatique et Instantané</li>
    </ul>
    <div style="display:flex; flex-direction:column; gap:12px; max-width:300px; margin:0 auto;">
      <a href="/register" class="btn-pill btn-green">Créer un Compte</a>
      <a href="#plateformes" class="btn-pill btn-dark">Voir Nos Services</a>
    </div>
  </section>

  <!-- ESPACE CLIENT LOGIN CARD -->
  <section id="login-box" style="padding: 16px 0 36px;">
    <div class="card">
      <h2 style="text-align:center; font-size:1.65rem; font-weight:800; margin-bottom:6px;">Espace Client</h2>
      <p style="text-align:center; color:var(--text-muted); font-size:0.9rem; margin-bottom:22px;">Connectez-vous à votre tableau de bord</p>
      <form method="POST" action="/login">
        <div class="input-group">
          <i class="fa-solid fa-user input-icon"></i>
          <input type="text" name="username" class="input-field" placeholder="Nom d'utilisateur ou E-mail" required>
        </div>
        <div class="input-group">
          <i class="fa-solid fa-lock input-icon"></i>
          <input type="password" name="password" id="loginPass" class="input-field" placeholder="Mot de passe" required>
          <i class="fa-solid fa-eye" onclick="togglePass()" style="position:absolute; right:16px; top:50%; transform:translateY(-50%); color:#64748b; cursor:pointer;"></i>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.85rem; margin: 14px 0 20px;">
          <label style="display:flex; align-items:center; gap:8px; font-weight:600;">
            <input type="checkbox" checked style="accent-color:#22c55e; width:16px; height:16px;"> Se souvenir de moi
          </label>
          <a href="https://wa.me{{ settings.whatsapp_number|replace('+','') }}" class="text-green" style="font-weight:700;">Mot de passe oublié ?</a>
        </div>
        <button type="submit" class="btn-pill btn-green" style="width:100%; border-radius:14px; padding:15px;">Se Connecter</button>
      </form>
      <p style="text-align:center; margin-top:18px; font-size:0.9rem; color:var(--text-muted);">
        Pas encore de compte ? <a href="/register" style="color:#0f172a; font-weight:800;">S'inscrire</a>
      </p>
    </div>
  </section>

  <!-- NOTRE CROISSANCE -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-chart-line"></i> NOTRE CROISSANCE</div>
    <h2 class="sec-title">Une Évolution <span class="text-green">Constante</span></h2>
    <p class="lead-text">Des milliers de créateurs et d'entreprises nous font confiance pour dynamiser leur présence en ligne de manière efficace et sécurisée.</p>
    <div class="card">
      <div class="stat-num">25,400+</div>
      <div class="stat-label">UTILISATEURS ACTIFS</div>
    </div>
    <div class="card">
      <div class="stat-num amber">4,850+</div>
      <div class="stat-label">SERVICES ACTIFS</div>
    </div>
    <div class="card">
      <div class="stat-num">1,524,300+</div>
      <div class="stat-label">COMMANDES TRAITÉES</div>
    </div>
  </section>

  <!-- RÉSEAUX SOCIAUX -->
  <section id="plateformes" class="section">
    <div class="badge-pill"><i class="fa-solid fa-layer-group"></i> RÉSEAUX SOCIAUX</div>
    <h2 class="sec-title">Solutions Pour <span class="text-green">Toutes Les Plateformes</span></h2>
    <p class="lead-text">Nous fournissons des services complets pour booster votre influence sur les réseaux les plus populaires du marché.</p>

    <div class="card card-soft-green">
      <div class="icon-sq" style="background:#fce7f3; color:#e11d48;"><i class="fa-brands fa-instagram"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Croissance Instagram</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Augmentez votre nombre d'abonnés, générez plus de likes et boostez les vues de vos Reels pour améliorer votre preuve sociale.</p>
    </div>
    <div class="card card-soft-amber">
      <div class="icon-sq" style="background:#dbeafe; color:#2563eb;"><i class="fa-brands fa-facebook-f"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Engagement Facebook</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Développez votre page professionnelle. Obtenez des abonnés réels, des likes et des vues pour atteindre les critères de monétisation.</p>
    </div>
    <div class="card">
      <div class="icon-sq" style="background:#fee2e2; color:#dc2626;"><i class="fa-brands fa-youtube"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Autorité YouTube</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Faites décoller votre chaîne avec de vrais abonnés et des vues à haute rétention. Atteignez rapidement la monétisation YouTube.</p>
    </div>
    <div class="card card-soft-amber">
      <div class="icon-sq" style="background:#e2e8f0; color:#0f172a;"><i class="fa-brands fa-tiktok"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Viralité TikTok</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Dominez l'algorithme For You (Pour Toi). Propulsez vos vidéos avec des milliers de vues, likes, partages et abonnés actifs.</p>
    </div>
    <div class="card">
      <div class="icon-sq" style="background:#e0f2fe; color:#0284c7;"><i class="fa-brands fa-twitter"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Influence Twitter (X)</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Faites entendre votre voix sur X. Achetez des retweets, des likes et des abonnés pour donner plus de poids à votre marque.</p>
    </div>
    <div class="card card-soft-green">
      <div class="icon-sq" style="background:#dcfce7; color:#16a34a;"><i class="fa-brands fa-whatsapp"></i></div>
      <h3 style="font-size:1.3rem; font-weight:800; margin-bottom:8px;">Marketing WhatsApp</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Optimisez vos chaînes et groupes WhatsApp. Attirez plus de membres réels pour diffuser vos offres commerciales directement.</p>
    </div>
  </section>

  <!-- COMMENT ÇA MARCHE -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-shoe-prints"></i> PROCESSUS SIMPLE</div>
    <h2 class="sec-title">Comment Ça <span class="text-green">Marche</span></h2>
    <p class="lead-text">Notre processus de commande est entièrement rationalisé pour vous faire gagner du temps. Suivez ces 4 étapes simples.</p>

    <div class="card" style="border-color:#86efac;">
      <div class="step-badge">1</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Inscription Rapide</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Créez votre compte gratuitement en une seconde. Notre tableau de bord est hautement sécurisé et facile à naviguer.</p>
    </div>
    <div class="card">
      <div class="step-badge">2</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Recharge de Solde</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Déposez facilement via M-Pesa, Orange Money, Airtel Money, Illicocash ou Crypto en USD $ ou Francs Congolais (FC).</p>
    </div>
    <div class="card">
      <div class="step-badge">3</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Passer une Commande</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Choisissez parmi notre large gamme de services SMM, collez le lien de votre publication et confirmez en un clic.</p>
    </div>
    <div class="card card-soft-green">
      <div class="step-badge green">4</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Résultats Immédiats</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Profitez de services SMM de qualité supérieure livrés à temps. Regardez votre engagement augmenter instantanément.</p>
    </div>
  </section>

  <!-- NOS ATOUTS -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-star"></i> NOS ATOUTS</div>
    <h2 class="sec-title">Pourquoi Choisir <span class="text-green">Notre Panel ?</span></h2>
    <div class="card">
      <div class="icon-sq" style="background:#dcfce7; color:#16a34a;"><i class="fa-solid fa-shield"></i></div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Sans Mot de Passe</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Aucun membre de notre personnel ne demande votre mot de passe. Seul votre lien public est nécessaire.</p>
    </div>
    <div class="card card-soft-amber">
      <div class="icon-sq" style="background:#fef3c7; color:#d97706;"><i class="fa-solid fa-code"></i></div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">API Performante</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Prise en charge API complète pour les revendeurs souhaitant automatiser leurs commandes.</p>
    </div>
    <div class="card">
      <div class="icon-sq" style="background:#dcfce7; color:#16a34a;"><i class="fa-solid fa-headset"></i></div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Support 24/7</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Notre équipe basée à Kinshasa est toujours disponible sur WhatsApp et par ticket pour vous assister.</p>
    </div>
    <div class="card">
      <div class="icon-sq" style="background:#fef3c7; color:#d97706;"><i class="fa-solid fa-truck-fast"></i></div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">Livraison Express</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Votre commande commence à être traitée en quelques secondes par notre système automatisé.</p>
    </div>
  </section>

  <!-- SERVICES GÉOLOCALISÉS -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-location-dot"></i> SERVICES GÉOLOCALISÉS</div>
    <h2 class="sec-title">Développez Votre <span class="text-green">Portée Mondiale</span></h2>
    <p class="lead-text">Nous fournissons un engagement ciblé d'utilisateurs réels à travers l'Afrique francophone et au-delà.</p>

    <div class="card" style="border-color:#22c55e;">
      <div class="flag-box">🇨🇩</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">SMM Panel RD Congo</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Influence massive, vues et followers ciblés pour une visibilité rapide et constante en République Démocratique du Congo.</p>
    </div>
    <div class="card">
      <div class="flag-box">🇸🇳</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">SMM Panel Sénégal</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Engagement réel et croissance rapide pour dominer le marché numérique sénégalais.</p>
    </div>
    <div class="card">
      <div class="flag-box">🇨🇮</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">SMM Panel Côte d'Ivoire</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Ciblage précis pour influencer la communauté ivoirienne. Parfait pour les e-commerçants locaux.</p>
    </div>
    <div class="card">
      <div class="flag-box">🇨🇲</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">SMM Panel Cameroun</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Augmentez votre portée et votre autorité auprès du public camerounais avec nos services garantis.</p>
    </div>
    <div class="card">
      <div class="flag-box">🇫🇷</div>
      <h3 style="font-size:1.25rem; font-weight:800; margin-bottom:8px;">SMM Panel France</h3>
      <p style="color:var(--text-muted); font-size:0.92rem;">Touchez le marché européen francophone avec des services 100% organiques, ciblés et sécurisés.</p>
    </div>
  </section>

  <!-- MÉTHODES DE PAIEMENT -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-credit-card"></i> PAIEMENT FLEXIBLE</div>
    <h2 class="sec-title">Méthodes de Paiement <span class="text-green">Sécurisées</span></h2>
    <p class="lead-text">Rechargez votre portefeuille en USD $ ou Francs Congolais (FC) via nos passerelles locales et internationales.</p>

    <div class="card card-soft-amber">
      <div class="pay-badge-box" style="background:#e60000; color:#fff;">vodacom M-Pesa</div>
      <h3 style="font-size:1.2rem; font-weight:800;">M-Pesa RDC</h3>
      <p style="color:var(--text-muted); font-size:0.9rem;">Transfert mobile instantané</p>
    </div>
    <div class="card">
      <div class="pay-badge-box" style="background:#000000; color:#ff7900;">Orange Money</div>
      <h3 style="font-size:1.2rem; font-weight:800;">Orange Money RDC</h3>
      <p style="color:var(--text-muted); font-size:0.9rem;">Paiement simple et local</p>
    </div>
    <div class="card card-soft-amber">
      <div class="pay-badge-box" style="background:#ed1c24; color:#fff;">airtel money</div>
      <h3 style="font-size:1.2rem; font-weight:800;">Airtel Money RDC</h3>
      <p style="color:var(--text-muted); font-size:0.9rem;">Recharge directe par mobile</p>
    </div>
    <div class="card">
      <div class="pay-badge-box" style="background:#1d4ed8; color:#fff;">Illicocash Rawbank</div>
      <h3 style="font-size:1.2rem; font-weight:800;">Illicocash RDC</h3>
      <p style="color:var(--text-muted); font-size:0.9rem;">Paiement mobile Rawbank RDC</p>
    </div>
    <div class="card">
      <div class="pay-badge-box" style="background:#0f172a; color:#facc15;"><i class="fa-brands fa-bitcoin"></i> USDT / Crypto</div>
      <h3 style="font-size:1.2rem; font-weight:800;">Cryptomonnaie</h3>
      <p style="color:var(--text-muted); font-size:0.9rem;">Transaction 100% sécurisée</p>
    </div>
  </section>

  <!-- TÉMOIGNAGES -->
  <section class="section">
    <div class="badge-pill"><i class="fa-solid fa-comments"></i> AVIS UTILISATEURS</div>
    <h2 class="sec-title">Témoignages</h2>
    <p class="lead-text">Noté <strong>4.8/5</strong> par de nombreux clients satisfaits en RDC et à travers le monde.</p>
    <div class="card">
      <div style="width:54px; height:54px; border-radius:50%; background:#dcfce7; color:#16a34a; font-weight:800; font-size:1.2rem; display:flex; align-items:center; justify-content:center; margin:0 auto 10px;">MC</div>
      <h4 style="font-weight:800;">Marie C. — Kinshasa</h4>
      <div style="color:#f59e0b; margin:4px 0 12px;">★★★★★</div>
      <p style="font-weight:700; margin-bottom:8px;">Excellent service client.</p>
      <p style="color:var(--text-muted); font-size:0.9rem; font-style:italic;">"La portée de mon entreprise sur les réseaux a considérablement augmenté depuis que j'utilise {{ settings.site_name }}. Recharge M-Pesa super rapide !"</p>
    </div>
  </section>

  <!-- SUPPORT CARD -->
  <section style="padding: 10px 0 30px;">
    <div class="card" style="text-align:center;">
      <div class="badge-pill"><i class="fa-solid fa-headset"></i> SUPPORT CLIENT</div>
      <h2 class="sec-title">Besoin d'<span class="text-green">Assistance ?</span></h2>
      <p class="lead-text">Contactez notre équipe de support amicale et experte, disponible 24h/24 et 7j/7 pour vous assister !</p>
      <a href="https://wa.me{{ settings.whatsapp_number|replace('+','') }}" class="btn-pill btn-green" style="border-radius:14px; padding:15px 28px;">Contacter le Support →</a>
    </div>
  </section>

  <!-- FAQ -->
  <section id="faq" class="section">
    <div class="badge-pill"><i class="fa-solid fa-circle-question"></i> FAQ</div>
    <h2 class="sec-title">Questions <span class="text-green">Fréquentes</span></h2>
    <div class="faq-item open" onclick="this.classList.toggle('open')">
      <div class="faq-q">Les entreprises peuvent-elles utiliser ces services ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Oui ! Nos services sont idéaux pour les marques, artistes, créateurs de contenu et PME souhaitant renforcer leur crédibilité.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Quelles plateformes sont prises en charge ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">TikTok, Instagram, Facebook, YouTube, Telegram, X (Twitter), WhatsApp, Spotify et bien d'autres.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Comment puis-je payer depuis la RDC ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Vous pouvez recharger directement via M-Pesa, Orange Money, Airtel Money, Illicocash (en USD $ ou Francs Congolais FC) ou par USDT.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Que faire si ma commande est bloquée ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Ouvrez simplement un ticket dans votre tableau de bord ou écrivez-nous sur WhatsApp avec le numéro de commande.</div>
    </div>
  </section>
</div>

<!-- DARK FOOTER -->
<footer class="dark-footer">
  <div class="container">
    <h2 style="font-size:1.85rem; font-weight:800;">{{ settings.site_name }}<span class="text-green">.</span></h2>
    <p style="color:#94a3b8; font-size:0.9rem; margin-top:10px;">Le Panel SMM le plus rapide, abordable et fiable en RDC. Boostez vos réseaux sociaux avec un système 100% automatisé.</p>

    <div class="footer-contact">
      <div class="footer-contact-row"><div class="footer-ico"><i class="fa-solid fa-envelope"></i></div><span>{{ settings.support_email }}</span></div>
      <div class="footer-contact-row"><div class="footer-ico"><i class="fa-solid fa-phone"></i></div><span>{{ settings.whatsapp_number }}</span></div>
      <div class="footer-contact-row"><div class="footer-ico"><i class="fa-solid fa-location-dot"></i></div><span>Congo Kinshasa (RDC)</span></div>
    </div>

    <div class="social-row">
      <a href="#" class="social-btn" style="color:#f43f5e;"><i class="fa-brands fa-instagram"></i></a>
      <a href="#" class="social-btn" style="color:#3b82f6;"><i class="fa-brands fa-facebook-f"></i></a>
      <a href="#" class="social-btn" style="color:#ef4444;"><i class="fa-brands fa-youtube"></i></a>
      <a href="https://wa.me{{ settings.whatsapp_number|replace('+','') }}" class="social-btn" style="color:#22c55e;"><i class="fa-brands fa-whatsapp"></i></a>
    </div>

    <div class="footer-links">
      <h4>Liens Rapides</h4>
      <ul>
        <li><a href="/">Accueil</a></li>
        <li><a href="#plateformes">Services</a></li>
        <li><a href="/register">S'inscrire</a></li>
        <li><a href="/admin">Espace Administration</a></li>
      </ul>

      <h4>Nos Services</h4>
      <ul>
        <li>Panel SMM TikTok</li>
        <li>Panel SMM Facebook</li>
        <li>Panel SMM YouTube</li>
        <li>Panel SMM Instagram</li>
        <li>Panel SMM Telegram</li>
      </ul>
    </div>

    <div style="margin-top:34px; padding-top:20px; border-top:1px solid #1e293b; color:#64748b; font-size:0.85rem;">
      Copyright 2026 © {{ settings.site_name }}. Tous droits réservés.
    </div>
  </div>
</footer>

<a href="https://wa.me{{ settings.whatsapp_number|replace('+','') }}" class="wa-float" target="_blank"><i class="fa-brands fa-whatsapp"></i></a>

<script>
function togglePass() {
  const p = document.getElementById('loginPass');
  p.type = p.type === 'password' ? 'text' : 'password';
}
</script>
</body>
</html>
"""

REGISTER_TEMPLATE = BASE_HEAD + """
<nav class="pub-nav">
  <a href="/" class="brand-logo">
    <div class="brand-icon"><i class="fa-solid fa-rocket"></i></div>
    <div>
      <span>{{ settings.site_name }}</span>
      <span class="brand-sub">{{ settings.site_tagline }}</span>
    </div>
  </a>
  <a href="/" class="btn-pill btn-dark" style="padding:9px 18px; font-size:0.85rem;">Connexion</a>
</nav>

<div class="container" style="padding-top:30px; padding-bottom:50px;">
  <h1 style="text-align:center; font-size:1.85rem; font-weight:800; margin-bottom:24px;">S'inscrire maintenant</h1>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      {% for cat, msg in messages %}
        <div class="alert {{ 'error' if cat == 'error' else '' }}">{{ msg }}</div>
      {% endfor %}
    {% endif %}
  {% endwith %}

  <div class="card">
    <form method="POST" action="/register">
      <label style="font-weight:700; font-size:0.9rem; display:flex; align-items:center; gap:8px; margin-bottom:6px;">
        <span style="width:28px; height:28px; border-radius:8px; background:#fef3c7; color:#d97706; display:inline-flex; align-items:center; justify-content:center;"><i class="fa-solid fa-user"></i></span>
        Nom d'utilisateur
      </label>
      <input type="text" name="username" class="input-field" style="padding-left:16px; margin-bottom:16px;" placeholder="Ex: Nanayo243" required>

      <label style="font-weight:700; font-size:0.9rem; display:flex; align-items:center; gap:8px; margin-bottom:6px;">
        <span style="width:28px; height:28px; border-radius:8px; background:#fef3c7; color:#d97706; display:inline-flex; align-items:center; justify-content:center;"><i class="fa-solid fa-envelope"></i></span>
        E-mail
      </label>
      <input type="email" name="email" class="input-field" style="padding-left:16px; margin-bottom:16px;" placeholder="votre@email.com" required>

      <label style="font-weight:700; font-size:0.9rem; display:flex; align-items:center; gap:8px; margin-bottom:6px;">
        <span style="width:28px; height:28px; border-radius:8px; background:#fef3c7; color:#d97706; display:inline-flex; align-items:center; justify-content:center;"><i class="fa-solid fa-lock"></i></span>
        Mot de passe
      </label>
      <input type="password" name="password" class="input-field" style="padding-left:16px; margin-bottom:16px;" placeholder="••••••••" required>

      <label style="font-weight:700; font-size:0.9rem; display:flex; align-items:center; gap:8px; margin-bottom:6px;">
        <span style="width:28px; height:28px; border-radius:8px; background:#fef3c7; color:#d97706; display:inline-flex; align-items:center; justify-content:center;"><i class="fa-solid fa-lock"></i></span>
        Confirmer le mot de passe
      </label>
      <input type="password" name="confirm_password" class="input-field" style="padding-left:16px; margin-bottom:18px;" placeholder="••••••••" required>

      <label style="display:flex; align-items:center; gap:10px; font-size:0.88rem; margin-bottom:20px;">
        <input type="checkbox" required style="width:18px; height:18px; accent-color:#22c55e;">
        J'accepte les termes et conditions d'utilisation
      </label>

      <button type="submit" class="btn-pill" style="width:100%; border-radius:14px; padding:15px; background: linear-gradient(90deg, #f59e0b, #4ade80); color:#fff; font-size:1.05rem;">
        S'inscrire
      </button>
    </form>
  </div>
</div>
</body>
</html>
"""

DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Tableau de Bord — {{ settings.site_name }}</title>
  <link href="https://googleapis.com" rel="stylesheet">
  <link rel="stylesheet" href="https://cloudflare.com">
  <style>
    :root {
      --bg: #f1f5f9;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --input-bg: #f1f5f9;
    }
    body.dark-mode {
      --bg: #0b0f17;
      --card: #151c28;
      --text: #f8fafc;
      --muted: #94a3b8;
      --border: #263042;
      --input-bg: #1e293b;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }
    body { background: var(--bg); color: var(--text); transition: 0.2s; padding-bottom: 80px; }
    a { text-decoration: none; color: inherit; }

    /* Top App Bar (Dark like screenshot) */
    .dash-header { background: #111622; color: #ffffff; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 100; }
    .hamburger { font-size: 1.5rem; background: none; border: none; color: #ffffff; cursor: pointer; }
    .header-brand { background: #ffffff; color: #0f172a; padding: 5px 12px; border-radius: 10px; font-weight: 800; font-size: 1rem; display: flex; align-items: center; gap: 6px; }
    .header-right { display: flex; align-items: center; gap: 10px; }
    .theme-pill { background: #1e293b; border-radius: 999px; padding: 4px; display: flex; align-items: center; gap: 6px; cursor: pointer; border: 1px solid #334155; }
    .theme-pill span { width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.75rem; }
    .avatar-circle { width: 38px; height: 38px; border-radius: 50%; background: linear-gradient(135deg, #f59e0b, #22c55e); color: #fff; font-weight: 800; display: flex; align-items: center; justify-content: center; border: 2px solid #f59e0b; }

    /* Side Drawer (Dark with NOUVEAU ribbon) */
    .drawer-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.6); z-index: 200; display: none; }
    .drawer-overlay.open { display: block; }
    .drawer { position: fixed; top: 0; left: 0; bottom: 0; width: 285px; background: #111622; color: #fff; z-index: 201; padding: 18px; overflow-y: auto; transform: translateX(-100%); transition: 0.25s; }
    .drawer.open { transform: translateX(0); }
    .profile-card-drawer { position: relative; border: 1.5px solid #22c55e; border-radius: 18px; padding: 18px 14px; text-align: center; margin: 16px 0; overflow: hidden; background: #161d2d; }
    .ribbon-new { position: absolute; top: 14px; right: -32px; background: #4ade80; color: #0f172a; font-weight: 800; font-size: 0.68rem; padding: 4px 36px; transform: rotate(45deg); }
    .balance-pill-drawer { margin-top: 12px; padding: 8px; border-radius: 10px; background: linear-gradient(90deg, #f59e0b, #4ade80); font-weight: 800; color: #fff; }
    .drawer-menu { list-style: none; display: flex; flex-direction: column; gap: 6px; }
    .drawer-menu a { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; font-weight: 600; font-size: 0.94rem; color: #e2e8f0; }
    .drawer-menu a.active { background: linear-gradient(90deg, #f59e0b, #4ade80); color: #ffffff; font-weight: 800; }

    /* Container */
    .wrap { max-width: 720px; margin: 0 auto; padding: 16px; }

    /* 4 Stat Grid */
    .stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 18px; }
    .stat-box { background: var(--card); border-radius: 16px; padding: 14px; border: 1px solid var(--border); display: flex; align-items: center; gap: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); }
    .stat-ico { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.2rem; flex-shrink: 0; }
    .stat-val { font-weight: 800; font-size: 1.05rem; }
    .stat-lbl { font-size: 0.78rem; color: var(--muted); }

    /* 12 Social Filter Buttons Grid */
    .social-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 18px; }
    .soc-filter { background: #141923; border: 2px solid transparent; border-radius: 12px; height: 48px; display: flex; align-items: center; justify-content: center; font-size: 1.35rem; cursor: pointer; transition: 0.15s; }
    .soc-filter.active { border-color: #4ade80; transform: scale(1.03); }

    /* Main Panel Box */
    .panel-box { background: var(--card); border-radius: 20px; padding: 18px; border: 1.5px solid #fde68a; }
    .tab-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 18px; }
    .tab-btn { padding: 12px; border-radius: 12px; font-weight: 700; font-size: 0.9rem; text-align: center; border: 1.5px solid #f59e0b; color: #f59e0b; background: transparent; cursor: pointer; }
    .tab-btn.active { background: #f59e0b; color: #ffffff; }

    .form-label { font-weight: 700; font-size: 0.92rem; margin: 14px 0 6px; display: block; }
    .ctrl { width: 100%; padding: 14px; border-radius: 12px; border: 1px solid var(--border); background: var(--input-bg); color: var(--text); font-size: 0.95rem; outline: none; }
    .btn-submit-grad { width: 100%; margin-top: 20px; padding: 15px; border: none; border-radius: 14px; background: linear-gradient(90deg, #f59e0b, #4ade80); color: #ffffff; font-weight: 800; font-size: 1.05rem; cursor: pointer; }

    /* Add Funds RDC Grid */
    .sub-tabs { display: flex; gap: 8px; background: #141923; padding: 6px; border-radius: 14px; margin-bottom: 18px; }
    .sub-tab { flex: 1; padding: 10px; border-radius: 10px; border: none; font-weight: 700; font-size: 0.88rem; cursor: pointer; color: #94a3b8; background: transparent; }
    .sub-tab.active { background: #ffffff; color: #0f172a; }
    .pay-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .pay-card { background: #ffffff; color: #0f172a; border-radius: 16px; padding: 14px 10px; text-align: center; border: 2px solid transparent; cursor: pointer; position: relative; }
    .pay-card.selected { border-color: #22c55e; background: #f0fdf4; }
    .opt-tag { font-size: 0.65rem; font-weight: 800; color: #2563eb; text-transform: uppercase; display: block; margin-bottom: 8px; }

    /* Orders Table */
    .order-card { background: var(--input-bg); border-radius: 14px; padding: 14px; margin-bottom: 10px; border: 1px solid var(--border); }
    .badge-status { padding: 4px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 800; background: #dcfce7; color: #166534; }

    .wa-float { position: fixed; bottom: 20px; right: 18px; z-index: 99; width: 54px; height: 54px; border-radius: 50%; background: #22c55e; color: #ffffff; display: flex; align-items: center; justify-content: center; font-size: 1.6rem; box-shadow: 0 8px 20px rgba
