"""
Offline evaluation of the Study First post recommender on SYNTHETIC data.

Why synthetic? The real app has almost no data yet, so we simulate tutors and
help posts using the same subjects/courses as the app (frontend/lib/data/subjects.dart).

How ground truth is created (independent of the model's scoring rules):
  - Every tutor has hidden "expert courses" (2-3 courses they are truly good at).
  - Relevance of a post for a tutor:
        2 = post's course is one of the tutor's expert courses
        1 = same subject area as an expert course, different course
        0 = unrelated
  - The model NEVER sees the expert courses. It only sees a noisy profile:
        favoriteSubjects (80% faithful to expertise, 20% random noise),
        a bio made of topic words (some from expertise, some random),
        a partial tutoring history (60% chance to include each expert course).
  - Posts get random timestamps unrelated to relevance, so the original
    "newest first" feed behaves like a random order for relevance purposes.

Run:  python evaluate.py
"""
import math
import random
from datetime import datetime, timedelta, timezone

import matcher

# --- Mirrors frontend/lib/data/subjects.dart -----------------------------
SUBJECTS = {
    "Math": ["MATH 101", "MATH 201", "MATH 301"],
    "Science": ["PHYS 101", "CHEM 101", "BIO 101"],
    "Art": ["ART 101", "ART 201", "DESIGN 101"],
    "History": ["HIST 101", "HIST 201", "HIST 301"],
    "Computer Science": ["CS 101", "CS 201", "CS 301"],
    "Architecture": ["ARCH 101", "ARCH 201", "ARCH 301"],
    "Engineering": ["ENGR 101", "ENGR 201", "ENGR 301"],
}
COURSE_SUBJECT = {c: s for s, cs in SUBJECTS.items() for c in cs}

TOPICS = {
    "MATH 101": ["limits", "continuity", "basic derivatives", "precalculus"],
    "MATH 201": ["integrals", "series", "multivariable calculus", "partial derivatives"],
    "MATH 301": ["linear algebra", "eigenvalues", "differential equations", "matrices"],
    "PHYS 101": ["newton laws", "kinematics", "forces", "motion problems"],
    "CHEM 101": ["stoichiometry", "periodic table", "chemical bonding", "molarity"],
    "BIO 101": ["cell biology", "genetics", "photosynthesis", "evolution"],
    "ART 101": ["sketching", "color theory", "drawing basics", "shading"],
    "ART 201": ["painting", "composition", "art critique", "mixed media"],
    "DESIGN 101": ["typography", "layout", "graphic design", "branding"],
    "HIST 101": ["world history", "ancient civilizations", "essay thesis", "primary sources"],
    "HIST 201": ["philippine revolution", "colonial period", "nationalism", "essay writing"],
    "HIST 301": ["historiography", "cold war", "research paper", "modern history"],
    "CS 101": ["python loops", "functions", "recursion", "programming basics"],
    "CS 201": ["data structures", "linked lists", "trees", "sorting algorithms"],
    "CS 301": ["databases", "sql queries", "operating systems", "networks"],
    "ARCH 101": ["architectural drawing", "floor plans", "design studio", "scale models"],
    "ARCH 201": ["building materials", "structures", "site analysis", "architectural history"],
    "ARCH 301": ["urban planning", "sustainable design", "cad modeling", "building codes"],
    "ENGR 101": ["statics", "truss analysis", "free body diagrams", "engineering basics"],
    "ENGR 201": ["circuits", "thermodynamics", "dynamics", "mechanics"],
    "ENGR 301": ["control systems", "signals", "materials science", "fluid mechanics"],
}
FILLER = ["need help", "struggling with", "review session for", "exam coming up",
          "can someone explain", "study partner for", "quiz tomorrow", "homework on"]
BIO_FILLER = ["happy to help", "patient tutor", "enjoy teaching", "good with explanations",
              "available evenings", "love problem solving"]
ALL_COURSES = list(COURSE_SUBJECT)


