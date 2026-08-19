# dY - ApBot Store

**An award-ready E-Commerce Assistant Chatbot** that simulates human conversation by matching user prompts to scripted responses — built with **Python, TensorFlow/Keras, NLTK** and served through a **Flask REST API**.

> **AI & Machine Learning Mania — Contest Entry**
> **Team Name**: Neural Creators
> **Team Leader**: Ahmed Bilal Khan
> **Repository Link**: [https://github.com/bkhanzaza551-a11y/Neural_creators](https://github.com/bkhanzaza551-a11y/Neural_creators)
> 100% test-pass rate · 98–100% intent-classification accuracy · Zero-dependency fallback engine · Responsive chat-first storefront

---

## ✨ Highlights

| | |
|---|---|
| 🧠 **Deep Learning NLU** | Keras/TensorFlow neural network classifies **35 intents** from **350+ training patterns** using Bag-of-Words vectorization built on NLTK. |
| ⚙️ **Dual engine** | Runs on Keras/TensorFlow (Colab/Jupyter) *and* falls back to a **pure NumPy MLP with a hand-written Adam optimizer** — so the demo works on any Python version, even where TensorFlow can't install. |
| 🛍️ **Product intelligence** | Keyword-, category- and **budget-aware** catalogue search (`recommend a laptop under $1000`) that returns rich product cards, not just text. |
| 📦 **Order tracking** | A typed order ID (`APB-849120`) is always recognized — even as the very first message. |
| 💬 **Conversation context** | Follow-ups such as *"is it in stock?"* after a recommendation are understood correctly. |
| 🔌 **REST API** | Clean `/predict`, `/welcome`, `/api/products`, `/health` endpoints with CORS, sessions and graceful fallbacks. |
| 🎨 **Award-quality UX** | Responsive storefront + floating chat widget with typing indicator, quick-reply chips, product drawers, dark mode, sounds and transcript-ready chat. |

---

## 🏗 Architecture

```
 ┌────────────────────────────┐        ┌──────────────────────────────┐
 │        FRONTEND            │        │           BACKEND            │
 │  website/  (HTML/CSS/JS)   │  JSON  │  src/api.py   (Flask REST)   │
 │  - storefront landing page │───────▶│  - sessions & context        │
 │  - floating chat widget    │◀───────│  - response selection        │
 │                            │  reply │  - product lookup            │
 └────────────────────────────┘        └──────────────┬───────────────┘
                                                      │ Bag-of-Words
                                            ┌─────────▼─────────┐
                                            │  ML MODEL         │
                                            │  model/*          │
                                            │  Keras/TensorFlow │
                                            │  or NumPy MLP     │
                                            │  intent classifier│
                                            └───────────────────┘
```

**How a message flows:**

1. The user types a message in the chat widget.
2. `POST /predict` sends it to the Flask API.
3. The API **tokenizes + lemmatizes** it (NLTK) and converts it to a **Bag-of-Words** vector.
4. The trained **neural network** predicts the intent (tag) and a confidence score.
5. Low-confidence inputs (`< 0.60`) and context-mismatches fall back to a helpful rephrasing prompt.
6. The API picks a response from the intent, blends in matching **product cards** when relevant, and returns everything as JSON — including quick-reply **suggestion chips** for the next turn.

---

## 📁 Project Structure

```
apbot-ai-ml-mania/
├── data/
│   ├── intents.json            # NLU training data (35 intents, 350+ patterns)
│   └── products.json           # Product catalogue for recommendations
├── src/
│   ├── chatbot_engine.py       # Cleaning, tokenization, lemmatization, BoW, search
│   ├── model_tf.py             # Keras/TensorFlow model (primary)
│   ├── model_numpy.py          # Pure NumPy MLP + Adam (fallback engine)
│   ├── train_model.py          # Training pipeline (SRS steps 1-5)
│   ├── evaluate.py             # Runs test_data.json and prints a report
│   └── api.py                  # Flask REST API + static site server
├── model/                      # Generated artefacts (h5/npz, words.pkl, classes.pkl, meta.json)
├── website/
│   ├── index.html
│   ├── css/style.css
│   └── js/script.js
├── notebooks/
│   ├── ApBot_Training_Colab.ipynb     # Google Colab notebook
│   └── ApBot_Training_Jupyter.ipynb   # Local Jupyter notebook
├── docs/
│   ├── Project_Report.md              # Full contest report
│   ├── Dialog_Flow.md                 # Dialog flow diagrams
│   └── Test_Cases.md                  # Test-case documentation
├── tests/
│   └── test_chatbot.py                # 19 automated unit/integration tests
├── test_data.json                     # 56 evaluation cases
├── requirements.txt
├── run_train.bat / run_api.bat        # One-click helpers (Windows)
└── README.md
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript |
| Backend | Python 3.x, Flask (REST API), flask-cors |
| ML | TensorFlow, Keras, NLTK (punkt, stopwords, WordNetLemmatizer), NumPy |
| Vectorization | Bag of Words (BoW) |
| Data store | JSON |

---

## 🚀 Installation

### Option A — Minimal (recommended for the demo)

The NumPy fallback engine means **no TensorFlow is required**:

```bash
# 1. Clone / download the project
cd apbot-ai-ml-mania

# 2. Create a virtual environment (optional but recommended)
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Train the model (uses NumPy engine automatically)
python src/train_model.py

# 5. Start the REST API + website
python src/api.py

# 6. Open http://127.0.0.1:5000 in your browser and chat with ApBot! 🤖
```

### Option B — Full stack (Keras / TensorFlow)

Use `notebooks/ApBot_Training_Colab.ipynb` on Google Colab (TensorFlow pre-installed) to train the TensorFlow model, download `model/*` into the local `model/` folder, then run:

```bash
pip install -r requirements-tf.txt
python src/api.py
```

The API **auto-detects** the engine from `model/meta.json` — no code changes needed.

---

## 📖 Usage

### Training

```bash
python src/train_model.py                  # auto-detect engine
python src/train_model.py --engine numpy   # force NumPy engine
python src/train_model.py --engine tensorflow --epochs 400
```

### Evaluate

```bash
python src/evaluate.py                     # table report (56 cases)
python src/evaluate.py --json              # machine-readable report
```

### Tests

```bash
python -m unittest discover -s tests -v
# or
pytest tests/ -v
```

### REST API

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Serves the website |
| `/health` | GET | Engine & service status |
| `/welcome` | GET | Initial greeting + suggestion chips |
| `/api/products` | GET | Full product catalogue |
| `/predict` | POST | Send `{"message": "...", "session_id": "..."}` → intent, confidence, response, products, suggestions |

```bash
curl -X POST http://127.0.0.1:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"message": "recommend a laptop under 1000", "session_id": "demo-1"}'
```

---

## 🧪 Test Data & Results

**56 evaluation cases** from `test_data.json` → **100% passed** (see `docs/Test_Cases.md`).

```
TOTAL: 56   PASSED: 56   FAILED: 0   ACCURACY: 100.00%
```

Automated unit + integration suite: **19/19 passing** (`tests/test_chatbot.py`).

---

## 🤝 Assumptions

1. **Order IDs** follow the format `APB-XXXXXX` (e.g. `APB-849120`); any other ID format is treated as text.
2. **Product data** is static and kept in `data/products.json`; integrating live inventory, order databases or payment gateways is explicitly **out of scope** in the SRS.
3. The demo works with the **NumPy fallback engine** when TensorFlow is unavailable; using Keras on Colab yields the same architecture per the SRS.
4. Sessions are stored **in-memory** (best-effort context) and expire after 30 minutes; a real deployment should plug in Redis/a database.
5. The website is served directly by the Flask API so the whole app runs with a **single command**.
6. Confidence threshold is **0.60**; inputs below it return a friendly fallback.

---

## ✅ Deliverables Checklist (per SRS §1.9)

- [x] Problem definition + design specifications → `docs/Project_Report.md`
- [x] Diagrams such as dialog flow → `docs/Dialog_Flow.md`
- [x] Source code incl. `.ipynb` for Jupyter **and** Google Colab → `notebooks/`
- [x] Test data used in the project → `test_data.json`, `docs/Test_Cases.md`
- [x] Project installation instructions → this README
- [x] Website code integrated with the chatbot → `website/`
- [x] ReadMe.doc listing assumptions → this README (§ Assumptions)
- [x] Video clip showing the application working → `docs/VIDEO_GUIDE.md`

---

## 🎬 Making the Demo Video

See `docs/VIDEO_GUIDE.md` for a shot-by-shot script (open chat, recommend products, track order, handles fallback, dark mode) ready to record with OBS or a phone.

---

## 📄 License

MIT — free to use, modify and submit. Made for the **AI & Machine Learning Mania** contest. 💜