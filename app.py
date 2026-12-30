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
        avg_time TEXT DEFAULT '12 minutes'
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
            (801, "Spotify", "Spotify - Ecoutes & Abonnes", "Spotify Plays Premium", 1.90, 100, 500000, "45 minutes"),
            (901, "Snapchat", "Snapchat - Vues Spotlight", "Snapchat Vues Rapides", 2.10, 100, 200000, "20 minutes"),
        ]
        c.executemany("INSERT INTO services (api_service_id, platform, category, name, rate, min_qty, max_qty, avg_time) VALUES (?,?,?,?,?,?,?,?)", demo_services)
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

ICONS = {
    "rocket": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#22c55e" stroke-width="2.2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
    "tiktok": '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/></svg>',
    "insta": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ec4899" stroke-width="2.2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="#ec4899"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" width="22" height="22" fill="#3b82f6"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" width="22" height="22" fill="#ef4444"><path d="M22.54 6.42a2.78 2.78 0 0 0-1.94-2C18.88 4 12 4 12 4s-6.88 0-8.6.46a2.78 2.78 0 0 0-1.94 2A29 29 0 0 0 1 11.75a29 29 0 0 0 .46 5.33A2.78 2.78 0 0 0 3.4 19c1.72.46 8.6.46 8.6.46s6.88 0 8.6-.46a2.78 2.78 0 0 0 1.94-2 29 29 0 0 0 .46-5.25 29 29 0 0 0-.46-5.33z"/><polygon points="9.75 15.02 15.5 11.75 9.75 8.48 9.75 15.02" fill="#fff"/></svg>',
    "tg": '<svg viewBox="0 0 24 24" width="22" height="22" fill="#0ea5e9"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
    "wa": '<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>',
    "x": '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>',
    "spotify": '<svg viewBox="0 0 24 24" width="22" height="22" fill="#22c55e"><circle cx="12" cy="12" r="10"/><path d="M8 14.5c2.5-1 5.5-1 8 .5M7 11.5c3-1.2 7-1.2 10 .5M6.5 8.5c3.5-1.5 8-1.5 11.5 .5" stroke="#0f172a" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>'
}

