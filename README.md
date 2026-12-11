# AI-Powered Multi-Vendor E-Commerce Platform

A full-stack multi-vendor marketplace: customers shop across many sellers'
stores, sellers manage their own shop and inventory, and admins moderate the
whole platform. Recommendations and price trends are powered by a TF-IDF
machine-learning service.

## Architecture

```text
                    ┌─────────────────────────────┐
                    │  React 18 + Vite (frontend) │
                    │  http://localhost:5173      │
                    │  plain fetch, no mock data  │
                    └──────────────┬──────────────┘
                                   │  HTTP / REST
                                   │  VITE_API_URL
                                   ▼
                    ┌─────────────────────────────┐
                    │  FastAPI (backend)          │
                    │  http://localhost:8000      │
                    │  JWT auth · role-based      │
                    │  access (customer/seller/   │
                    │  admin)                     │
                    └──────────────┬──────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              ▼                    ▼                    ▼
   ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
   │ SQLAlchemy ORM   │  │ ML service       │  │ Static / seed    │
   │ SQLite (dev) /   │  │ TF-IDF content-  │  │ data, uploads    │
   │ PostgreSQL       │  │ based recommender│  │                  │
   │ (DATABASE_URL)   │  │ + price trends   │  │                  │
   └──────────────────┘  └──────────────────┘  └──────────────────┘
```

## Features

- **Shopping:** product grid, live search, category / price / sort filters, product detail pages.
- **AI recommendations:** "Recommended for you" (`/api/ml/recommendations/for-you`),
  trending products, per-product "You may also like", and price-trend history.
- **Cart & checkout:** persistent cart (API-backed), quantity edits, demo checkout
  with shipping address and mock payment — no real charge is ever made.
- **Orders:** order history and per-order tracking (`/api/orders/{id}/tracking`).
- **Seller dashboard:** revenue / product / order stats, shop creation, add / edit /
  delete products, inventory list, sales orders.
- **Admin panel:** platform stats, user list, all orders, top products from
  analytics, product moderation (delete).
- **Auth:** JWT login / register with roles `customer`, `seller`, `admin`;
  demo accounts with one-click fill on the login page.
- **Analytics:** overview and top-products endpoints surfaced in the admin panel.

## DukaanAgent — CPCX 2026 demo (agentic-AI store manager)

Built on top of this platform for **CPCX — Connected Pakistan Conference &
Expo 2026 (18–20 Dec, Islamabad)**. A seller photographs a product → gets a
bilingual listing → a Roman Urdu sales agent answers customers, confirms COD
orders, flags risky COD orders and books a courier → dashboard shows orders,
margin and returns prevented. Open the app and click **🤖 DukaanAgent** in the
header (no Flutter app in this repo — the demo is web + API).

**Honest labels (shown in the UI and API responses):**
- Listing generation is a **local heuristic demo** (keyword + category-average
  price) — **no live vision/LLM call** (no API key is configured).
- The courier slip is a **DEMO slip** — no real booking, no courier API call.
- COD risk is a **documented rule-based score**, not a trained model.
- Dashboard margin (20% assumed) and "returns prevented" are **estimates**.

**Run the DukaanAgent demo:**

```bash
# backend (from project root)
python -m venv venv && source venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000   # http://localhost:8000/docs
# frontend (new terminal)
cd frontend && npm install && npm run dev       # http://localhost:5173
```

Log in as seller (`seller@demo.com` / `Seller123!`), open **DukaanAgent**,
click **"12 Pakistani products seed karein"**, then run the 3 steps. Pitch
material: `cpcx/PITCH.md`, `cpcx/DEMO_SCRIPT.md`, `cpcx/CHECKLIST.md`.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/dukaanagent` | — | Feature info + honest labels |
| POST | `/api/dukaanagent/listing/generate` | — | Photo (multipart, ≤5 MB) + hint → bilingual listing draft |
| POST | `/api/dukaanagent/chat` | — | Roman Urdu sales-agent chat over live inventory |
| POST | `/api/dukaanagent/cod-risk` | — | COD risk score (green/amber/red + reasons) |
| POST | `/api/dukaanagent/cod/confirm` | — | Confirm COD order → real order + risk assessment + DEMO courier slip |
| POST | `/api/dukaanagent/seed-pakistani` | Seller/Admin | Seed 12 Pakistani demo products (PKR, idempotent) |
| GET | `/api/dukaanagent/demo-products` | — | List the demo-store products |
| GET | `/api/dukaanagent/dashboard` | Seller/Admin | DukaanAgent orders / revenue / est. margin / returns prevented |

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, Vite 5, plain `fetch` (no react-router — state-based navigation) |
| Backend | FastAPI, SQLAlchemy, Pydantic, JWT (python-jose / passlib) |
| ML | scikit-learn TF-IDF content-based recommendations |
| Database | SQLite (dev default), PostgreSQL via `DATABASE_URL` |
| DevOps | Docker, docker-compose, nginx (frontend), uvicorn |

## Setup

### Prerequisites

- Python 3.11+
- Node.js 20+ and npm

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Seed demo data (see backend/seed.py / backend README if present)
python -m backend.seed          # or: python seed.py — adjust to the backend layout
uvicorn backend.main:app --reload --port 8000
```

