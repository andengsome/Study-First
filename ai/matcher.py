"""
Study First - Post Recommender (content-based, hybrid scoring)

Goal: rank the open help posts shown on "Browse Posts" so each tutor
sees the most relevant requests first.

Algorithm:
  1. TF-IDF vectors of post text (subject + course + description) and
     tutor text (favorite subjects + bio + subjects/courses of past sessions).
  2. Cosine similarity between the tutor vector and every post vector.
  3. Weighted hybrid score:
        score = 0.50*text_similarity
              + 0.20*subject_match      (post subject is a favorite subject)
              + 0.10*history_match      (tutor already tutored this subject)
              + 0.10*recency            (newer posts first, exponential decay)
              + 0.10*tutee_rating       (post author's avg rating, neutral if none)
"""
import math
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

WEIGHTS = {"sim": 0.50, "subject": 0.20, "history": 0.10, "recency": 0.10, "rating": 0.10}
RECENCY_HALF_LIFE_HOURS = 48.0


def _tutor_text(tutor: dict, history: list) -> str:
    parts = list(tutor.get("favoriteSubjects", []))
    parts.append(tutor.get("description", ""))
    for s in history:
        parts += [s.get("subject", ""), s.get("course", "")]
    return " ".join(p for p in parts if p)


def _post_text(post: dict) -> str:
    return f'{post.get("subject", "")} {post.get("course", "")} {post.get("description", "")}'


def _recency(created_at: str | None, now: datetime) -> float:
    if not created_at:
        return 0.5
    try:
        t = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
    except ValueError:
        return 0.5
    hours = max((now - t).total_seconds() / 3600.0, 0.0)
    return 0.5 ** (hours / RECENCY_HALF_LIFE_HOURS)


def recommend(tutor: dict, posts: list, history: list | None = None,
              tutee_ratings: dict | None = None, top_k: int = 10) -> list:
    history = history or []
    tutee_ratings = tutee_ratings or {}
    if not posts:
        return []

    now = datetime.now(timezone.utc)
    docs = [_post_text(p) for p in posts]
    tutor_doc = _tutor_text(tutor, history)

    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vec.fit_transform(docs + [tutor_doc])
    sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()

    favs = {s.lower() for s in tutor.get("favoriteSubjects", [])}
    hist_subjects = {s.get("subject", "").lower() for s in history}
    hist_courses = {s.get("course", "").lower() for s in history}

    results = []
    for p, sim in zip(posts, sims):
        subj, course = p.get("subject", "").lower(), p.get("course", "").lower()
        subject_match = 1.0 if subj in favs else 0.0
        history_match = 1.0 if course in hist_courses else (0.5 if subj in hist_subjects else 0.0)
        recency = _recency(p.get("createdAt"), now)
        rating = tutee_ratings.get(p.get("tutee", "").lower())
        rating_norm = (rating / 5.0) if rating else 0.6  # neutral for unrated users

        score = (WEIGHTS["sim"] * sim + WEIGHTS["subject"] * subject_match +
                 WEIGHTS["history"] * history_match + WEIGHTS["recency"] * recency +
                 WEIGHTS["rating"] * rating_norm)

        reasons = []
        if subject_match: reasons.append(f'matches your favorite subject ({p.get("subject")})')
        if history_match == 1.0: reasons.append(f'you already tutored {p.get("course")}')
        elif history_match: reasons.append("similar to subjects you tutored before")
        if sim > 0.15: reasons.append("description matches your profile")
        if recency > 0.7: reasons.append("posted recently")

        results.append({"postId": p["id"], "score": round(float(score), 4),
                        "similarity": round(float(sim), 4), "reasons": reasons})

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_k]