BASE_CSS = """
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link href="https://googleapis.com" rel="stylesheet">
<style>
:root{--bg:#f8fafc;--card:#ffffff;--text:#0f172a;--muted:#64748b;--border:#e2e8f0;--green:#22c55e;--grad:linear-gradient(90deg,#f59e0b 0%,#22c55e 100%);--input-bg:#f1f5f9}
body.dark{--bg:#090d16;--card:#111827;--text:#f8fafc;--muted:#94a3b8;--border:#1f2937;--input-bg:#1e293b}
*{box-sizing:border-box;margin:0;padding:0;font-family:'Plus Jakarta Sans',sans-serif}
body{background:var(--bg);color:var(--text);transition:.2s;padding-bottom:44px}
a{text-decoration:none;color:inherit}
.container{max-width:500px;margin:0 auto;padding:0 16px}
.topbar{background:rgba(255,255,255,.95);backdrop-filter:blur(10px);border-bottom:1px solid #e2e8f0;padding:12px 16px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:50}
.topbar.dark-bar{background:#090d16;border-bottom:1px solid #1f2937;color:#fff}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:20px;letter-spacing:-.4px}
.brand-logo{width:36px;height:36px;border-radius:11px;background:#0f172a;color:#facc15;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 12px rgba(15,23,42,.2)}
.badge-pill{display:inline-flex;align-items:center;gap:7px;padding:7px 15px;border-radius:99px;border:1px solid #bbf7d0;background:#f0fdf4;color:#15803d;font-size:11px;font-weight:800;letter-spacing:.6px;text-transform:uppercase}
.title-xl{font-size:29px;font-weight:800;line-height:1.18;margin:14px 0;letter-spacing:-.5px}
.text-green{color:#22c55e}
.card{background:var(--card);border:1px solid var(--border);border-radius:22px;padding:22px;margin-bottom:16px;box-shadow:0 6px 24px rgba(15,23,42,.04)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:15px 20px;border-radius:99px;font-weight:700;font-size:15px;border:none;cursor:pointer;transition:.15s}
.btn:active{transform:scale(.98)}
.btn-green{background:linear-gradient(135deg,#4ade80,#22c55e);color:#fff;box-shadow:0 8px 20px rgba(34,197,94,.3)}
.btn-dark{background:#0f172a;color:#fff;box-shadow:0 8px 20px rgba(15,23,42,.18)}
.btn-grad{background:var(--grad);color:#fff;border-radius:14px;box-shadow:0 8px 20px rgba(34,197,94,.25)}
.input-group{margin-bottom:14px;text-align:left}
.input-group label{display:block;font-size:13px;font-weight:700;margin-bottom:6px;color:var(--text)}
.input-box{display:flex;align-items:center;background:var(--input-bg);border:1px solid var(--border);border-radius:13px;padding:0 14px}
.input-box input,.input-box select,.input-box textarea{width:100%;border:none;background:transparent;padding:13px 0;color:var(--text);font-size:14px;font-weight:500;outline:none}
.stat-box{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:22px;text-align:center;margin-bottom:12px;box-shadow:0 4px 16px rgba(15,23,42,.03)}
.stat-num{font-size:32px;font-weight:800;letter-spacing:-.5px}
.step-num{width:52px;height:52px;border-radius:15px;background:#0f172a;color:#fff;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:800;margin:0 auto 14px}
.step-num.green{background:#22c55e;box-shadow:0 6px 16px rgba(34,197,94,.35)}
.plat-icon{width:54px;height:54px;border-radius:16px;display:flex;align-items:center;justify-content:center;margin:0 auto 14px}
.flag-badge{width:56px;height:56px;border-radius:16px;background:#f0fdf4;border:2px solid #bbf7d0;color:#15803d;font-weight:800;font-size:18px;display:flex;align-items:center;justify-content:center;margin:0 auto 12px}
.footer-dark{background:#090d16;color:#cbd5e1;padding:40px 20px;margin-top:36px}
.footer-dark h3{color:#fff;font-size:18px;font-weight:800;margin-bottom:10px}
.footer-line{width:34px;height:3px;background:#22c55e;border-radius:4px;margin-bottom:16px}
.wa-float{position:fixed;right:18px;bottom:20px;width:56px;height:56px;border-radius:50%;background:#22c55e;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:0 8px 25px rgba(34,197,94,.45);z-index:99}
.alert{padding:13px 16px;border-radius:14px;font-size:13px;font-weight:700;margin-bottom:14px;background:#dcfce7;color:#166534}
.alert.err{background:#fee2e2;color:#991b1b}
.dash-grid-4{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0}
.mini-card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:13px;display:flex;align-items:center;gap:11px;box-shadow:0 4px 14px rgba(15,23,42,.03)}
.mini-ico{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px;flex-shrink:0}
.net-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:16px}
.net-btn{background:#0f172a;color:#fff;border:2px solid transparent;border-radius:14px;padding:12px 4px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:11px;font-weight:700;cursor:pointer}
.net-btn.active{border-color:#22c55e;background:#1e293b;box-shadow:0 4px 12px rgba(34,197,94,.25)}
.drawer{position:fixed;inset:0;background:rgba(0,0,0,.65);backdrop-filter:blur(3px);z-index:100;display:none}
.drawer.open{display:block}
.drawer-panel{width:285px;height:100%;background:#090d16;color:#fff;padding:18px;overflow-y:auto;border-right:1px solid #1f2937}
.drawer-profile{background:#111827;border:1px solid #22c55e;border-radius:18px;padding:18px 14px;text-align:center;margin-bottom:18px;position:relative;overflow:hidden}
.ribbon-new{position:absolute;top:12px;right:-28px;background:var(--grad);color:#fff;font-size:9px;font-weight:800;padding:3px 30px;transform:rotate(45deg);letter-spacing:.5px}
.drawer-link{display:flex;align-items:center;gap:12px;padding:13px 15px;border-radius:13px;color:#cbd5e1;font-size:14px;font-weight:700;margin-bottom:5px}
.drawer-link.active{background:var(--grad);color:#fff}
.pay-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.pay-card{background:#fff;color:#0f172a;border-radius:18px;padding:16px 12px;text-align:center;position:relative;cursor:pointer;border:2.5px solid transparent;transition:.15s}
.pay-card.selected{border-color:#22c55e;box-shadow:0 6px 20px rgba(34,197,94,.3)}
.pay-tag{position:absolute;top:8px;right:8px;font-size:9px;font-weight:800;color:#0284c7;background:#e0f2fe;padding:2px 7px;border-radius:6px}
.pay-badge{width:46px;height:46px;border-radius:13px;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:17px;margin:0 auto 8px}
</style>
"""
HOME_HTML = """<!DOCTYPE html><html lang="fr"><head><title>{{ s.site_name }} - Panel SMM RDC & Afrique</title>""" + BASE_CSS + """</head><body>
<div class="topbar">
  <a href="/" class="brand"><div class="brand-logo">""" + ICONS["rocket"] + """</div><span>Luka-<span class="text-green">Boost</span></span></a>
  <div>{% if user %}<a href="/dashboard" class="btn btn-green" style="padding:9px 18px;font-size:13px;">Dashboard</a>{% else %}<a href="/register" class="btn btn-dark" style="padding:9px 18px;font-size:13px;">S'inscrire</a>{% endif %}</div>
</div>

<div class="container" style="text-align:center;padding-top:26px;">
  {% if msg %}<div class="alert {{ 'err' if err else '' }}">{{ msg }}</div>{% endif %}
  <div class="badge-pill">""" + ICONS["shield"] + """ PANEL SECURISE ET FIABLE</div>
  <h1 class="title-xl">Fournisseur SMM Panel <span class="text-green">Fiable & Ultra-Rapide</span></h1>
  <p style="color:var(--muted);font-size:14px;line-height:1.6;margin-bottom:20px;">
    {{ s.site_name }} est la solution professionnelle ideale pour propulser votre presence sur les reseaux sociaux en RDC et en Afrique.
  </p>
  <div style="text-align:left;max-width:340px;margin:0 auto 22px;font-size:13.5px;font-weight:600;display:flex;flex-direction:column;gap:10px;">
    <div style="display:flex;align-items:center;gap:10px;"><span style="color:#22c55e;font-weight:800;">✓</span> Services Premium et Actifs</div>
    <div style="display:flex;align-items:center;gap:10px;"><span style="color:#f59e0b;font-weight:800;">★</span> Des tarifs exceptionnels des 0.001$/K</div>
    <div style="display:flex;align-items:center;gap:10px;"><span style="color:#eab308;font-weight:800;">⚡</span> Demarrage Automatique et Instantane</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:12px;margin-bottom:28px;">
    <a href="/register" class="btn btn-green">Creer un Compte</a>
    <a href="/services-public" class="btn btn-dark">Voir Nos Services</a>
  </div>

  <div class="card" id="login">
    <h2 style="font-size:22px;font-weight:800;margin-bottom:4px;">Espace Client</h2>
    <p style="color:var(--muted);font-size:13px;margin-bottom:18px;">Connectez-vous a votre tableau de bord</p>
    <form method="POST" action="/login">
      <div class="input-group"><div class="input-box"><input type="text" name="username" placeholder="Nom d'utilisateur ou Email" required></div></div>
      <div class="input-group"><div class="input-box"><input type="password" name="password" placeholder="Mot de passe" required></div></div>
      <button type="submit" class="btn btn-green" style="border-radius:14px;">Se Connecter</button>
    </form>
    <p style="margin-top:14px;font-size:13px;color:var(--muted);">Pas encore de compte ? <a href="/register" class="text-green" style="font-weight:700;">S'inscrire</a></p>
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill">NOTRE CROISSANCE</div>
    <h2 class="title-xl">Une Evolution <span class="text-green">Constante</span></h2>
    <div class="stat-box"><div class="stat-num">25,400+</div><div style="font-size:11px;font-weight:800;color:var(--muted);margin-top:4px;">UTILISATEURS ACTIFS</div></div>
    <div class="stat-box"><div class="stat-num" style="color:#f59e0b;">4,850+</div><div style="font-size:11px;font-weight:800;color:var(--muted);margin-top:4px;">SERVICES ACTIFS</div></div>
    <div class="stat-box"><div class="stat-num">1,524,300+</div><div style="font-size:11px;font-weight:800;color:var(--muted);margin-top:4px;">COMMANDES TRAITEES</div></div>
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill">RESEAUX SOCIAUX</div>
    <h2 class="title-xl">Solutions Pour <span class="text-green">Toutes Les Plateformes</span></h2>
    {% for p in platforms %}
    <div class="card">
      <div class="plat-icon" style="background:{{ p.bg }};">{{ p.svg|safe }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:8px;">{{ p.title }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ p.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill">PROCESSUS SIMPLE</div>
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
    <div class="badge-pill">NOS ATOUTS</div>
    <h2 class="title-xl">Pourquoi Choisir <span class="text-green">Notre Panel ?</span></h2>
    {% for at in atouts %}
    <div class="card">
      <div class="plat-icon" style="background:#dcfce7;color:#16a34a;font-weight:800;font-size:20px;">{{ at.sym }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:8px;">{{ at.title }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ at.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill">SERVICES GEOLOCALISES</div>
    <h2 class="title-xl">Developpez Votre <span class="text-green">Portee Mondiale</span></h2>
    {% for c in countries %}
    <div class="card">
      <div class="flag-badge">{{ c.code }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:6px;">SMM Panel {{ c.name }}</h3>
      <p style="color:var(--muted);font-size:13px;line-height:1.5;">{{ c.desc }}</p>
    </div>
    {% endfor %}
  </div>

  <div style="margin-top:32px;">
    <div class="badge-pill">PAIEMENT FLEXIBLE</div>
    <h2 class="title-xl">Methodes de Paiement <span class="text-green">Securisees</span></h2>
    {% for pm in payments %}
    <div class="card">
      <div class="pay-badge" style="background:{{ pm.bg }};">{{ pm.code }}</div>
      <h3 style="font-size:18px;font-weight:800;margin-bottom:4px;">{{ pm.name }}</h3>
      <p style="color:var(--muted);font-size:13px;">{{ pm.sub }}</p>
    </div>
    {% endfor %}
  </div>

  <div class="card" style="margin-top:24px;text-align:left;">
    <div style="text-align:center;margin-bottom:12px;"><div class="badge-pill">TEMOIGNAGES</div></div>
    <div style="color:#f59e0b;font-size:16px;font-weight:800;margin-bottom:8px;">★★★★★ <span style="color:var(--text);font-size:13px;">4.9/5</span></div>
    <p style="color:var(--muted);font-size:13px;line-height:1.6;margin-bottom:14px;">"Les services sur Luka-Boost ont transforme ma visibilite en quelques jours. J'ai recharge avec M-Pesa en Francs Congolais et mes vues TikTok ont demarre immediatement !"</p>
    <div style="display:flex;align-items:center;gap:10px;">
      <div style="width:40px;height:40px;border-radius:50%;background:#0f172a;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;">MC</div>
      <div><div style="font-weight:800;font-size:14px;">Marie C.</div><div style="font-size:12px;color:#22c55e;font-weight:700;">Creatrice de contenu - Kinshasa</div></div>
    </div>
  </div>

  <div class="card" style="margin-top:20px;">
    <div class="badge-pill">SUPPORT CLIENT</div>
    <h2 class="title-xl">Besoin <span class="text-green">d'Assistance ?</span></h2>
    <p style="color:var(--muted);font-size:13px;margin-bottom:16px;">Notre equipe est disponible 24h/24 et 7j/7 sur WhatsApp pour vos recharges Mobile Money RDC et commandes.</p>
    <a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="btn btn-green" style="border-radius:14px;">Contacter le Support →</a>
  </div>

  <div style="margin-top:28px;text-align:left;">
    <div style="text-align:center;margin-bottom:16px;"><div class="badge-pill">FAQ</div></div>
    {% for f in faqs %}
    <details class="card" style="padding:16px;">
      <summary style="font-weight:800;font-size:14px;cursor:pointer;">{{ f.q }}</summary>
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
      <div><span style="color:#f59e0b;font-weight:800;margin-right:8px;">TEL :</span> +{{ s.whatsapp_num }}</div>
      <div><span style="color:#f59e0b;font-weight:800;margin-right:8px;">ADRESSE :</span> Congo Kinshasa (RDC)</div>
    </div>
    <h3>Liens Rapides</h3><div class="footer-line"></div>
    <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;margin-bottom:22px;">
      <a href="/">Accueil</a>
      <a href="/services-public">Catalogue Services</a>
      <a href="/register">Creer un compte</a>
      <a href="/admin">Espace Administration</a>
    </div>
    <p style="text-align:center;font-size:12px;color:#64748b;border-top:1px solid #1f2937;padding-top:18px;">Copyright 2026 © {{ s.site_name }}. Tous droits reserves.</p>
  </div>
</footer>
<a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="wa-float">""" + ICONS["wa"] + """</a>
</body></html>"""

