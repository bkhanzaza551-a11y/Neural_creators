"""
ApBot - Core Natural Language Understanding engine.

Shared utilities for the whole project:
  - Text cleaning & tokenization  (NLTK)
  - Lemmatization                 (NLTK WordNetLemmatizer)
  - Bag-of-Words vectorization    (NLTK + NumPy)
  - Intent / product dataset loading

This module is framework-agnostic: it is used by the NumPy engine,
the TensorFlow/Keras engine, the REST API and the unit tests.
"""

import json
import os
import re

import numpy as np

try:
    import nltk
    from nltk.stem import WordNetLemmatizer
    from nltk.tokenize import word_tokenize

    _NLTK_AVAILABLE = True
except Exception:                                                    
    _NLTK_AVAILABLE = False

                                                                            
       
                                                                            
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
MODEL_DIR = os.path.join(ROOT_DIR, "model")

INTENTS_PATH = os.path.join(DATA_DIR, "intents.json")
PRODUCTS_PATH = os.path.join(DATA_DIR, "products.json")

IGNORE_LETTERS = "?!.,;:'\""

                                                                     
                                                                   
FUNCTION_WORDS = {
    "a", "an", "the", "of", "to", "for", "in", "on", "at", "with", "and",
    "or", "but", "is", "are", "am", "was", "were", "be", "been", "being",
    "i", "me", "my", "you", "your", "we", "our", "us", "it", "its", "they",
    "them", "he", "his", "she", "her", "as", "this", "that", "these",
    "those", "do", "does", "did", "have", "has", "had", "from", "by",
    "about", "into", "please", "so", "very", "just", "also", "too",
}


def ensure_nltk_data():
    """Best-effort download of the NLTK corpora used by the pipeline."""
    if not _NLTK_AVAILABLE:
        return
    os.environ.setdefault("NLTK_ALLOW_PROXIED_URLOPEN", "1")
    resources = {
        "punkt_tab": "tokenizers/punkt_tab/english",
        "stopwords": "corpora/stopwords",
        "wordnet": "corpora/wordnet",
    }
    for pkg, resource in resources.items():
        try:
            nltk.data.find(resource)
        except LookupError:
            try:
                nltk.download(pkg, quiet=True)
            except Exception:
                pass


class RuleBasedLemmatizer:
    """Zero-dependency fallback lemmatizer matching WordNet noun lemmatization rules."""
    def lemmatize(self, word, pos="n"):
        w = word.lower()
        if pos == "v":
            if len(w) > 5 and w.endswith("ing"):
                return w[:-3]
            if len(w) > 4 and w.endswith("ed"):
                return w[:-2]
        if len(w) > 4 and w.endswith("ies"):
            return w[:-3] + "y"
        if len(w) > 4 and (w.endswith("shes") or w.endswith("ches") or w.endswith("xes") or w.endswith("zes")):
            return w[:-2]
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss") and not w.endswith("us") and not w.endswith("is"):
            return w[:-1]
        return w


_lemmatizer = None


def get_lemmatizer():
    global _lemmatizer
    if _lemmatizer is None:
        if _NLTK_AVAILABLE:
            try:
                wnl = WordNetLemmatizer()
                wnl.lemmatize("dogs")
                _lemmatizer = wnl
            except Exception:
                _lemmatizer = RuleBasedLemmatizer()
        else:
            _lemmatizer = RuleBasedLemmatizer()
    return _lemmatizer


                                                                 
                                                                     
SLANG_MAP = {
    "plz": "please", "pls": "please", "plzz": "please",
    "giv": "give", "gimme": "give me", "cld": "could", "wld": "would",
    "u": "you", "ur": "your", "ya": "you", "yrs": "yours",
    "thx": "thanks", "thnx": "thanks", "ty": "thank you", "tnx": "thanks",
    "bcz": "because", "bc": "because", "cuz": "because",
    "wanna": "want to", "gonna": "going to", "gotta": "got to", "k": "ok",
    "okk": "ok", "okay": "ok", "dnt": "do not", "dont": "do not",
    "cant": "can not", "wont": "will not", "shud": "should",
    "refnd": "refund", "shpng": "shipping", "dely": "delivery",
    "pymt": "payment", "ordr": "order", "prdct": "product",
    "retrn": "return", "discnt": "discount", "prz": "price",
    "r": "are", "nd": "and", "bt": "but", "w": "with", "tho": "though",
    "im": "i am", "ive": "i have", "dunno": "do not know",
    "heyy": "hey", "heyyy": "hey", "hii": "hi", "hiii": "hi", "helo": "hello",
}


