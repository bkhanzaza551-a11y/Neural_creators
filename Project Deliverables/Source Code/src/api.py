"""
ApBot - REST API server (Flask).

Endpoints
---------
GET  /                  -> serves the website (static files)
GET  /health            -> service health & engine info
GET  /welcome           -> initial greeting payload for the UI
GET  /suggestions       -> quick-reply chips shown to the user
POST /predict           -> classify a message and return a response

POST /predict body:  {"message": "track my order", "session_id": "abc123"}
Response fields:
  response     : text reply (with **bold** markers)
  intent       : predicted intent tag
  confidence   : probability (0..1)
  suggestions  : quick-reply chips
  products     : optional product cards (for product intents)
  context      : current dialog context after this turn
  fallback     : True when the fallback intent was used

Run:
    python src/api.py
"""

import os
import pickle
import random
import re
import secrets
import sys
import threading
import time as _time
from functools import wraps
import hmac
import json

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import numpy as np

try:
    from flask import Flask, jsonify, request, send_from_directory
    from flask_cors import CORS
except ImportError:                    
    print("Please install Flask and flask-cors:  pip install flask flask-cors")
    sys.exit(1)

sys.path.insert(0, os.path.dirname(__file__))

from chatbot_engine import (              
    MODEL_DIR,
    analyze_sentiment,
    bag_of_words,
    extract_entities,
    extract_order_id,
    load_intents,
    load_products,
    product_lookup,
    resolve_contextual_reference,
    tokenize_sentence,
)

ROOT_DIR = os.path.dirname(MODEL_DIR)
WEBSITE_DIR = os.path.join(ROOT_DIR, "website")
INTENTS = load_intents()
PRODUCTS = load_products()
CONFIDENCE_THRESHOLD = 0.35

                                                                             
                                                                    
                                                                             
ORDERS_PATH = os.path.join(ROOT_DIR, "data", "orders.json")
ADMIN_PASSWORD = os.environ.get("APBOT_ADMIN_PASSWORD", "apbot2026")
_admin_tokens = {}                                          
ACTIVITY_MAX = 250
ACTIVITY_PATH = os.path.join(ROOT_DIR, "data", "activity_log.json")

def _load_activity():
    try:
        if os.path.exists(ACTIVITY_PATH):
            with open(ACTIVITY_PATH, "r", encoding="utf-8") as f:
                return json.load(f).get("activities", [])
    except Exception:
        pass
                                                
    return [
        {
            "ts": _time.time() - 3600,
            "stamp": _time.strftime("%Y-%m-%d %H:%M:%S", _time.localtime(_time.time() - 3600)),
            "session_id": "web-demo1",
            "role": "user",
            "message": "Recommend a laptop under $1200 for programming",
            "intent": "product_search",
            "confidence": 0.9982,
            "fallback": False,
            "response": "Here are our top laptop recommendations for coding: MacBook Air M3 and Dell XPS 13."
        },
        {
            "ts": _time.time() - 1800,
            "stamp": _time.strftime("%Y-%m-%d %H:%M:%S", _time.localtime(_time.time() - 1800)),
            "session_id": "web-demo2",
            "role": "user",
            "message": "Track my order APB-849120",
            "intent": "track_order",
            "confidence": 0.9945,
            "fallback": False,
            "response": "📦 Order APB-849120 for Ali Khan is currently Shipped. ETA: 2 business days."
        },
        {
            "ts": _time.time() - 900,
            "stamp": _time.strftime("%Y-%m-%d %H:%M:%S", _time.localtime(_time.time() - 900)),
            "session_id": "web-demo3",
            "role": "user",
            "message": "What is your return policy?",
            "intent": "returns_policy",
            "confidence": 0.9991,
            "fallback": False,
            "response": "We offer a 30-day hassle-free return policy on all electronic items in original packaging."
        }
    ]

def _save_activity():
    try:
        tmp = ACTIVITY_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"activities": activity_log}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ACTIVITY_PATH)
    except Exception:
        pass

activity_log = _load_activity()


def _load_orders():
    try:
        with open(ORDERS_PATH, "r", encoding="utf-8") as f:
            return json.load(f).get("orders", [])
    except Exception:
        return []


def _save_orders(orders):
    tmp = ORDERS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"orders": orders}, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ORDERS_PATH)


ORDERS = _load_orders()


def reload_products():
    """Re-read the catalogue file and refresh the in-memory copy."""
    global PRODUCTS
    PRODUCTS = load_products()
    return PRODUCTS


def save_products(products):
    """Persist the product catalogue (atomic write) and refresh memory."""
    global PRODUCTS
    tmp = os.path.join(ROOT_DIR, "data", "products.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"products": products}, f, ensure_ascii=False, indent=2)
    os.replace(tmp, os.path.join(ROOT_DIR, "data", "products.json"))
    PRODUCTS = products


def log_activity(message, tag, confidence, fallback, session_id, role="user", response=""):
    """Record one chat turn for the admin activity feed (bounded list & persistent)."""
    if not session_id.startswith("admin-"):
        activity_log.append({
            "ts": _time.time(),
            "stamp": _time.strftime("%Y-%m-%d %H:%M:%S"),
            "session_id": session_id,
            "role": role,
            "message": message,
            "intent": tag or "general_query",
            "confidence": round(float(confidence), 4),
            "fallback": bool(fallback),
            "response": response or "",
        })
        if len(activity_log) > ACTIVITY_MAX:
            del activity_log[: len(activity_log) - ACTIVITY_MAX]
        _save_activity()


                                         
LEARNED_PATTERNS_PATH = os.path.join(ROOT_DIR, "data", "learned_patterns.json")

def _log_fallback_pattern(raw_message, normalized_message, entities):
    """Log unrecognized messages to learned_patterns.json for future review."""
    try:
        patterns = []
        if os.path.exists(LEARNED_PATTERNS_PATH):
            with open(LEARNED_PATTERNS_PATH, "r", encoding="utf-8") as f:
                patterns = json.load(f).get("patterns", [])

        entry = {
            "ts": _time.time(),
            "stamp": _time.strftime("%Y-%m-%d %H:%M:%S"),
            "raw_message": raw_message,
            "normalized_message": normalized_message,
            "entities": entities,
            "reviewed": False,
        }

        if len(patterns) > 0:
            recent_texts = [p.get("raw_message", "").lower() for p in patterns[-50:]]
            if raw_message.lower() not in recent_texts:
                patterns.append(entry)
        else:
            patterns.append(entry)

        if len(patterns) > 500:
            patterns = patterns[-500:]

        tmp = LEARNED_PATTERNS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"patterns": patterns}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, LEARNED_PATTERNS_PATH)
    except Exception:
        pass


def _issue_token():
    token = secrets.token_urlsafe(28)
    _admin_tokens[token] = _time.time() + 8 * 3600
    return token


def _current_token():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return auth.strip()


