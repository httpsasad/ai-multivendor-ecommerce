# DukaanAgent — CPCX 2026 pitch (5 slides)

Event: **CPCX — 10th Connected Pakistan Conference & Expo, 18–20 Dec 2026,
Pak-China Friendship Centre, Islamabad. Startup Competition: Sat 19 Dec,
Upper Auditorium.** (Conference + expo + awards — NOT a hackathon.)

## Slide 1 — Problem (masla)
- Pakistan ke lakhon chhote sellers (Facebook / WhatsApp / Instagram par)
  roz ghanton aik hi sawal ka jawab dete hain: "price kya hai?", "COD hai?",
  "delivery kab hogi?"
- Listing banana slow hai: photo lo, description likho, price socho.
- COD orders ka sab se bara nuksan: **returns**. Naya number, ghalat address,
  zyada value — parcel wapas, courier charges + time dono zaya.
- Seller ke paas koi aik jagah nahi jahan listing, chat, COD risk aur courier
  aik saath ho.

## Slide 2 — Demo (live, 90 seconds)
- **0–30s:** Seller kurti ki photo leta hai → DukaanAgent listing banata hai
  (Roman Urdu + English, price category-average se).
- **30–65s:** Customer WhatsApp-style chat mein Roman Urdu mein poochta hai
  "Medium size hai? COD available hai?" → agent real stock/price se jawab
  deta hai aur COD order confirm karta hai.
- **65–90s:** COD-risk score (green/amber/red + wajah) aur courier slip
  screen par; dashboard par orders, revenue aur returns-prevented dikhte hain.
- Demo script: `DEMO_SCRIPT.md`. Sirf aik number bolna hai: **[X] pilot
  sellers / [X] orders** — real numbers, invent nahi karne.

## Slide 3 — Business model (paisa kaise banega)
- **Per-order fee:** har confirmed COD order par chhoti fee (e.g. Rs [X]).
- **Monthly plan:** sellers ke liye Rs [X]/month (unlimited listings + agent).
- **Courier margin:** courier booking par partner margin (baad mein, API ke baad).
- Customer = wohi seller jo CPCX ke hall mein baitha hai. Market: Pakistan ke
  e-commerce sellers + Enablers/HHC-type agencies jo sellers ko train karte hain.

## Slide 4 — Traction (sach — placeholders, invent nahi karne)
- Pilot sellers: **[X — real naam + count bharna hai]**
- Demo orders processed: **[X]**
- Time saved per order: **[X — pilot sellers se pooch kar likhna]**
- Aaj ki haalat: working demo, live backend + React dashboard, 33/33 tests pass.
- Jo abhi DEMO hai (slide par saaf likhna): listing heuristic hai (live LLM
  nahi), courier slip demo hai (real booking nahi), COD risk rule-based hai.

## Slide 5 — Ask (kya chahiye)
- **Pilot sellers:** CPCX se [X] sellers jo agle haftay real orders par chalाएँ.
- **Mentorship / intro:** e-commerce enablers aur courier partners se intro.
- **Investment (optional):** Rs [X] — [X] months runway, [X] par kharch hoga.
- **Contact:** [Hafizzz ka naam / email / phone / GitHub link bharna hai]
  Repo: https://github.com/httpsasad/ai-multivendor-ecommerce
