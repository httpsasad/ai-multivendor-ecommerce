"""DukaanAgent — pure logic for the CPCX 2026 demo.

Everything in this module is deterministic and testable without a database.
It is deliberately honest about what it is:

* Listing generation is a LOCAL HEURISTIC (keyword matching against the
  seller's hint / photo filename + the category-average price from the real
  catalogue). There is NO live vision model or LLM call here — no
  GEMINI/OPENAI key exists in this environment. The API response always
  carries ``generation_mode: "heuristic-demo"`` so a demo can never be
  mistaken for a live AI call. A real provider can be plugged in later
  behind ``DUKAAN_LLM_PROVIDER``; until then the heuristic is the product.
* COD risk scoring is a documented RULE-BASED score, not a trained model.
* The courier slip is a DEMO slip — no real booking is ever made.
"""

import re

# ---------------------------------------------------------------------------
# Keyword -> category mapping (Roman Urdu + English, as sellers type them)
# ---------------------------------------------------------------------------

# (category name in this catalogue, keywords, Roman Urdu label)
CATEGORY_KEYWORDS = [
    ("Fashion", ["kurti", "lawn", "shalwar", "kameez", "suit", "dupatta", "dress",
                 "shirt", "t-shirt", "jeans", "jacket", "sweater", "abaya", "hijab",
                 "lehenga", "frock", "shalwar kameez", "unstiched", "unstitched",
                 "2pc", "3pc", "two piece", "three piece"],
     "Fashion"),
    ("Beauty", ["serum", "cream", "face", "skincare", "skin", "makeup", "lipstick",
                "foundation", "moisturizer", "lotion", "shampoo", "oil", "perfume"],
     "Beauty"),
    ("Electronics", ["headphone", "earbuds", "speaker", "watch", "smart watch",
                     "charger", "cable", "keyboard", "mouse", "webcam", "hub",
                     "mobile", "phone", "laptop", "tablet", "camera"],
     "Electronics"),
    ("Sports", ["shoes", "sneaker", "joggers", "running", "yoga", "mat",
                "dumbbell", "gym", "cricket", "bat", "ball", "fitness"],
     "Sports"),
    ("Home & Kitchen", ["cookware", "lamp", "bed sheet", "bottle", "cutting board",
                        "kitchen", "home", "curtain", "cushion", "blanket", "towel"],
     "Home & Kitchen"),
]

# Price suggestion (PKR) per category when the catalogue has no comparable
# product yet. Used ONLY as a fallback; the real basis is the category
# average price from the live catalogue.
FALLBACK_PRICE_PKR = {
    "Fashion": 2499.0,
    "Beauty": 1499.0,
    "Electronics": 4999.0,
    "Sports": 3499.0,
    "Home & Kitchen": 1999.0,
}

# ---------------------------------------------------------------------------
# Listing generation (heuristic demo)
# ---------------------------------------------------------------------------


def guess_category(text: str) -> tuple[str | None, list[str]]:
    """Return (category name, matched keywords) for free text, or (None, [])."""
    hay = (text or "").lower()
    best: tuple[str | None, list[str]] = (None, [])
    for category, keywords, _label in CATEGORY_KEYWORDS:
        matched = [kw for kw in keywords if kw in hay]
        if len(matched) > len(best[1]):
            best = (category, matched)
    return best