def make_tutor(rng, idx):
    expert = rng.sample(ALL_COURSES, rng.choice([2, 3]))
    expert_subjects = list({COURSE_SUBJECT[c] for c in expert})

    favs = []
    for s in expert_subjects:
        favs.append(s if rng.random() < 0.8 else rng.choice(list(SUBJECTS)))
    favs = list(dict.fromkeys(favs))

    words = []
    for c in expert:
        words += rng.sample(TOPICS[c], 2)
    for _ in range(2):  # noise words from random courses
        words.append(rng.choice(TOPICS[rng.choice(ALL_COURSES)]))
    bio = " ".join(rng.sample(words, len(words)) + rng.sample(BIO_FILLER, 2))

    history = [{"subject": COURSE_SUBJECT[c], "course": c}
               for c in expert if rng.random() < 0.6]
    profile = {"username": f"tutor{idx}", "favoriteSubjects": favs, "description": bio}
    return profile, history, set(expert)


def make_posts(rng, n, now):
    posts = []
    for i in range(n):
        course = rng.choice(ALL_COURSES)
        topic = rng.choice(TOPICS[course])
        extra = rng.choice(TOPICS[rng.choice(ALL_COURSES)]) if rng.random() < 0.15 else ""
        desc = f"{rng.choice(FILLER)} {topic} {extra}".strip()
        posts.append({
            "id": f"p{i}", "tutee": f"student{rng.randint(1, 30)}",
            "subject": COURSE_SUBJECT[course], "course": course, "description": desc,
            "createdAt": (now - timedelta(hours=rng.uniform(0, 168))).isoformat(),
        })
    return posts


def relevance(post, expert_courses):
    if post["course"] in expert_courses:
        return 2
    expert_subjects = {COURSE_SUBJECT[c] for c in expert_courses}
    return 1 if post["subject"] in expert_subjects else 0


# --- Metrics --------------------------------------------------------------
def precision_at_k(rels, k):
    return sum(1 for r in rels[:k] if r == 2) / k


def ndcg_at_k(rels, k):
    def dcg(rs):
        return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rs[:k]))
    ideal = dcg(sorted(rels, reverse=True))
    return dcg(rels) / ideal if ideal > 0 else 0.0


# --- Rankers --------------------------------------------------------------
def rank_model(profile, history, posts, weights=None):
    old = dict(matcher.WEIGHTS)
    if weights:
        matcher.WEIGHTS.update(weights)
    try:
        recs = matcher.recommend(profile, posts, history, {}, top_k=len(posts))
    finally:
        matcher.WEIGHTS.clear()
        matcher.WEIGHTS.update(old)
    by_id = {p["id"]: p for p in posts}
    return [by_id[r["postId"]] for r in recs]


def rank_newest(posts):
    return sorted(posts, key=lambda p: p["createdAt"], reverse=True)


def rank_random(posts, rng):
    shuffled = posts[:]
    rng.shuffle(shuffled)
    return shuffled


def main(n_tutors=300, n_posts=40, k=5, seed=42):
    rng = random.Random(seed)
    now = datetime.now(timezone.utc)

    rankers = {
        "Random order": None,
        "Newest first (original app)": None,
        "Ours: text similarity only": {"sim": 1, "subject": 0, "history": 0, "recency": 0, "rating": 0},
        "Ours: subject match only": {"sim": 0, "subject": 1, "history": 0, "recency": 0, "rating": 0},
        "Ours: full hybrid": {},  # default weights
    }
    totals = {name: {"p": 0.0, "n": 0.0} for name in rankers}
    counted = 0

    for t in range(n_tutors):
        profile, history, expert = make_tutor(rng, t)
        posts = make_posts(rng, n_posts, now)
        rel = {p["id"]: relevance(p, expert) for p in posts}
        if not any(r == 2 for r in rel.values()):
            continue  # skip tutors with nothing to find
        counted += 1

        for name, weights in rankers.items():
            if name == "Random order":
                ranked = rank_random(posts, rng)
            elif name.startswith("Newest"):
                ranked = rank_newest(posts)
            else:
                ranked = rank_model(profile, history, posts, weights)
            rels = [rel[p["id"]] for p in ranked]
            totals[name]["p"] += precision_at_k(rels, k)
            totals[name]["n"] += ndcg_at_k(rels, k)

    print(f"\nSynthetic evaluation: {counted} tutors x {n_posts} open posts, K={k}, seed={seed}\n")
    print(f"{'Ranker':<32}{'Precision@' + str(k):>14}{'NDCG@' + str(k):>12}")
    print("-" * 58)
    for name, v in totals.items():
        print(f"{name:<32}{v['p'] / counted:>14.3f}{v['n'] / counted:>12.3f}")
    print()


if __name__ == "__main__":
    main()