REGISTER_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Inscription - {{ s.site_name }}</title>""" + BASE_CSS + """</head><body>
<div class="topbar">
  <a href="/" class="brand"><div class="brand-logo">""" + ICONS["rocket"] + """</div><span>Luka-<span class="text-green">Boost</span></span></a>
  <a href="/" style="font-size:13px;font-weight:800;color:#22c55e;">Connexion</a>
</div>
<div class="container" style="padding-top:24px;">
  <h1 style="font-size:26px;font-weight:800;margin-bottom:16px;">S'inscrire maintenant</h1>
  {% if msg %}<div class="alert err">{{ msg }}</div>{% endif %}
  <form method="POST" class="card">
    <div class="input-group"><label>Nom d'utilisateur</label><div class="input-box"><input type="text" name="username" placeholder="Ex: Nalton243" required></div></div>
    <div class="input-group"><label>E-mail</label><div class="input-box"><input type="email" name="email" placeholder="exemple@gmail.com" required></div></div>
    <div class="input-group"><label>Mot de passe</label><div class="input-box"><input type="password" name="password" required></div></div>
    <div class="input-group"><label>Confirmer le mot de passe</label><div class="input-box"><input type="password" name="confirm" required></div></div>
    <button type="submit" class="btn btn-grad">S'inscrire</button>
  </form>
