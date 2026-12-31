import os, sqlite3, requests
from flask import Flask, request, session, redirect, url_for, render_template_string, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lukaboost_rdc_secret_2026")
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
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, method TEXT,
        amount_usd REAL, reference TEXT, status TEXT DEFAULT 'En attente',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT);
    """)
    defaults = {
        "fc_rate": "2850", "api_url": "", "api_key": "", "margin": "30",
        "mpesa": "+243 81 000 0000", "airtel": "+243 99 000 0000",
        "orange": "+243 89 000 0000", "illico": "+243 90 000 0000",
        "whatsapp_support": "243810000000"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (k, v) VALUES (?, ?)", (k, v))
    if not c.execute("SELECT id FROM users WHERE email='admin'").fetchone():
        c.execute("INSERT INTO users (name, email, whatsapp, password, is_admin) VALUES (?,?,?,?,1)",
                  ("Admin Luka", "admin", "+243000000000", generate_password_hash("admin123")))
    if not c.execute("SELECT id FROM services").fetchone():
        samples = [
            ("101", "TikTok", "Abonnés TikTok Haute Qualité [Rapide]", 1.50, 100, 50000),
            ("102", "TikTok", "Vues TikTok Instantanées [1M/Jour]", 0.25, 100, 1000000),
            ("103", "TikTok", "Likes TikTok Réels", 0.60, 50, 50000),
            ("201", "Facebook", "Abonnés Page Facebook + Profil", 1.80, 100, 50000),
            ("202", "Facebook", "Likes Publication Facebook", 0.90, 50, 20000),
            ("301", "Instagram", "Followers Instagram Garantis", 1.40, 100, 100000),
            ("401", "Telegram", "Membres Canal Telegram", 1.20, 100, 50000),
            ("501", "YouTube", "Vues YouTube Monétisables", 2.50, 100, 100000),
            ("601", "X", "Abonnés X (Twitter)", 2.20, 50, 20000),
            ("701", "WhatsApp", "Membres Chaîne WhatsApp", 3.00, 50, 10000),
            ("801", "Autre", "Écoutes Spotify Premium", 1.60, 500, 100000)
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
<title>Luka-Boost RDC | SMM Panel</title>
<link rel="stylesheet" href="https://cloudflare.com">
<style>
:root {
  --bg: #f4f6fa; --card: #ffffff; --text: #111827; --muted: #6b7280;
  --border: #e5e7eb; --primary: #2563eb; --accent: #facc15; --green: #16a34a;
  --warn-bg: #fefce8; --warn-border: #fde047; --warn-text: #854d0e; --nav: #ffffff;
}
[data-theme="dark"] {
  --bg: #0b0f19; --card: #151c2c; --text: #f3f4f6; --muted: #9ca3af;
  --border: #263147; --primary: #3b82f6; --accent: #facc15; --green: #22c55e;
  --warn-bg: #292108; --warn-border: #854d0e; --warn-text: #fde047; --nav: #111827;
}
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
body { background: var(--bg); color: var(--text); padding-bottom: 85px; transition: background .2s, color .2s; }
.topbar {
  position: sticky; top: 0; z-index: 50; background: var(--card); border-bottom: 1px solid var(--border);
  padding: 12px 15px; display: flex; align-items: center; justify-content: space-between;
}
.brand { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 18px; text-decoration: none; color: var(--text); }
.rocket { background: #111; color: var(--accent); width: 32px; height: 32px; border-radius: 9px; display: flex; align-items: center; justify-content: center; }
.top-right { display: flex; align-items: center; gap: 8px; }
.solde-box { text-align: right; line-height: 1.15; }
.solde-lbl { font-size: 10px; color: var(--muted); font-weight: 700; }
.solde-val { font-size: 13px; font-weight: 800; }
.solde-fc { font-size: 10px; color: var(--green); font-weight: 700; }
.btn-add { background: var(--green); color: #fff; border: none; padding: 7px 11px; border-radius: 8px; font-weight: 700; font-size: 12px; text-decoration: none; }
.theme-btn { background: var(--bg); color: var(--text); border: 1px solid var(--border); width: 34px; height: 34px; border-radius: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center; }
.container { max-width: 540px; margin: 0 auto; padding: 15px; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 16px; margin-bottom: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.03); }
.page-title { display: flex; align-items: center; gap: 10px; font-size: 20px; font-weight: 800; margin-bottom: 15px; }
.title-icon { background: var(--primary); color: #fff; width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; }
.net-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 16px; }
.net-item {
  border: 1.5px solid var(--border); background: var(--bg); border-radius: 12px; padding: 10px 4px;
  text-align: center; cursor: pointer; transition: .15s;
}
.net-item.active { border-color: var(--primary); background: rgba(37,99,235,0.08); }
.net-ico { width: 36px; height: 36px; border-radius: 50%; margin: 0 auto 6px; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 16px; }
.net-name { font-size: 11px; font-weight: 700; }
label { display: block; font-size: 13px; font-weight: 700; margin: 12px 0 6px; }
input, select {
  width: 100%; padding: 12px; border-radius: 10px; border: 1px solid var(--border);
  background: var(--bg); color: var(--text); font-size: 14px; outline: none;
}
.price-summary { margin: 12px 0; font-weight: 800; font-size: 15px; display: flex; justify-content: space-between; align-items: center; }
.warn-box {
  background: var(--warn-bg); border: 1px solid var(--warn-border); color: var(--warn-text);
  border-radius: 12px; padding: 13px; font-size: 12px; line-height: 1.5; margin-top: 14px;
}
.btn-main {
  width: 100%; background: var(--primary); color: #fff; border: none; padding: 14px;
  border-radius: 12px; font-size: 15px; font-weight: 800; cursor: pointer; margin-top: 12px;
}
.btn-green { background: var(--green); }
.bottom-nav {
  position: fixed; bottom: 0; left: 0; right: 0; background: var(--nav); border-top: 1px solid var(--border);
  display: grid; grid-template-columns: repeat(6, 1fr); padding: 6px 2px; z-index: 60;
}
.nav-link { text-decoration: none; color: var(--muted); text-align: center; font-size: 10px; font-weight: 600; display: flex; flex-direction: column; align-items: center; gap: 3px; }
.nav-link i { font-size: 17px; }
.nav-link.active { color: var(--primary); font-weight: 800; }
.ref-banner { background: linear-gradient(135deg, #6d28d9, #2563eb); color: #fff; border-radius: 16px; padding: 18px; margin-bottom: 14px; }
.alert { padding: 11px; border-radius: 10px; margin-bottom: 12px; font-size: 13px; font-weight: 700; background: rgba(37,99,235,0.12); color: var(--primary); }
.hero { text-align: center; padding: 25px 10px; }
.hero h1 { font-size: 28px; font-weight: 900; line-height: 1.2; margin-bottom: 12px; }
.hero span { color: var(--primary); }
.stats-dark { background: #0f172a; color: #fff; border-radius: 16px; padding: 20px; display: grid; grid-template-columns: 1fr 1fr; gap: 16px; text-align: center; margin-top: 15px; }
.drawer { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.6); z-index: 100; }
.drawer-panel { width: 260px; height: 100%; background: #0f172a; color: #fff; padding: 20px; }
.drawer-panel a { display: block; color: #cbd5e1; text-decoration: none; padding: 12px; border-radius: 10px; margin-bottom: 5px; font-weight: 600; }
.drawer-panel a.act { background: var(--primary); color: #fff; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th, td { padding: 9px 6px; border-bottom: 1px solid var(--border); text-align: left; }
</style>
</head>
<body>

<div class="topbar">
  <a href="/" class="brand"><div class="rocket"><i class="fas fa-rocket"></i></div><span>Luka-Boost</span></a>
  <div class="top-right">
    {% if user %}
      <div class="solde-box">
        <div class="solde-lbl">SOLDE</div>
        <div class="solde-val">${{ "%.2f"|format(user['balance']) }}</div>
        <div class="solde-fc">{{ "{:,.0f}".format(user['balance'] * rate) }} FC</div>
      </div>
      <a href="/?tab=fonds" class="btn-add">Ajouter +</a>
    {% else %}
      <a href="/login" style="text-decoration:none;color:var(--text);font-weight:700;font-size:13px;">Connexion</a>
      <a href="/register" class="btn-add" style="background:var(--primary);">S'inscrire</a>
    {% endif %}
    <button class="theme-btn" onclick="toggleTheme()" title="Mode Jour / Sombre"><i id="theme-ico" class="fas fa-moon"></i></button>
  </div>
</div>

<div class="container">
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}

  {% if not user and page == 'landing' %}
    <div class="hero">
      <h1>Boostez votre présence <span>sur les réseaux sociaux</span></h1>
      <p style="color:var(--muted);font-size:14px;line-height:1.5;margin-bottom:20px;">
        La référence en RDC pour développer votre audience TikTok, Instagram, Facebook et YouTube. Paiement rapide par M-Pesa, Airtel, Orange et Illicocash.
      </p>
      <a href="/register" class="btn-main" style="display:block;text-decoration:none;">🚀 Commencer maintenant</a>
      <a href="/login" class="btn-main" style="display:block;text-decoration:none;background:var(--card);color:var(--text);border:1px solid var(--border);">Se connecter</a>
    </div>
    <div class="card"><b>⚡ Livraison Instantanée</b><p style="color:var(--muted);font-size:13px;margin-top:4px;">Services 100% automatisés disponibles 24h/24.</p></div>
    <div class="card"><b>🛡️ Paiements Mobile Money RDC</b><p style="color:var(--muted);font-size:13px;margin-top:4px;">Rechargez en USD ($) ou Francs Congolais (FC) via M-Pesa, Airtel Money, Orange Money et Illicocash.</p></div>
    <div class="stats-dark">
      <div><b style="color:#60a5fa;font-size:22px;">1M+</b><div style="font-size:12px;color:#94a3b8;">Commandes</div></div>
      <div><b style="color:#c084fc;font-size:22px;">50k+</b><div style="font-size:12px;color:#94a3b8;">Utilisateurs</div></div>
      <div><b style="color:#4ade80;font-size:22px;">0.2s</b><div style="font-size:12px;color:#94a3b8;">Vitesse</div></div>
      <div><b style="color:#facc15;font-size:22px;">24/7</b><div style="font-size:12px;color:#94a3b8;">Support RDC</div></div>
    </div>

  {% elif page == 'login' %}
    <div class="card">
      <h2 style="margin-bottom:12px;">Connexion Luka-Boost</h2>
      <form method="POST">
        <label>Email ou Identifiant</label><input type="text" name="email" required placeholder="exemple@gmail.com">
        <label>Mot de passe</label><input type="password" name="password" required>
        <button class="btn-main">Se connecter</button>
      </form>
      <p style="text-align:center;margin-top:12px;font-size:13px;">Pas de compte ? <a href="/register">S'inscrire</a></p>
    </div>

  {% elif page == 'register' %}
    <div class="card">
      <h2 style="margin-bottom:4px;">Créer un compte</h2>
      <p style="color:var(--muted);font-size:13px;margin-bottom:12px;">Inscription gratuite et rapide</p>
      <form method="POST">
        <label>Prénom</label><input type="text" name="name" required placeholder="Votre prénom">
        <label>Email</label><input type="email" name="email" required placeholder="exemple@gmail.com">
        <label>WhatsApp RDC</label><input type="text" name="whatsapp" required placeholder="+243...">
        <label>Mot de passe</label><input type="password" name="password" required minlength="6">
        <button class="btn-main">S'inscrire</button>
      </form>
      <p style="text-align:center;margin-top:12px;font-size:13px;">Déjà inscrit ? <a href="/login">Se connecter</a></p>
    </div>

  {% elif user and tab == 'new' %}
    <div class="page-title"><div class="title-icon"><i class="fas fa-bolt"></i></div><span>Nouvelle Commande</span></div>
    <div class="card">
      <div style="font-size:11px;font-weight:800;color:var(--muted);margin-bottom:8px;">RÉSEAU SOCIAL</div>
      <div class="net-grid">
        {% set nets = [
          ('TikTok', 'fab fa-tiktok', '#000000'),
          ('Facebook', 'fab fa-facebook-f', '#1877f2'),
          ('Instagram', 'fab fa-instagram', '#e1306c'),
          ('Telegram', 'fab fa-telegram-plane', '#0088cc'),
          ('YouTube', 'fab fa-youtube', '#ff0000'),
          ('X', 'fab fa-x-twitter', '#111827'),
          ('WhatsApp', 'fab fa-whatsapp', '#25d366'),
          ('Autre', 'fas fa-ellipsis-h', '#64748b')
        ] %}
        {% for n, ico, col in nets %}
        <div class="net-item {% if loop.first %}active{% endif %}" onclick="filterNet('{{ n }}', this)">
          <div class="net-ico" style="background:{{ col }};"><i class="{{ ico }}"></i></div>
          <div class="net-name">{{ n }}</div>
        </div>
        {% endfor %}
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
        <b>Remarque :</b><br>
        1. Si vous avez déjà acheté des followers sur un lien, assurez-vous que la commande précédente est terminée avant d'en relancer une.<br>
        2. Assurez-vous que votre compte est <b>public</b> et ne changez pas le nom d'utilisateur pendant la livraison.<br>
        3. Une qualité élevée garantit des comptes réels et moins de chutes.
      </div>
    </div>

  {% elif user and tab == 'orders' %}
    <div class="page-title"><div class="title-icon"><i class="fas fa-sync-alt"></i></div><span>Mes Commandes</span></div>
    <div class="card" style="overflow-x:auto;">
      {% if orders %}
      <table>
        <tr><th>ID</th><th>Service</th><th>Qté</th><th>Prix</th><th>Statut</th></tr>
        {% for o in orders %}
        <tr>
          <td>#{{ o['id'] }}</td>
          <td><b>{{ o['network'] }}</b><br>{{ o['service_name'][:28] }}</td>
          <td>{{ o['qty'] }}</td>
          <td>${{ "%.2f"|format(o['charge_usd']) }}</td>
          <td><span style="color:var(--green);font-weight:700;">{{ o['status'] }}</span></td>
        </tr>
        {% endfor %}
      </table>
      {% else %}
      <p style="text-align:center;color:var(--muted);padding:25px 0;">Aucune commande pour le moment.</p>
      {% endif %}
    </div>

  {% elif user and tab == 'fonds' %}
    <div class="page-title"><div class="title-icon" style="background:var(--green);"><i class="fas fa-wallet"></i></div><span>Recharger mon compte</span></div>
    <div class="card">
      <div class="alert" style="text-align:center;">Envoyez le montant sur l'un de nos numéros Mobile Money RDC puis validez ci-dessous 👇</div>
      <div style="font-size:13px;line-height:1.8;margin-bottom:12px;padding:10px;background:var(--bg);border-radius:10px;">
        🟢 <b>M-Pesa :</b> {{ cfg['mpesa'] }}<br>
        🔴 <b>Airtel Money :</b> {{ cfg['airtel'] }}<br>
        🟠 <b>Orange Money :</b> {{ cfg['orange'] }}<br>
        🔵 <b>Illicocash :</b> {{ cfg['illico'] }}<br>
        💱 <b>Taux actuel :</b> 1$ = {{ rate|int }} FC
      </div>
      <form method="POST" action="/deposit">
        <label>Moyen de paiement</label>
        <select name="method">
          <option>M-Pesa RDC</option><option>Airtel Money RDC</option>
          <option>Orange Money RDC</option><option>Illicocash</option>
        </select>
        <label>Montant envoyé (en USD $)</label>
        <input type="number" step="0.1" min="1" name="amount_usd" required placeholder="Ex: 5">
        <label>ID de transaction / Numéro expéditeur</label>
        <input type="text" name="reference" required placeholder="Ex: MP261231... ou +243...">
        <button class="btn-main btn-green">Confirmer le paiement</button>
      </form>
    </div>

  {% elif user and tab == 'gagner' %}
    <div class="page-title"><div class="title-icon" style="background:#7c3aed;"><i class="fas fa-share-alt"></i></div><span>Gagner de l'argent</span></div>
    <div class="ref-banner">
      <div style="font-size:13px;opacity:.9;">Gains Disponibles</div>
      <div style="font-size:28px;font-weight:900;margin:4px 0;">${{ "%.2f"|format(user['ref_earnings']) }} ({{ "{:,.0f}".format(user['ref_earnings'] * rate) }} FC)</div>
      <div style="color:#fde047;font-weight:700;font-size:13px;margin-bottom:14px;">Gagnez 5% de commission à vie sur vos filleuls !</div>
      <form method="POST" action="/transfer_ref">
        <button class="btn-main" style="background:rgba(255,255,255,0.2);margin-top:0;">⇄ Transférer au solde principal</button>
      </form>
    </div>
    <div class="card">
      <b>✨ Comment ça marche ?</b>
      <p style="font-size:13px;color:var(--muted);margin:8px 0;">1. Copiez votre lien unique :<br><input type="text" readonly value="{{ request.host_url }}register?ref={{ user['id'] }}" style="margin-top:6px;"></p>
      <p style="font-size:13px;color:var(--muted);">2. Partagez sur WhatsApp et Facebook.<br>3. Recevez 5% sur chaque rechargement !</p>
    </div>

  {% elif user and tab == 'support' %}
    <div class="page-title"><div class="title-icon"><i class="fas fa-headset"></i></div><span>Support Client RDC</span></div>
    <div class="card" style="text-align:center;padding:25px 15px;">
      <p style="margin-bottom:15px;font-size:14px;">Un souci avec une commande ou un dépôt Mobile Money ? Notre équipe sur WhatsApp vous répond rapidement.</p>
      <a href="https://wa.me{{ cfg['whatsapp_support'] }}" target="_blank" class="btn-main btn-green" style="display:block;text-decoration:none;"><i class="fab fa-whatsapp"></i> Discuter avec un Agent Humain</a>
    </div>
  {% endif %}
</div>

{% if user %}
<div class="bottom-nav">
  <a href="/?tab=new" class="nav-link {% if tab=='new' %}active{% endif %}"><i class="fas fa-home"></i><span>Commander</span></a>
  <a href="/?tab=orders" class="nav-link {% if tab=='orders' %}active{% endif %}"><i class="fas fa-th-large"></i><span>Commandes</span></a>
  <a href="/?tab=fonds" class="nav-link {% if tab=='fonds' %}active{% endif %}"><i class="fas fa-wallet"></i><span>Fonds</span></a>
  <a href="/?tab=gagner" class="nav-link {% if tab=='gagner' %}active{% endif %}"><i class="fas fa-share-alt"></i><span>Gagner</span></a>
  <a href="/?tab=support" class="nav-link {% if tab=='support' %}active{% endif %}"><i class="fas fa-comment-dots"></i><span>Support</span></a>
  <a href="javascript:void(0)" onclick="document.getElementById('drawer').style.display='block'" class="nav-link"><i class="fas fa-bars"></i><span>Menu</span></a>
</div>

<div id="drawer" class="drawer" onclick="if(event.target===this)this.style.display='none'">
  <div class="drawer-panel">
    <div style="margin-bottom:20px;padding-bottom:15px;border-bottom:1px solid #1e293b;">
      <b>{{ user['name'] }}</b><br><span style="font-size:12px;color:#94a3b8;">{{ user['email'] }}</span>
    </div>
    <a href="/?tab=new">🏠 Nouvelle Commande</a>
    <a href="/?tab=orders">📦 Mes Commandes</a>
    <a href="/?tab=fonds">💳 Recharger Fonds</a>
    <a href="/?tab=gagner">🎁 Affiliation 5%</a>
    {% if user['is_admin'] %}<a href="/admin" class="act">⚙️ Espace Admin</a>{% endif %}
    <a href="/logout" style="color:#f87171;margin-top:20px;">🚪 Déconnexion</a>
  </div>
</div>
{% endif %}

<script>
const SERVICES = {{ services_json|safe }};
const RATE = {{ rate }};

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('lb_theme', next);
  document.getElementById('theme-ico').className = next === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}
(function(){
  const saved = localStorage.getItem('lb_theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  const ico = document.getElementById('theme-ico');
  if(ico) ico.className = saved === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
})();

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
    opt.textContent = `${s.name} - $${s.rate_usd}/1k (${Math.round(s.rate_usd*RATE)} FC)`;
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
  const fc = Math.round(usd * RATE);
  document.getElementById('total-txt').textContent = `$${usd.toFixed(2)} (${fc.toLocaleString()} FC)`;
}
if(document.getElementById('srv-select')) filterNet('TikTok', document.querySelector('.net-item'));
</script>
</body></html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Admin Luka-Boost</title>
<style>
body{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:15px;max-width:600px;margin:auto;}
.card{background:#1e293b;padding:15px;border-radius:14px;margin-bottom:15px;}
input,select{width:100%;padding:10px;margin:6px 0 12px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;}
button{background:#2563eb;color:#fff;border:none;padding:11px 15px;border-radius:8px;font-weight:700;cursor:pointer;width:100%;}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:15px;}
.stat{background:#1e293b;padding:12px;border-radius:12px;text-align:center;}
</style></head><body>
<h2>⚙️ Admin Luka-Boost <a href="/" style="float:right;color:#facc15;font-size:14px;">Retour Site</a></h2>
{% if msg %}<div style="background:#16a34a;padding:10px;border-radius:8px;margin-bottom:12px;">{{ msg }}</div>{% endif %}
<div class="grid">
  <div class="stat"><b>{{ stats['users'] }}</b><br><small>Clients</small></div>
  <div class="stat"><b>{{ stats['orders'] }}</b><br><small>Commandes</small></div>
</div>

<div class="card">
  <h3>💳 Dépôts en attente</h3>
  {% for d in deposits %}
    <div style="border-bottom:1px solid #334155;padding:8px 0;font-size:13px;">
      <b>{{ d['email'] }}</b> — ${{ d['amount_usd'] }} ({{ d['method'] }})<br>Ref: {{ d['reference'] }}
      <form method="POST" action="/admin/approve/{{ d['id'] }}" style="margin-top:6px;">
        <button style="background:#16a34a;padding:7px;">✅ Valider & Créditer</button>
      </form>
    </div>
  {% else %}<small>Aucun dépôt en attente.</small>{% endfor %}
</div>

<div class="card">
  <h3>⚙️ Réglages API, Taux FC & Mobile Money</h3>
  <form method="POST" action="/admin/settings">
    <label>Taux 1 USD en FC</label><input name="fc_rate" value="{{ cfg['fc_rate'] }}">
    <label>Marge bénéficiaire (%)</label><input name="margin" value="{{ cfg['margin'] }}">
    <label>URL API Fournisseur</label><input name="api_url" value="{{ cfg['api_url'] }}" placeholder="https://fournisseur.com">
    <label>Clé API Fournisseur</label><input name="api_key" value="{{ cfg['api_key'] }}">
    <label>Numéro M-Pesa</label><input name="mpesa" value="{{ cfg['mpesa'] }}">
    <label>Numéro Airtel Money</label><input name="airtel" value="{{ cfg['airtel'] }}">
    <label>Numéro Orange Money</label><input name="orange" value="{{ cfg['orange'] }}">
    <label>Numéro Illicocash</label><input name="illico" value="{{ cfg['illico'] }}">
    <label>WhatsApp Support (sans +)</label><input name="whatsapp_support" value="{{ cfg['whatsapp_support'] }}">
    <button>Enregistrer Réglages</button>
  </form>
  <form method="POST" action="/admin/import_api" style="margin-top:10px;">
    <button style="background:#7c3aed;">📥 Importer Services depuis API</button>
  </form>
</div>

<div class="card">
  <h3>➕ Ajouter un Service Manuellement</h3>
  <form method="POST" action="/admin/add_service">
    <select name="network"><option>TikTok</option><option>Facebook</option><option>Instagram</option><option>Telegram</option><option>YouTube</option><option>X</option><option>WhatsApp</option><option>Autre</option></select>
    <input name="api_id" placeholder="ID Service API (ex: 105)" required>
    <input name="name" placeholder="Nom du service" required>
    <input name="rate_usd" type="number" step="0.01" placeholder="Prix client pour 1000 ($)" required>
    <button>Ajouter le Service</button>
  </form>
</div>
</body></html>"""

import json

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
    if request.method == "POST":
        c = db()
        u = c.execute("SELECT * FROM users WHERE email=?", (request.form["email"].strip(),)).fetchone()
        c.close()
        if u and check_password_hash(u["password"], request.form["password"]):
            session["uid"] = u["id"]
            return redirect("/")
        return render_template_string(HTML, user=None, page="login", msg="Identifiants incorrects")
    return render_template_string(HTML, user=None, page="login")

@app.route("/register", methods=["GET", "POST"])
def register():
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
            return render_template_string(HTML, user=None, page="register", msg="Cet email existe déjà.")
    return render_template_string(HTML, user=None, page="register")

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
    c.execute("INSERT INTO deposits (user_id, method, amount_usd, reference) VALUES (?,?,?,?)",
              (u["id"], request.form["method"], float(request.form["amount_usd"]), request.form["reference"]))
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
    except Exception as e:
        return redirect(f"/admin?msg=Erreur+API")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
