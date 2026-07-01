# OSINT Recon Bot + Dashboard

Bot Telegram untuk recon berbasis input **email / nomor telepon / nama / username**,
dengan dashboard web untuk melihat histori hasil per klien. Dibangun untuk deploy
di [Render.com](https://render.com).

## Arsitektur

```
Telegram User
     │  /email, /phone, /name, /username
     ▼
 Bot (aiogram)  ──POST /jobs──▶  Backend (FastAPI)
                                       │
                                       ├─ email_recon   (breach check via XposedOrNot)
                                       ├─ username_recon (cek profil publik lintas platform)
                                       ├─ phone_recon   (parsing nomor + dork link)
                                       └─ name_recon    (dork link + SerpApi opsional)
                                       │
                                       ▼
                                 PostgreSQL (Render)
                                       │
                                       ▼
                          Dashboard (/dashboard, server-rendered)
```

## Struktur folder

```
osint-bot/
├── backend/
│   ├── main.py                 # FastAPI app: /jobs, /dashboard
│   ├── requirements.txt
│   ├── models/db.py             # SQLAlchemy models (Client, Report)
│   ├── modules/
│   │   ├── aggregator.py
│   │   ├── email_recon.py
│   │   ├── username_recon.py
│   │   ├── phone_recon.py
│   │   └── name_recon.py
│   └── dashboard/
│       ├── templates/          # dashboard.html, report_detail.html
│       └── static/style.css
├── bot/
│   ├── main.py                 # aiogram bot
│   └── requirements.txt
├── render.yaml                 # blueprint deploy Render (2 service + db)
└── .env.example
```

## Setup Lokal

**1. Backend**
```bash
cd osint-bot
python -m venv venv && source venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```
Dashboard bisa diakses di `http://localhost:8000/dashboard`

**2. Bot** (di terminal terpisah)
```bash
export BOT_TOKEN="token_dari_botfather"
export BACKEND_URL="http://localhost:8000"
pip install -r bot/requirements.txt
python bot/main.py
```

## Deploy ke Render

1. Push project ini ke GitHub repo.
2. Di Render dashboard: **New > Blueprint**, connect ke repo ini — Render otomatis
   baca `render.yaml` dan buat 3 resource sekaligus: `osint-backend` (web),
   `osint-bot` (worker), `osint-db` (PostgreSQL).
3. Isi environment variable yang `sync: false` secara manual di Render:
   - `BOT_TOKEN` → token dari [@BotFather](https://t.me/BotFather)
   - `SERPAPI_KEY` → (opsional, buat recon nama lebih akurat, https://serpapi.com)
4. Deploy. Dashboard akan bisa diakses di `https://osint-backend-xxxx.onrender.com/dashboard`

> ⚠️ Free plan Render bakal sleep kalau idle — request pertama setelah sleep bisa
> lambat ~30 detik. Untuk demo/percobaan ini biasanya masih oke.

## Command Bot

| Command | Contoh | Fungsi |
|---|---|---|
| `/email` | `/email john@gmail.com` | Cek breach data + kandidat username terkait |
| `/username` | `/username johndoe123` | Cek keberadaan username di 10 platform |
| `/phone` | `/phone 081234567890` | Validasi nomor + carrier + link pencarian |
| `/name` | `/name John Doe` | Generate link dork (sekolah/pekerjaan/sosmed) |

## Roadmap Selanjutnya

- [ ] Ganti `BackgroundTasks` FastAPI dengan job queue asli (Celery/RQ + Redis) biar lebih stabil untuk volume tinggi
- [ ] Tambah modul: reverse image search (PimEyes/Lenso), geolocation image (TracePoint)
- [ ] Autentikasi dashboard (saat ini masih public, tambahkan login sebelum dipakai produksi)
- [ ] Rate limiting per user Telegram biar gak abuse ke API pihak ketiga
- [ ] Export report ke PDF per klien
- [ ] Cache hasil biar query yang sama gak fetch ulang tiap saat

## Catatan Kepatuhan

Tools ini menarik data dari sumber publik/API resmi. Untuk dipakai sebagai layanan
komersial di Indonesia, pastikan tetap comply dengan **UU PDP** — khususnya soal
consent, tujuan pemrosesan data, dan retensi data pribadi pihak ketiga.