</div></body></html>"""

DASH_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Dashboard - {{ s.site_name }}</title>""" + BASE_CSS + """</head><body>
<div class="topbar dark-bar">
  <div style="display:flex;align-items:center;gap:12px;">
    <button onclick="document.getElementById('drawer').classList.add('open')" style="background:none;border:none;color:#fff;font-size:24px;cursor:pointer;">☰</button>
    <a href="/dashboard" class="brand"><div class="brand-logo" style="background:#facc15;color:#0f172a;">""" + ICONS["rocket"] + """</div><span>Luka-<span class="text-green">Boost</span></span></a>
  </div>
  <button onclick="document.body.classList.toggle('dark')" style="background:#1e293b;border:1px solid #334155;color:#facc15;padding:7px 13px;border-radius:99px;font-size:12px;font-weight:700;cursor:pointer;">Clair / Sombre</button>
</div>

<div class="drawer" id="drawer" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="drawer-panel">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
      <span style="font-weight:800;font-size:19px;">Luka-<span class="text-green">Boost</span></span>
      <button onclick="document.getElementById('drawer').classList.remove('open')" style="background:#ef4444;border:none;color:#fff;width:30px;height:30px;border-radius:50%;font-weight:800;">X</button>
    </div>
    <div class="drawer-profile">
      <div class="ribbon-new">NOUVEAU</div>
      <div style="width:58px;height:58px;border-radius:50%;background:var(--grad);margin:0 auto 10px;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;">{{ user.username[0]|upper }}</div>
      <div style="font-weight:800;font-size:16px;margin-bottom:10px;">{{ user.username }}</div>
      <div style="background:var(--grad);padding:7px 12px;border-radius:99px;font-weight:800;font-size:13px;">$ {{ "%.2f"|format(user.balance) }} ({{ "{:,.0f}".format(user.balance * (s.usd_to_fc|float)) }} FC)</div>
    </div>
    <a href="/dashboard?tab=order" class="drawer-link {{ 'active' if tab=='order' else '' }}">Nouvelle commande</a>
    <a href="/dashboard?tab=orders" class="drawer-link {{ 'active' if tab=='orders' else '' }}">Historique commandes</a>
    <a href="/dashboard?tab=funds" class="drawer-link {{ 'active' if tab=='funds' else '' }}">Ajouter des fonds</a>
    <a href="/dashboard?tab=services" class="drawer-link {{ 'active' if tab=='services' else '' }}">Tous les services</a>
    <a href="/dashboard?tab=support" class="drawer-link {{ 'active' if tab=='support' else '' }}">Support Client</a>
    <a href="/logout" class="drawer-link" style="color:#f87171;margin-top:16px;">Deconnexion</a>
  </div>
</div>

<div class="container">
  {% if msg %}<div class="alert {{ 'err' if err else '' }}" style="margin-top:14px;">{{ msg }}</div>{% endif %}

  <div class="dash-grid-4">
    <div class="mini-card">
      <div class="mini-ico" style="background:#ffedd5;color:#f97316;">{{ user.username[0]|upper }}</div>
      <div><div style="font-size:11px;color:var(--muted);">Utilisateur</div><div style="font-weight:800;font-size:14px;">{{ user.username }}</div></div>
    </div>
    <div class="mini-card">
      <div class="mini-ico" style="background:#dcfce7;color:#16a34a;">$</div>
      <div><div style="font-size:11px;color:var(--muted);">Solde</div><div style="font-weight:800;font-size:14px;">$ {{ "%.2f"|format(user.balance) }}</div><div style="font-size:10px;color:#22c55e;font-weight:800;">{{ "{:,.0f}".format(user.balance * (s.usd_to_fc|float)) }} FC</div></div>
    </div>
    <div class="mini-card">
      <div class="mini-ico" style="background:#fef3c7;color:#d97706;">#</div>
      <div><div style="font-size:11px;color:var(--muted);">Commandes</div><div style="font-weight:800;font-size:14px;">{{ order_count }}</div></div>
    </div>
    <div class="mini-card">
      <div class="mini-ico" style="background:#fce7f3;color:#db2777;">!</div>
      <div><div style="font-size:11px;color:var(--muted);">Annonce</div><a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" style="display:inline-block;background:#22c55e;color:#fff;font-size:11px;font-weight:800;padding:3px 10px;border-radius:6px;margin-top:2px;">Rejoindre →</a></div>
    </div>
  </div>

  {% if tab == 'order' %}
  <div class="net-grid">
    <div class="net-btn active" onclick="filterPlat('ALL', this)"><span style="font-size:16px;">✦</span><span>Tout</span></div>
    <div class="net-btn" onclick="filterPlat('TikTok', this)">""" + ICONS["tiktok"] + """<span>TikTok</span></div>
    <div class="net-btn" onclick="filterPlat('Instagram', this)">""" + ICONS["insta"] + """<span>Insta</span></div>
    <div class="net-btn" onclick="filterPlat('Facebook', this)">""" + ICONS["fb"] + """<span>Facebook</span></div>
    <div class="net-btn" onclick="filterPlat('YouTube', this)">""" + ICONS["yt"] + """<span>YouTube</span></div>
    <div class="net-btn" onclick="filterPlat('X', this)">""" + ICONS["x"] + """<span>Twitter X</span></div>
    <div class="net-btn" onclick="filterPlat('Telegram', this)">""" + ICONS["tg"] + """<span>Telegram</span></div>
    <div class="net-btn" onclick="filterPlat('Spotify', this)">""" + ICONS["spotify"] + """<span>Spotify</span></div>
  </div>

  <div class="card">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px;">
      <a href="/dashboard?tab=order" class="btn" style="background:#f59e0b;color:#fff;border-radius:12px;padding:11px;font-size:13px;">Nouvelle commande</a>
      <a href="/dashboard?tab=funds" class="btn" style="background:var(--input-bg);color:#f59e0b;border:1.5px solid #f59e0b;border-radius:12px;padding:11px;font-size:13px;">Ajouter des fonds</a>
    </div>
    <form method="POST" action="/order">
      <div class="input-group"><label>Rechercher</label><div class="input-box"><input type="text" id="searchBox" onkeyup="searchServices()" placeholder="Rechercher un service..."></div></div>
      <div class="input-group"><label>Service</label><div class="input-box"><select name="service_id" id="serviceSelect" onchange="calcPrice()" required>{% for sv in services %}<option value="{{ sv.id }}" data-plat="{{ sv.platform }}" data-rate="{{ sv.rate }}" data-min="{{ sv.min_qty }}" data-max="{{ sv.max_qty }}" data-avg="{{ sv.avg_time }}">#{{ sv.id }} - {{ sv.name }} (${{ "%.2f"|format(sv.rate) }}/1000)</option>{% endfor %}</select></div></div>
      <div class="input-group"><label>Temps moyen</label><div class="input-box"><input type="text" id="avgTime" readonly value="12 minutes"></div></div>
      <div class="input-group"><label>Lien</label><div class="input-box"><input type="url" name="link" placeholder="https://..." required></div></div>
      <div class="input-group"><label>Quantite</label><div class="input-box"><input type="number" name="quantity" id="qtyInput" oninput="calcPrice()" value="1000" min="10" required></div><div id="minMaxText" style="font-size:11px;color:var(--muted);margin-top:4px;">Min: 10 - Max: 100000</div></div>
      <div class="input-group"><label>Frais totaux (USD & FC)</label><div class="input-box" style="justify-content:space-between;padding:13px 14px;font-weight:800;"><span id="priceUsd">$ 0.00</span><span id="priceFc" style="color:#22c55e;">0 FC</span></div></div>
      <button type="submit" class="btn btn-grad">Soumettre</button>
    </form>
  </div>

  {% elif tab == 'funds' %}
  <div class="card" style="background:#090d16;color:#fff;border-color:#1f2937;">
    <div style="display:flex;gap:8px;margin-bottom:16px;">
      <span style="background:#fff;color:#0f172a;padding:8px 14px;border-radius:10px;font-weight:800;font-size:13px;">Mobile Money RDC</span>
    </div>
    <p style="font-size:12px;font-weight:800;margin-bottom:12px;letter-spacing:.4px;">PAIEMENT RDC & CARTE (M-PESA, ORANGE, AIRTEL, ILLICOCASH)</p>
    <div class="pay-grid">
      <div class="pay-card selected" onclick="selectPay('M-Pesa Vodacom RDC', '{{ s.mpesa_num }}', this)"><span class="pay-tag">RDC</span><div class="pay-badge" style="background:#ef4444;">M</div><div style="font-weight:800;font-size:14px;">M-Pesa</div><div style="font-size:11px;color:#64748b;">Vodacom RDC</div></div>
      <div class="pay-card" onclick="selectPay('Orange Money RDC', '{{ s.orange_num }}', this)"><span class="pay-tag">RDC</span><div class="pay-badge" style="background:#f97316;">OM</div><div style="font-weight:800;font-size:14px;">Orange Money</div><div style="font-size:11px;color:#64748b;">Orange RDC</div></div>
      <div class="pay-card" onclick="selectPay('Airtel Money RDC', '{{ s.airtel_num }}', this)"><span class="pay-tag">RDC</span><div class="pay-badge" style="background:#dc2626;">A</div><div style="font-weight:800;font-size:14px;">Airtel Money</div><div style="font-size:11px;color:#64748b;">Airtel RDC</div></div>
      <div class="pay-card" onclick="selectPay('Illicocash Rawbank RDC', '{{ s.illico_num }}', this)"><span class="pay-tag">RDC</span><div class="pay-badge" style="background:#2563eb;">IC</div><div style="font-weight:800;font-size:14px;">Illicocash</div><div style="font-size:11px;color:#64748b;">Rawbank RDC</div></div>
    </div>
    <div style="background:#111827;border:1px solid #1f2937;border-radius:14px;padding:14px;margin-top:16px;">
      <div style="font-size:12px;color:#94a3b8;">Envoyez votre depot au numero :</div>
      <div id="payNumber" style="font-size:19px;font-weight:800;color:#22c55e;margin:4px 0;">{{ s.mpesa_num }}</div>
      <div style="font-size:11px;color:#cbd5e1;">Taux du jour : 1 USD = {{ s.usd_to_fc }} FC</div>
    </div>
    <form method="POST" action="/deposit" style="margin-top:14px;">
      <input type="hidden" name="method" id="payMethodInput" value="M-Pesa Vodacom RDC">
      <div class="input-group"><label style="color:#fff;">Montant en USD ($)</label><div class="input-box" style="background:#1e293b;border-color:#334155;"><input type="number" step="0.5" min="1" name="amount_usd" id="depUsd" oninput="calcDep()" value="5" style="color:#fff;" required></div><div id="depFcInfo" style="font-size:12px;color:#22c55e;margin-top:4px;font-weight:700;">Equivalent a payer : 14,250 FC</div></div>
      <div class="input-group"><label style="color:#fff;">ID Transaction / Numero expediteur</label><div class="input-box" style="background:#1e293b;border-color:#334155;"><input type="text" name="reference" placeholder="Ex: MP261230... ou votre numero" style="color:#fff;" required></div></div>
      <button type="submit" class="btn btn-grad">Confirmer le depot</button>
    </form>
  </div>

  {% elif tab == 'orders' %}
  <div class="card"><h3 style="font-weight:800;margin-bottom:12px;">Historique commandes</h3>{% for o in orders %}<div style="border-bottom:1px solid var(--border);padding:12px 0;font-size:13px;"><div style="display:flex;justify-content:space-between;font-weight:800;"><span>#{{ o.id }} - {{ o.service_name }}</span><span style="color:#22c55e;">${{ "%.2f"|format(o.charge) }}</span></div><div style="color:var(--muted);font-size:12px;margin-top:3px;">Qte: {{ o.quantity }} - Statut: <strong>{{ o.status }}</strong></div></div>{% else %}<p style="color:var(--muted);font-size:13px;">Aucune commande.</p>{% endfor %}</div>

  {% elif tab == 'services' %}
  <div class="card"><h3 style="font-weight:800;margin-bottom:12px;">Tous les Services ({{ services|length }})</h3>{% for sv in services %}<div style="border-bottom:1px solid var(--border);padding:11px 0;font-size:13px;"><div style="font-weight:800;">#{{ sv.id }} [{{ sv.platform }}] {{ sv.name }}</div><div style="color:#22c55e;font-weight:700;margin-top:3px;">${{ "%.2f"|format(sv.rate) }} / 1000 ({{ "{:,.0f}".format(sv.rate * (s.usd_to_fc|float)) }} FC)</div></div>{% endfor %}</div>

  {% elif tab == 'support' %}
  <div class="card"><h3 style="font-weight:800;margin-bottom:12px;">Ouvrir un Ticket Support</h3><form method="POST" action="/ticket"><div class="input-group"><label>Sujet</label><div class="input-box"><input type="text" name="subject" required></div></div><div class="input-group"><label>Message</label><div class="input-box"><textarea name="message" rows="3" required></textarea></div></div><button type="submit" class="btn btn-green">Envoyer</button></form></div>
  {% endif %}
</div>
<a href="https://wa.me{{ s.whatsapp_num }}" target="_blank" class="wa-float">""" + ICONS["wa"] + """</a>
<script>
const rateFc = {{ s.usd_to_fc|float }};
function calcPrice(){const sel=document.getElementById('serviceSelect');if(!sel)return;const opt=sel.options[sel.selectedIndex];const usd=(parseFloat(opt.dataset.rate||0)*parseInt(document.getElementById('qtyInput').value||0))/1000;document.getElementById('priceUsd').innerText='$ '+usd.toFixed(3);document.getElementById('priceFc').innerText=Math.round(usd*rateFc).toLocaleString()+' FC';document.getElementById('avgTime').value=opt.dataset.avg||'12 minutes';document.getElementById('minMaxText').innerText='Min: '+opt.dataset.min+' - Max: '+opt.dataset.max;}
function filterPlat(plat,el){document.querySelectorAll('.net-btn').forEach(b=>b.classList.remove('active'));el.classList.add('active');const sel=document.getElementById('serviceSelect');let f=-1;for(let i=0;i<sel.options.length;i++){const show=(plat==='ALL'||sel.options[i].dataset.plat===plat);sel.options[i].style.display=show?'':'none';if(show&&f===-1)f=i;}if(f!==-1){sel.selectedIndex=f;calcPrice();}}
function searchServices(){const q=document.getElementById('searchBox').value.toLowerCase();const sel=document.getElementById('serviceSelect');for(let i=0;i<sel.options.length;i++){sel.options[i].style.display=sel.options[i].text.toLowerCase().includes(q)?'':'none';}}
function selectPay(m,n,el){document.querySelectorAll('.pay-card').forEach(c=>c.classList.remove('selected'));el.classList.add('selected');document.getElementById('payMethodInput').value=m;document.getElementById('payNumber').innerText=n;}
function calcDep(){const u=parseFloat(document.getElementById('depUsd').value||0);document.getElementById('depFcInfo').innerText='Equivalent a payer : '+Math.round(u*rateFc).toLocaleString()+' FC';}
calcPrice();
</script></body></html>"""

