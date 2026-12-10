"""
Study First - Post Recommender (content-based, hybrid scoring)

Goal: rank the open help posts shown on "Browse Posts" so each tutor
sees the most relevant requests first.

Algorithm:
  1. TF-IDF vectors of post text (subject + course + description) and
     tutor text (favorite subjects + bio + subjects/courses of past sessions).
  2. Cosine similarity between the tutor vector and every post vector.
  3. Weighted hybrid score of five signals:
        sim      text similarity
        subject  post subject is one of the tutor's favorite subjects
        history  tutor already tutored this course (1.0) / subject (0.5)
        recency  newer posts first, exponential decay (48h half-life)
        rating   post author's average rating (neutral if unrated)

Weights were tuned with tune.py (see README for the experiment and caveats).
"""
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Tuned on synthetic data (tune.py). recency/rating are kept small but non-zero:
# the synthetic data cannot measure their value, but they are sensible in the real app.
WEIGHTS = {"sim": 0.65, "subject": 0.10, "history": 0.20, "recency": 0.05, "rating": 0.0}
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


def compute_features(tutor: dict, posts: list, history: list | None = None,
                     tutee_ratings: dict | None = None) -> list:
    """Compute the five raw signals (each in 0..1) for every post. No weighting."""
    history = history or []
    tutee_ratings = tutee_ratings or {}
    if not posts:
        return []

    now = datetime.now(timezone.utc)
    docs = [_post_text(p) for p in posts]
    tutor_doc = _tutor_text(tutor, history)

    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vec.fit_transform(docs + [tutor_doc])
    sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()

    favs = {s.lower() for s in tutor.get("favoriteSubjects", [])}
    hist_subjects = {s.get("subject", "").lower() for s in history}
    hist_courses = {s.get("course", "").lower() for s in history}

    feats = []
    for p, sim in zip(posts, sims):
        subj, course = p.get("subject", "").lower(), p.get("course", "").lower()
        rating = tutee_ratings.get(p.get("tutee", "").lower())
        feats.append({
            "post": p,
            "sim": float(sim),
            "subject": 1.0 if subj in favs else 0.0,
            "history": 1.0 if course in hist_courses else (0.5 if subj in hist_subjects else 0.0),
            "recency": _recency(p.get("createdAt"), now),
            "rating": (rating / 5.0) if rating else 0.6,  # neutral for unrated users
        })
    return feats


def combine(feats: list, weights: dict | None = None, top_k: int = 10) -> list:
    """Turn raw signals into a ranked list with scores and human-readable reasons."""
    w = weights or WEIGHTS
    results = []
    for f in feats:
        p = f["post"]
        score = sum(w[name] * f[name] for name in ("sim", "subject", "history", "recency", "rating"))

        reasons = []
        if f["subject"]:
            reasons.append(f'matches your favorite subject ({p.get("subject")})')
        if f["history"] == 1.0:
            reasons.append(f'you already tutored {p.get("course")}')
        elif f["history"]:
            reasons.append("similar to subjects you tutored before")
        if f["sim"] > 0.15:
            reasons.append("description matches your profile")
        if f["recency"] > 0.7:
            reasons.append("posted recently")

        results.append({"postId": p["id"], "score": round(score, 4),
                        "similarity": round(f["sim"], 4), "reasons": reasons})

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_k]


def recommend(tutor: dict, posts: list, history: list | None = None,
              tutee_ratings: dict | None = None, top_k: int = 10) -> list:
    return combine(compute_features(tutor, posts, history, tutee_ratings), WEIGHTS, top_k)
