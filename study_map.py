from __future__ import annotations

import re
from collections import Counter


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "this",
    "that",
    "from",
    "eine",
    "einer",
    "und",
    "oder",
    "mit",
    "der",
    "die",
    "das",
}


def extract_topics(text: str, limit: int = 12) -> list[str]:
    tokens = re.findall(r"[A-Za-zA-Z0-9_]{4,}", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS and not t.isdigit()]
    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(limit)]


def build_study_map(text: str) -> dict[str, list[str]]:
    topics = extract_topics(text, limit=15)
    grouped = {"core": topics[:5], "supporting": topics[5:10], "extra": topics[10:15]}
    return grouped