ADMIN_HTML = """<!DOCTYPE html><html lang="fr"><head><title>Admin - {{ s.site_name }}</title>""" + BASE_CSS + """</head><body style="background:#090d16;color:#fff;">
<div class="container" style="padding-top:24px;">
  {% if not is_admin %}
  <div class="card" style="background:#111827;border-color:#1f2937;color:#fff;margin-top:60px;">
    <h2 style="text-align:center;margin-bottom:16px;">Admin <span class="text-green">Luka-Boost</span></h2>
    {% if msg %}<div class="alert err">{{ msg }}</div>{% endif %}
    <form method="POST" action="/admin">
      <div class="input-group"><label style="color:#cbd5e1;">Identifiant</label><div class="input-box" style="background:#0f172a;"><input type="text" name="user" required style="color:#fff;"></div></div>
      <div class="input-group"><label style="color:#cbd5e1;">Mot de passe</label><div class="input-box" style="background:#0f172a;"><input type="password" name="pass" required style="color:#fff;"></div></div>
      <button type="submit" class="btn btn-grad">Connexion Admin</button>
    </form>
  </div>
  {% else %}
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;"><h2>Panel <span class="text-green">Admin</span></h2><a href="/admin/logout" style="color:#f87171;font-weight:800;">Quitter</a></div>
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
  <div class="dash-grid-4">
    <div class="stat-box" style="background:#1e3a8a;border:none;"><div class="stat-num">{{ stats.users }}</div><div style="font-size:11px;">Total Users</div></div>
    <div class="stat-box" style="background:#065f46;border:none;"><div class="stat-num">{{ stats.orders }}</div><div style="font-size:11px;">Total Orders</div></div>
    <div class="stat-box" style="background:#7f1d1d;border:none;"><div class="stat-num">{{ stats.pending_dep }}</div><div style="font-size:11px;">Depots</div></div>
    <div class="stat-box" style="background:#78350f;border:none;"><div class="stat-num">{{ stats.services }}</div><div style="font-size:11px;">Services</div></div>
  </div>
  <div class="card" style="background:#111827;border-color:#1f2937;color:#fff;">
    <h3 style="margin-bottom:12px;color:#22c55e;">Validation Depots Mobile Money RDC</h3>
    {% for d in deposits %}<div style="border-bottom:1px solid #1f2937;padding:10px 0;font-size:13px;"><div><strong>{{ d.username }}</strong> - {{ d.method }} - <strong>${{ "%.2f"|format(d.amount_usd) }}</strong> ({{ "{:,.0f}".format(d.amount_fc) }} FC)</div><div style="color:#94a3b8;font-size:12px;">Ref: {{ d.reference }} - {{ d.status }}</div>{% if d.status == 'En attente' %}<div style="display:flex;gap:8px;margin-top:8px;"><a href="/admin/approve_deposit/{{ d.id }}" style="background:#22c55e;color:#fff;padding:5px 12px;border-radius:8px;font-weight:700;">Valider</a><a href="/admin/reject_deposit/{{ d.id }}" style="background:#ef4444;color:#fff;padding:5px 12px;border-radius:8px;font-weight:700;">Refuser</a></div>{% endif %}</div>{% else %}<p style="color:#94a3b8;font-size:13px;">Aucun depot.</p>{% endfor %}
  </div>
  <form method="POST" action="/admin/settings" class="card" style="background:#111827;border-color:#1f2937;color:#fff;">
    <h3 style="margin-bottom:12px;color:#f59e0b;">Reglages API & RDC</h3>
    <div class="input-group"><label style="color:#cbd5e1;">URL API</label><div class="input-box" style="background:#0f172a;"><input type="text" name="api_url" value="{{ s.api_url }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Cle API</label><div class="input-box" style="background:#0f172a;"><input type="text" name="api_key" value="{{ s.api_key }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Marge (%)</label><div class="input-box" style="background:#0f172a;"><input type="number" name="profit_margin" value="{{ s.profit_margin }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Taux 1 USD en FC</label><div class="input-box" style="background:#0f172a;"><input type="number" name="usd_to_fc" value="{{ s.usd_to_fc }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">M-Pesa RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="mpesa_num" value="{{ s.mpesa_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Airtel Money RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="airtel_num" value="{{ s.airtel_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Orange Money RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="orange_num" value="{{ s.orange_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">Illicocash RDC</label><div class="input-box" style="background:#0f172a;"><input type="text" name="illico_num" value="{{ s.illico_num }}" style="color:#fff;"></div></div>
    <div class="input-group"><label style="color:#cbd5e1;">WhatsApp (sans +)</label><div class="input-box" style="background:#0f172a;"><input type="text" name="whatsapp_num" value="{{ s.whatsapp_num }}" style="color:#fff;"></div></div>
    <button type="submit" class="btn btn-grad">Enregistrer</button>
  </form>
  <div class="card" style="background:#111827;border-color:#1f2937;color:#fff;"><a href="/admin/import_services" class="btn btn-green" style="border-radius:12px;">Importer services API</a></div>
  {% endif %}
</div></body></html>"""