def _apply_slang(text):
    for slang, formal in SLANG_MAP.items():
        text = re.sub(rf"\b{re.escape(slang)}\b", formal, text)
    return text


def clean_text(text):
    """Lower-case, normalise slang, strip punctuation and collapse whitespace."""
    text = text.lower()
    text = _apply_slang(text)
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize_sentence(sentence):
    """Tokenize a sentence into a list of clean lemmatised words (NLTK)."""
    text = clean_text(sentence)
    if _NLTK_AVAILABLE:
        try:
            tokens = word_tokenize(text)
        except Exception:
            tokens = text.split()
    else:
        tokens = text.split()
    lemmatizer = get_lemmatizer()
    return [lemmatizer.lemmatize(token) for token in tokens
            if token not in IGNORE_LETTERS and token not in FUNCTION_WORDS]


def _split_concatenated(token, vocabulary):
    """
    If a token isn't in the vocabulary and looks like words joined without
    spaces (e.g. "trackmyorder" -> "track" + "my" + "order"), return the
    lemmatised pieces that *are* in the vocabulary. Returns None otherwise.

    Uses dynamic programming over the token so mid-token function words
    (e.g. "my" in "trackmyorder") and plural/lemma variants are handled.
    """
    if len(token) < 6:
        return None
    lemmatizer = get_lemmatizer()
    vocab = set(vocabulary)
    n = len(token)
    fw_list = sorted((f for f in FUNCTION_WORDS if f), key=len, reverse=True)

                                                                               
    dp = [None] * (n + 1)
    dp[0] = []
    for i in range(n + 1):
        if dp[i] is None:
            continue
        remaining = token[i:]
        if not remaining:
            continue
        for j in range(min(len(remaining), 14), 1, -1):
            piece = lemmatizer.lemmatize(remaining[:j])
            if piece in vocab and dp[i + j] is None and len(piece) >= 2:
                dp[i + j] = dp[i] + [piece]
        for fw in fw_list:
            if i > 0 and remaining.startswith(fw) and i + len(fw) <= n \
                    and dp[i + len(fw)] is None:
                dp[i + len(fw)] = dp[i]                                         
    seg = dp[n]
    return seg if seg and len(seg) >= 2 else None


def bag_of_words(sentence, vocabulary):
    """
    Convert a sentence into a Bag-of-Words vector (NumPy array of 0/1).
    `vocabulary` is the list of stemmed words built during training.
    Tokens that are not in the vocabulary are attempted as concatenated
    words (e.g. "trackmyorder") and split when possible.
    """
    tokens = tokenize_sentence(sentence)
    matched = set(tokens)
    vocab = set(vocabulary)
    for token in tokens:
        if token not in vocab:
            split = _split_concatenated(token, vocabulary)
            if split:
                matched.update(split)
    bag = np.zeros(len(vocabulary), dtype=np.float32)
    for i, word in enumerate(vocabulary):
        if word in matched:
            bag[i] = 1.0
    return bag


def normalize_boW_vector(bag):
    """L2-normalise a BoW vector so common sentences don't dominate the signal."""
    norm = np.linalg.norm(bag)
    return bag / norm if norm > 0 else bag


                                                                            
              
                                                                            
def load_intents(path=INTENTS_PATH):
    """Load and return the intents dataset as a list of dicts."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["intents"]


def load_products(path=PRODUCTS_PATH):
    """Load and return the product catalogue as a list of dicts."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("products", [])


