from flask import Flask, render_template_string, request, redirect, url_for, session
import sqlite3
import requests

app = Flask(__name__)
app.secret_key = "lukaboost_secret_key_2026"

# --- CONFIGURATION LUKABOOST.COM ---
SITE_NAME = "Lukaboost"
TAUX_FC = 2850
ADMIN_PASSWORD = "admin123"

def init_db():
    conn = sqlite3.connect('lukaboost.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, balance REAL DEFAULT 0.0)')
    c.execute('CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, api_service_id INTEGER, category TEXT, name TEXT, rate_usd REAL, min_qty INTEGER, max_qty INTEGER, avg_time TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, service_name TEXT, link TEXT, quantity INTEGER, charge_usd REAL, api_order_id TEXT, status TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('api_url', 'https://josmanboost.com')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('api_key', 'VOTRE_CLE_API_ICI')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('whatsapp', '+243000000000')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('mpesa_num', '0810000000')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('airtel_num', '0990000000')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('orange_num', '0890000000')")

    if c.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty, avg_time) VALUES (43922, 'TikTok - Likes', '43922 TikTok Likes HQ [1K]', 1.02, 10, 1000000, '15 min')")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty, avg_time) VALUES (43923, 'TikTok - Followers', '43923 TikTok Abonnés Actifs [1K]', 1.80, 100, 50000, '1 heure')")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty, avg_time) VALUES (10210, 'Facebook - Followers', '10210 Facebook Followers Réels [1K]', 1.00, 100, 100000, '30 min')")
        c.execute("INSERT INTO services (api_service_id, category, name, rate_usd, min_qty, max_qty, avg_time) VALUES (20510, 'Instagram - Followers', '20510 Instagram Followers HQ [1K]', 0.95, 50, 100000, '20 min')")
    conn.commit()
    conn.close()

init_db()

def get_setting(key):
    conn = sqlite3.connect('lukaboost.db')
    val = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return val[0] if val else ""

HTML_LAYOUT = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ site_name }} - SMM Panel RDC</title>
    <style>
        :root { --bg:#f4f6f9; --card:#fff; --text:#111827; --muted:#6b7280; --input:#eef1f5; --border:#e5e7eb; --green:#38c172; --orange:#f59e0b; }
        body.dark { --bg:#0f1115; --card:#181b22; --text:#f9fafb; --muted:#9ca3af; --input:#232732; --border:#2d3340; }
        * { box-sizing:border-box; font-family:sans-serif; }
        body { margin:0; background:var(--bg); color:var(--text); padding-bottom:80px; }
        .topbar { background:#111827; color:#fff; padding:12px 16px; display:flex; justify-content:space-between; align-items:center; position:sticky; top:0; z-index:100; }
        .brand { background:#fff; color:#111; padding:4px 10px; border-radius:6px; font-weight:900; font-style:italic; font-size:17px; text-decoration:none; }
        .brand span { color:var(--orange); }
        .sidebar { position:fixed; top:0; left:-290px; width:280px; height:100%; background:#14171d; color:#fff; z-index:999; transition:0.3s; padding:16px; }
        .sidebar.open { left:0; }
        .nav-link { display:block; color:#e5e7eb; text-decoration:none; padding:12px; border-radius:10px; margin-bottom:6px; }
        .nav-link.active { background:linear-gradient(90deg, #f59e0b, #38c172); color:#fff; font-weight:bold; }
        .container { max-width:540px; margin:0 auto; padding:16px; }
        .card { background:var(--card); border-radius:18px; padding:20px; margin-bottom:16px; border:1px solid var(--border); }
        .btn-green { background:var(--green); color:#fff; border:none; padding:14px; border-radius:30px; width:100%; font-size:16px; font-weight:700; cursor:pointer; display:block; text-align:center; text-decoration:none; margin-bottom:10px; }
        .btn-dark { background:#111827; color:#fff; border:none; padding:14px; border-radius:30px; width:100%; font-size:16px; font-weight:700; cursor:pointer; display:block; text-align:center; text-decoration:none; }
        .btn-grad { background:linear-gradient(90deg, #f59e0b, #38c172); color:#fff; bor