@app.route("/")
def index():
    platforms = [
        {"svg": ICONS["insta"], "bg": "#fce7f3", "title": "Croissance Instagram", "desc": "Augmentez votre nombre d'abonnes, generez plus de likes et boostez les vues de vos Reels."},
        {"svg": ICONS["fb"], "bg": "#dbeafe", "title": "Engagement Facebook", "desc": "Developpez votre page professionnelle avec des abonnes, likes et vues video reels."},
        {"svg": ICONS["yt"], "bg": "#fee2e2", "title": "Autorite YouTube", "desc": "Faites decoller votre chaine avec de vrais abonnes et des vues a haute retention."},
        {"svg": ICONS["tiktok"], "bg": "#f1f5f9", "title": "Viralite TikTok", "desc": "Dominez l'algorithme For You. Propulsez vos videos avec des milliers de vues et likes."},
        {"svg": ICONS["x"], "bg": "#e0f2fe", "title": "Influence Twitter (X)", "desc": "Achetez des retweets, des likes et des abonnes pour donner plus de poids a votre marque."},
        {"svg": ICONS["wa"], "bg": "#dcfce7", "title": "Marketing WhatsApp", "desc": "Optimisez vos chaines et groupes WhatsApp avec des membres actifs."},
    ]
    steps = [
        {"num": "1", "title": "Inscription Rapide", "desc": "Creez votre compte gratuitement en une seconde. Tableau de bord securise."},
        {"num": "2", "title": "Recharge de Solde", "desc": "Deposez facilement via M-Pesa, Airtel Money, Orange Money, Illicocash ou Crypto."},
        {"num": "3", "title": "Passer une Commande", "desc": "Choisissez un service SMM, collez le lien de votre publication et confirmez."},
        {"num": "4", "title": "Resultats Immediats", "desc": "Profitez de services livres a temps et regardez vos chiffres augmenter."},
    ]
    atouts = [
        {"sym": "🔒", "title": "Sans Mot de Passe", "desc": "Aucun acces a votre compte n'est requis. Seul votre lien public suffit."},
        {"sym": "⚡", "title": "API Performante", "desc": "Prise en charge API complete pour les revendeurs et agences."},
        {"sym": "🎧", "title": "Support 24/7", "desc": "Notre equipe d'assistance dediee repond a toutes vos questions sur WhatsApp."},
        {"sym": "📊", "title": "Tableau de Bord Intuitif", "desc": "Suivez vos commandes et conversions USD/FC en temps reel."},
        {"sym": "🏷️", "title": "Tarifs Imbattables", "desc": "Prix directs fournisseur accessibles a tous les budgets en RDC."},
        {"sym": "🚀", "title": "Livraison Express", "desc": "Traitement automatise en quelques secondes apres validation."},
    ]
    countries = [
        {"code": "RDC", "name": "RD Congo", "desc": "Influence massive, vues et followers cibles pour une visibilite rapide en Republique Democratique du Congo."},
        {"code": "CI", "name": "Cote d'Ivoire", "desc": "Ciblage precis pour influencer la communaute ivoirienne."},
        {"code": "SN", "name": "Senegal", "desc": "Engagement reel et croissance rapide sur le marche senegalais."},
        {"code": "CM", "name": "Cameroun", "desc": "Augmentez votre portee aupres du public camerounais."},
        {"code": "FR", "name": "France", "desc": "Touchez le marche europeen francophone avec des services securises."},
    ]
    payments = [
        {"code": "M", "bg": "#ef4444", "name": "M-Pesa Vodacom RDC", "sub": "Transfert mobile instantane"},
        {"code": "OM", "bg": "#f97316", "name": "Orange Money RDC", "sub": "Paiement simple et local"},
        {"code": "A", "bg": "#dc2626", "name": "Airtel Money RDC", "sub": "Recharge directe par mobile"},
        {"code": "IC", "bg": "#2563eb", "name": "Illicocash Rawbank", "sub": "Paiement mobile bancaire RDC"},
        {"code": "USDT", "bg": "#16a34a", "name": "Cryptomonnaie", "sub": "USDT, BTC, TRX securise"},
        {"code": "VISA", "bg": "#1e40af", "name": "Visa / Mastercard", "sub": "Paiement international"},
    ]
    faqs = [
        {"q": "Les entreprises peuvent-elles utiliser ces services ?", "a": "Oui, nos services aident les entreprises, artistes et createurs en RDC a renforcer leur credibilite."},
        {"q": "Comment puis-je payer depuis la RDC ?", "a": "Vous pouvez recharger directement en Francs Congolais (FC) ou USD via M-Pesa, Airtel Money, Orange Money et Illicocash."},
        {"q": "Est-ce sans danger pour mon compte ?", "a": "Oui, a 100 %. Nous ne demandons jamais votre mot de passe, uniquement le lien public."},
        {"q": "Que faire si ma commande est bloquee ?", "a": "Contactez notre support 24/7 via le bouton WhatsApp en bas a droite avec votre numero de commande."},
    ]
    return render_template_string(HOME_HTML, s=get_settings(), user=current_user(), platforms=platforms, steps=steps, atouts=atouts, countries=countries, payments=payments, faqs=faqs, msg=request.args.get("msg"), err=request.args.get("err"))