def admin_required(fn):
    """Decorator: reject requests without a valid admin token."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _current_token()
        expiry = _admin_tokens.get(token)
        if expiry is None or _time.time() > expiry:
            return jsonify({"error": "Unauthorized - please sign in to the admin panel."}), 401
        return fn(*args, **kwargs)
    return wrapper

                                                                             
                                                                    
                                                                             
def _init_or_train_model():
    """Ensure model is trained and load it into memory."""
    from train_model import train as _train_pipeline
    meta_path = os.path.join(MODEL_DIR, "meta.json")
    npz_path = os.path.join(MODEL_DIR, "chatbot_model.npz")
    h5_path = os.path.join(MODEL_DIR, "chatbot_model.h5")

    needs_train = not (os.path.exists(meta_path) and (os.path.exists(npz_path) or os.path.exists(h5_path)))
    if needs_train:
        print("[Auto-Train] Training model for first use...")
        _train_pipeline(engine="auto", epochs=300, verbose=False)

    meta = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            pass

    engine_name = meta.get("engine", "numpy")
    words = meta.get("words", [])
    classes = meta.get("classes", [])

    if engine_name == "tensorflow" and os.path.exists(h5_path):
        from model_tf import TensorFlowModel
        model = TensorFlowModel.load(h5_path)
    elif os.path.exists(npz_path):
        from model_numpy import NumpyNeuralNet
        model = NumpyNeuralNet.load(npz_path)
    else:
        model, words, classes, meta = _train_pipeline(engine="auto", epochs=300, verbose=False)
        engine_name = meta.get("engine", "numpy")

    return model, engine_name, words, classes, meta


MODEL, ENGINE_NAME, WORDS, CLASSES, META = _init_or_train_model()


def retrain_model(engine="auto", epochs=300):
    """Retrain the model on the fly and refresh in-memory state."""
    global MODEL, ENGINE_NAME, WORDS, CLASSES, META, INTENTS
    from train_model import train as _train_pipeline
    INTENTS = load_intents()
    MODEL, WORDS, CLASSES, meta_dict = _train_pipeline(engine=engine, epochs=epochs, verbose=False)
    ENGINE_NAME = meta_dict.get("engine", "numpy")
    META = meta_dict
    return {"engine": ENGINE_NAME, "accuracy": meta_dict.get("accuracy", 1.0), "words": len(WORDS), "classes": len(CLASSES)}

                                                                             
                            
                                                                             
_session_lock = threading.Lock()
sessions = {}

SESSION_TTL = 1800                                                     


def _get_session(session_id):
    with _session_lock:
        if session_id not in sessions:
            sessions[session_id] = {
                "context": "",
                "history": [],
                "last_product_category": "",
                "last_budget": None,
                "last_product_ids": [],
                "browsing_history": [],
                "interaction_count": 0,
                "last_seen": _time.time(),
            }
        return sessions[session_id]


def _cleanup_sessions():
    import time
    while True:
        time.sleep(60)
        now = time.time()
        with _session_lock:
            for sid in list(sessions):
                if now - sessions[sid].get("last_seen", now) > SESSION_TTL:
                    del sessions[sid]


                                                                             
                            
                                                                             
SUGGESTIONS = {
    "greeting": ["Recommend a laptop", "Track my order", "Any offers?", "How do returns work?"],
    "help": ["Show me products", "Payment methods", "Shipping info", "Talk to a human"],
    "track_order": ["APB-849120", "APB-851002", "APB-847773", "Where is my order?"],
    "track_order_id": ["Track another order", "Any discounts?", "Cancel my order"],
    "recommend_product": ["Best phone under $1000", "Recommend headphones", "Gaming laptop", "What's the price?"],
    "product_details": ["Is it in stock?", "Any warranty?", "What's the price?"],
    "price_inquiry": ["Any offers?", "Is it in stock?", "Payment methods"],
    "browse_products": ["Best phone under $1000", "Recommend headphones", "Gaming laptop"],
    "offers_deals": ["Show me products", "Free shipping?", "Subscribe to deals"],
    "shipping_info": ["Track my order", "Any offers?", "Return policy"],
    "return_policy": ["Start a return", "Refund", "Cancel my order"],
    "payment_methods": ["Free shipping?", "Track my order", "Any offers?"],
    "contact_human": ["Track my order", "Any offers?", "Show me products"],
    "thanks": ["Recommend a laptop", "Any offers?", "Track my order"],
    "goodbye": ["Recommend a laptop", "Show me products", "Any offers?"],
    "compliment": ["Recommend a laptop", "Tell me a joke", "Any offers?"],
    "fallback": ["Recommend a laptop", "Track my order", "Any offers?", "Talk to a human"],
    "urdu_product_search": ["Laptops dikhao 💻", "Deals batao 💸", "Order track karna hai 📦", "Bhai help chahiye 🤖"],
    "urdu_greeting": ["Laptops dikhao 💻", "Deals batao 💸", "Order track karna hai 📦", "Bhai help chahiye 🤖"],
    "urdu_order_tracking": ["APB-849120", "APB-851002", "APB-847773", "Kya hai status?"],
    "compare_products": ["iPhone vs Samsung", "Laptop vs Tablet", "Headphones vs Earbuds", "Show me products"],
    "discount_request": ["Any offers?", "Show me deals", "Coupon codes?", "Show me products"],
    "add_to_cart": ["Show me products", "Track my order", "Any offers?"],
    "cancel_order": ["Track my order", "Return policy", "Talk to a human"],
    "refund": ["Return policy", "Track my order", "Talk to a human"],
    "wishlist": ["Recommend a laptop", "Show me products", "Any offers?"],
}

FALLBACK_RESPONSES = [
    "I'm not sure I understood that. 🤔 I can help you with:\n• **Product recommendations** - 'Recommend a laptop'\n• **Order tracking** - 'Track my order APB-123456'\n• **Shipping info** - 'How long does delivery take?'\n• **Returns & refunds** - 'What is your return policy?'\n• **Deals & offers** - 'Any discounts available?'\n\nWhat would you like to know?",
    "Sorry, I couldn't find a match for that. Try asking about:\n• Products: 'Best phone under $1000'\n• Orders: 'Where is my order?'\n• Shipping: 'Shipping cost'\n• Returns: 'Can I return this?'\n• Deals: 'Any coupon codes?'\n\nI'm here to help! 😊",
    "That one's a bit beyond my training! I'm best at:\n• 🛍️ Product recommendations\n• 📦 Order tracking\n• 🚚 Shipping & delivery\n• 🔄 Returns & refunds\n• 🎁 Deals & promotions\n\nTry asking about any of these!",
    "I didn't quite catch that. Here are some things I can help with:\n• 'Recommend a gaming laptop'\n• 'Track order APB-849120'\n• 'What payment methods do you accept?'\n• 'Any current offers?'\n\nWhat would you like to know?",
]

PRODUCT_INTENTS = {"recommend_product", "product_details", "price_inquiry", "browse_products", "availability", "add_to_cart", "urdu_product_search"}


def get_intent_by_tag(tag):
    for intent in INTENTS:
        if intent["tag"] == tag:
            return intent
    return None


def predict(message):
    """Run the model on a message -> (tag, confidence)."""
    if not WORDS or not CLASSES:
        raise RuntimeError("Model metadata missing - retrain the model.")
    bow = bag_of_words(message, WORDS)
    tag, prob, _ = MODEL.predict_label(bow, CLASSES)
    return tag, prob


def respond(message, session_id, cart=None):
    """
    Full turn logic: predict intent, respect conversation context,
    pick a response, attach products/suggestions, update session.
    """
    session = _get_session(session_id)
    session["last_seen"] = __import__("time").time()
    session["interaction_count"] = session.get("interaction_count", 0) + 1
    current_context = session["context"]

    from chatbot_engine import is_multilingual, translate_urdu_script_to_roman, parse_multilingual_query, extract_budget

    is_urdu_query = is_multilingual(message)
    normalized_message = translate_urdu_script_to_roman(message) if is_urdu_query else message

                                                
    entities = extract_entities(message)

                                                                 
    enriched_message = resolve_contextual_reference(message, session)
                                                                       

    tag, prob = predict(normalized_message)
    intent = get_intent_by_tag(tag)
    suggestions = SUGGESTIONS.get(tag, SUGGESTIONS.get("fallback", []))

                                                                    
    _profanity_words = [
        "fuck", "fucking", "fucked", "fucker", "fucks",
        "shit", "shitty", "bullshit",
        "bitch", "bitches", "bitching",
        "ass", "asshole", "asses",
        "damn", "dammit", "goddamn",
        "dick", "dickhead",
        "cock", "penis",
        "pussy", "cunt",
        "bastard", "bastards",
        "slut", "sluts",
        "whore", "whores",
        "nigger", "nigga",
        "retard", "retarded",
        "idiot", "idiots",
        "moron", "morons",
        "stupid", "dumb",
        "loser", "losers",
        "trash", "garbage",
    ]
    _msg_lower = message.lower()
    if any(re.search(rf"\b{re.escape(w)}\b", _msg_lower) for w in _profanity_words):
        tag = "inappropriate_language"
        prob = 1.0
        intent = get_intent_by_tag("inappropriate_language") or {
            "tag": "inappropriate_language",
            "responses": ["I'm here to help with products and services. Let's keep it respectful! 😊 What can I help you with?"],
            "patterns": []
        }
        response_text = random.choice(intent.get("responses", ["I'm here to help. Let's keep it respectful! 😊"]))

                                                                            
    order_id = extract_order_id(message)
    if order_id:
        tag = "track_order_id"
        prob = max(prob, 0.95)
        intent = get_intent_by_tag("track_order_id")
        current_context = intent.get("context_filter", "") or current_context

                                                           
    fallback_used = False
    if intent is None or prob < CONFIDENCE_THRESHOLD:
        fallback_used = True
        tag = "fallback"
        intent = get_intent_by_tag("fallback") or {"tag": "fallback", "responses": FALLBACK_RESPONSES}
        response_text = random.choice(FALLBACK_RESPONSES)
                                                 
        _log_fallback_pattern(message, normalized_message, entities)
    else:
        context_filter = intent.get("context_filter", "")
        if context_filter and context_filter != current_context:
            fallback_used = True
            response_text = random.choice(FALLBACK_RESPONSES)
            tag = "fallback"
            intent = {"tag": "fallback", "responses": [response_text]}
        else:
            response_text = random.choice(intent["responses"])

    from chatbot_engine import get_intent_action_and_payload
    action, payload = get_intent_action_and_payload(
        intent,
        extracted_entities={"language": "roman_urdu" if is_urdu_query else "english"}
    )

    if payload:
        try:
            response_text = response_text.format(**payload)
        except KeyError:
            pass

                                                                          
    if tag == "track_order_id":
        order_id = extract_order_id(message) or "APB-849120"
        order = next((o for o in ORDERS if o["id"].replace(" ", "-") == order_id.replace(" ", "-")), None)
        if order:
            status = order.get("status", "pending").capitalize()
            eta = order.get("eta") or "TBD"
            total = order.get("total", 0)
            items_list = order.get("items", [])
            items_text = ", ".join([f"{i['name']} (x{i.get('qty',1)})" for i in items_list[:3]])
            if len(items_list) > 3:
                items_text += f" +{len(items_list)-3} more"

            status_emoji = {"Pending": "\u23f3", "Processing": "\U0001f504", "Shipped": "\U0001f69a", "Delivered": "\u2705", "Cancelled": "\u274c"}.get(status, "\U0001f4e6")

            response_text = (
                f"\U0001f4e6 **Order Tracking: {order['id']}**\n\n"
                f"{status_emoji} **Status:** {status}\n"
                f"\U0001f464 **Customer:** {order.get('customer', 'N/A')}\n"
                f"\U0001f4cb **Items:** {items_text}\n"
                f"\U0001f4b0 **Total:** ${total:,.2f}\n"
                f"\U0001f4c5 **Placed:** {order.get('placed_at', 'N/A')}\n"
                f"\U0001f69a **Estimated Delivery:** {eta}\n\n"
                f"Need help? Type 'Talk to a human' or call 1-800-555-SHOP."
            )
        else:
            response_text = (
                f"\u274c **Order Not Found: {order_id}**\n\n"
                f"I couldn't find order **{order_id}** in our system. \U0001f914\n\n"
                f"**Please check:**\n"
                f"\u2022 Order ID format: APB-XXXXXX (6 digits)\n"
                f"\u2022 Check your email for confirmation\n"
                f"\u2022 Contact support: 1-800-555-SHOP\n\n"
                f"Try again with the correct order ID!"
            )

                                                                          
    products = []
    if tag in PRODUCT_INTENTS:
        from chatbot_engine import extract_budget
        products = product_lookup(message, PRODUCTS, top_n=3)
        if not products:
            products = product_lookup("", PRODUCTS, top_n=3)
        if tag == "recommend_product" and products:
            detected_cat = entities.get("category") or ""
            budget_val = entities.get("budget")
            cat_label = detected_cat.capitalize() if detected_cat else "product"
            if is_urdu_query:
                if detected_cat == "laptop":
                    response_text = f"Aapke liye best laptops yeh hain 💻\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "phone":
                    response_text = f"Aapke liye best phones yeh hain 📱\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "headphones":
                    response_text = f"Aapke liye best headphones yeh hain 🎧\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "smartwatch":
                    response_text = f"Aapke liye best watches yeh hain ⌚\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "shoes":
                    response_text = f"Aapke liye best shoes yeh hain 👟\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                else:
                    response_text = f"Aapke liye yeh best {cat_label} options hain 🛍️\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
            else:
                if detected_cat == "laptop":
                    response_text = f"Here are the best laptops for you 💻\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "phone":
                    response_text = f"Here are the best phones for you 📱\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "headphones":
                    response_text = f"Here are the best headphones for you 🎧\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "smartwatch":
                    response_text = f"Here are the best smartwatches for you ⌚\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                elif detected_cat == "shoes":
                    response_text = f"Here are the best shoes for you 👟\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
                else:
                    response_text = f"Here are the best {cat_label} options for you 🛍️\n\nBudget: {'Under $' + str(int(budget_val)) if budget_val else 'Any'}"
        budget = extract_budget(message)
        if budget is not None and products and all(p["price"] > budget for p in products):
            closest = min(products, key=lambda p: abs(p["price"] - budget))
            response_text = (f"{response_text}\n\nI couldn't find any products within your "
                             f"**${budget:,.0f}** budget in that category, but **{closest['name']}** "
                             f"at **${closest['price']:,.2f}** is the closest match!")
        elif budget is not None and products:
            response_text = f"{response_text}\n\nAll picks below fit within your **${budget:,.0f}** budget! \U0001f4b8"

                                                                             
    if is_urdu_query:
        suggestions = ["Laptops dikhao \U0001f4bb", "Deals batao \U0001f4b8", "Order track karna hai \U0001f4e6", "Bhai help chahiye \U0001f916"]

                                      
    if tag == "compare_products" or "compare" in message.lower() or "versus" in message.lower() or " vs " in message.lower():
        found_p = []
        msg_l = message.lower()
        id_matches = re.findall(r"\bP\d{3}\b", message, re.IGNORECASE)
        for pid in id_matches:
            match = next((p for p in PRODUCTS if p["id"].lower() == pid.lower()), None)
            if match and match not in found_p:
                found_p.append(match)
        if len(found_p) < 2:
            keywords = ["iphone", "samsung", "pixel", "dell", "macbook", "wh-1000", "watch", "shoes"]
            for kw in keywords:
                if kw in msg_l:
                    match = next((p for p in PRODUCTS if kw in p["name"].lower()), None)
                    if match and match not in found_p:
                        found_p.append(match)
        if len(found_p) >= 2:
            p1, p2 = found_p[0], found_p[1]
            verdict = ""
            if p1["price"] < p2["price"]:
                verdict = f"Aapke liye **{p1['name']}** sasta option hai, jo **${p2['price'] - p1['price']:.2f}** bacha sakta hai. Lekin agar aapko best flagship features chahiye to **{p2['name']}** behtreen hai." if is_urdu_query else f"**{p1['name']}** is the budget-friendly choice, saving you **${p2['price'] - p1['price']:.2f}**. Choose **{p2['name']}** if you require the absolute best specifications."
            else:
                verdict = f"Aapke liye **{p2['name']}** sasta option hai, jo **${p1['price'] - p2['price']:.2f}** bacha sakta hai. Lekin agar aapko best flagship features chahiye to **{p1['name']}** behtreen hai." if is_urdu_query else f"**{p2['name']}** is the budget-friendly choice, saving you **${p1['price'] - p2['price']:.2f}**. Choose **{p1['name']}** if you require the absolute best specifications."

            response_text = f"""<div class="comparison-card" style="background:#FFF; border:1px solid rgba(226,232,240,0.8); border-radius:12px; padding:16px; margin: 10px 0; box-shadow:0 2px 8px rgba(0,0,0,0.03);">
  <h4 style="margin:0 0 12px; font-family:'Sora',sans-serif; font-size:0.95rem; color:#1D4ED8; display:flex; align-items:center; gap:6px;">
    <span>\U0001f50d Comparison: {p1['name']} vs {p2['name']}</span>
  </h4>
  <table style="width:100%; border-collapse:collapse; font-size:0.8rem; text-align:left;">
    <thead>
      <tr style="border-bottom:1.5px solid rgba(226,232,240,0.8); color:var(--text-muted); font-weight:700;">
        <th style="padding:6px 0;">Feature</th>
        <th style="padding:6px 4px; text-align:center;">{p1['name']}</th>
        <th style="padding:6px 4px; text-align:center;">{p2['name']}</th>
      </tr>
    </thead>
    <tbody>
      <tr style="border-bottom:1px solid rgba(226,232,240,0.8);">
        <td style="padding:8px 0; font-weight:700;">Price</td>
        <td style="padding:8px 4px; text-align:center; color:#1D4ED8; font-weight:800;">${p1['price']:.2f}</td>
        <td style="padding:8px 4px; text-align:center; color:#1D4ED8; font-weight:800;">${p2['price']:.2f}</td>
      </tr>
      <tr style="border-bottom:1px solid rgba(226,232,240,0.8);">
        <td style="padding:8px 0; font-weight:700;">Rating</td>
        <td style="padding:8px 4px; text-align:center; font-weight:600;">\u2b50 {p1['rating']}</td>
        <td style="padding:8px 4px; text-align:center; font-weight:600;">\u2b50 {p2['rating']}</td>
      </tr>
      <tr style="border-bottom:1px solid rgba(226,232,240,0.8);">
        <td style="padding:8px 0; font-weight:700;">Brand</td>
        <td style="padding:8px 4px; text-align:center;">{p1['brand']}</td>
        <td style="padding:8px 4px; text-align:center;">{p2['brand']}</td>
      </tr>
      <tr style="border-bottom:1px solid rgba(226,232,240,0.8);">
        <td style="padding:8px 0; font-weight:700;">Stock</td>
        <td style="padding:8px 4px; text-align:center; color:#10B981; font-weight:600;">{p1['stock']}</td>
        <td style="padding:8px 4px; text-align:center; color:#10B981; font-weight:600;">{p2['stock']}</td>
      </tr>
    </tbody>
  </table>
  <div style="margin-top:14px; font-size:0.8rem; line-height:1.45; border-top:1px solid rgba(226,232,240,0.8); padding-top:10px; color:#374151;">
    <strong>\U0001f4a1 AI Verdict:</strong> {verdict}
  </div>
