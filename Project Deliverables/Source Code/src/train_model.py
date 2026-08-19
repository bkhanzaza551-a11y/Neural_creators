"""
ApBot - Training pipeline.

Steps (mirrors the SRS development phase):
  1. Prepare the NLU training data (data/intents.json)
  2. Build the BoW vocabulary & one-hot training arrays
  3. Define the model (Keras/TensorFlow primary, NumPy fallback)
  4. Compile & fit
  5. Evaluate + save artefacts (model, words.pkl, classes.pkl, meta.json)

Usage:
    python train_model.py
    python train_model.py --engine numpy     # force the NumPy engine
    python train_model.py --epochs 400
"""

import argparse
import os
import pickle
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

from chatbot_engine import (              
    MODEL_DIR,
    build_training_data,
    build_vocabulary,
    load_intents,
)
from model_numpy import NumpyNeuralNet, save_meta              


def model_available(engine):
    if engine == "numpy":
        return True
    try:
        import tensorflow as tf              
        return True
    except Exception:
        return False


def train(engine="auto", epochs=300, seed=42, verbose=True):
    """Train the model and return (model, words, classes, meta)."""
    random.seed(seed)
    np.random.seed(seed)

    if verbose:
        print("=" * 64)
        print("  ApBot  ::  AI & Machine Learning Mania  ::  Model Training")
        print("=" * 64)

                                  
    intents = load_intents()
    if verbose:
        print(f"\n[1/5] Loaded {len(intents)} intents from data/intents.json")

                                           
    words, classes, documents = build_vocabulary(intents)
    X, y = build_training_data(intents, words, classes)
    if verbose:
        print(f"[2/5] Vocabulary: {len(words)} words | Classes: {len(classes)} | "
              f"Patterns: {X.shape[0]}")

                                 
    if engine == "numpy":
        chosen_engine = "numpy"
    elif engine == "tensorflow":
        chosen_engine = "tensorflow" if model_available("tensorflow") else None
        if chosen_engine is None:
            if verbose:
                print("\n[!] TensorFlow is not installed on this machine. Falling back to NumPy.")
            chosen_engine = "numpy"
    else:        
        chosen_engine = "tensorflow" if model_available("tensorflow") else "numpy"
    
    if verbose:
        print(f"[3/5] Backend engine: {chosen_engine.upper()}")

    os.makedirs(MODEL_DIR, exist_ok=True)

    if chosen_engine == "tensorflow":
        from model_tf import train_tf, save_tf_model, TensorFlowModel
        if verbose:
            print("[4/5] Compiling & fitting the Keras model ...")
        raw_model, history = train_tf(X, y, epochs=epochs)
        acc = float(history.history["accuracy"][-1])
        val_acc = float(history.history.get("val_accuracy", [0])[-1])
        if verbose:
            print(f"[5/5] Final accuracy: {acc:.4f} | Validation accuracy: {val_acc:.4f}")
        save_tf_model(raw_model, words, classes, accuracies={"train": acc, "val": val_acc})
        model = TensorFlowModel(raw_model)
    else:
        if verbose:
            print("[4/5] Compiling & fitting the NumPy MLP (Adam) ...")
        net = NumpyNeuralNet(input_size=len(words), output_size=len(classes), seed=seed)
        history = net.train(X, y, epochs=epochs, verbose=verbose)
        acc = float(history["accuracy"][-1])
        if verbose:
            print(f"[5/5] Final accuracy: {acc:.4f}")
        net.save(os.path.join(MODEL_DIR, "chatbot_model.npz"))
        save_meta("numpy", words, classes, accuracies={"train": acc})
        model = net

                           
    with open(os.path.join(MODEL_DIR, "words.pkl"), "wb") as f:
        pickle.dump(words, f)
    with open(os.path.join(MODEL_DIR, "classes.pkl"), "wb") as f:
        pickle.dump(classes, f)

    if verbose:
        print("\nModel artefacts written to model/")
        for name in sorted(os.listdir(MODEL_DIR)):
            print(f"   - {name}")

    return model, words, classes, {"engine": chosen_engine, "accuracy": acc}


def main():
    parser = argparse.ArgumentParser(description="Train the ApBot intent classifier.")
    parser.add_argument("--engine", choices=["auto", "tensorflow", "numpy"], default="auto",
                        help="Which backend to use (default: auto-detect).")
    parser.add_argument("--epochs", type=int, default=300, help="Training epochs.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    train(engine=args.engine, epochs=args.epochs, seed=args.seed, verbose=True)


if __name__ == "__main__":
    main()