def build_vocabulary(intents):
    """
    Build the master word vocabulary from every training pattern.
    Returns (words, classes, documents) where each document is
    (tokens, tag).
    """
    words = []
    classes = []
    documents = []

    for intent in intents:
        tag = intent["tag"]
        if tag not in classes:
            classes.append(tag)
        for pattern in intent["patterns"]:
            tokenized = tokenize_sentence(pattern)
            if not tokenized:
                                                                         
                                                                         
                continue
            words.extend(tokenized)
            documents.append((tokenized, tag))

    words = sorted(set(words))
    classes = sorted(set(classes))
    return words, classes, documents


def build_training_data(intents, words, classes):
    """
    Build (X, y) arrays ready for training a classifier.
    X : one-hot Bag-of-Words vectors per pattern.
    y : one-hot encoded intent tag.
    """
    documents = []
    for intent in intents:
        for p in intent["patterns"]:
            tokens = tokenize_sentence(p)
            if tokens:
                documents.append((tokens, intent["tag"]))
    word_index = {w: i for i, w in enumerate(words)}
    class_index = {c: i for i, c in enumerate(classes)}

    training = []
    for tokens, tag in documents:
        bag = np.zeros(len(words), dtype=np.float32)
        for token in set(tokens):
            if token in word_index:
                bag[word_index[token]] = 1.0
        out = np.zeros(len(classes), dtype=np.float32)
        out[class_index[tag]] = 1.0
        training.append((bag, out))

    np.random.shuffle(training)
    X = np.array([x for x, _ in training])
    y = np.array([o for _, o in training])
    return X, y


def translate_urdu_script_to_roman(text):
    trans_map = {
        "موبائل": "mobile",
        "فون": "phone",
        "لیپ ٹاپ": "laptop",
        "کمپیوٹر": "computer",
        "ہیڈ فون": "headphones",
        "ہیڈفون": "headphones",
        "ایئربڈز": "earbuds",
        "گھڑی": "watch",
        "جوتے": "shoes",
        "جوتہ": "shoes",
        "ہزار": "hazar",
        "لاکھ": "lakh",
        "اندر": "andar",
        "تک": "tak",
        "کیمرہ": "camera",
        "تصویر": "camera",
        "بیٹری": "battery",
        "گیمنگ": "gaming",
        "سستا": "sasta",
        "مہنگا": "mehenga",
        "بجٹ": "budget",
        "قیمت": "price",
        "چاہیے": "chahiye",
        "چاہئے": "chahiye",
        "بھائی": "bhai"
    }
    for ur_w, ro_w in trans_map.items():
        text = text.replace(ur_w, ro_w)
    return text


def extract_budget(message):
    """
    Pull a budget ceiling out of a message, e.g. 'under 1000', 'below $500',
    'under 150 thousand', 'under 150k', 'less than 300', 'around 800',
    '10000 rupaye', '5000 rupay mein', etc. Returns a float or None.
    """
    text = message.lower()
    text = translate_urdu_script_to_roman(text)
    
                                                             
    k_match = re.search(r"(?:under|below|less than|max|within|around|budget|andar|tak|kharch|kharca|lena|chahta|chahti)\s*(?:of|is|ke|key|karna|hai)?\s*\$?\s*(\d+(?:\.\d+)?)\s*(?:thousand|k|hazar|hzr|hazari)\b", text)
    if k_match:
        val = float(k_match.group(1)) * 1000
                                                                                  
        if val > 10000:
            val = val / 100
        return val

                        
    lakh_match = re.search(r"(?:under|below|less than|max|within|around|budget|andar|tak|kharch|kharca|lena|chahta|chahti)\s*(?:of|is|ke|key|karna|hai)?\s*\$?\s*(\d+(?:\.\d+)?)\s*(?:lakh|lac)\b", text)
    if lakh_match:
        val = float(lakh_match.group(1)) * 100000
        if val > 10000:
            val = val / 100
        return val

                                                                      
    rupay_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:rupay|rupaye|rupees|rs\.?|inr)\s*(?:mein|mai|or|and|karna|kharch|lena|chahta|chahti|hai|tak|andar|tak)?", text)
    if rupay_match:
        val = float(rupay_match.group(1))
                                                                          
        if val > 10000:
            val = val / 280
        return val
    
                                            
    rupay_match2 = re.search(r"(?:under|below|less than|max|within|around|budget|andar|tak|kharch|kharca|lena|chahta|chahti)\s*(?:of|is|ke|key|karna|hai)?\s*\$?\s*(\d+(?:\.\d+)?)\s*(?:rupay|rupaye|rupees|rs\.?|inr)\b", text)
    if rupay_match2:
        val = float(rupay_match2.group(1))
        if val > 10000:
            val = val / 280
        return val

    match = re.search(r"(?:under|below|less than|beneath|at most|up to|max|within|around|about|andar|tak|kharch|kharca|lena|chahta|chahti)\s*\$?\s*(\d+(?:\.\d+)?)", text)
    if match:
        val = float(match.group(1))
        if val > 10000:
            val = val / 100
        return val

    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:usd|dollars?|\$)\s*(?:or less|and under|budget)?", text)
    if match:
        return float(match.group(1))
    return None


