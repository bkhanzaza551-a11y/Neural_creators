"""Generate the ApBot Jupyter + Google Colab notebooks (.ipynb)."""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
NB_DIR = os.path.join(ROOT, "..", "notebooks")


def md(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(True)}


def code(source):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": source.splitlines(True)}


INTRO = """# 🤖 ApBot — AI & Machine Learning Mania

### An E-Commerce Assistant Chatbot built with **TensorFlow / Keras + NLTK**

ApBot simulates human conversation by matching user prompts to scripted responses.
It is trained on an **intents dataset** (`intents.json`) containing categories
(intents), patterns, and corresponding responses.

> **The development phase (per the SRS):**
> 1. Preparing the NLU training data
> 2. Defining the NLU model configuration
> 3. Compiling and fitting the model
> 4. Testing the model
> 5. Integrating the Chatbot with the Website

---

## 📚 Project Structure

| Path | Purpose |
|------|---------|
| `data/intents.json` | NLU training data (35 intents, 350+ patterns) |
| `data/products.json` | Product catalogue for recommendations |
| `src/chatbot_engine.py` | Tokenization, lemmatization, Bag-of-Words |
| `src/model_tf.py` | Keras / TensorFlow neural network |
| `src/model_numpy.py` | Pure NumPy neural net (fallback engine) |
| `src/train_model.py` | Training pipeline |
| `src/api.py` | Flask REST API serving the chatbot |
| `website/` | Front-end (HTML / CSS / JS) chat widget |

---

## ⚙️ Step 1 — Setup

If you run this notebook on **Google Colab**, TensorFlow and NLTK are already
available. We only need to make sure the NLTK corpora (`punkt_tab`,
`stopwords`, `wordnet`) are downloaded and the dataset files are accessible."""

SETUP_CODE = """# ----------------------------------------------------------------
# 1.1  Install any missing packages (Colab already has TensorFlow)
# ----------------------------------------------------------------
!pip install -q nltk flask

# ----------------------------------------------------------------
# 1.2  Download the NLTK corpora used for tokenization & lemmatization
# ----------------------------------------------------------------
import nltk, os, warnings
warnings.filterwarnings("ignore")

os.environ["NLTK_ALLOW_PROXIED_URLOPEN"] = "1"
for pkg in ["punkt_tab", "punkt", "stopwords", "wordnet"]:
    try:
        nltk.download(pkg, quiet=True)
    except Exception:
        pass
print("NLTK resources ready.")"""

DATA_CODE = """# ----------------------------------------------------------------
# 1.3  Load the training dataset (data/intents.json)
#
# Google Colab:  open the FILES panel on the left and **upload** the
#                project's data/intents.json file into this folder,
#                then run this cell.
# Local Jupyter: make sure you run the notebook from the project root
#                so data/intents.json is found automatically.
# ----------------------------------------------------------------
import json, pathlib

path = pathlib.Path("data/intents.json")
if not path.exists():
    path = pathlib.Path("intents.json")

with open(path, "r", encoding="utf-8") as f:
    intents = json.load(f)["intents"]

print(f"Loaded {path} with {len(intents)} intents.")"""

IMPORTS_CODE = """# ----------------------------------------------------------------
# 2.1  Imports
# ----------------------------------------------------------------
import json
import pickle
import random
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.optimizers import Adam

from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

lemmatizer = WordNetLemmatizer()
IGNORE_LETTERS = "?!.,;:'\\""

print("TensorFlow version:", tf.__version__)"""

PREPROCESS_CODE = """# ----------------------------------------------------------------
# 2.2  Preprocessing: tokenize + lemmatize every pattern
# ----------------------------------------------------------------
words, classes, documents = [], [], []

for intent in intents:
    for pattern in intent["patterns"]:
        tokenized = word_tokenize(pattern.lower())
        for token in tokenized:
            if token not in IGNORE_LETTERS:
                words.append(lemmatizer.lemmatize(token))

        documents.append((tokenized, intent["tag"]))
        if intent["tag"] not in classes:
            classes.append(intent["tag"])

words = sorted(set(words))
classes = sorted(classes)
print(f"Vocabulary size : {len(words)}")
print(f"Classes (intents): {len(classes)}")
print(f"Training patterns : {len(documents)}")
print("\\nFirst 20 vocabulary words:", words[:20])"""

