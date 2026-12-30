import os
import sqlite3
import datetime
import urllib.parse
import requests
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, flash, jsonify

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
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            balance REAL DEFAULT 0.0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            api_service_id TEXT,
            platform TEXT NOT NULL,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            rate REAL NOT NULL,
            min_qty INTEGER DEFAULT 10,
            max_qty INTEGER DEFAULT 1000000,
            avg_time TEXT DEFAULT 'Instantané',
            active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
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
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            method TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            amount_fc REAL NOT NULL,
            reference TEXT NOT NULL,
            status TEXT DEFAULT 'En attente',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            bonus_amount REAL NOT NULL,
            uses_left INTEGER DEFAULT 50
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            reply TEXT DEFAULT '',
            status TEXT DEFAULT 'Ouvert',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    default_settings = {
        "site_name": "Luka-Boost",
        "exchange_rate": "2850",
        "api_url": "",
        "api_key": "",
        "profit_margin": "30",
        "mpesa_number": "+243 81 000 0001",
        "orange_number": "+243 89 000 0002",
        "airtel_number": "+243 99 000 0003",
        "illicocash_number": "+243 82 000 0004",
        "whatsapp_number": "243824387288",
        "support_email": "contact@lukaboost.com",
        "announcement": "Rejoignez notre canal officiel WhatsApp & Telegram pour recevoir les offres promo RDC !"
    }
    for k, v in default_settings.items():
        cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    cur.execute("SELECT COUNT(*) FROM services")
    if cur.fetchone()[0] == 0:
        demo_services = [
            ("43922", "TikTok", "TikTok - Likes [ Profils HQ - Fondateurs ]", "TikTok Likes ~ Rapide & Stable", 0.35, 10, 1000000, "12 minutes"),
            ("43925", "TikTok", "TikTok - Vues [ Viralité For You ]", "TikTok Vues ~ Démarrage Instantané", 0.05, 100, 10000000, "3 minutes"),
            ("43930", "TikTok", "TikTok - Abonnés [ Haute Rétention ]", "TikTok Abonnés ~ Garanti 30j", 1.80, 10, 500000, "25 minutes"),
            ("10210", "Instagram", "Instagram - Abonnés [ Réels & Actifs ]", "Instagram Followers ~ Qualité Premium", 1.20, 10, 500000, "15 minutes"),
            ("10215", "Instagram", "Instagram - Likes [ Ultra Rapide ]", "Instagram Likes ~ Instantané", 0.25, 10, 500000, "5 minutes"),
            ("10220", "Instagram", "Instagram - Vues Reels", "Instagram Reels Views ~ Rapide", 0.10, 100, 5000000, "4 minutes"),
            ("20101", "Facebook", "Facebook - Abonnés Page & Profil", "Facebook Page Followers ~ Stable", 1.50, 10, 200000, "30 minutes"),
            ("20105", "Facebook", "Facebook - Likes Publication", "Facebook Post Likes ~ Rapide", 0.45, 10, 100000, "10 minutes"),
            ("30101", "YouTube", "YouTube - Vues Haute Rétention", "YouTube Views ~ Monétisable", 1.90, 100, 1000000, "1 heure"),
            ("30105", "YouTube", "YouTube - Abonnés Chaîne", "YouTube Subscribers ~ Garanti", 4.50, 10, 100000, "2 heures"),
            ("50101", "Telegram", "Telegram - Membres Groupe / Canal", "Telegram Channel Members ~ Rapide", 0.95, 10, 500000, "8 minutes"),
            ("50105", "Telegram", "Telegram - Vues Post", "Telegram Post Views ~ Instantané", 0.04, 100, 2000000, "2 minutes"),
            ("60101", "X", "X (Twitter) - Abonnés", "X Followers ~ Haute Qualité", 2.10, 10, 100000, "40 minutes"),
            ("70101", "Spotify", "Spotify - Écoutes / Streams", "Spotify Plays ~ Monde", 0.80, 100, 1000000, "1 heure"),
            ("80101", "WhatsApp", "WhatsApp - Membres Chaîne", "WhatsApp Channel Followers ~ Réels", 3.50, 10, 50000, "45 minutes")
        ]
        cur.executemany("""
            INSERT INTO services (api_service_id, platform, category, name, rate, min_qty, max_qty, avg_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, demo_services)

    conn.commit()
    conn.close()


init_db()


def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    conn.close()
    return user


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


LOGO_SVG = """
<div style="display:inline-flex;align-items:center;gap:10px;text-decoration:none;">
  <div style="width:38px;height:38px;border-radius:12px;background:#0f172a;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 10px rgba(0,0,0,0.15);border:1.5px solid #facc15;">
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
      <path d="M12 2C12 2 17 6.5 17 13.5C17 16.5 15.5 18.5 15.5 18.5H8.5C8.5 18.5 7 16.5 7 13.5C7 6.5 12 2 12 2Z" fill="#facc15"/>
      <circle cx="12" cy="11" r="2.2" fill="#0f172a"/>
      <path d="M7 14L4 17.5L8.5 17.5" fill="#ffffff"/>
      <path d="M17 14L20 17.5L15.5 17.5" fill="#ffffff"/>
      <path d="M10 18.5L12 22L14 18.5H10Z" fill="#22c55e"/>
    </svg>
  </div>
  <div style="line-height:1;">
    <div style="font-size:21px;font-weight:900;letter-spacing:-0.5px;">
      <span class="brand-main">Luka-</span><span style="color:#22c55e;">Boost</span>
    </div>
    <div style="font-size:10px;font-weight:700;color:#f59e0b;letter-spacing:0.5px;text-align:right;">AfricaBoost RDC</div>
  </div>
</div>
"""


LANDING_HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ cfg.site_name }} - Fournisseur SMM Panel Fiable & Ultra-Rapide RDC</title>
<link rel="stylesheet" href="https://cloudflare.com">
<style>
  :root {
    --bg: #f8fafc;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #64748b;
    --green: #34d399;
    --green-dark: #22c55e;
    --border: #e2e8f0;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { background: var(--bg); color: var(--text); line-height: 1.6; overflow-x: hidden; }
  .brand-main { color: #0f172a; }
  header {
    position: sticky; top: 0; z-index: 100; background: #ffffff;
    padding: 14px 20px; display: flex; align-items: center; justify-content: space-between;
    border-bottom: 1px solid var(--border); box-shadow: 0 2px 10px rgba(0,0,0,0.03);
  }
  .container { max-width: 680px; margin: 0 auto; padding: 24px 18px; }
  .pill-badge {
    display: inline-flex; align-items: center; gap: 8px;
    background: #ffffff; border: 1.5px solid #bbf7d0;
    padding: 7px 16px; border-radius: 999px; font-size: 12px; font-weight: 800;
    letter-spacing: 0.6px; color: #0f172a; margin-bottom: 18px;
    box-shadow: 0 2px 8px rgba(34,197,94,0.08);
  }
  .pill-icon {
    width: 22px; height: 22px; border-radius: 50%; background: #4ade80;
    color: #fff; display: inline-flex; align-items: center; justify-content: center; font-size: 11px;
  }
  .hero { text-align: center; padding-top: 12px; }
  .hero h1 { font-size: 32px; font-weight: 900; line-height: 1.2; margin-bottom: 16px; color: #0f172a; }
  .hero h1 span { color: #4ade80; }
  .hero p { color: var(--muted); font-size: 15px; margin-bottom: 22px; }
  .hero-features { list-style: none; text-align: left; max-width: 380px; margin: 0 auto 26px; }
  .hero-features li { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 14px; margin-bottom: 12px; }
  .btn-pill-green {
    display: block; width: 100%; max-width: 310px; margin: 0 auto 14px;
    background: #4ade80; color: #ffffff; text-decoration: none; font-weight: 800;
    padding: 15px 24px; border-radius: 999px; font-size: 16px; text-align: center;
    box-shadow: 0 8px 20px rgba(74, 222, 128, 0.35); border: none; cursor: pointer;
  }
  .btn-pill-dark {
    display: block; width: 100%; max-width: 310px; margin: 0 auto 28px;
    background: #0f172a; color: #ffffff; text-decoration: none; font-weight: 800;
    padding: 15px 24px; border-radius: 999px; font-size: 16px; text-align: center;
  }
  .login-card {
    background: #ffffff; border-radius: 26px; padding: 30px 22px;
    box-shadow: 0 12px 35px rgba(15, 23, 42, 0.06); border: 1px solid #f1f5f9;
    margin-bottom: 36px; text-align: center;
  }
  .login-card h2 { font-size: 26px; font-weight: 900; margin-bottom: 6px; }
  .login-card .sub { color: var(--muted); font-size: 14px; margin-bottom: 22px; }
  .input-box {
    display: flex; align-items: center; background: #f1f5f9; border-radius: 14px;
    padding: 14px 16px; margin-bottom: 14px; border: 1.5px solid transparent;
  }
  .input-box:focus-within { border-color: #4ade80; background: #fff; }
  .input-box i { color: #64748b; margin-right: 12px; font-size: 16px; }
  .input-box input {
    border: none; background: transparent; outline: none; width: 100%;
    font-size: 15px; color: #0f172a; font-weight: 600;
  }
  .login-row {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 13px; margin: 10px 0 20px; font-weight: 600;
  }
  .btn-submit-green {
    width: 100%; background: #4ade80; color: #ffffff; border: none;
    padding: 15px; border-radius: 14px; font-size: 16px; font-weight: 800;
    cursor: pointer; box-shadow: 0 6px 18px rgba(74, 222, 128, 0.35);
  }
  .section { text-align: center; padding: 30px 0; }
  .section h2 { font-size: 28px; font-weight: 900; line-height: 1.25; margin-bottom: 14px; }
  .section h2 span { color: #4ade80; }
  .section p.desc { color: var(--muted); font-size: 15px; margin-bottom: 26px; }
  .stat-card {
    background: #ffffff; border-radius: 22px; padding: 26px 20px; margin-bottom: 16px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04); border: 1px solid #f1f5f9;
  }
  .stat-num { font-size: 34px; font-weight: 900; margin-bottom: 4px; }
  .stat-label { font-size: 12px; font-weight: 800; letter-spacing: 1px; color: var(--muted); }
  .feature-card {
    background: #ffffff; border-radius: 24px; padding: 28px 22px; margin-bottom: 18px;
    box-shadow: 0 8px 25px rgba(15, 23, 42, 0.04); border: 1.5px solid #f1f5f9;
    text-align: center;
  }
  .feature-card.tint-green { background: linear-gradient(180deg, #f0fdf4 0%, #ffffff 100%); border-color: #bbf7d0; }
  .feature-card.tint-amber { background: linear-gradient(180deg, #fffbeb 0%, #ffffff 100%); border-color: #fde68a; }
  .icon-square {
    width: 62px; height: 62px; border-radius: 18px; margin: 0 auto 16px;
    display: flex; align-items: center; justify-content: center; font-size: 26px;
  }
  .step-num {
    width: 64px; height: 64px; border-radius: 18px; background: #0f172a; color: #ffffff;
    font-size: 24px; font-weight: 900; display: flex; align-items: center; justify-content: center;
    margin: 0 auto 16px;
  }
  .step-num.green { background: #4ade80; }
  .feature-card h3 { font-size: 20px; font-weight: 800; margin-bottom: 10px; }
  .feature-card p { color: var(--muted); font-size: 14px; }
  .flag-emoji { font-size: 46px; line-height: 1; margin-bottom: 12px; display: block; }
  .pay-badge {
    display: inline-block; padding: 10px 18px; border-radius: 12px; font-weight: 900;
    font-size: 16px; margin-bottom: 12px;
  }
  .faq-item {
    background: #ffffff; border-radius: 16px; margin-bottom: 12px;
    border: 1px solid var(--border); text-align: left; overflow: hidden;
  }
  .faq-q {
    padding: 18px 20px; font-weight: 800; font-size: 15px; cursor: pointer;
    display: flex; justify-content: space-between; align-items: center;
  }
  .faq-a { padding: 0 20px 18px; color: var(--muted); font-size: 14px; display: none; }
  .faq-item.open .faq-a { display: block; }
  footer {
    background: #0b0f19; color: #ffffff; padding: 44px 22px 30px; text-align: center; margin-top: 30px;
  }
  footer h2 { font-size: 28px; font-weight: 900; margin-bottom: 12px; }
  footer h2 span { color: #22c55e; }
  footer p.fdesc { color: #94a3b8; font-size: 14px; max-width: 440px; margin: 0 auto 26px; }
  .f-contact-row {
    display: flex; align-items: center; justify-content: center; gap: 12px;
    margin-bottom: 14px; font-size: 15px; color: #e2e8f0;
  }
  .f-icon-box {
    width: 36px; height: 36px; border-radius: 10px; background: #1e293b;
    color: #f59e0b; display: flex; align-items: center; justify-content: center;
  }
  .f-socials { display: flex; justify-content: center; gap: 12px; margin: 24px 0 32px; }
  .f-socials a {
    width: 44px; height: 44px; border-radius: 12px; background: #1e293b;
    display: flex; align-items: center; justify-content: center; font-size: 18px; text-decoration: none;
  }
  .f-col-title { font-size: 18px; font-weight: 800; margin-bottom: 6px; }
  .f-line { width: 42px; height: 3px; background: #22c55e; margin: 0 auto 16px; border-radius: 99px; }
  .f-links { list-style: none; margin-bottom: 28px; }
  .f-links li { margin-bottom: 10px; }
  .f-links a { color: #cbd5e1; text-decoration: none; font-size: 14px; }
  .wa-float {
    position: fixed; right: 18px; bottom: 20px; z-index: 999;
    width: 58px; height: 58px; border-radius: 50%; background: #25d366;
    color: #ffffff; display: flex; align-items: center; justify-content: center;
    font-size: 30px; box-shadow: 0 8px 22px rgba(37, 211, 102, 0.45); text-decoration: none;
  }
  .flash-msg {
    background: #fee2e2; color: #b91c1c; padding: 12px 16px; border-radius: 12px;
    font-size: 13px; font-weight: 700; margin-bottom: 16px;
  }
  .flash-ok { background: #dcfce7; color: #15803d; }
</style>
</head>
<body>

<header>
  <a href="{{ url_for('index') }}" style="text-decoration:none;">{{ logo_svg|safe }}</a>
  <div style="display:flex;gap:8px;">
    <a href="#login-section" style="padding:8px 14px;border-radius:10px;background:#f1f5f9;color:#0f172a;font-weight:700;font-size:13px;text-decoration:none;">Connexion</a>
    <a href="{{ url_for('register') }}" style="padding:8px 14px;border-radius:10px;background:#4ade80;color:#fff;font-weight:800;font-size:13px;text-decoration:none;">S'inscrire</a>
  </div>
</header>

<div class="container">
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      {% for cat, msg in messages %}
        <div class="flash-msg {% if cat == 'success' %}flash-ok{% endif %}">{{ msg }}</div>
      {% endfor %}
    {% endif %}
  {% endwith %}

  <!-- HERO -->
  <section class="hero">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-shield-halved"></i></span> PANEL SÉCURISÉ ET FIABLE</div>
    <h1>Fournisseur SMM Panel <span>Fiable & Ultra-Rapide</span></h1>
    <p>{{ cfg.site_name }} est la solution professionnelle idéale pour propulser votre présence sur les réseaux sociaux en RDC et en Afrique. Obtenez une croissance rapide et un engagement réel en toute sécurité.</p>

    <ul class="hero-features">
      <li><i class="fa-solid fa-circle-check" style="color:#4ade80;"></i> Services Premium et Actifs</li>
      <li><i class="fa-solid fa-tag" style="color:#f59e0b;"></i> Des tarifs exceptionnels dès 0.001$/K</li>
      <li><i class="fa-solid fa-bolt" style="color:#facc15;"></i> Démarrage Automatique et Instantané</li>
    </ul>

    <a href="{{ url_for('register') }}" class="btn-pill-green">Créer un Compte</a>
    <a href="#services-section" class="btn-pill-dark">Voir Nos Services</a>
  </section>

  <!-- ESPACE CLIENT (LOGIN CARD) -->
  <section class="login-card" id="login-section">
    <h2>Espace Client</h2>
    <p class="sub">Connectez-vous à votre tableau de bord</p>
    <form method="POST" action="{{ url_for('login') }}">
      <div class="input-box">
        <i class="fa-solid fa-user"></i>
        <input type="text" name="username" placeholder="Nom d'utilisateur ou Email" required>
      </div>
      <div class="input-box">
        <i class="fa-solid fa-lock"></i>
        <input type="password" name="password" id="loginPass" placeholder="Mot de passe" required>
        <i class="fa-solid fa-eye" style="cursor:pointer;margin-right:0;" onclick="var p=document.getElementById('loginPass');p.type=p.type==='password'?'text':'password';"></i>
      </div>
      <div class="login-row">
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" checked style="accent-color:#4ade80;"> Se souvenir de moi
        </label>
        <a href="https://wa.me{{ cfg.whatsapp_number }}?text=Bonjour%20Luka-Boost,%20j'ai%20oublié%20mon%20mot%20de%20passe" style="color:#22c55e;text-decoration:none;">Mot de passe oublié ?</a>
      </div>
      <button type="submit" class="btn-submit-green">Se Connecter</button>
    </form>
    <p style="margin-top:18px;font-size:14px;color:#475569;">
      Pas encore de compte ? <a href="{{ url_for('register') }}" style="color:#0f172a;font-weight:800;text-decoration:none;">S'inscrire</a>
    </p>
  </section>

  <!-- NOTRE CROISSANCE -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-chart-line"></i></span> NOTRE CROISSANCE</div>
    <h2>Une Évolution <span>Constante</span></h2>
    <p class="desc">Des milliers de créateurs et d'entreprises nous font confiance pour dynamiser leur présence en ligne de manière efficace et sécurisée.</p>

    <div class="stat-card">
      <div class="stat-num" style="color:#0f172a;">25,400+</div>
      <div class="stat-label">UTILISATEURS ACTIFS</div>
    </div>
    <div class="stat-card">
      <div class="stat-num" style="color:#f59e0b;">4,850+</div>
      <div class="stat-label">SERVICES ACTIFS</div>
    </div>
    <div class="stat-card">
      <div class="stat-num" style="color:#0f172a;">1,524,300+</div>
      <div class="stat-label">COMMANDES TRAITÉES</div>
    </div>
  </section>

  <!-- RESEAUX SOCIAUX -->
  <section class="section" id="services-section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-layer-group"></i></span> RÉSEAUX SOCIAUX</div>
    <h2>Solutions Pour <span>Toutes Les Plateformes</span></h2>
    <p class="desc">Nous fournissons des services complets pour booster votre influence sur les réseaux les plus populaires du marché.</p>

    <div class="feature-card tint-green">
      <div class="icon-square" style="background:#fce7f3;color:#e11d48;"><i class="fa-brands fa-instagram"></i></div>
      <h3>Croissance Instagram</h3>
      <p>Augmentez votre nombre d'abonnés, générez plus de likes et boostez les vues de vos Reels pour améliorer votre preuve sociale.</p>
    </div>

    <div class="feature-card tint-amber">
      <div class="icon-square" style="background:#dbeafe;color:#2563eb;"><i class="fa-brands fa-facebook-f"></i></div>
      <h3>Engagement Facebook</h3>
      <p>Développez votre page professionnelle. Obtenez des abonnés réels, des likes et des partages pour maximiser la portée de vos publications.</p>
    </div>

    <div class="feature-card">
      <div class="icon-square" style="background:#fee2e2;color:#dc2626;"><i class="fa-brands fa-youtube"></i></div>
      <h3>Autorité YouTube</h3>
      <p>Faites décoller votre chaîne avec de vrais abonnés et des vues à haute rétention. Atteignez rapidement les critères de monétisation.</p>
    </div>

    <div class="feature-card tint-amber">
      <div class="icon-square" style="background:#f1f5f9;color:#0f172a;"><i class="fa-brands fa-tiktok"></i></div>
      <h3>Viralité TikTok</h3>
      <p>Dominez l'algorithme For You (Pour Toi). Propulsez vos vidéos avec des milliers de vues, likes, partages et nouveaux abonnés.</p>
    </div>

    <div class="feature-card">
      <div class="icon-square" style="background:#e0f2fe;color:#0284c7;"><i class="fa-brands fa-twitter"></i></div>
      <h3>Influence Twitter (X)</h3>
      <p>Faites entendre votre voix sur X. Achetez des retweets, des likes et des abonnés pour donner plus de poids à votre marque.</p>
    </div>

    <div class="feature-card tint-green">
      <div class="icon-square" style="background:#dcfce7;color:#16a34a;"><i class="fa-brands fa-whatsapp"></i></div>
      <h3>Marketing WhatsApp</h3>
      <p>Optimisez vos chaînes et groupes WhatsApp. Attirez plus de membres réels pour diffuser vos offres commerciales directement.</p>
    </div>
  </section>

  <!-- COMMENT CA MARCHE -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-shoe-prints"></i></span> PROCESSUS SIMPLE</div>
    <h2>Comment Ça <span>Marche</span></h2>
    <p class="desc">Notre processus de commande est entièrement rationalisé pour vous faire gagner du temps. Suivez ces 4 étapes simples.</p>

    <div class="feature-card" style="border-color:#bbf7d0;">
      <div class="step-num">1</div>
      <h3>Inscription Rapide</h3>
      <p>Créez votre compte gratuitement en une seconde. Notre tableau de bord est hautement sécurisé et facile à naviguer.</p>
    </div>
    <div class="feature-card">
      <div class="step-num">2</div>
      <h3>Recharge de Solde</h3>
      <p>Déposez facilement via M-Pesa, Airtel Money, Orange Money, Illicocash, Crypto ou Carte Bancaire en USD ou Francs Congolais (FC).</p>
    </div>
    <div class="feature-card">
      <div class="step-num">3</div>
      <h3>Passer une Commande</h3>
      <p>Choisissez parmi notre large gamme de services SMM, collez le lien de votre publication et confirmez votre commande en un clic.</p>
    </div>
    <div class="feature-card tint-green">
      <div class="step-num green">4</div>
      <h3>Résultats Immédiats</h3>
      <p>Profitez de services SMM de qualité supérieure livrés à temps. Regardez votre engagement augmenter instantanément.</p>
    </div>
  </section>

  <!-- NOS ATOUTS -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-star"></i></span> NOS ATOUTS</div>
    <h2>Pourquoi Choisir <span>Notre Panel ?</span></h2>
    <p class="desc">Nous fournissons des solutions professionnelles pour augmenter l'engagement sur toutes les plateformes avec un traitement rapide et des prix compétitifs.</p>

    <div class="feature-card">
      <div class="icon-square" style="background:#dcfce7;color:#22c55e;"><i class="fa-solid fa-shield-halved"></i></div>
      <h3>Sans Mot de Passe</h3>
      <p>Nous utilisons des méthodes sécurisées. Seul votre lien public est nécessaire, jamais votre mot de passe.</p>
    </div>
    <div class="feature-card tint-amber">
      <div class="icon-square" style="background:#fef3c7;color:#f59e0b;"><i class="fa-solid fa-code"></i></div>
      <h3>API Performante</h3>
      <p>Nous offrons une prise en charge API pour que nos clients revendeurs puissent connecter leur propre panel.</p>
    </div>
    <div class="feature-card">
      <div class="icon-square" style="background:#dcfce7;color:#22c55e;"><i class="fa-solid fa-headset"></i></div>
      <h3>Support 24/7</h3>
      <p>Notre équipe d'assistance dédiée à Kinshasa est toujours disponible sur WhatsApp et par ticket.</p>
    </div>
    <div class="feature-card tint-green">
      <div class="icon-square" style="background:#dcfce7;color:#22c55e;"><i class="fa-solid fa-gauge-high"></i></div>
      <h3>Tableau de Bord Intuitif</h3>
      <p>Un panel SMM élégamment conçu en mode clair et sombre pour suivre vos commandes facilement.</p>
    </div>
    <div class="feature-card">
      <div class="icon-square" style="background:#dcfce7;color:#22c55e;"><i class="fa-solid fa-tags"></i></div>
      <h3>Tarifs Imbattables</h3>
      <p>En tant que fournisseur direct, nous proposons des prix de gros commencant à seulement 0.001$/K.</p>
    </div>
    <div class="feature-card">
      <div class="icon-square" style="background:#fef3c7;color:#f59e0b;"><i class="fa-solid fa-truck-fast"></i></div>
      <h3>Livraison Express</h3>
      <p>Votre commande commence à être traitée en quelques secondes par notre système automatisé.</p>
    </div>
  </section>

  <!-- SERVICES GEOLOCALISES -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-location-dot"></i></span> SERVICES GÉOLOCALISÉS</div>
    <h2>Développez Votre <span>Portée Mondiale</span></h2>
    <p class="desc">Nous fournissons un engagement ciblé d'utilisateurs réels à travers la RDC, l'Afrique francophone et l'international.</p>

    <div class="feature-card tint-green">
      <span class="flag-emoji">🇨🇩</span>
      <h3>SMM Panel RD Congo</h3>
      <p>Influence massive, vues et followers ciblés pour une visibilité rapide et constante en République Démocratique du Congo.</p>
    </div>
    <div class="feature-card">
      <span class="flag-emoji">🇸🇳</span>
      <h3>SMM Panel Sénégal</h3>
      <p>Engagement réel et croissance rapide pour dominer le marché numérique sénégalais.</p>
    </div>
    <div class="feature-card">
      <span class="flag-emoji">🇨🇮</span>
      <h3>SMM Panel Côte d'Ivoire</h3>
      <p>Ciblage précis pour influencer la communauté ivoirienne, parfait pour les créateurs et e-commerçants.</p>
    </div>
    <div class="feature-card">
      <span class="flag-emoji">🇨🇲</span>
      <h3>SMM Panel Cameroun</h3>
      <p>Augmentez votre portée et votre autorité auprès du public camerounais avec nos services garantis.</p>
    </div>
    <div class="feature-card">
      <span class="flag-emoji">🇫🇷</span>
      <h3>SMM Panel France</h3>
      <p>Touchez le marché européen francophone avec des services organiques, ciblés et sécurisés.</p>
    </div>
  </section>

  <!-- METHODES DE PAIEMENT -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-credit-card"></i></span> PAIEMENT FLEXIBLE</div>
    <h2>Méthodes de Paiement <span>Sécurisées</span></h2>
    <p class="desc">Nous prenons en charge les paiements mobiles locaux RDC et internationaux en USD (\$) et Francs Congolais (FC).</p>

    <div class="feature-card tint-amber">
      <span class="pay-badge" style="background:#dc2626;color:#fff;">vodacom M-Pesa</span>
      <h3>M-Pesa RDC</h3>
      <p>Transfert mobile instantané en USD ou FC</p>
    </div>
    <div class="feature-card">
      <span class="pay-badge" style="background:#0f172a;color:#f97316;">Orange Money</span>
      <h3>Orange Money RDC</h3>
      <p>Paiement simple et local 24h/24</p>
    </div>
    <div class="feature-card tint-amber">
      <span class="pay-badge" style="background:#e11d48;color:#fff;">airtel money</span>
      <h3>Airtel Money RDC</h3>
      <p>Recharge directe par mobile</p>
    </div>
    <div class="feature-card">
      <span class="pay-badge" style="background:#2563eb;color:#fff;">Illicocash Rawbank</span>
      <h3>Illicocash RDC</h3>
      <p>Paiement rapide via Rawbank RDC</p>
    </div>
    <div class="feature-card">
      <span class="pay-badge" style="background:#0284c7;color:#fff;">Wave / MTN / Moov</span>
      <h3>Mobile Money Afrique</h3>
      <p>Paiement instantané en Afrique de l'Ouest et Centrale</p>
    </div>
    <div class="feature-card tint-green">
      <span class="pay-badge" style="background:#1e3a8a;color:#fff;">VISA / MasterCard / Crypto</span>
      <h3>Cartes & Cryptomonnaie</h3>
      <p>Acceptées mondialement (USDT, BTC, Visa, Mastercard)</p>
    </div>
  </section>

  <!-- TEMOIGNAGES -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-comments"></i></span> AVIS UTILISATEURS</div>
    <h2>Témoignages</h2>
    <p class="desc">Noté 4.8/5 par de nombreux clients satisfaits à Kinshasa et à travers le monde.</p>
    <div class="feature-card">
      <div style="width:58px;height:58px;border-radius:50%;background:#dcfce7;color:#15803d;font-weight:900;font-size:22px;display:flex;align-items:center;justify-content:center;margin:0 auto 10px;">MC</div>
      <h3>Marie C.</h3>
      <div style="color:#f59e0b;margin-bottom:10px;">★★★★★</div>
      <p style="font-weight:700;color:#0f172a;margin-bottom:6px;">Excellent service client.</p>
      <p>"La portée de mon entreprise sur les réseaux a considérablement augmenté depuis que nous avons commencé avec Luka-Boost. Recharge M-Pesa ultra rapide !"</p>
    </div>
  </section>

  <!-- SUPPORT CARD -->
  <section class="feature-card tint-green" style="margin-bottom:30px;">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-headset"></i></span> SUPPORT CLIENT</div>
    <h2 style="font-size:26px;font-weight:900;margin-bottom:10px;">Besoin <span style="color:#4ade80;">d'Assistance ?</span></h2>
    <p style="margin-bottom:20px;">Contactez notre équipe de support amicale et experte, disponible 24h/24 et 7j/7 pour vous assister avec toutes vos requêtes !</p>
    <a href="https://wa.me{{ cfg.whatsapp_number }}" class="btn-pill-green" style="margin-bottom:0;">Contacter le Support →</a>
  </section>

  <!-- FAQ -->
  <section class="section">
    <div class="pill-badge"><span class="pill-icon"><i class="fa-solid fa-question"></i></span> FAQ</div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Les entreprises peuvent-elles utiliser ces services ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Oui, nos services sont idéaux pour les marques, artistes, créateurs de contenu et agences souhaitant renforcer leur crédibilité en ligne.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Quelles plateformes sont prises en charge ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">TikTok, Instagram, Facebook, YouTube, Telegram, X (Twitter), WhatsApp, Spotify, LinkedIn, Discord et plus encore.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Pourquoi vos tarifs sont-ils si bas ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Nous sommes connectés directement aux serveurs fournisseurs principaux sans intermédiaires, ce qui garantit des prix de gros dès 0.001\$/K.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Comment puis-je payer en RDC ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Vous pouvez recharger votre compte directement par M-Pesa, Airtel Money, Orange Money, Illicocash, Crypto USDT ou Carte Bancaire.</div>
    </div>
    <div class="faq-item" onclick="this.classList.toggle('open')">
      <div class="faq-q">Que faire si ma commande est bloquée ? <i class="fa-solid fa-chevron-down"></i></div>
      <div class="faq-a">Contactez notre support 24/7 via le bouton WhatsApp ou ouvrez un ticket dans votre espace client avec l'ID de votre commande.</div>
    </div>
  </section>
</div>

<footer>
  <h2>Luka-<span>Boost.</span></h2>
  <p class="fdesc">Le Panel SMM le plus rapide, abordable, fiable et performant en RDC et en Afrique. Boostez vos réseaux sociaux avec un système 100% automatisé.</p>

  <div class="f-contact-row"><div class="f-icon-box"><i class="fa-solid fa-envelope"></i></div> {{ cfg.support_email }}</div>
  <div class="f-contact-row"><div class="f-icon-box"><i class="fa-solid fa-phone"></i></div> +{{ cfg.whatsapp_number }}</div>
  <div class="f-contact-row"><div class="f-icon-box"><i class="fa-solid fa-location-dot"></i></div> Congo Kinshasa</div>

  <div class="f-socials">
    <a href="#" style="color:#e11d48;"><i class="fa-brands fa-instagram"></i></a>
    <a href="#" style="color:#3b82f6;"><i class="fa-brands fa-facebook-f"></i></a>
    <a href="#" style="color:#ef4444;"><i class="fa-brands fa-youtube"></i></a>
    <a href="https://wa.me{{ cfg.whatsapp_number }}" style="color:#22c55e;"><i class="fa-brands fa-whatsapp"></i></a>
  </div>

  <div class="f-col-title">Liens Rapides</div>
  <div class="f-line"></div>
  <ul class="f-links">
    <li><a href="{{ url_for('index') }}">Accueil</a></li>
    <li><a href="#services-section">Services</a></li>
    <li><a href="{{ url_for('register') }}">S'inscrire</a></li>
    <li><a href="https://wa.me{{ cfg.whatsapp_number }}">Contactez-nous</a></li>
  </ul>

  <div class="f-col-title">Nos Services</div>
  <div class="f-line"></div>
  <ul class="f-links">
    <li><a href="#services-section">Panel SMM TikTok</a></li>
    <li><a href="#services-section">Panel SMM Instagram</a></li>
    <li><a href="#services-section">Panel SMM Facebook</a></li>
    <li><a href="#services-section">Panel SMM YouTube</a></li>
    <li><a href="#services-section">Panel SMM Telegram</a></li>
  </ul>

  <div style="border-top:1px solid #1e293b;padding-top:20px;margin-top:20px;color:#94a3b8;font-size:13px;">
    Copyright 2026 © {{ cfg.site_name }}. Tous droits réservés.
  </div>
</footer>

<a href="https://wa.me{{ cfg.whatsapp_number }}" class="wa-float" target="_blank"><i class="fa-brands fa-whatsapp"></i></a>
</body>
</html>
"""


REGISTER_HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>S'inscrire - {{ cfg.site_name }}</title>
<link rel="stylesheet" href="https://cloudflare.com">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { background: #f8fafc; color: #0f172a; }
  .brand-main { color: #0f172a; }
  header { background: #fff; padding: 14px 20px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; }
  .wrap { max-width: 480px; margin: 24px auto; padding: 0 18px; }
  h1 { font-size: 28px; font-weight: 900; margin-bottom: 20px; }
  .field-label { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 14px; margin-bottom: 8px; }
  .field-icon { width: 32px; height: 32px; border-radius: 8px; background: #fef3c7; color: #f59e0b; display: inline-flex; align-items: center; justify-content: center; }
  input[type=text], input[type=email], input[type=password] {
    width: 100%; background: #e2e8f0; border: 1.5px solid transparent; border-radius: 12px;
    padding: 14px 16px; font-size: 15px; margin-bottom: 16px; outline: none; font-weight: 600;
  }
  input:focus { background: #fff; border-color: #22c55e; }
  .captcha-box {
    background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px;
    display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px;
  }
  .btn-grad {
    width: 100%; border: none; border-radius: 14px; padding: 15px; font-size: 17px; font-weight: 900;
    color: #fff; background: linear-gradient(90deg, #f59e0b 0%, #22c55e 100%); cursor: pointer;
    box-shadow: 0 8px 20px rgba(34, 197, 94, 0.3);
  }
  .err { background: #fee2e2; color: #b91c1c; padding: 12px; border-radius: 10px; margin-bottom: 14px; font-weight: 700; font-size: 13px; }
</style>
</head>
<body>
<header>
  <a href="{{ url_for('index') }}" style="text-decoration:none;">{{ logo_svg|safe }}</a>
  <a href="{{ url_for('index') }}" style="color:#22c55e;font-weight:800;text-decoration:none;font-size:14px;">Connexion</a>
</header>
<div class="wrap">
  <h1>S'inscrire maintenant</h1>
  {% with messages = get_flashed_messages() %}
    {% if messages %}<div class="err">{{ messages[0] }}</div>{% endif %}
  {% endwith %}
  <form method="POST">
    <div class="field-label"><span class="field-icon"><i class="fa-solid fa-user"></i></span> Nom d'utilisateur</div>
    <input type="text" name="username" required>

    <div class="field-label"><span class="field-icon"><i class="fa-solid fa-envelope"></i></span> E-mail</div>
    <input type="email" name="email" required>

    <div class="field-label"><span class="field-icon"><i class="fa-solid fa-lock"></i></span> Mot de passe</div>
    <input type="password" name="password" required>

    <div class="field-label"><span class="field-icon"><i class="fa-solid fa-lock"></i></span> Confirmer le mot de passe</div>
    <input type="password" name="confirm_password" required>

    <div class="captcha-box">
      <label style="display:flex;align-items:center;gap:10px;font-weight:600;font-size:14px;cursor:pointer;">
        <input type="checkbox" required style="width:22px;height:22px;accent-color:#22c55e;"> Je ne suis pas un robot
      </label>
      <span style="font-size:11px;color:#64748b;font-weight:700;"><i class="fa-solid fa-shield-check" style="color:#22c55e;"></i> Sécurisé</span>
    </div>

    <label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;margin-bottom:18px;cursor:pointer;">
      <input type="checkbox" required style="accent-color:#22c55e;"> J'accepte les termes et conditions de {{ cfg.site_name }}
    </label>

    <button type="submit" class="btn-grad">S'inscrire</button>
  </form>
</div>
</body>
</html>
"""


DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tableau de bord - {{ cfg.site_name }}</title>
<link rel="stylesheet" href="https://cloudflare.com">
<style>
  :root {
    --bg: #f1f5f9;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #64748b;
    --input-bg: #e2e8f0;
    --border: #e2e8f0;
  }
  body.dark-mode {
    --bg: #0b0f19;
    --card: #111827;
    --text: #f8fafc;
    --muted: #94a3b8;
    --input-bg: #1e293b;
    --border: #1f2937;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { background: var(--bg); color: var(--text); transition: 0.2s; padding-bottom: 80px; }
  .brand-main { color: #ffffff; }
  .top-nav {
    background: #0b0f19; color: #fff; padding: 12px 16px;
    display: flex; align-items: center; justify-content: space-between;
    position: sticky; top: 0; z-index: 200; border-bottom: 1px solid #1e293b;
  }
  .hamburger { font-size: 24px; cursor: pointer; background: none; border: none; color: #fff; }
  .theme-pill {
    display: inline-flex; align-items: center; background: #1e293b; border-radius: 999px;
    padding: 3px; cursor: pointer; border: 1px solid #334155;
  }
  .theme-pill span {
    width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 13px;
  }
  .theme-pill .sun { background: #4ade80; color: #fff; }
  .avatar-circle {
    width: 36px; height: 36px; border-radius: 50%; background: linear-gradient(135deg, #f59e0b, #22c55e);
    color: #fff; font-weight: 900; display: flex; align-items: center; justify-content: center; font-size: 15px;
  }

  /* DRAWER MENU */
  .drawer-overlay {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 500;
  }
  .drawer-overlay.open { display: block; }
  .drawer {
    width: 290px; max-width: 84%; height: 100%; background: #0b0f19; color: #fff;
    padding: 18px; overflow-y: auto; position: relative;
  }
  .drawer-profile {
    border: 1.5px solid #22c55e; border-radius: 16px; padding: 18px 14px;
    text-align: center; position: relative; overflow: hidden; margin: 16px 0 20px; background: #111827;
  }
  .ribbon-new {
    position: absolute; top: 12px; right: -28px; background: #22c55e; color: #fff;
    font-size: 10px; font-weight: 900; padding: 3px 30px; transform: rotate(45deg);
  }
  .drawer-bal {
    margin-top: 12px; padding: 8px; border-radius: 10px; font-weight: 900; font-size: 15px;
    background: linear-gradient(90deg, #f59e0b 0%, #22c55e 100%); color: #fff;
  }
  .drawer-item {
    display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px;
    color: #e2e8f0; text-decoration: none; font-weight: 700; font-size: 14px; margin-bottom: 6px; cursor: pointer;
  }
  .drawer-item.active {
    background: linear-gradient(90deg, #f59e0b 0%, #22c55e 100%); color: #fff;
  }

  .wrap { max-width: 680px; margin: 0 auto; padding: 16px; }
  .stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 18px; }
  .stat-box {
    background: var(--card); border-radius: 16px; padding: 14px;
    display: flex; align-items: center; gap: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    border: 1px solid var(--border);
  }
  .stat-ico {
    width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center;
    justify-content: center; font-size: 18px; flex-shrink: 0;
  }
  .btn-rejoindre {
    display: inline-block; background: #22c55e; color: #fff; text-decoration: none;
    padding: 5px 12px; border-radius: 8px; font-size: 12px; font-weight: 800; margin-top: 4px;
  }

  /* 12 ICON SOCIAL GRID */
  .social-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 18px; }
  .soc-btn {
    background: #111827; border: 1.5px solid #1e293b; border-radius: 12px; height: 46px;
    display: flex; align-items: center; justify-content: center; font-size: 20px; cursor: pointer;
    transition: 0.15s;
  }
  .soc-btn.active, .soc-btn:hover { border-color: #22c55e; transform: translateY(-2px); }

  .main-card {
    background: var(--card); border-radius: 20px; padding: 18px;
    border: 1.5px solid #fed7aa; box-shadow: 0 6px 20px rgba(0,0,0,0.04);
  }
  .tab-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 18px; }
  .tab-btn {
    padding: 12px; border-radius: 12px; font-weight: 800; font-size: 14px; cursor: pointer;
    text-align: center; border: 1.5px solid #f59e0b; background: transparent; color: #f59e0b;
  }
  .tab-btn.active { background: #f59e0b; color: #fff; }

  .field-lbl { font-weight: 800; font-size: 14px; margin: 12px 0 6px; display: block; }
  .ctrl {
    width: 100%; background: var(--input-bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 12px; padding: 13px 14px; font-size: 14px; font-weight: 600; outline: none;
  }
  .btn-submit-grad {
    width: 100%; border: none; border-radius: 14px; padding: 15px; font-size: 17px; font-weight: 900;
    color: #fff; background: linear-gradient(90deg, #f59e0b 0%, #22c55e 100%); cursor: pointer; margin-top: 16px;
  }

  /* ADD FUNDS RDC CARDS */
  .fund-tabs { display: flex; gap: 8px; background: #1e293b; padding: 6px; border-radius: 14px; margin-bottom: 18px; }
  .fund-tab {
    flex: 1; text-align: center; padding: 10px; border-radius: 10px; font-weight: 800;
    font-size: 13px; color: #cbd5e1; cursor: pointer;
  }
  .fund-tab.active { background: #ffffff