def build_listing(hint: str, filename: str | None, category_name: str | None,
                  category_avg_price: float | None) -> dict:
    """Build a bilingual listing draft from a hint + optional photo filename.

    ``hint`` is what the seller typed (e.g. "ladies lawn kurti medium").
    ``category_avg_price`` is the live catalogue average for the category
    (PKR for demo-store products). Never invents a "vision" result.
    """
    text = f"{hint or ''} {filename or ''}".strip()
    guessed, matched = guess_category(text)
    category = category_name or guessed or "Fashion"

    if category_avg_price:
        suggested = round(float(category_avg_price), 2)
        price_basis = (f"Is category ki average price catalogue mein "
                       f"Rs {suggested:,.0f} hai — usi ke aas-paas rakhi hai.")
    else:
        suggested = FALLBACK_PRICE_PKR.get(category, 2499.0)
        price_basis = ("Is category ka catalogue mein koi comparable product "
                       "nahi mila, is liye standard demo price use ki hai.")

    title_hint = (hint or "").strip() or (filename or "Product")
    title_en = title_hint.title() if title_hint else "New Product"
    title_ur = f"{title_en} — Best Quality, Cash on Delivery Available"

    description_en = (
        f"{title_en}. Premium quality product from our store. "
        f"Category: {category}. Limited stock — order now on cash on delivery. "
        f"Delivery all over Pakistan."
    )
    description_ur = (
        f"{title_en} — behtareen quality, munasib price. "
        f"Category: {category}. Cash on Delivery (COD) available hai, "
        f"pooray Pakistan mein delivery. Stock limited hai, abhi order karein!"
    )

    return {
        "generation_mode": "heuristic-demo",
        "ai_provider": None,
        "ai_note": ("DEMO: listing aik local heuristic (keyword + category-average "
                    "price) se bani hai — live vision/LLM call nahi. Koi API key "
                    "configure nahi hai."),
        "title_en": title_en,
        "title_roman_urdu": title_ur,
        "description_en": description_en,
        "description_roman_urdu": description_ur,
        "suggested_price": suggested,
        "currency": "PKR",
        "price_basis": price_basis,
        "category_guess": category,
        "category_confidence": "heuristic",
        "matched_keywords": matched,
        "detected": {
            "filename": filename,
            "hint": hint or "",
        },
    }


# ---------------------------------------------------------------------------
# Roman Urdu sales-agent chat (rule-based, answers from real inventory)
# ---------------------------------------------------------------------------

_GREETINGS = ["salam", "assalam", "hello", "hi", "aoa", "salaam"]
_PRICE_WORDS = ["price", "keemat", "qemat", "kitne", "kitna", "rate", "paisa", "cost"]
_SIZE_WORDS = ["size", "sizes", "medium", "large", "small", "xl", "l", "m", "s"]
_COD_WORDS = ["cod", "cash on delivery", "cash", "delivery payment"]
_DELIVERY_WORDS = ["delivery", "kab", "pohanch", "pahonch", "time", "kitne din", "shipping"]
_STOCK_WORDS = ["stock", "available", "hai?", "mil", "available hai"]
_ORDER_WORDS = ["order", "mangwana", "chahiye", "buy", "kharid", "confirm", "book"]
_CITY_WORDS = ["lahore", "karachi", "islamabad", "rawalpindi", "faisalabad",
               "multan", "peshawar", "quetta", "gujranwala", "sialkot", "hyderabad"]

KNOWN_CITIES = ["Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad",
                "Multan", "Peshawar", "Quetta", "Gujranwala", "Sialkot", "Hyderabad"]