BOW_CODE = """# ----------------------------------------------------------------
# 2.3  Word vectorization using Bag of Words (BoW)
# ----------------------------------------------------------------
def bag_of_words(sentence, vocabulary):
    sentence_words = [lemmatizer.lemmatize(w.lower()) for w in word_tokenize(sentence)]
    bag = np.zeros(len(vocabulary), dtype=np.float32)
    for i, w in enumerate(vocabulary):
        if w in sentence_words:
            bag[i] = 1.0
    return bag

def build_training_data(intents, words, classes, ignore_letters):
    word_index = {w: i for i, w in enumerate(words)}
    class_index = {c: i for i, c in enumerate(classes)}
    training = []
    for intent in intents:
        for pattern in intent["patterns"]:
            bag = bag_of_words(pattern, words)
            out = np.zeros(len(classes), dtype=np.float32)
            out[class_index[intent["tag"]]] = 1.0
            training.append((bag, out))
    random.shuffle(training)
    X = np.array([t[0] for t in training])
    y = np.array([t[1] for t in training])
    return X, y

X, y = build_training_data(intents, words, classes, IGNORE_LETTERS)
print("Input matrix  X:", X.shape, "(patterns x vocabulary)")
print("Label matrix  y:", y.shape, "(patterns x classes)")"""

MODEL_CODE = """# ----------------------------------------------------------------
# 3.1  Define the NLU model configuration (Keras Sequential)
# ----------------------------------------------------------------
model = keras.Sequential([
    keras.layers.Input(shape=(len(words),)),
    keras.layers.Dense(128, activation="relu"),
    keras.layers.Dropout(0.5),
    keras.layers.Dense(64, activation="relu"),
    keras.layers.Dropout(0.5),
    keras.layers.Dense(len(classes), activation="softmax"),
])

model.compile(
    optimizer=Adam(learning_rate=0.001),
    loss="categorical_crossentropy",
    metrics=["accuracy"],
)

model.summary()"""

FIT_CODE = """# ----------------------------------------------------------------
# 3.2  Compile and fit the model
# ----------------------------------------------------------------
EPOCHS = 300
BATCH_SIZE = 8

history = model.fit(
    X, y,
    epochs=EPOCHS,
    batch_size=BATCH_SIZE,
    validation_split=0.2,
    verbose=1,
)

final_acc = history.history["accuracy"][-1]
val_acc = history.history["val_accuracy"][-1]
print(f"\\nFinal training accuracy   : {final_acc:.4f}")
print(f"Final validation accuracy : {val_acc:.4f}")"""

PLOT_CODE = """# ----------------------------------------------------------------
# 3.3  Visualize the training curves
# ----------------------------------------------------------------
import matplotlib.pyplot as plt

fig, ax = plt.subplots(1, 2, figsize=(12, 4))

ax[0].plot(history.history["accuracy"], label="train")
ax[0].plot(history.history["val_accuracy"], label="validation")
ax[0].set_title("Model accuracy")
ax[0].set_xlabel("Epoch")
ax[0].set_ylabel("Accuracy")
ax[0].legend()

ax[1].plot(history.history["loss"], label="train")
ax[1].plot(history.history["val_loss"], label="validation")
ax[1].set_title("Model loss")
ax[1].set_xlabel("Epoch")
ax[1].set_ylabel("Loss")
ax[1].legend()

plt.tight_layout()
plt.show()"""

SAVE_CODE = """# ----------------------------------------------------------------
# 3.4  Save the model and artefacts
# ----------------------------------------------------------------
import os, pickle
os.makedirs("model", exist_ok=True)

model.save("model/chatbot_model.h5")

with open("model/words.pkl", "wb") as f:
    pickle.dump(words, f)
with open("model/classes.pkl", "wb") as f:
    pickle.dump(classes, f)

meta = {
    "engine": "tensorflow",
    "vocab_size": len(words),
    "num_classes": len(classes),
    "words": words,
    "classes": classes,
    "best_accuracy": {"train": final_acc, "val": val_acc},
}
with open("model/meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2)

print("Artefacts saved to model/:")
for name in sorted(os.listdir("model")):
    print("  -", name)"""

