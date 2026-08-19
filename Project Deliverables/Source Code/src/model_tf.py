"""
ApBot - TensorFlow / Keras engine (primary, as per the SRS).

This is the model defined by the project specification:
  Input  : Bag-of-Words vector (len(vocabulary))
  Hidden : 128 units (ReLU) -> Dropout 0.5
  Hidden : 64 units  (ReLU) -> Dropout 0.5
  Output : softmax over intent classes
  Loss   : categorical cross-entropy, optimiser Adam

TensorFlow may be unavailable on very new Python versions; the training
script auto-falls-back to the pure NumPy engine in that case. On Google
Colab / Jupyter (see notebooks/) this Keras engine is always used.

Artifacts saved:
    model/chatbot_model.h5  -> Keras model
    model/meta.json         -> engine metadata
"""

import os

from chatbot_engine import MODEL_DIR


def build_model(input_size, output_size):
    import tensorflow as tf
    from tensorflow import keras

    model = keras.Sequential([
        keras.layers.Input(shape=(input_size,)),
        keras.layers.Dense(128, activation="relu"),
        keras.layers.Dropout(0.5),
        keras.layers.Dense(64, activation="relu"),
        keras.layers.Dropout(0.5),
        keras.layers.Dense(output_size, activation="softmax"),
    ])
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


class TensorFlowModel:
    """Thin wrapper so the API can treat Keras and NumPy engines identically."""

    def __init__(self, model=None):
        self.model = model

    def predict(self, X):
        import numpy as np
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        return self.model.predict(X, verbose=0)

    def predict_label(self, X, classes):
        prob = self.predict(X)[0]
        index = int(prob.argmax())
        return classes[index], float(prob[index]), prob.tolist()

    def save(self, path):
        self.model.save(path)

    @classmethod
    def load(cls, path):
        import tensorflow as tf
        return cls(tf.keras.models.load_model(path))


def train_tf(X, y, epochs=300, batch_size=8, verbose=1):
    """Compile and fit the Keras model, returning (model, history)."""
    model = build_model(X.shape[1], y.shape[1])
    history = model.fit(
        X, y,
        epochs=epochs,
        batch_size=batch_size,
        validation_split=0.2,
        verbose=verbose,
    )
    return model, history


def save_tf_model(model, words, classes, accuracies=None):
    """Save the Keras model and engine metadata."""
    os.makedirs(MODEL_DIR, exist_ok=True)
    model.save(os.path.join(MODEL_DIR, "chatbot_model.h5"))
    import json
    meta = {
        "engine": "tensorflow",
        "vocab_size": len(words),
        "num_classes": len(classes),
        "words": words,
        "classes": classes,
        "best_accuracy": accuracies,
    }
    with open(os.path.join(MODEL_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[TF] Model saved to {os.path.join(MODEL_DIR, 'chatbot_model.h5')}")
