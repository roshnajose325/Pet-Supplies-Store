# Paws & Clover — Full-Stack Pet Store (Python + SQL)

A complete boutique pet store & grooming spa web app featuring:
- **Storefront (`index.html`)** — Catalog, search, filters, sorting, product reviews, wishlist, cart, promo code **`PAWS10`**, checkout & receipt
- **Dedicated Member & Admin Dashboard (`dashboard.html`)** — Sidebar workspace with Overview KPIs, Order History, Pet Profiles CRUD, Grooming & Vet Appointments, Wishlist, Profile Settings, and **Admin Store Console**
- **Backend (`api/index.py`)** — Python **Flask 3.1** REST API + **SQL** (automatic **SQLite** locally, optional **PostgreSQL** via `DATABASE_URL`)

## Demo Accounts (Seeded Automatically)
| Role | Email | Password |
|---|---|---|
| **Customer** | `roshna@example.com` | `Paws123!` |
| **Admin** | `admin@pawsandclover.shop` | `Admin123!` |

## Run Locally
```powershell
cd d:\sem8\dw_5\pet-store
C:\Users\joser\AppData\Local\Programs\Python\Python313\python.exe -m api.index
```
- Storefront: **http://127.0.0.1:5000**
- Dashboard: **http://127.0.0.1:5000/dashboard.html**

---

## Easiest Free Hosting: **Render** (Easier Than Vercel for Python + SQL!)
Render natively runs Python Flask + `gunicorn` with **zero `vercel.json` quirks** — `render.yaml` and `Procfile` are already included!

1. Push/upload `d:\sem8\dw_5\pet-store` to a **GitHub** repo (e.g. `paws-and-clover`).
2. Sign up free at **[https://render.com](https://render.com)** using **GitHub**.
3. Click **New + → Web Service** → select your `paws-and-clover` repo.
4. Render auto-detects Python and fills:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn api.index:app --bind 0.0.0.0:$PORT`
5. Select **Free** plan → click **Create Web Service**.
6. Wait ~2 minutes and you get a live **`https://paws-and-clover.onrender.com`** link (with `/dashboard.html` working right out of the box!).

*(Optional for permanent cloud SQL across restarts: in Render click **New + → PostgreSQL (Free)** and paste its Internal Database URL into your Web Service's **Environment → `DATABASE_URL`**.)*

### Alternative: **Vercel**
`vercel.json` is also still configured if you ever want to deploy on Vercel with Neon/Supabase Postgres.