The API is then at `http://localhost:8000` (docs at `/docs`).

### Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8000`. To point at a
different backend, set `VITE_API_URL` (e.g. in `frontend/.env`):

```text
VITE_API_URL=http://localhost:8000
```

Production build: `npm run build` (output in `frontend/dist/`).

## Docker / docker-compose

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173` (nginx serves the Vite build on port 80 in the container, mapped to 5173)
- Backend: `http://localhost:8000`

See `docker-compose.yml`. The backend container mounts `./backend` data so the
SQLite file persists; set `DATABASE_URL` to a PostgreSQL URL to use Postgres
instead (see `.env.example`).

## API endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | — | Register `{email, password, full_name, role?}` |
| POST | `/api/auth/login` | — | Login → `{access_token, token_type, user}` |
| GET | `/api/auth/me` | Bearer | Current user |
| GET | `/api/categories` | — | List categories |
| GET | `/api/products?search=&category_id=&shop_id=&min_price=&max_price=&sort=` | — | List / filter products |
| GET | `/api/products/{id}` | — | Product detail |
| POST | `/api/products` | Seller/Admin | Create product |
| PUT | `/api/products/{id}` | Seller/Admin | Update product |
| DELETE | `/api/products/{id}` | Seller/Admin | Delete product |
| GET | `/api/shops` | — | List shops |
| GET | `/api/shops/{id}` | — | Shop detail |
| POST | `/api/shops` | Seller/Admin | Create shop |
| GET | `/api/cart` | Bearer | Current cart |
| POST | `/api/cart` | Bearer | Add `{product_id, quantity}` |
| PUT | `/api/cart/{item_id}` | Bearer | Set `{quantity}` |
| DELETE | `/api/cart/{item_id}` | Bearer | Remove item |
| POST | `/api/orders` | Bearer | Create order `{shipping_address, payment_method}` |
| GET | `/api/orders` | Bearer | My orders |
| GET | `/api/orders/{id}` | Bearer | Order detail |
| GET | `/api/orders/{id}/tracking` | Bearer | Order tracking |
| GET | `/api/seller/dashboard` | Seller | Seller stats |
| GET | `/api/seller/orders` | Seller | Seller's orders |
| GET | `/api/seller/products` | Seller | Seller's products |
| GET | `/api/admin/stats` | Admin | Platform stats |
| GET | `/api/admin/users` | Admin | All users |
| GET | `/api/admin/orders` | Admin | All orders |
| GET | `/api/analytics/overview` | Admin | Analytics overview |
| GET | `/api/analytics/top-products` | Admin | Top-selling products |
| GET | `/api/ml/recommendations?product_id=&limit=5` | — | Similar products |
| GET | `/api/ml/recommendations/for-you` | Bearer | Personalised picks |
| GET | `/api/ml/trending` | — | Trending products |
| GET | `/api/ml/price-trend/{product_id}` | — | Price history / trend |

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@demo.com` | `Admin123!` |
| Seller | `seller@demo.com` | `Seller123!` |
| Customer | `customer@demo.com` | `Customer123!` |

These are seeded by the backend; the login page also offers one-click fill.

## Screenshots

Real screenshots of the running app — demo data only (logged in as seller
`seller@demo.com`, 12 seeded Pakistani demo products, demo COD order).
No real customers, orders or payments.

### Marketplace

![Marketplace homepage — product grid with AI recommendations](screenshots/homepage.png)

### DukaanAgent — CPCX 2026 demo

Step 1 — photo se listing (heuristic demo — no live vision/LLM call):

![DukaanAgent Step 1 — photo-to-listing](screenshots/dukaanagent-listing.png)

Step 2 — Roman Urdu sales-agent chat:

![DukaanAgent Step 2 — Roman Urdu sales-agent chat](screenshots/dukaanagent-chat.png)

Step 2 — COD order confirm with risk score + DEMO courier slip:

![DukaanAgent Step 2 — COD confirm, GREEN risk, DEMO courier slip](screenshots/dukaanagent-cod.png)

Step 3 — seller dashboard (orders / revenue / est. margin):

![DukaanAgent Step 3 — seller dashboard](screenshots/dashboard.png)

Seller dashboard (platform):

![Seller dashboard](screenshots/seller-dashboard.png)

Full DukaanAgent page (all three steps):

![DukaanAgent full page](screenshots/dukaanagent-full.png)

## Project structure

```text
ai-multivendor-ecommerce/
├── README.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── requirements.txt            # root copy of backend requirements (reference)
├── package.json                # root scripts (frontend workspace)
├── backend/                    # FastAPI app (built by the backend agent)
│   ├── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── ...
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── index.html
    ├── package.json
    ├── vite.config.js          # port 5173, /api proxy → localhost:8000
    └── src/
        ├── main.jsx
        ├── App.jsx             # state-based navigation, no react-router
        ├── api.js              # fetch wrapper + all API functions
        ├── index.css
        ├── components/
        │   ├── Header.jsx
        │   └── ProductCard.jsx
        └── pages/
            ├── Home.jsx
            ├── ProductDetail.jsx
            ├── Cart.jsx
            ├── Checkout.jsx
            ├── Orders.jsx
            ├── SellerDashboard.jsx
            ├── AdminPanel.jsx
            ├── Login.jsx
            └── Register.jsx
```