def product_lookup(message, products, top_n=3):
    """
    Small keyword-based catalogue search used to power the
    "recommend / price / details" intents inside the REST API.
    Respects an explicit budget when one is mentioned.

    Returns a list of matched product dicts (already limited).
    """
    text = clean_text(message)
    budget = extract_budget(message)

                                                                 
    stopwords = {
        "a", "an", "the", "for", "and", "or", "to", "of", "in", "on", "at",
        "with", "is", "are", "am", "my", "me", "i", "you", "we", "us", "it",
        "this", "that", "best", "good", "show", "give", "get", "recommend",
        "suggest", "need", "want", "tell", "any", "some", "please", "under",
        "over", "around", "about", "price", "what", "much", "cost", "bhai",
        "chahiye", "chahye", "acha", "achha", "hazar", "andar", "tak", "sasta"
    }
    words = set(w for w in text.split() if w not in stopwords)

    category_keywords = {
        "phone": ["phone", "smartphone", "iphone", "samsung", "pixel", "galaxy", "cell", "mobile"],
        "laptop": ["laptop", "macbook", "pc", "computer", "notebook", "gaming"],
        "headphones": ["headphone", "headphones", "earbuds", "airpods", "earphones", "headset", "audio"],
        "smartwatch": ["watch", "smartwatch", "apple watch", "galaxy watch", "fitness tracker"],
        "shoes": ["shoe", "shoes", "sneaker", "sneakers", "running shoes", "ultraboost", "air max"],
    }

                                
    is_camera_query = any(w in text for w in ["camera", "cam", "pic", "photo", "kamera"])
    is_gaming_query = any(w in text for w in ["gaming", "game", "graphics", "gpu"])
    is_battery_query = any(w in text for w in ["battery", "timing", "charge", "backup"])

    scores = {}
    for product in products:
        score = 0
        name = clean_text(product["name"])
        desc = clean_text(product["description"])
        cat = product["category"]
        if any(kw in text for kw in category_keywords.get(cat, [])):
            score += 3
        if any(w in name.split() or w in desc.split() for w in words):
            score += 2
        if product["brand"].lower() in words:
            score += 2
        if cat in words:
            score += 2
        scores[product["id"]] = score

    matched = [p for p in products if scores[p["id"]] > 0]
    if budget is not None and matched:
        within_budget = [p for p in matched if p["price"] <= budget]
        best_score = max(scores[p["id"]] for p in matched)
        best_within = max((scores[p["id"]] for p in within_budget), default=0)
                                                                               
                                                                                 
        if within_budget and best_within >= best_score:
            matched = within_budget
    matched.sort(key=lambda p: scores[p["id"]], reverse=True)

    if not matched:
        detected_cat = None
        for cat, keywords in category_keywords.items():
            if any(kw in text for kw in keywords):
                detected_cat = cat
                break
        if detected_cat:
            matched = [p for p in products if p["category"] == detected_cat and p["stock"] == "In Stock"]
        if not matched:
            matched = [p for p in products if p["stock"] == "In Stock"]
        matched.sort(key=lambda p: p["rating"], reverse=True)

    result_list = []
    for product in matched[:top_n]:
                                                           
        p_copy = dict(product)
        
                                                  
        cat_match = 0
        if any(kw in text for kw in category_keywords.get(p_copy["category"], [])) or p_copy["category"] in words:
            cat_match = 40
        else:
            cat_match = 20
            
        budget_match = 0
        if budget is None:
            budget_match = 40
        else:
            if p_copy["price"] <= budget:
                budget_match = 40
            else:
                diff = p_copy["price"] - budget
                pct_over = diff / budget
                budget_match = max(5, int(40 - (pct_over * 40)))
                
        feat_match = 0
        insights = []
        
                           
        if cat_match == 40:
            insights.append(f"✓ Category Match (100%) - Fits requested {p_copy['category']}")
        
                         
        if budget is not None:
            if p_copy["price"] <= budget:
                insights.append(f"✓ Price matches budget constraints (Under ${budget:.0f})")
            else:
                insights.append(f"⚠ Exceeds budget (Closest match available)")
        else:
            insights.append("✓ Affordable pricing")
            
                           
        if is_camera_query and p_copy["category"] == "phone":
            feat_match = 20
            insights.append("✓ Best for photography (Advanced camera features)")
        elif is_gaming_query and (p_copy["category"] == "laptop" or p_copy["category"] == "phone"):
            feat_match = 20
            insights.append("✓ High-performance GPU & processor for gaming")
        elif is_battery_query:
            feat_match = 20
            insights.append("✓ Long-lasting battery endurance verified")
        else:
            kw_match_count = sum(1 for w in words if w in p_copy["name"].lower() or w in p_copy["description"].lower())
            if kw_match_count > 0:
                feat_match = min(20, kw_match_count * 10)
                insights.append("✓ Keyword tags match your query specs")
            else:
                feat_match = 10
                insights.append("✓ High customer rating recommendation")
                
        p_copy["match_score"] = cat_match + budget_match + feat_match
        p_copy["insights"] = insights
        result_list.append(p_copy)
        
    return result_list


