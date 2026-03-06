import math
import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def embed_text(text: str, dim: int = 384) -> list[float]:
    tokens = tokenize(text)
    if not tokens:
        return [0.0] * dim

    counts = Counter(tokens)
    vector = [0.0] * dim
    for token, freq in counts.items():
        index = hash(token) % dim
        vector[index] += float(freq)

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def embed_many(texts: list[str], dim: int = 384) -> list[list[float]]:
    return [embed_text(text, dim=dim) for text in texts]