def _contains(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def _has_word(text: str, words: list[str]) -> bool:
    """Whole-word match (so a lone 's'/'m'/'l' size or 'hi' can't match
    inside another word like 'smart' or 'hai')."""
    return re.search(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", text) is not None


def find_product_in_text(text: str, products: list) -> object | None:
    """Best product match by token overlap with name/description/category."""
    hay = text.lower()
    tokens = set(re.findall(r"[a-z]+", hay))
    best, best_score = None, 0
    for p in products:
        name_tokens = set(re.findall(r"[a-z]+", (p.name or "").lower()))
        desc_tokens = set(re.findall(r"[a-z]+", (p.description or "").lower()))
        score = len(tokens & name_tokens) * 3 + len(tokens & desc_tokens)
        # Category keywords also count (e.g. "kurti" matches a kurti product).
        cat_name = (p.category.name.lower() if getattr(p, "category", None) else "")
        if any(kw in hay for kw in re.findall(r"[a-z]+", cat_name)):
            score += 1
        if score > best_score:
            best, best_score = p, score
    return best if best_score > 0 else None


def extract_city(text: str) -> str | None:
    hay = text.lower()
    for city in KNOWN_CITIES:
        if city.lower() in hay:
            return city
    return None


def extract_phone(text: str) -> str | None:
    m = re.search(r"(03\d{9}|\+92\d{10})", text.replace(" ", "").replace("-", ""))
    return m.group(1) if m else None


def agent_reply(message: str, products: list, context_product=None) -> dict:
    """Rule-based Roman Urdu reply. Returns reply + intent + product + draft.

    ``products`` is the live catalogue (SQLAlchemy Product rows). The agent
    never invents a price or stock figure — it only quotes the product row.
    """
    text = (message or "").strip().lower()
    product = find_product_in_text(text, products) or context_product

    if not text:
        return {"intent": "empty",
                "reply": "Assalam-o-Alaikum! Main DukaanAgent hoon. Aap kis product ke baare mein poochna chahte hain?",
                "product_id": None, "needs": ["product"]}

    if _has_word(text, _GREETINGS) and len(text) < 25:
        return {"intent": "greeting",
                "reply": ("Walaikum Assalam! Main DukaanAgent hoon — aapki dukaan ka AI "
                          "sales agent. Product ka naam likhein, main price, size aur "
                          "delivery bata dunga. COD bhi available hai!"),
                "product_id": None, "needs": ["product"]}

    if _contains(text, _ORDER_WORDS) and product is not None:
        return {"intent": "order",
                "reply": (f"Zaroor! {product.name} — Rs {product.price:,.0f} — aapka COD order "
                          f"confirm kar deta hoon. Bas apna naam, mobile number, sheher "
                          f"aur poora address bhej dein."),
                "product_id": product.id, "needs": ["name", "phone", "city", "address"]}

    if product is None:
        return {"intent": "unknown_product",
                "reply": ("Maaf kijiye, ye product meri dukaan mein nahi mila. Koi aur "
                          "product ka naam likhein — jaise kurti, serum ya sneakers — "
                          "ya 'products' likh kar list dekh lein."),
                "product_id": None, "needs": ["product"]}

    in_stock = (product.stock or 0) > 0
    stock_line = (f"Stock mein {product.stock} available hain."
                  if in_stock else "Is waqt stock khatam hai — jald aa raha hai.")
    if _contains(text, _PRICE_WORDS):
        return {"intent": "price",
                "reply": (f"{product.name} ki price Rs {product.price:,.0f} hai. {stock_line} "
                          f"COD par order karna ho to 'order karein' likhein."),
                "product_id": product.id, "needs": []}
    if _has_word(text, _SIZE_WORDS):
        return {"intent": "size",
                "reply": (f"{product.name} — Rs {product.price:,.0f}. Size ke liye seller se "
                          f"confirm kar ke batata hoon; aam tor par S / M / L / XL milte hain. "
                          f"{stock_line}"),
                "product_id": product.id, "needs": []}
    if _contains(text, _COD_WORDS):
        return {"intent": "cod",
                "reply": (f"Ji han! {product.name} par Cash on Delivery (COD) available hai. "
                          f"Price Rs {product.price:,.0f} hai, delivery charges sheher ke "
                          f"hisab se honge. Order ke liye apna sheher aur address bhej dein."),
                "product_id": product.id, "needs": ["city", "address"]}
    if _contains(text, _DELIVERY_WORDS):
        return {"intent": "delivery",
                "reply": (f"{product.name} ki delivery Lahore / Karachi / Islamabad mein "
                          f"2-3 din, baqi shehron mein 3-5 din mein hoti hai. Price "
                          f"Rs {product.price:,.0f} hai."),
                "product_id": product.id, "needs": ["city"]}
    if _contains(text, _STOCK_WORDS):
        return {"intent": "stock",
                "reply": (f"{product.name} — Rs {product.price:,.0f}. {stock_line}"),
                "product_id": product.id, "needs": []}

    # Default: product summary.
    return {"intent": "product_info",
            "reply": (f"{product.name} — Rs {product.price:,.0f}. {stock_line} "
                      f"COD available hai. Price, size ya delivery ke baare mein "
                      f"kuch bhi poochein!"),
            "product_id": product.id, "needs": []}


# ---------------------------------------------------------------------------
# COD risk scoring (documented rule-based score, 0-100)
# ---------------------------------------------------------------------------

# City tiers: big-city COD return rates are lower in practice; this is a
# transparent heuristic for the demo, not a trained model.
LOW_RISK_CITIES = {"lahore", "karachi", "islamabad", "rawalpindi"}
MEDIUM_RISK_CITIES = {"faisalabad", "multan", "gujranwala", "sialkot",
                      "hyderabad", "peshawar", "quetta"}


def score_cod_risk(phone: str, city: str, address: str, order_value: float,
                   quantity: int = 1, is_new_number: bool = True,
                   prior_orders: int = 0) -> dict:
    """Score a COD order. Returns score (0-100), level, reasons, recommendation.

    Weights (documented, demo only):
    +30 new phone number (never ordered before)      -15 prior successful orders (>=2)
    +20 order value >= Rs 5,000                      +10 order value >= Rs 3,000
    +15 city outside the known-city list             +5  smaller city (medium tier)
    +10 address shorter than 15 characters           +10 quantity >= 3
    """
    score = 0
    reasons: list[str] = []

    if is_new_number and prior_orders == 0:
        score += 30
        reasons.append("Naya number hai — pehle kabhi order nahi kiya (+30).")
    elif prior_orders >= 2:
        score -= 15
        reasons.append(f"Pehle {prior_orders} successful orders hain (-15).")

    if order_value >= 5000:
        score += 20
        reasons.append(f"Order value zyada hai (Rs {order_value:,.0f}) (+20).")
    elif order_value >= 3000:
        score += 10
        reasons.append(f"Order value Rs {order_value:,.0f} hai (+10).")

    city_key = (city or "").strip().lower()
    if city_key in LOW_RISK_CITIES:
        reasons.append(f"{city} bara sheher hai — COD risk kam hota hai (+0).")
    elif city_key in MEDIUM_RISK_CITIES:
        score += 5
        reasons.append(f"{city} medium-tier sheher hai (+5).")
    elif city_key:
        score += 15
        reasons.append(f"{city} hamari known list mein nahi — risk zyada (+15).")
    else:
        score += 15
        reasons.append("Sheher nahi bataya gaya (+15).")

    if len((address or "").strip()) < 15:
        score += 10
        reasons.append("Address mukammal nahi lag raha (+10).")

    if quantity >= 3:
        score += 10
        reasons.append(f"Quantity zyada hai ({quantity}) (+10).")

    score = max(0, min(100, score))
    if score < 35:
        level, action = "green", "Ship karein — risk kam hai."
    elif score < 65:
        level, action = "amber", "Pehle customer ko call kar ke confirm karein, phir ship karein."
    else:
        level, action = "red", "ROK DEIN — pehle advance ya call-confirmation lein; warna return ka chance zyada hai."

    return {
        "score": score,
        "level": level,  # green | amber | red
        "reasons": reasons,
        "recommendation": action,
        "model": "rule-based-demo",
        "model_note": ("DEMO: ye aik documented rule-based score hai, trained ML "
                       "model nahi. Weights code mein likhe hain."),
    }


# ---------------------------------------------------------------------------
# Courier slip (DEMO — no real booking)
# ---------------------------------------------------------------------------

def make_demo_courier_slip(order_number: str, city: str) -> dict:
    import secrets
    tracking = f"TRX-DEMO-{secrets.token_hex(4).upper()}"
    city_key = (city or "").strip().lower()
    days = "2-3 din" if city_key in LOW_RISK_CITIES else "3-5 din"
    return {
        "courier": "Trax",
        "tracking_number": tracking,
        "status": "DEMO — koi real booking nahi hui",
        "demo_note": ("DEMO SLIP: ye aik demo tracking number hai. Koi courier API "
                      "call nahi hui aur koi parcel book nahi hua — real booking "
                      "ke liye Trax/TCS API key chahiye hogi."),
        "expected_delivery": days,
        "order_number": order_number,
        "destination_city": city,
    }