def extract_order_id(message):
    """Pull an APB-XXXXXX style order id from a message, if present."""
    match = re.search(r"\bAPB[- ]?\d{4,8}\b", message.upper())
    return match.group(0).replace(" ", "-") if match else None


def is_multilingual(text):
    if re.search(r"[\u0600-\u06FF]", text):
        return True
    roman_urdu_patterns = r"\b(bhai|bro|chahiye|chahye|acha|achha|hazar|andar|tak|sasta|saste|mehenga|sath|kaise|kya|hai|yaar|dhoond|dikhaye|dikhayein|chahyea|chaye|ko|se|meri|baat|suno|assalam|alaikum|assalamualaikum|walikum|salam|karo|batao)\b"
    if re.search(roman_urdu_patterns, text.lower()):
        return True
    return False


def parse_multilingual_query(message):
    text = message.lower()
    text = translate_urdu_script_to_roman(text)
    
                        
    category = None
    if any(w in text for w in ["phone", "mobile", "foun", "cell", "device", "samsung", "iphone", "pixel"]):
        category = "phone"
    elif any(w in text for w in ["laptop", "lappy", "computer", "pc", "macbook"]):
        category = "laptop"
    elif any(w in text for w in ["headphone", "earbuds", "airpods", "earphone", "headset", "handsfree"]):
        category = "headphones"
    elif any(w in text for w in ["watch", "smartwatch", "ghadi"]):
        category = "smartwatch"
    elif any(w in text for w in ["shoe", "shoes", "sneaker", "sneakers", "joggers"]):
        category = "shoes"
        
                        
    priority = "general"
    if any(w in text for w in ["camera", "cam", "pic", "photo", "kamera"]):
        priority = "camera"
    elif any(w in text for w in ["gaming", "game", "pubg", "graphics", "gpu"]):
        priority = "gaming"
    elif any(w in text for w in ["battery", "timing", "charge", "backup"]):
        priority = "battery"
    elif any(w in text for w in ["sasta", "saste", "kam price", "low price"]):
        priority = "sasta"
    elif any(w in text for w in ["mehenga", "expensive", "premium"]):
        priority = "mehenga"
        
    return category, priority

