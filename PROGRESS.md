# DukaanAgent — CPCX 2026 build progress

Working copy of `httpsasad/ai-multivendor-ecommerce` (remote head `90095de`,
28 Nov 2026 — verified via GitHub; local snapshot in `~/workspace/projects/`
was current, copied here, NOT pushed yet).

## What already existed (baseline, 28 Nov 2026)
- FastAPI + SQLAlchemy (SQLite dev / Postgres via DATABASE_URL), JWT auth,
  roles customer/seller/admin; React 18 + Vite frontend, no router.
- 24 seeded products (USD-style prices), 3 shops, 5 categories, TF-IDF
  recommender + price trends, cart/checkout (mock payment), orders + tracking,
  seller dashboard, admin panel. 17 backend tests.
- NO Flutter app in this repo (mobile was in the brief, not in the code).
- NO WhatsApp integration, NO COD flow (checkout marks orders "paid"),
  NO risk scoring, NO courier integration, NO listing generation.

## What is missing for DukaanAgent (to build)
- [x] Photo -> listing generation (heuristic demo — NO LLM/vision key in env)
- [x] Roman Urdu sales-agent chat over real inventory + COD confirm
- [x] COD risk score (green/amber/red + reasons)
- [x] Courier booking — DEMO slip only (no free/no-key Pakistani courier API)
- [x] DukaanAgent dashboard (orders / revenue / est. margin / returns prevented)
- [x] 12 Pakistani demo products (PKR) via seed endpoint
- [x] Frontend DukaanAgent page wired into App + Header
- [x] Tests for all new endpoints
- [x] Full test suite run (baseline + new) — **33/33 pass** (14.79s)
- [x] Local run verified end-to-end (backend + frontend build)
  - Live smoke test 2026-12-10: /health ok; listing (heuristic-demo) ok;
    chat price from real inventory ok; seed 12 products ok; COD confirm
    DA-… green 30 + TRX-DEMO slip ok; dashboard 1 order / Rs 2,499 / est.
    margin Rs 499.80 ok; frontend `npm run build` ok (44 modules).
- [x] CPCX pitch material (PITCH.md, DEMO_SCRIPT.md, CHECKLIST.md)
- [ ] Push to GitHub main (user approved 2026-12-10) — see push notes below

## Honest labels (never remove these)
- Listing generation is a LOCAL HEURISTIC (keyword + category-average price),
  NOT a live vision/LLM call. No GEMINI/OPENAI key exists in this environment.
- Courier slip is a DEMO slip — no real booking is made.
- "Returns prevented" is an ESTIMATE = red-risk COD orders held for review.
- Margin is an ESTIMATE at an assumed 20% gross margin.
- Demo-store products are priced in PKR; legacy catalogue prices are
  USD-style numbers. DukaanAgent dashboard totals are demo figures.
- Traction/pilot numbers are [X] placeholders — DO NOT invent.

## Push notes
- Target: existing repo `httpsasad/ai-multivendor-ecommerce`, branch `main`
  (default branch confirmed via GitHub). Do NOT create a new repo.
- Push via the GitHub connector snapshot-push procedure
  (`/opt/hatch/connectors/github/references/snapshot-push.md`).
- If push fails (e.g. 403), record the exact error + fix needed, keep this
  local copy as the source of truth.
