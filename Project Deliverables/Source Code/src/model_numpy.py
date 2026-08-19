"""
ApBot - Pure NumPy neural network (fallback engine).

Implements a fully-connected 3-layer MLP (128 -> 64 -> num_classes) with
ReLU activations, softmax output, cross-entropy loss and the Adam
optimizer - written from scratch with NumPy only.

This gives the project a zero-dependency execution path (runs even where
TensorFlow cannot be installed, e.g. Python 3.14) while the Keras engine
in `model_tf.py` is used on Google Colab / Jupyter.

Artifacts saved:
    model/chatbot_model.npz   -> weights & biases
    model/meta.json           -> engine metadata
"""

import json
import os

import numpy as np

from chatbot_engine import MODEL_DIR


class NumpyNeuralNet:
    """Two-hidden-layer MLP with Adam optimisation, implemented in NumPy."""

    def __init__(self, input_size, hidden1=128, hidden2=64, output_size=2, seed=42):
        rng = np.random.RandomState(seed)
        self.input_size = input_size
        self.hidden1 = hidden1
        self.hidden2 = hidden2
        self.output_size = output_size

                                                     
        self.W1 = rng.randn(input_size, hidden1) * np.sqrt(2.0 / input_size)
        self.b1 = np.zeros(hidden1)
        self.W2 = rng.randn(hidden1, hidden2) * np.sqrt(2.0 / hidden1)
        self.b2 = np.zeros(hidden2)
        self.W3 = rng.randn(hidden2, output_size) * np.sqrt(2.0 / hidden2)
        self.b3 = np.zeros(output_size)

                    
        self.m = [np.zeros_like(self.W1), np.zeros_like(self.W2), np.zeros_like(self.W3),
                  np.zeros_like(self.b1), np.zeros_like(self.b2), np.zeros_like(self.b3)]
        self.v = [np.zeros_like(p) for p in self.m]
        self.t = 0

                                                                        
    def forward(self, X):
        self.z1 = X @ self.W1 + self.b1
        self.a1 = np.maximum(self.z1, 0)
        self.z2 = self.a1 @ self.W2 + self.b2
        self.a2 = np.maximum(self.z2, 0)
        self.z3 = self.a2 @ self.W3 + self.b3
        z_max = self.z3.max(axis=1, keepdims=True)
        exp = np.exp(self.z3 - z_max)
        self.probs = exp / exp.sum(axis=1, keepdims=True)
        return self.probs

    def predict(self, X):
        """Return class probabilities for a single vector or batch."""
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        return self.forward(X)

    def predict_label(self, X, classes):
        prob = self.predict(X)[0]
        index = int(np.argmax(prob))
        return classes[index], float(prob[index]), prob.tolist()

                                                                        
    def loss(self, X, y_onehot):
        probs = self.forward(X)
        eps = 1e-12
        return -np.mean(np.sum(y_onehot * np.log(probs + eps), axis=1))

    def accuracy(self, X, y_onehot):
        preds = np.argmax(self.forward(X), axis=1)
        labels = np.argmax(y_onehot, axis=1)
        return float(np.mean(preds == labels))

    def _backward(self, X, y_onehot):
        m = X.shape[0]
        dz3 = self.probs - y_onehot
        dW3 = self.a2.T @ dz3 / m
        db3 = dz3.sum(axis=0) / m
        da2 = dz3 @ self.W3.T
        dz2 = da2 * (self.a2 > 0)
        dW2 = self.a1.T @ dz2 / m
        db2 = dz2.sum(axis=0) / m
        da1 = dz2 @ self.W2.T
        dz1 = da1 * (self.a1 > 0)
        dW1 = X.T @ dz1 / m
        db1 = dz1.sum(axis=0) / m
        return [dW1, dW2, dW3, db1, db2, db3]

    def _adam_update(self, grads, lr=0.001, beta1=0.9, beta2=0.999, eps=1e-8):
        params = [self.W1, self.W2, self.W3, self.b1, self.b2, self.b3]
        self.t += 1
        for i, (param, grad) in enumerate(zip(params, grads)):
            self.m[i] = beta1 * self.m[i] + (1 - beta1) * grad
            self.v[i] = beta2 * self.v[i] + (1 - beta2) * (grad ** 2)
            m_hat = self.m[i] / (1 - beta1 ** self.t)
            v_hat = self.v[i] / (1 - beta2 ** self.t)
            param -= lr * m_hat / (np.sqrt(v_hat) + eps)

    def train(self, X, y, epochs=500, batch_size=64, lr=0.001, verbose=True):
        """Mini-batch Adam training. Returns a dict of history."""
        n = X.shape[0]
        history = {"loss": [], "accuracy": []}
        for epoch in range(1, epochs + 1):
            perm = np.random.permutation(n)
            for start in range(0, n, batch_size):
                idx = perm[start:start + batch_size]
                Xb, yb = X[idx], y[idx]
                self.forward(Xb)
                grads = self._backward(Xb, yb)
                self._adam_update(grads, lr=lr)

            if epoch % 10 == 0 or epoch == 1 or epoch == epochs:
                loss = self.loss(X, y)
                acc = self.accuracy(X, y)
                history["loss"].append(loss)
                history["accuracy"].append(acc)
                if verbose:
                    print(f"  epoch {epoch:4d}/{epochs}  loss {loss:.4f}  accuracy {acc:.4f}")
        return history

                                                                        
    def save(self, path):
        np.savez_compressed(
            path,
            W1=self.W1, b1=self.b1, W2=self.W2, b2=self.b2, W3=self.W3, b3=self.b3,
            input_size=self.input_size, output_size=self.output_size,
        )

    @classmethod
    def load(cls, path):
        data = np.load(path, allow_pickle=True)
        net = cls(int(data["input_size"]), output_size=int(data["output_size"]))
        net.W1, net.b1 = data["W1"], data["b1"]
        net.W2, net.b2 = data["W2"], data["b2"]
        net.W3, net.b3 = data["W3"], data["b3"]
        return net


def save_meta(engine, words, classes, accuracies=None):
    """Write engine metadata consumed by the API loader."""
    meta = {
        "engine": engine,
        "vocab_size": len(words),
        "num_classes": len(classes),
        "words": words,
        "classes": classes,
        "best_accuracy": accuracies,
    }
    with open(os.path.join(MODEL_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)


def load_meta():
    with open(os.path.join(MODEL_DIR, "meta.json"), "r", encoding="utf-8") as f:
        return json.load(f)