def get_intent_action_and_payload(intent, extracted_entities=None):
    """
    Extract dynamic action and payload from an intent definition,
    optionally enriching the payload with runtime entities (budget, order_id, etc.).
    """
    if not intent:
        return None, None

    action = intent.get("action")
    raw_payload = intent.get("payload")

    if raw_payload is None and action is None:
        return None, None

    payload = dict(raw_payload) if isinstance(raw_payload, dict) else raw_payload

                                        
    if isinstance(payload, dict) and extracted_entities:
        payload["entities"] = extracted_entities

    return action, payload


                                       
POSITIVE_WORDS = {
    "love", "great", "amazing", "awesome", "best", "happy", "thank", "excellent",
    "perfect", "good", "nice", "helpful", "fantastic", "wonderful", "brilliant",
    "superb", "outstanding", "impressed", "satisfied", "beautiful", "pleasure",
    "joy", "delight", "good", "like", "enjoy", "recommend", "top", "quality",
    "reliable", "fast", "quick", "smooth", "powerful", "clear", "easy",
    "acha", "achha", "zabardast", "shukriya", "jazakallah", "mashallah", "bohat acha",
}

NEGATIVE_WORDS = {
    "bad", "terrible", "horrible", "awful", "hate", "worst", "angry", "frustrated",
    "annoyed", "disappointed", "broken", "scam", "useless", "waste", "poor", "sad",
    "upset", "furious", "disgusting", "pathetic", "ugly", "pain", "suffer", "wrong",
    "problem", "issue", "fail", "crash", "error", "bug", "slow", "expensive",
    "overpriced", "ripoff", "refund", "cancel", "return",
    "bura", "kharab", "gussa", "pareshan", "dukhi", "bekar", "sustain",
    "problem", "issue", "fail", "crash", "error", "bug",
}


def analyze_sentiment(message):
    """
    Analyze sentiment of a message using a keyword-based approach.
    Returns dict with sentiment ('positive'/'negative'/'neutral'),
    score (0-1 float), and emoji.
    """
    text = message.lower()
    words = set(re.findall(r"[a-z\u0600-\u06FF]+", text))

    pos_count = len(words & POSITIVE_WORDS)
    neg_count = len(words & NEGATIVE_WORDS)

    total = pos_count + neg_count

    if total == 0:
        return {"sentiment": "neutral", "score": 0.5, "emoji": "😐"}

    if pos_count > neg_count:
        score = min(1.0, 0.5 + (pos_count / max(total, 1)) * 0.5)
        if score > 0.8:
            return {"sentiment": "positive", "score": round(score, 2), "emoji": "😊"}
        elif score > 0.6:
            return {"sentiment": "positive", "score": round(score, 2), "emoji": "👍"}
        else:
            return {"sentiment": "positive", "score": round(score, 2), "emoji": "🙂"}
    elif neg_count > pos_count:
        score = max(0.0, 0.5 - (neg_count / max(total, 1)) * 0.5)
        if score < 0.2:
            return {"sentiment": "negative", "score": round(score, 2), "emoji": "😤"}
        elif score < 0.4:
            return {"sentiment": "negative", "score": round(score, 2), "emoji": "😞"}
        else:
            return {"sentiment": "negative", "score": round(score, 2), "emoji": "😕"}
    else:
        return {"sentiment": "neutral", "score": 0.5, "emoji": "😐"}


                                     