@app.route("/services-public")
def services_public():
    conn = get_db()
    svs = conn.execute("SELECT * FROM services").fetchall()
    conn.close()
    s = get_settings()
    html = """<!DOCTYPE html><html><head><title>Services</title>""" + BASE_CSS + """</head><body><div class="topbar"><a href="/" class="brand"><div class="brand-logo">""" + ICONS["rocket"] + """</div><span>Luka-<span class="text-green">Boost</span></span></a><a href="/register" class="btn btn-green" style="width:auto;padding:8px 16px;font-size:13px;">Commander</a></div><div class="container" style="padding-top:20px;">{% for sv in svs %}<div class="card" style="padding:14px;"><div style="font-weight:800;">#{{ sv.id }} [{{ sv.platform }}] {{ sv.name }}</div><div style="color:#22c55e;font-weight:700;margin-top:4px;">${{ "%.2f"|format(sv.rate) }} / 1000 ({{ "{:,.0f}".format(sv.rate * (s.usd_to_fc|float)) }} FC)</div></div>{% endfor %}</div></body></html>"""
    return render_template_string(html, svs=svs, s=s)

@app.route("/register", methods=["GET", "POST"])
def register():
    s = get_settings()
    if request.method == "POST":
        u, e, p = request.form["username"].strip(), request.form["email"].strip(), request.form["password"]
        if p != request.form["confirm"]:
            return render_template_string(REGISTER_HTML, s=s, msg="Mots de passe differents.")
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username, email, password, api_key, created_at) VALUES (?,?,?,?,?)", (u, e, hash_pw(p), secrets.token_hex(16), datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            session["user_id"] = conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()["id"]
            conn.close()
            return redirect("/dashboard")
        except sqlite3.IntegrityError:
            conn.close()
            return render_template_string(REGISTER_HTML, s=s, msg="Compte deja existant.")
    return render_template_string(REGISTER_HTML, s=s, msg=None)

@app.route("/login", methods=["POST"])
def login():
    ident, pw = request.form["username"].strip(), hash_pw(request.form["password"])
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE (username=? OR email=?) AND password=?", (ident, ident, pw)).fetchone()
    conn.close()
    if user:
        session["user_id"] = user["id"]
        return redirect("/dashboard")
    return redirect("/?msg=Identifiants+incorrects&err=1#login")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect("/")

@app.route("/dashboard")
def dashboard():
    user = current_user()
    if not user:
        return redirect("/")
    tab = request.args.get("tab", "order")
    conn = get_db()
    services = conn.execute("SELECT * FROM services").fetchall()
    orders = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    conn.close()
    return render_template_string(DASH_HTML, user=user, s=get_settings(), tab=tab, services=services, orders=orders, order_count=len(orders), msg=request.args.get("msg"), err=request.args.get("err"))