TEST_CODE = """# ----------------------------------------------------------------
# 4.1  Test the model on unseen (manual) inputs
# ----------------------------------------------------------------
def predict(sentence):
    bow = bag_of_words(sentence, words)
    prob = model.predict(bow[None, :], verbose=0)[0]
    idx = int(np.argmax(prob))
    return classes[idx], float(prob[idx])

tests = [
    "Hi there",
    "track my order",
    "APB-849120",
    "do you have any discounts",
    "recommend a laptop under 1000",
    "what is the shipping cost",
    "I want a refund",
    "what payment methods do you accept",
    "tell me a joke",
    "complete gibberish xyzq",
]
print(f"{'User input':42s} -> {'Predicted intent':22s} {'Confidence'}")
print("-" * 80)
for t in tests:
    tag, prob = predict(t)
    print(f"{t:42s} -> {tag:22s} {prob:.3f}")"""

DOWNLOAD_CODE = """# ----------------------------------------------------------------
# 4.2  Download the trained artefacts for local / server deployment
# ----------------------------------------------------------------
from google.colab import files
import glob

files.download("model/chatbot_model.h5")
files.download("model/words.pkl")
files.download("model/classes.pkl")
files.download("model/meta.json")

print('''
Next steps:
  1. Copy these artefacts into the project  model/  folder.
  2. Run the REST API locally:
        pip install flask flask-cors nltk
        python src/api.py
  3. Open http://127.0.0.1:5000 in your browser and chat with ApBot!''')"""


def build(extra_markdown=()):
    cells = [
        md(INTRO),
        md(extra_markdown[0]) if extra_markdown else md("# ✅ Setup"),
        code(SETUP_CODE),
        code(DATA_CODE),
        md("# 🧹 Step 2 — Natural Language Understanding (NLU)"),
        code(IMPORTS_CODE),
        code(PREPROCESS_CODE),
        code(BOW_CODE),
        md("# 🧠 Step 3 — Model Configuration, Compilation & Fitting"),
        code(MODEL_CODE),
        code(FIT_CODE),
        code(PLOT_CODE),
        code(SAVE_CODE),
        md("# 🧪 Step 4 — Testing the Model"),
        code(TEST_CODE),
        code(DOWNLOAD_CODE),
        md(extra_markdown[1]) if len(extra_markdown) > 1 else md("# ✅ Done — the model is trained!"),
    ]
    return {"cells": cells, "metadata": {
        "colab": {"provenance": [], "name": "ApBot_Model_Training.ipynb"},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python", "version": "3.10.12"},
    }, "nbformat": 4, "nbformat_minor": 0}


os.makedirs(NB_DIR, exist_ok=True)

colab_extra = (
    "# 🚀 Step 1 — Google Colab setup\n\nThis notebook was designed to run on **Google Colab** "
    "(TensorFlow pre-installed). Open it in Colab via:\n\n"
    "```\nFile > Upload notebook > ApBot_Training_Colab.ipynb\n```\n\n"
    "Then run the cells in order. The final cells let you download the trained "
    "artefacts (`chatbot_model.h5`, `words.pkl`, `classes.pkl`, `meta.json`) "
    "and drop them into your local project's `model/` folder.",
    "# 🏁 Conclusion\n\nYou have now trained and exported a production-ready "
    "intent classifier. Integrate it by running `src/api.py`, then open the "
    "website and chat with ApBot!\n\nHappy hacking! 🤖",
)

with open(os.path.join(NB_DIR, "ApBot_Training_Colab.ipynb"), "w", encoding="utf-8") as f:
    json.dump(build(colab_extra), f, indent=1)

with open(os.path.join(NB_DIR, "ApBot_Training_Jupyter.ipynb"), "w", encoding="utf-8") as f:
    json.dump(build(), f, indent=1)

print("Notebooks written to", NB_DIR)