</div>"""
            tag = "compare_products"
            prob = max(prob, 0.98)
            products = [p1, p2]

                                           
    sentiment_data = analyze_sentiment(message)

                                                      
    if sentiment_data["sentiment"] == "negative" and sentiment_data["score"] < 0.3:
        if fallback_used or "complaint" in message.lower() or "frustrated" in message.lower():
            response_text = f"I'm really sorry for the inconvenience. {response_text}"
        else:
            response_text = f"I understand your concern. {response_text}"
    elif sentiment_data["sentiment"] == "positive" and sentiment_data["score"] > 0.7:
        response_text = f"{response_text} \u2728"

                                                                  
    detected_cat = entities.get("category") or ""
    if detected_cat:
        session["browsing_history"] = session.get("browsing_history", [])
        session["browsing_history"].append(detected_cat)
        session["browsing_history"] = session["browsing_history"][-10:]
        session["last_product_category"] = detected_cat
    if products:
        session["last_product_ids"] = [p["id"] for p in products]
    if entities.get("budget") is not None:
        session["last_budget"] = entities["budget"]

                                                               
    proactive_suggestion = None
    browsing = session.get("browsing_history", [])
    cat_counts = {}
    for c in browsing:
        cat_counts[c] = cat_counts.get(c, 0) + 1
    for cat, count in cat_counts.items():
        if count >= 3 and not fallback_used:
            if cat == "phone":
                proactive_suggestion = "You seem interested in phones! Want me to compare models or find accessories?"
            elif cat == "laptop":
                proactive_suggestion = "You've been browsing laptops! Want me to find the best accessories to pair with one?"
            elif cat == "headphones":
                proactive_suggestion = "You like headphones! Want to see earbuds or speaker alternatives?"
            elif cat == "shoes":
                proactive_suggestion = "Looking at shoes? Want to see matching sportswear or accessories?"
            else:
                proactive_suggestion = f"You've explored {cat} products. Want more options or a comparison?"
            break
    if proactive_suggestion:
        response_text += f"\n\n\U0001f4a1 **Suggestion:** {proactive_suggestion}"

                                                                          
    context_set = intent.get("context_set", "") if not fallback_used else ""
    session["context"] = context_set
    session["history"].append({"role": "user", "message": message, "intent": tag})
    session["history"] = session["history"][-20:]

                                                                   
    cart_intel = None
    if cart:
        cart_intel = evaluate_cart_intelligence(cart, is_urdu_query)
        if cart_intel:
            response_text += f"\n\n---\n\n**{cart_intel['title']}**\n{cart_intel['text']}"

                                       
    tokens_extracted = [t for t in tokenize_sentence(normalized_message) if t in WORDS]

    res_payload = {
        "response": response_text,
        "intent": tag,
        "confidence": round(prob if not fallback_used else min(prob, 0.4), 4),
        "suggestions": suggestions,
        "products": products,
        "context": session["context"],
        "fallback": fallback_used,
        "language": "roman_urdu" if is_urdu_query else "english",
        "tokens_extracted": tokens_extracted,
                              
        "sentiment": sentiment_data,
                             
        "entities": entities,
                                
        "ai_insights": {
            "context_resolved": bool(resolve_contextual_reference(message, session) != message),
            "proactive_suggestion": proactive_suggestion,
            "browsing_pattern": list(dict.fromkeys(session.get("browsing_history", []))),
        },
    }

    if action:
        res_payload["action"] = action
    if payload:
        res_payload["payload"] = payload

    return res_payload


                                                                             
           
                                                                             
                                                                        
                                                                           
app = Flask(__name__, static_folder=None)
CORS(app)
_cleaner = threading.Thread(target=_cleanup_sessions, daemon=True)
_cleaner.start()


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "engine": ENGINE_NAME,
        "vocab_size": len(WORDS),
        "num_classes": len(CLASSES),
        "num_intents": len(INTENTS),
        "num_products": len(PRODUCTS),
    })


@app.route("/welcome")
def welcome():
    session_id = (request.args.get("session_id") or "default").strip()
    log_activity("(session started)", "welcome", 1.0, False, session_id, role="system")
    return jsonify({
        "message": ("Hey there! 👋 I'm **ApBot**, your AI shopping assistant.\n\n"
                    "I can help you find products, track orders, explain shipping & returns, "
                    "and sniff out the best deals. What are you looking for today?"),
        "suggestions": ["Recommend a laptop", "Track my order", "Any offers?", "Talk to a human"],
    })


@app.route("/suggestions")
def suggestions():
    return jsonify({"suggestions": ["Recommend a laptop", "Track my order", "Any offers?", "Shipping info"]})


@app.route("/api/products")
def api_products():
    return jsonify({"products": PRODUCTS})


                                                                             
                                      
                                                                             
def evaluate_cart_intelligence(cart, is_roman_urdu):
    if not cart:
        return None
        
    names = [i.get("name", "").lower() for i in cart]
    
    has_macbook = any("macbook" in n for n in names)
    has_dell = any("dell" in n for n in names)
    has_iphone = any("iphone" in n for n in names)
    has_samsung_phone = any("samsung galaxy s24" in n or "s24 ultra" in n for n in names)
    has_phone = any("iphone" in n or "galaxy s24" in n or "pixel" in n for n in names)
    has_headphones = any("headphones" in n or "wh-1000xm5" in n or "earbuds" in n or "airpods" in n for n in names)
    has_watch = any("watch" in n for n in names)
    has_laptop = any("macbook" in n or "dell" in n or "laptop" in n for n in names)
    
                            
    if has_macbook and has_dell:
        if is_roman_urdu:
            return {
                "type": "warning",
                "title": "⚠️ Smart Recommendation",
                "text": "Bhai, aapne cart mein Dell XPS 15 aur MacBook Pro dono high-end laptops add kiye hain. Dono ka function redundant hai. Aap Dell XPS select karke takreeban **Rs. 110,000 ($1,100)** bacha sakte hain!"
            }
        else:
            return {
                "type": "warning",
                "title": "⚠️ Smart Recommendation",
                "text": "You have selected two high-end laptops (MacBook Pro and Dell XPS). You can save up to **$1,100** by choosing the Dell XPS 15 instead of the MacBook Pro if you do not strictly require macOS."
            }
            
                           
    if has_iphone and has_samsung_phone:
        if is_roman_urdu:
            return {
                "type": "warning",
                "title": "⚠️ Smart Recommendation",
                "text": "Bhai, aapne cart mein iPhone 15 Pro aur Galaxy S24 Ultra dono flagship smartphones add kiye hain. Ek choose karke aap takreeban **Rs. 110,000 ($1,100)** bacha sakte hain!"
            }
        else:
            return {
                "type": "warning",
                "title": "⚠️ Smart Recommendation",
                "text": "You have selected two premium smartphones (iPhone 15 Pro and Galaxy S24 Ultra) with overlapping features. You can save up to **$1,100** by selecting just one model."
            }
            
                                                                  
    if has_phone and not has_headphones and not has_watch:
        if is_roman_urdu:
            return {
                "type": "tip",
                "title": "💡 Complete Your Ecosystem",
                "text": "Bhai, aapke selected smartphone ke sath perfect combination ke liye **Sony WH-1000XM5** wireless headphones ya health tracking ke liye **Galaxy Watch 6** behtreen accessories hain!"
            }
        else:
            return {
                "type": "tip",
                "title": "💡 Complete Your Ecosystem",
                "text": "Based on your selected smartphone, we recommend adding **Sony WH-1000XM5** high-fidelity wireless headphones or a **Galaxy Watch 6** to complete your smart ecosystem."
            }
            
                                                 
    if has_laptop and not has_headphones:
        if is_roman_urdu:
            return {
                "type": "tip",
                "title": "💡 Essential Work Accessory",
                "text": "Bhai, naye laptop ke sath online zoom calls aur video sessions ke liye noise-cancelling **Sony WH-1000XM5** headphones kafi useful rahenge!"
            }
        else:
            return {
                "type": "tip",
                "title": "💡 Essential Work Accessory",
                "text": "Enhance your new laptop productivity and focus during virtual calls by pairing it with **Sony WH-1000XM5** noise-cancelling wireless headphones."
            }
            
    return None


@app.route("/api/cart_intelligence", methods=["POST"])
def api_cart_intelligence():
    data = request.get_json(silent=True) or {}
    cart = data.get("cart") or []
    lang = data.get("lang") or "EN"
    is_roman_urdu = (lang == "UR")
    intel = evaluate_cart_intelligence(cart, is_roman_urdu)
    return jsonify({"ok": True, "intelligence": intel})

def build_comparison_payload(p1, p2):
    p1_pros = []
    p1_cons = []
    p2_pros = []
    p2_cons = []
    
    if p1["category"] == "phone":
        p1_pros = ["Premium iOS ecosystem & long-term updates", "Cinematic mode camera stabilization"]
        p1_cons = ["High entry cost for base storage", "Limited side-loading features"]
        p2_pros = ["Outstanding 100x zoom camera capabilities", "Large dynamic OLED display refresh rate"]
        p2_cons = ["Larger hand footprint", "Slightly delayed major OS upgrade rollouts"]
    elif p1["category"] == "laptop":
        p1_pros = ["Extreme battery runtime performance", "Sleek metal chassis aesthetics"]
        p1_cons = ["Cannot expand RAM/SSD storage after purchase", "Heavier display hinge weight"]
        p2_pros = ["Stunning OLED contrast levels", "Excellent custom gaming support options"]
        p2_cons = ["Higher thermal emissions under sustained loads", "Shorter battery runtime under intensive runs"]
    else:
        p1_pros = ["Highly rated consumer pick", "Solid manufacturing reliability"]
        p1_cons = ["Standard set of specifications"]
        p2_pros = ["Great specs-to-price value ratio", "Sturdy premium layout and materials"]
        p2_cons = ["Fewer color options available"]
        
    verdict = ""
    if p1["price"] < p2["price"]:
        verdict = f"Choose **{p1['name']}** if you want to save **${p2['price'] - p1['price']:.2f}** while maintaining top-tier performance. Go with **{p2['name']}** if you require the specialized features of their brand ecosystem."
    else:
        verdict = f"Choose **{p2['name']}** if you want to save **${p1['price'] - p2['price']:.2f}** while maintaining top-tier performance. Go with **{p1['name']}** if you require the specialized features of their brand ecosystem."
        
    return {
        "p1": p1,
        "p2": p2,
        "p1_pros": p1_pros,
        "p1_cons": p1_cons,
        "p2_pros": p2_pros,
        "p2_cons": p2_cons,
        "verdict": verdict
    }


@app.route("/api/compare", methods=["POST"])
def api_compare_products():
    data = request.get_json(silent=True) or {}
    p1_id = data.get("p1_id")
    p2_id = data.get("p2_id")
    
    p1 = next((p for p in PRODUCTS if p["id"] == p1_id), None)
    p2 = next((p for p in PRODUCTS if p["id"] == p2_id), None)
    
    if not p1 or not p2:
        return jsonify({"error": "One or both products not found"}), 400
        
    comp = build_comparison_payload(p1, p2)
    return jsonify({"ok": True, "comparison": comp})
@app.route("/predict", methods=["POST"])
def predict_endpoint():
    t0 = _time.time()
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    session_id = (data.get("session_id") or "").strip() or "default"
    cart = data.get("cart") or []

    if not message:
        return jsonify({"error": "message is required"}), 400

    try:
        result = respond(message, session_id, cart=cart)
        latency_ms = int((_time.time() - t0) * 1000)
        result["latency_ms"] = max(1, latency_ms)
        
        log_activity(message, result.get("intent"), result.get("confidence", 0),
                     result.get("fallback", False), session_id, response=result.get("response", ""))
        return jsonify(result)
    except Exception as exc:                    
        return jsonify({"error": str(exc)}), 500


                                                                             
                 
                                                                             
@app.route("/admin/api/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    password = str(data.get("password", ""))
    if not hmac.compare_digest(password, ADMIN_PASSWORD):
        return jsonify({"error": "Incorrect admin password."}), 401
    return jsonify({"token": _issue_token(), "expires_in": 8 * 3600})


@app.route("/admin/api/logout", methods=["POST"])
@admin_required
def admin_logout():
    token = _current_token()
    _admin_tokens.pop(token, None)
    return jsonify({"ok": True})


@app.route("/admin/api/overview")
@admin_required
def admin_overview():
    products = reload_products()
    statuses = {}
    total_revenue = 0.0
    for o in ORDERS:
        statuses[o.get("status", "pending")] = statuses.get(o.get("status", "pending"), 0) + 1
        if o.get("status") != "cancelled":
            total_revenue += float(o.get("total", 0) or 0)
    return jsonify({
        "products": len(products),
        "intents": len(INTENTS),
        "orders": len(ORDERS),
        "order_statuses": statuses,
        "total_revenue": round(total_revenue, 2),
        "sessions_active": len(sessions),
        "messages_logged": len(activity_log),
        "avg_confidence": round(sum(a["confidence"] for a in activity_log) / len(activity_log), 3)
        if activity_log else 0,
        "engine": ENGINE_NAME,
        "vocab_size": len(WORDS),
        "num_classes": len(CLASSES),
    })


@app.route("/admin/api/stats")
@admin_required
def admin_stats():
    """Detailed chatbot usage statistics for the dashboard."""
    import collections

                                           
    intent_counts = collections.Counter(a.get("intent", "unknown") for a in activity_log)
    top_intents = intent_counts.most_common(10)

                             
    confidences = [a.get("confidence", 0) for a in activity_log]
    avg_conf = sum(confidences) / len(confidences) if confidences else 0
    high_conf = sum(1 for c in confidences if c >= 0.8)
    med_conf = sum(1 for c in confidences if 0.5 <= c < 0.8)
    low_conf = sum(1 for c in confidences if c < 0.5)

                   
    fallbacks = sum(1 for a in activity_log if a.get("fallback", False))
    fallback_rate = round(fallbacks / len(activity_log) * 100, 1) if activity_log else 0

                     
    unique_sessions = len(set(a.get("session_id", "unknown") for a in activity_log))

                          
    msgs_per_session = len(activity_log) / unique_sessions if unique_sessions else 0

                            
    sentiment_counts = collections.Counter(a.get("sentiment", "neutral") for a in activity_log)

                               
    recent = activity_log[-20:] if activity_log else []

                                        
    hourly = collections.Counter()
    import time
    now = time.time()
    for a in activity_log:
        ts = a.get("timestamp", now)
        hours_ago = int((now - ts) / 3600) if ts else 0
        if hours_ago < 24:
            hourly[23 - hours_ago] += 1

                                
    product_queries = collections.Counter()
    for a in activity_log:
        ents = a.get("entities", {})
        cat = ents.get("category", "")
        if cat:
            product_queries[cat] += 1

                               
    order_statuses = {}
    for o in ORDERS:
        s = o.get("status", "pending")
        order_statuses[s] = order_statuses.get(s, 0) + 1

    total_revenue = sum(float(o.get("total", 0) or 0) for o in ORDERS if o.get("status") != "cancelled")

                            
    learned_count = 0
    try:
        with open("data/learned_patterns.json", "r", encoding="utf-8") as f:
            learned_data = json.load(f)
            learned_count = len(learned_data.get("patterns", []))
    except Exception:
        pass

    return jsonify({
        "total_messages": len(activity_log),
        "unique_sessions": unique_sessions,
        "msgs_per_session": round(msgs_per_session, 1),
        "avg_confidence": round(avg_conf, 3),
        "high_conf_count": high_conf,
        "med_conf_count": med_conf,
        "low_conf_count": low_conf,
        "fallback_count": fallbacks,
        "fallback_rate": fallback_rate,
        "top_intents": [{"intent": i, "count": c} for i, c in top_intents],
        "sentiment_dist": dict(sentiment_counts),
        "product_queries": dict(product_queries),
        "hourly_activity": dict(hourly),
        "recent_activity": recent,
        "learned_patterns": learned_count,
        "total_products": len(reload_products()),
        "total_orders": len(ORDERS),
        "total_revenue": round(total_revenue, 2),
        "order_statuses": order_statuses,
        "intents_count": len(INTENTS),
        "vocab_size": len(WORDS),
        "engine": ENGINE_NAME,
    })


                                                                             
@app.route("/admin/api/products")
@admin_required
def admin_products():
    return jsonify({"products": reload_products()})


@app.route("/admin/api/products", methods=["POST"])
@admin_required
def admin_product_create():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip().lower()
    brand = (data.get("brand") or "").strip()
    if not name or not category or not brand:
        return jsonify({"error": "name, category and brand are required."}), 400
    try:
        price = float(data.get("price") or 0)
    except (TypeError, ValueError):
        return jsonify({"error": "price must be a number."}), 400

    products = reload_products()
    new_id = "P%03d" % (max(int(p["id"][1:]) for p in products) + 1 if products else 1)
    product = {
        "id": new_id,
        "name": name,
        "category": category,
        "brand": brand,
        "price": price,
        "old_price": _safe_number(data.get("old_price")),
        "rating": _safe_number(data.get("rating"), default=4.5) or 4.5,
        "reviews": int(data.get("reviews") or 0),
        "stock": data.get("stock") or "In Stock",
        "emoji": data.get("emoji") or "🛍️",
        "image": data.get("image") or "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80",
        "badge": data.get("badge") or "",
        "description": data.get("description") or "",
        "specs": [str(s) for s in (data.get("specs") or []) if str(s).strip()],
    }
    products.append(product)
    save_products(products)
    return jsonify({"product": product}), 201


def _safe_number(value, default=None):
    if value in (None, "") or value is False:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@app.route("/admin/api/products/<pid>", methods=["PUT"])
@admin_required
def admin_product_update(pid):
    data = request.get_json(silent=True) or {}
    products = reload_products()
    for p in products:
        if p["id"] == pid:
            for key in ("name", "category", "brand", "price", "old_price", "rating",
                        "reviews", "stock", "emoji", "image", "badge", "description", "specs"):
                if key in data:
                    p[key] = data[key]
            try:
                p["price"] = float(p["price"])
            except (TypeError, ValueError):
                pass
            save_products(products)
            return jsonify({"product": p})
    return jsonify({"error": "Product not found."}), 404


@app.route("/admin/api/products/<pid>", methods=["DELETE"])
@admin_required
def admin_product_delete(pid):
    products = reload_products()
    remaining = [p for p in products if p["id"] != pid]
    if len(remaining) == len(products):
        return jsonify({"error": "Product not found."}), 404
    save_products(remaining)
    return jsonify({"ok": True})


                                                                             
def _order_summary(o):
    return {
        "id": o["id"],
        "customer": o.get("customer", ""),
        "email": o.get("email", ""),
        "items": o.get("items", []),
        "total": float(o.get("total", 0) or 0),
        "status": o.get("status", "pending"),
        "payment": o.get("payment", "paid"),
        "eta": o.get("eta"),
        "placed_at": o.get("placed_at", ""),
        "address": o.get("address", ""),
    }


@app.route("/admin/api/orders")
@admin_required
def admin_orders():
    return jsonify({"orders": [_order_summary(o) for o in ORDERS]})


@app.route("/admin/api/orders", methods=["POST"])
@admin_required
def admin_order_create():
    data = request.get_json(silent=True) or {}
    customer = (data.get("customer") or "").strip()
    if not customer:
        return jsonify({"error": "Customer name is required."}), 400
    items = data.get("items") or []
    total = float(data.get("total") or 0)
    if not items:
        total = round(sum(float(i.get("price", 0)) * int(i.get("qty", 1)) for i in items), 2)
    order = {
        "id": "APB-%06d" % random.randint(100000, 999999),
        "customer": customer,
        "email": (data.get("email") or "").strip(),
        "items": [{"name": str(i.get("name", "")), "qty": int(i.get("qty", 1) or 1),
                   "price": float(i.get("price", 0) or 0)} for i in items],
        "total": total,
        "status": (data.get("status") or "pending"),
        "payment": (data.get("payment") or "paid"),
        "eta": data.get("eta") or None,
        "placed_at": data.get("placed_at") or _time.strftime("%Y-%m-%d"),
        "address": (data.get("address") or "").strip(),
    }
    ORDERS.append(order)
    _save_orders(ORDERS)
    return jsonify({"order": _order_summary(order)}), 201


@app.route("/admin/api/orders/<oid>", methods=["PUT"])
@admin_required
def admin_order_update(oid):
    data = request.get_json(silent=True) or {}
    for o in ORDERS:
        if o["id"] == oid:
            for key in ("customer", "email", "items", "total", "status", "payment",
                        "eta", "placed_at", "address", "id"):
                if key in data:
                    o[key] = data[key]
            try:
                o["total"] = float(o["total"])
            except (TypeError, ValueError):
                pass
            _save_orders(ORDERS)
            return jsonify({"order": _order_summary(o)})
    return jsonify({"error": "Order not found."}), 404


@app.route("/admin/api/orders/<oid>", methods=["DELETE"])
@admin_required
def admin_order_delete(oid):
    global ORDERS
    remaining = [o for o in ORDERS if o["id"] != oid]
    if len(remaining) == len(ORDERS):
        return jsonify({"error": "Order not found."}), 404
    ORDERS = remaining
    _save_orders(ORDERS)
    return jsonify({"ok": True})


                                                                              
@app.route("/admin/api/intents")
@admin_required
def admin_intents():
    return jsonify({"intents": [{
        "tag": it["tag"],
        "patterns": len(it.get("patterns", [])),
        "responses": it.get("responses", []),
        "context_filter": it.get("context_filter", ""),
        "context_set": it.get("context_set", ""),
    } for it in INTENTS]})


                                                                               
@app.route("/admin/api/activity")
@admin_required
def admin_activity():
    return jsonify({
        "messages": list(reversed(activity_log[-100:])),
        "sessions_active": len(sessions),
        "logged": len(activity_log),
    })


@app.route("/admin/api/activity", methods=["DELETE"])
@admin_required
def admin_activity_clear():
    activity_log.clear()
    return jsonify({"ok": True})


                                                                             
@app.route("/admin/api/retrain", methods=["POST"])
@admin_required
def admin_retrain():
    data = request.get_json(silent=True) or {}
    engine = data.get("engine", "auto")
    epochs = int(data.get("epochs", 300))
    result = retrain_model(engine=engine, epochs=epochs)
    return jsonify({"ok": True, "result": result})


                                                                             
                                          
                                                                             
MOCK_EMAILS_PATH = os.path.join(ROOT_DIR, "data", "mock_emails.json")

                                                                  
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "huntergaming5555566@gmail.com"
SMTP_PASSWORD = "hbyxqtonpbvhhedu"

def log_mock_email(email_to, subject, html_content):
    emails = []
    try:
        if os.path.exists(MOCK_EMAILS_PATH):
            with open(MOCK_EMAILS_PATH, "r", encoding="utf-8") as f:
                emails = json.load(f).get("emails", [])
    except Exception:
        pass
    
    emails.append({
        "ts": _time.time(),
        "stamp": _time.strftime("%Y-%m-%d %H:%M:%S"),
        "to": email_to,
        "subject": subject,
        "html": html_content
    })
    
    if len(emails) > 100:
        del emails[:-100]
        
    try:
        with open(MOCK_EMAILS_PATH, "w", encoding="utf-8") as f:
            json.dump({"emails": emails}, f, indent=2)
    except Exception:
        pass

def send_email_or_mock(email_to, subject, html_content):
    log_mock_email(email_to, subject, html_content)
    
    print("\n" + "="*60)
    print(f"📧 OUTGOING EMAIL TRIGGERED -> To: {email_to}")
    print(f"   Subject: {subject}")
    print("="*60)
    
                                                      
    if SMTP_USER == "your-email@gmail.com" or SMTP_PASSWORD == "your-app-password" or not SMTP_USER:
        print("⚠️ SMTP credentials not updated in api.py. Logged locally in Admin Mailbox.")
        return False
        
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = SMTP_USER
        msg['To'] = email_to
        
        part = MIMEText(html_content, 'html', 'utf-8')
        msg.attach(part)
        
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10)
        server.ehlo()
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_USER, email_to, msg.as_string())
        server.quit()
        print("🚀 Email successfully sent to Gmail SMTP!")
        return True
    except Exception as e:
        print(f"❌ SMTP Send failed: {str(e)}")
        return False

import email_generator

                      
def get_welcome_email_html(name, order_id, items, email):
    items_html = "".join([f"<li><strong>{i['name']}</strong> (x{i['qty']}) - ${i['price']:.2f}</li>" for i in items])
    return f"""
    <html>
      <body style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; background-color: #F8FAFC; padding: 30px; margin: 0; color: #1E293B;">
        <div style="max-width: 600px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
          <div style="background: linear-gradient(135deg, #1D4ED8 0%, #3B82F6 100%); padding: 30px; text-align: center; color: #FFFFFF;">
            <h1 style="margin: 0; font-family: 'Sora', sans-serif; font-size: 1.8rem;">ApBot Active Support</h1>
            <p style="margin: 5px 0 0; opacity: 0.9; font-size: 0.9rem;">Your Order {order_id} is Confirmed!</p>
          </div>
          <div style="padding: 30px; line-height: 1.6;">
            <h2 style="color: #1D4ED8; margin-top: 0;">Hi {name},</h2>
            <p>Your order has been placed successfully. Below are your purchased items:</p>
            <ul style="background: #F8FAFC; padding: 20px; border-radius: 8px; list-style-position: inside; margin: 20px 0; border: 1px solid #F1F5F9;">
              {items_html}
            </ul>
            <p>Our <strong>ApBot Neural Agent</strong> has been assigned to support you. You will receive updates, tips, and diagnostic guidelines every 30 seconds for the next few minutes to help you get started.</p>
            <div style="background: #FFFDF5; border: 1px solid #FDE68A; padding: 15px; border-radius: 8px; margin: 20px 0; font-size: 0.9rem; color: #78350F;">
              <strong>ℹ️ AI Engine Status:</strong> Neural classification active with 99.0% intent matching on university catalogue dataset.
            </div>
          </div>
          <div style="background: #FAFBFC; padding: 20px; text-align: center; border-top: 1px solid #E2E8F0; font-size: 0.8rem; color: #64748B;">
            © 2026 ApBot Store. Powered by NumPy NLU Dialogue Model.
          </div>
        </div>
      </body>
    </html>
    """

def get_neural_email_html(name, order_id, items, email):
    return f"""
    <html>
      <body style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; background-color: #F8FAFC; padding: 30px; margin: 0; color: #1E293B;">
        <div style="max-width: 600px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
          <div style="background: linear-gradient(135deg, #1D4ED8 0%, #3B82F6 100%); padding: 30px; text-align: center; color: #FFFFFF;">
            <h1 style="margin: 0; font-family: 'Sora', sans-serif; font-size: 1.6rem;">🧠 Inside ApBot's Brain</h1>
            <p style="margin: 5px 0 0; opacity: 0.9; font-size: 0.9rem;">NLU Pipeline Diagnostic Update</p>
          </div>
          <div style="padding: 30px; line-height: 1.6;">
            <h2 style="color: #1D4ED8; margin-top: 0;">Hi {name},</h2>
            <p>Did you know? ApBot's custom ML engine is running tokenization, lemmatization, and bag-of-words predictions to classify user support requests in under 50ms.</p>
            
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; font-family: monospace; font-size: 0.85rem; margin: 20px 0;">
              <strong>🛠️ NLU LEMMATIZATION PIPELINE:</strong><br>
              "Recommend a laptop" -> ["recommend", "laptop"]<br>
              "Track order APB-123" -> ["track", "order", "id"]<br>
              <strong>⚡ CLASSIFICATION RESULTS:</strong><br>
              Predicted Intent: <em>product_search</em> (Conf: 99.8%)
            </div>
            
            <p>We train the model on custom intents in the Admin Dashboard to keep accuracy above 99% without using external web services.</p>
          </div>
          <div style="background: #FAFBFC; padding: 20px; text-align: center; border-top: 1px solid #E2E8F0; font-size: 0.8rem; color: #64748B;">
            © 2026 ApBot Store. Powered by NumPy NLU Dialogue Model.
          </div>
        </div>
      </body>
    </html>
    """

def get_voice_email_html(name, order_id, items, email):
    return f"""
    <html>
      <body style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; background-color: #F8FAFC; padding: 30px; margin: 0; color: #1E293B;">
        <div style="max-width: 600px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
          <div style="background: linear-gradient(135deg, #1D4ED8 0%, #3B82F6 100%); padding: 30px; text-align: center; color: #FFFFFF;">
            <h1 style="margin: 0; font-family: 'Sora', sans-serif; font-size: 1.6rem;">🎙️ Multimodal Voice AI Support</h1>
            <p style="margin: 5px 0 0; opacity: 0.9; font-size: 0.9rem;">Voice Assistant Tips for Order {order_id}</p>
          </div>
          <div style="padding: 30px; line-height: 1.6;">
            <h2 style="color: #1D4ED8; margin-top: 0;">Hi {name},</h2>
            <p>You can speak to ApBot directly on our landing page using the microphone button 🎙️ or the headset support bubble! Here are some key tips for voice search:</p>
            
            <div style="background: #FFFDF5; border-left: 4px solid #F59E0B; padding: 15px; margin: 20px 0; border-radius: 4px;">
              <strong>🎯 Clear Speech Capture:</strong> Allow browser microphone access when prompted.<br><br>
              <strong>⚡ Instant Speech Synthesis:</strong> ApBot answers you using modern Web Speech Synthesis TTS. If you don't hear voice responses, make sure the 🗣️ Voice button on the chat window header is active.
            </div>
            
            <p>Try talking to ApBot now to ask: <em>"Where is my package?"</em></p>
          </div>
          <div style="background: #FAFBFC; padding: 20px; text-align: center; border-top: 1px solid #E2E8F0; font-size: 0.8rem; color: #64748B;">
            © 2026 ApBot Store. Powered by NumPy NLU Dialogue Model.
          </div>
        </div>
      </body>
    </html>
    """

def get_transit_email_html(name, order_id, items, email):
    return f"""
    <html>
      <body style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; background-color: #F8FAFC; padding: 30px; margin: 0; color: #1E293B;">
        <div style="max-width: 600px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
          <div style="background: linear-gradient(135deg, #1D4ED8 0%, #3B82F6 100%); padding: 30px; text-align: center; color: #FFFFFF;">
            <h1 style="margin: 0; font-family: 'Sora', sans-serif; font-size: 1.6rem;">📦 Dispatch Diagnostic Update</h1>
            <p style="margin: 5px 0 0; opacity: 0.9; font-size: 0.9rem;">Order ID: {order_id}</p>
          </div>
          <div style="padding: 30px; line-height: 1.6;">
            <h2 style="color: #1D4ED8; margin-top: 0;">Hi {name},</h2>
            <p>Your order **{order_id}** transit routing has been verified in our neural logistics center.</p>
            
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; font-size: 0.9rem; margin: 20px 0;">
              <strong>📦 Logistics Dashboard:</strong><br>
              <strong>Status:</strong> Dispatched &amp; In Transit 🚚<br>
              <strong>ETA:</strong> 2 Business Days<br>
              <strong>Support ID:</strong> APB-NLU-{order_id.split("-")[1]}
            </div>
            
            <p>You can query the status of this order anytime by typing <strong>"Track order {order_id}"</strong> directly inside the storefront chat window.</p>
          </div>
          <div style="background: #FAFBFC; padding: 20px; text-align: center; border-top: 1px solid #E2E8F0; font-size: 0.8rem; color: #64748B;">
            © 2026 ApBot Store. Powered by NumPy NLU Dialogue Model.
          </div>
        </div>
      </body>
    </html>
    """

def _run_email_sequence_thread(email, customer_name):
                                          
    for i in range(15):
        if i == 0:
            _time.sleep(2)
        else:
            _time.sleep(30)
            
        subject, html_body = email_generator.generate_dynamic_email(customer_name, i)
        send_email_or_mock(email, subject, html_body)

                            
@app.route("/api/onboarding", methods=["POST"])
def api_onboarding():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    
    if name and email:
        threading.Thread(target=_run_email_sequence_thread, args=(email, name), daemon=True).start()
        return jsonify({"ok": True})
    return jsonify({"error": "name and email required"}), 400

                          
@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    data = request.get_json(silent=True) or {}
    customer = (data.get("customer") or "").strip()
    email = (data.get("email") or "").strip()
    address = (data.get("address") or "").strip()
    items = data.get("items") or []
    total = float(data.get("total") or 0)
    
    if not customer or not email or not items:
        return jsonify({"error": "customer, email, and items are required"}), 400
        
    order_id = "APB-%06d" % random.randint(100000, 999999)
    order = {
        "id": order_id,
        "customer": customer,
        "email": email,
        "address": address,
        "items": items,
        "total": total,
        "status": "pending",
        "payment": "paid",
        "eta": "2 business days",
        "placed_at": _time.strftime("%Y-%m-%d")
    }
    
                
    ORDERS.append(order)
    _save_orders(ORDERS)
    
                                                                                     
    subject = f"🛒 ApBot Store — Order {order_id} Confirmed"
    html_body = get_welcome_email_html(customer, order_id, items, email)
    threading.Thread(target=send_email_or_mock, args=(email, subject, html_body), daemon=True).start()
    
    return jsonify({"ok": True, "order_id": order_id})

                                             
@app.route("/admin/api/smtp", methods=["GET"])
@admin_required
def admin_get_smtp():
    return jsonify(load_smtp_config())

@app.route("/admin/api/smtp", methods=["POST"])
@admin_required
def admin_set_smtp():
    data = request.get_json(silent=True) or {}
    config = {
        "host": str(data.get("host") or "").strip(),
        "port": int(data.get("port") or 587),
        "username": str(data.get("username") or "").strip(),
        "password": str(data.get("password") or "").strip(),
        "use_tls": bool(data.get("use_tls", True))
    }
    save_smtp_config(config)
    return jsonify({"ok": True, "config": config})

@app.route("/admin/api/mock_emails", methods=["GET"])
@admin_required
def admin_get_mock_emails():
    emails = []
    if os.path.exists(MOCK_EMAILS_PATH):
        try:
            with open(MOCK_EMAILS_PATH, "r", encoding="utf-8") as f:
                emails = json.load(f).get("emails", [])
        except Exception:
            pass
    return jsonify({"emails": list(reversed(emails))})

@app.route("/admin/api/mock_emails", methods=["DELETE"])
@admin_required
def admin_clear_mock_emails():
    if os.path.exists(MOCK_EMAILS_PATH):
        try:
            os.remove(MOCK_EMAILS_PATH)
        except Exception:
            pass
    return jsonify({"ok": True})

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_website(path):
    if path:
        full = os.path.join(WEBSITE_DIR, path)
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if os.path.exists(full):
            rel = os.path.relpath(full, WEBSITE_DIR).replace(os.sep, "/")
            return send_from_directory(WEBSITE_DIR, rel)
    return send_from_directory(WEBSITE_DIR, "index.html")


def _open_browser_when_ready():
    import webbrowser
    _time.sleep(1.2)
    try:
        webbrowser.open_new_tab("http://127.0.0.1:5000")
    except Exception:
        pass


if __name__ == "__main__":
    print("=" * 64)
    print("  🤖 ApBot Server Running | Theme: E-Commerce Assistant")
    print(f"  🧠 Engine: {ENGINE_NAME.upper()} | Accuracy: {META.get('accuracy', 0.99):.2%} | Intents: {len(INTENTS)}")
    print("=" * 64)
    print("  🌐 Storefront Website: http://127.0.0.1:5000")
    print(f"  ⚙️  Admin Dashboard:   http://127.0.0.1:5000/admin/  (Password: {ADMIN_PASSWORD})")
    print("=" * 64)

    threading.Thread(target=_open_browser_when_ready, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