@app.route("/order", methods=["POST"])
def place_order():
    user = current_user()
    if not user:
        return redirect("/")
    sid, link, qty = int(request.form["service_id"]), request.form["link"].strip(), int(request.form["quantity"])
    conn = get_db()
    sv = conn.execute("SELECT * FROM services WHERE id=?", (sid,)).fetchone()
    if not sv or qty < sv["min_qty"] or qty > sv["max_qty"]:
        conn.close()
        return redirect("/dashboard?msg=Quantite+invalide&err=1")
    charge = round((sv["rate"] * qty) / 1000.0, 4)
    if user["balance"] < charge:
        conn.close()
        return redirect("/dashboard?tab=funds&msg=Solde+insuffisant&err=1")
    s = get_settings()
    api_oid = ""
    if s["api_url"] and s["api_key"] and sv["api_service_id"]:
        try:
            r = requests.post(s["api_url"], data={"key": s["api_key"], "action": "add", "service": sv["api_service_id"], "link": link, "quantity": qty}, timeout=8).json()
            api_oid = str(r.get("order", ""))
        except Exception:
            pass
    conn.execute("UPDATE users SET balance = balance - ? WHERE id=?", (charge, user["id"]))
    conn.execute("INSERT INTO orders (user_id, service_id, service_name, link, quantity, charge, api_order_id, created_at) VALUES (?,?,?,?,?,?,?,?)", (user["id"], sid, sv["name"], link, qty, charge, api_oid, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    return redirect("/dashboard?tab=orders&msg=Commande+envoyee")

@app.route("/deposit", methods=["POST"])
def deposit():
    user = current_user()
    if not user:
        return redirect("/")
    s = get_settings()
    usd = float(request.form["amount_usd"])
    conn = get_db()
    conn.execute("INSERT INTO deposits (user_id, method, amount_usd, amount_fc, reference, created_at) VALUES (?,?,?,?,?,?)", (user["id"], request.form["method"], usd, usd * float(s["usd_to_fc"]), request.form["reference"], datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    return redirect("/dashboard?tab=funds&msg=Depot+enregistre")

@app.route("/ticket", methods=["POST"])
def ticket():
    user = current_user()
    if not user:
        return redirect("/")
    conn = get_db()
    conn.execute("INSERT INTO tickets (user_id, subject, message, created_at) VALUES (?,?,?,?)", (user["id"], request.form["subject"], request.form["message"], datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    return redirect("/dashboard?tab=support&msg=Ticket+envoye")

@app.route("/admin", methods=["GET", "POST"])
def admin():
    s = get_settings()
    if request.method == "POST":
        if request.form["user"] == os.environ.get("ADMIN_USER", "admin") and request.form["pass"] == os.environ.get("ADMIN_PASS", "admin123"):
            session["is_admin"] = True
            return redirect("/admin")
        return render_template_string(ADMIN_HTML, is_admin=False, s=s, msg="Identifiants invalides")
    if not session.get("is_admin"):
        return render_template_string(ADMIN_HTML, is_admin=False, s=s, msg=None)
    conn = get_db()
    stats = {"users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], "orders": conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0], "pending_dep": conn.execute("SELECT COUNT(*) FROM deposits WHERE status='En attente'").fetchone()[0], "services": conn.execute("SELECT COUNT(*) FROM services").fetchone()[0]}
    deposits = conn.execute("SELECT d.*, u.username FROM deposits d JOIN users u ON d.user_id=u.id ORDER BY d.id DESC LIMIT 20").fetchall()
    conn.close()
    return render_template_string(ADMIN_HTML, is_admin=True, s=s, stats=stats, deposits=deposits, msg=request.args.get("msg"))

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect("/admin")

@app.route("/admin/settings", methods=["POST"])
def admin_settings():
    if not session.get("is_admin"):
        return redirect("/admin")
    conn = get_db()
    for k in ["api_url", "api_key", "profit_margin", "usd_to_fc", "mpesa_num", "airtel_num", "orange_num", "illico_num", "whatsapp_num"]:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, request.form.get(k, "")))
    conn.commit()
    conn.close()
    return redirect("/admin?msg=Reglages+enregistres")

@app.route("/admin/approve_deposit/<int:did>")
def approve_deposit(did):
    if not session.get("is_admin"):
        return redirect("/admin")
    conn = get_db()
    dep = conn.execute("SELECT * FROM deposits WHERE id=?", (did,)).fetchone()
    if dep and dep["status"] == "En attente":
        conn.execute("UPDATE deposits SET status='Valide' WHERE id=?", (did,))
        conn.execute("UPDATE users SET balance = balance + ? WHERE id=?", (dep["amount_usd"], dep["user_id"]))
        conn.commit()
    conn.close()
    return redirect("/admin?msg=Depot+valide")

@app.route("/admin/reject_deposit/<int:did>")
def reject_deposit(did):
    if not session.get("is_admin"):
        return redirect("/admin")
    conn = get_db()
    conn.execute("UPDATE deposits SET status='Refuse' WHERE id=?", (did,))
    conn.commit()
    conn.close()
    return redirect("/admin?msg=Depot+refuse")

@app.route("/admin/import_services")
def import_services():
    if not session.get("is_admin"):
        return redirect("/admin")
    s = get_settings()
    if not s["api_url"] or not s["api_key"]:
        return redirect("/admin?msg=Configurez+API")
    try:
        data = requests.post(s["api_url"], data={"key": s["api_key"], "action": "services"}, timeout=15).json()
        margin = 1.0 + (float(s["profit_margin"]) / 100.0)
        conn = get_db()
        conn.execute("DELETE FROM services")
        for item in data[:300]:
            cat = item.get("category", "Autres")
            plat = "TikTok" if "tiktok" in cat.lower() else "Instagram" if "insta" in cat.lower() else "Facebook" if "face" in cat.lower() else "YouTube" if "you" in cat.lower() else "Telegram" if "tele" in cat.lower() else "X" if "twit" in cat.lower() else "WhatsApp" if "whats" in cat.lower() else "Autres"
            conn.execute("INSERT INTO services (api_service_id, platform, category, name, rate, min_qty, max_qty) VALUES (?,?,?,?,?,?,?)", (item.get("service"), plat, cat, item.get("name"), round(float(item.get("rate", 1)) * margin, 4), int(item.get("min", 10)), int(item.get("max", 100000))))
        conn.commit()
        conn.close()
        return redirect("/admin?msg=Services+importes")
    except Exception as e:
        return redirect(f"/admin?msg=Erreur:+{e}")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
