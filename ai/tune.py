"""
Tune the ranking weights on synthetic data, with a proper train/test split.

  1. Generate a TRAIN set and a separate TEST set (different random seeds).
  2. Compute each signal once per (tutor, post)  -> search is fast.
  3. Pick the weights with the best NDCG@5 on TRAIN.
  4. Report them on TEST, next to the default and baselines.

Run:  python tune.py
"""
import itertools
import random
from datetime import datetime, timezone

import evaluate as ev
import matcher

K = 5
TRAIN_SEEDS = [11, 12, 13]
TEST_SEEDS = [101, 102, 103]
TUTORS_PER_SEED = 250
POSTS_PER_TUTOR = 40


def build(seeds):
    now = datetime.now(timezone.utc)
    data = []
    for s in seeds:
        rng = random.Random(s)
        for t in range(TUTORS_PER_SEED):
            profile, history, expert = ev.make_tutor(rng, t)
            posts = ev.make_posts(rng, POSTS_PER_TUTOR, now)
            rel = {p["id"]: ev.relevance(p, expert) for p in posts}
            if not any(r == 2 for r in rel.values()):
                continue
            feats = matcher.compute_features(profile, posts, history, {})
            data.append((feats, rel))
    return data


def evaluate(data, weights):
    p_sum = n_sum = 0.0
    for feats, rel in data:
        ranked = matcher.combine(feats, weights, top_k=len(feats))
        rels = [rel[r["postId"]] for r in ranked]
        p_sum += ev.precision_at_k(rels, K)
        n_sum += ev.ndcg_at_k(rels, K)
    return p_sum / len(data), n_sum / len(data)


def main():
    print("Building datasets (this takes a moment)...")
    train, test = build(TRAIN_SEEDS), build(TEST_SEEDS)
    print(f"train tutors: {len(train)}   test tutors: {len(test)}\n")

    grid = []
    for sim, subj, hist, rec in itertools.product(
            [0.4, 0.5, 0.6, 0.7, 0.8], [0, 0.1, 0.2], [0, 0.1, 0.2, 0.3], [0, 0.05, 0.1]):
        rating = round(1 - sim - subj - hist - rec, 2)
        if rating >= 0 and rating <= 0.1:
            grid.append({"sim": sim, "subject": subj, "history": hist,
                         "recency": rec, "rating": rating})
    print(f"searching {len(grid)} weight combinations on TRAIN...")

    scored = sorted(((evaluate(train, w)[1], w) for w in grid), key=lambda x: -x[0])
    best = scored[0][1]

    rows = {
        "Tuned (best on train)": best,
        "Shipped in matcher.py": matcher.WEIGHTS,
        "Old default (0.5/.2/.1/.1/.1)": {"sim": .5, "subject": .2, "history": .1, "recency": .1, "rating": .1},
        "Text similarity only": {"sim": 1, "subject": 0, "history": 0, "recency": 0, "rating": 0},
    }
    print(f"\n{'Weights':<32}{'TEST P@5':>10}{'TEST NDCG@5':>13}")
    print("-" * 55)
    for name, w in rows.items():
        p, n = evaluate(test, w)
        print(f"{name:<32}{p:>10.3f}{n:>13.3f}")

    print("\nBest weights found on TRAIN:", best)
    print("Top 5 on TRAIN (NDCG@5, weights):")
    for n, w in scored[:5]:
        print(f"  {n:.3f}  {w}")


if __name__ == "__main__":
    main()