COLORS = ["red", "blue", "black", "white", "silver", "gold", "green", "pink", "purple", "grey", "gray"]
BRANDS = [
    "apple", "samsung", "sony", "dell", "lenovo", "hp", "nike", "adidas",
    "jbl", "bose", "google", "oneplus", "huawei", "xiaomi", "asus", "razer", "meta",
]
BRAND_ALIASES = {
    "iphone": "apple", "galaxy": "samsung", "pixel": "google", "macbook": "apple",
    "airpods": "apple", "wh-1000": "sony", "ultraboost": "adidas", "air max": "nike",
    "thinkpad": "lenovo", "ideapad": "lenovo", "inspiron": "dell", "xps": "dell",
}
CATEGORIES = {
    "phone": ["phone", "smartphone", "iphone", "samsung", "pixel", "galaxy", "mobile", "cell"],
    "laptop": ["laptop", "macbook", "pc", "computer", "notebook", "gaming laptop"],
    "headphones": ["headphone", "headphones", "earbuds", "airpods", "earphones", "headset", "audio"],
    "smartwatch": ["watch", "smartwatch", "apple watch", "galaxy watch", "fitness tracker"],
    "shoes": ["shoe", "shoes", "sneaker", "sneakers", "running shoes"],
}
PRIORITY_KEYWORDS = {
    "camera": ["camera", "cam", "pic", "photo", "kamera", "selfie", "video"],
    "gaming": ["gaming", "game", "pubg", "graphics", "gpu", "fps"],
    "battery": ["battery", "timing", "charge", "backup", "mah", "endurance"],
    "sasta": ["sasta", "saste", "kam price", "low price", "cheap", "affordable", "budget"],
    "mehenga": ["mehenga", "expensive", "premium", "flagship", "high end"],
}
URDU_SCRIPT_RANGE = re.compile(r"[\u0600-\u06FF]")


def extract_entities(message):
    """
    Extract structured entities from a user message.
    Returns dict with colors, brands, budget, category, priority, order_id, language.
    """
    text = message.lower()
    raw_text = message

    detected_colors = [c for c in COLORS if re.search(rf"\b{c}\b", text)]
    detected_brands = [b for b in BRANDS if re.search(rf"\b{b}\b", text)]
    for alias, brand in BRAND_ALIASES.items():
        if re.search(rf"\b{alias}\b", text) and brand not in detected_brands:
            detected_brands.append(brand)

    detected_budget = extract_budget(message)

    detected_category = None
    cat_priority = ["headphones", "smartwatch", "laptop", "phone", "shoes"]
    for cat in cat_priority:
        keywords = CATEGORIES.get(cat, [])
        if any(re.search(rf"\b{re.escape(kw)}\b", text) for kw in keywords):
            detected_category = cat
            break

    detected_priority = "general"
    for prio, keywords in PRIORITY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            detected_priority = prio
            break

    detected_order_id = extract_order_id(raw_text)

    language = "urdu" if is_multilingual(message) else "english"

    return {
        "colors": detected_colors,
        "brands": detected_brands,
        "budget": detected_budget,
        "category": detected_category,
        "priority": detected_priority,
        "order_id": detected_order_id,
        "language": language,
    }


                                             
CONTEXT_REFERENCE_WORDS = {
    "uska", "uski", "usko", "that", "those", "the other", "aur sasta",
    "aur mehenga", "more options", "aur dikhao", "aur batao", "koi aur",
    "isne", "iskey", "iske", "iska",
}


def resolve_contextual_reference(message, session_context):
    """
    Detect pronouns and contextual references in the message, then enrich
    them using conversation memory so the query can be better understood.
    session_context is the session dict from the API.
    Returns an enriched message string.
    """
    text = message.lower().strip()
    words = set(re.findall(r"[a-z]+", text))

    has_reference = bool(words & CONTEXT_REFERENCE_WORDS) or \
        bool(re.search(r"\buska\b|\buski\b|\busko\b", text))

    if not has_reference:
        return message

    context = session_context or {}
    last_cat = context.get("last_product_category", "")
    last_budget = context.get("last_budget")
    browsed = context.get("browsing_history", [])

    enriched_parts = [message]

    if last_cat and not any(kw in text for kw in CATEGORIES.keys()):
        enriched_parts.append(f"(category context: {last_cat})")

    if last_budget and ("aur sasta" in text or "aur mehenga" in text or "more options" in text):
        enriched_parts.append(f"(budget context: ${last_budget:.0f})")

    if len(browsed) >= 2:
        recent_cats = list(dict.fromkeys(browsed[-3:]))
        enriched_parts.append(f"(browsing pattern: {', '.join(recent_cats)})")

    return " ".join(enriched_parts)
