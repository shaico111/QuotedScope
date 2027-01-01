"""Words-only systems: TF-IDF + logistic regression, with the same inputs and outputs as the fine-tuned models.

  "plain"        the message words next to the name of the topic. A linear model then has ONE weight per word for all
                 topics; the topic only moves the starting point.
  "interaction"  the same, plus a copy of the words for every topic, so that a word can weigh differently per topic.

Neither knows where in the message a word stands. Used by notebooks 13 and 14.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix, diags, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from scripts.qs.labels_v2 import ALLOWED, TYPE_OF

LABELS = list(TYPE_OF)
KINDS = ("plain", "interaction")


def vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)


def features(kind: str, words, labels: list[str]):
    """words: TF-IDF rows, one per matter; labels: the topic of each row."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    topic = np.array([[l == x for x in LABELS] for l in labels], float).reshape(len(labels), len(LABELS))
    blocks = [words, csr_matrix(topic)]
    if kind == "interaction":
        blocks += [diags(topic[:, j]) @ words for j in range(len(LABELS))]
    return hstack(blocks).tocsr()


class States:
    """The state of one topic in a message."""

    def __init__(self, kind: str, C: float = 10):
        self.kind, self.words = kind, vectorizer()
        self.model = LogisticRegression(C=C, max_iter=3000, class_weight="balanced")

    def fit(self, texts: list[str], labels: list[str], states: list[str]) -> "States":
        self.model.fit(features(self.kind, self.words.fit_transform(texts), labels), states)
        return self

    def predict(self, texts: list[str], labels: list[str]) -> list[str]:
        """The most probable state among those allowed for the topic, as in the decoding of the fine-tuned models."""
        if not len(texts):
            return []
        p = self.model.predict_proba(features(self.kind, self.words.transform(texts), labels))
        ok = np.array([[s in ALLOWED[TYPE_OF[l]] for s in self.model.classes_] for l in labels])
        return list(self.model.classes_[np.where(ok, p, -1).argmax(1)])


class Topics:
    """Which topics a message raises: one yes/no classifier per topic."""

    def __init__(self, C: float = 10):
        self.C, self.words = C, vectorizer()

    def fit(self, texts: list[str], raised: np.ndarray) -> "Topics":
        x = self.words.fit_transform(texts)
        self.models = [LogisticRegression(C=self.C, max_iter=3000, class_weight="balanced").fit(x, y) for y in raised.T]
        return self

    def predict(self, texts: list[str]) -> np.ndarray:
        x = self.words.transform(texts)
        return np.stack([m.predict_proba(x)[:, 1] for m in self.models], 1)
