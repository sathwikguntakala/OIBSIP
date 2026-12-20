"""
A tiny local knowledge base for general-knowledge questions.

This avoids any external QA dependency. ``answer`` does a simple keyword lookup
over a small built-in dictionary (extendable). It returns ``None`` when nothing
matches so the caller can fall back to a web search.

Author: Sathwik Guntakala
"""

import re

KNOWLEDGE_BASE = {
    "python": "Python is a high-level, general-purpose programming language "
              "known for its readable syntax.",
    "oasis infobyte": "Oasis Infobyte runs a student internship program "
                      "(OIBSIP) with hands-on project tasks.",
    "speech recognition": "Speech recognition converts spoken audio into text, "
                          "often using an online service.",
    "smtp": "SMTP (Simple Mail Transfer Protocol) is the standard protocol for "
            "sending email between servers.",
    "http": "HTTP is the protocol web browsers use to request pages and data "
            "from web servers.",
    "sql": "SQL (Structured Query Language) is used to query and manage data in "
           "relational databases.",
}

_STOPWORDS = {
    "what", "is", "a", "an", "the", "who", "when", "where", "why", "how",
    "tell", "me", "about", "define", "of", "please", "do", "you", "know",
}


def _keywords(question):
    words = re.findall(r"[a-z0-9]+", (question or "").lower())
    return [w for w in words if w not in _STOPWORDS]


def answer(question):
    """Return a knowledge-base answer for ``question``, or ``None``."""
    q = (question or "").lower()

    # Prefer a direct phrase match (handles multi-word keys first).
    for key, value in KNOWLEDGE_BASE.items():
        if key in q:
            return value

    # Otherwise match on individual keywords.
    words = set(_keywords(question))
    for key, value in KNOWLEDGE_BASE.items():
        if set(_keywords(key)) & words:
            return value

    return None
