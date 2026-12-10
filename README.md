# Study First – AI Post Recommender

> **Artificial Intelligence final project** · Collaboration with the 3rd-year *Study First* team
> Authors: `Nina Rica A. Dimaano`, `Andrea Sophia D. Mercado`, and `Mervin L. Debalucos` · Course: `CS 414 & CS 412`/`CS-4102` · Instructor: `Dr. Francis Jesmar Montalbo` · Date: `December 2026`

An AI feature for **Study First**, a peer-tutoring app (tutors and students, similar in spirit to Angkas but for tutoring). It ranks the open help requests on the **Browse Posts** screen so that each tutor sees the requests that fit them best first.

This repository is a **fork** of the 3rd-year team's project. The original app is theirs. Our contribution is the `ai/` folder, one new Dart service file, and a small change to one screen.

---

## 1. Problem

In Study First, a student posts a help request (subject, course, description). Tutors open **Browse Posts** and send offers (up to 3 pending at a time).

Before our change, that screen could only filter by subject or course code and listed posts newest first. A tutor with many open posts had to scan all of them, and a tutor's skills, bio, and past sessions played no role. With a limited offer quota, tutors benefit from seeing the most relevant requests first.

**Goal:** rank open posts per tutor, and tell the tutor *why* a post was recommended.

## 2. What we built vs. what the 3rd years built

| | 3rd-year team (original app) | Our AI contribution |
|---|---|---|
| Purpose | Complete tutoring app: login, posts, offers, sessions, ratings, notifications | A recommender that ranks posts for each tutor |
| Stack | Flutter (Dart), Firebase Firestore | Python (FastAPI, scikit-learn), plus a small Dart connector |
| Location | `frontend/` | `ai/`, `frontend/lib/services/ai_service.dart`, edits to `browse_posts_screen.dart` |

## 3. Algorithm

We use a **content-based recommender with hybrid scoring**: TF-IDF text similarity combined with four simple signals.

### 3.1 Why content-based?

- The app is new and has little interaction history, so collaborative filtering (which needs many past interactions) would suffer from the **cold-start problem**.
- Every post and every tutor already has text and structured data we can compare directly.
- It is **explainable**: each recommendation comes with human-readable reasons.

### 3.2 Signals

For a tutor *T* and an open post *P*, five signals are computed, each in the range 0 to 1:

| Signal | Meaning |
|---|---|
| `sim` | Cosine similarity between the TF-IDF vector of the post text (subject + course + description) and the tutor text (favorite subjects + bio + subjects/courses of completed sessions) |
| `subject` | 1 if the post's subject is one of the tutor's favorite subjects |
| `history` | 1 if the tutor already tutored this course, 0.5 if the same subject, else 0 |
| `recency` | `0.5^(hours since posted / 48)`: newer posts score higher (48-hour half-life) |
| `rating` | The post author's average rating divided by 5 (0.6 neutral value if unrated) |

### 3.3 Scoring

```
score(T, P) = w_sim·sim + w_subject·subject + w_history·history + w_recency·recency + w_rating·rating
```

Final weights (chosen in section 7):

| `sim` | `subject` | `history` | `recency` | `rating` |
|---|---|---|---|---|
| 0.65 | 0.10 | 0.20 | 0.05 | 0.00 |

**TF-IDF** weights a term by how often it appears in a document and how rare it is across documents. We use unigrams and bigrams, English stop-word removal, and sublinear term frequency (`1 + log(tf)`). Similarity is the cosine of the angle between two vectors:

```
cos(a, b) = (a · b) / (‖a‖ ‖b‖)
```

### 3.4 Explanations

Each result includes reasons, for example *"matches your favorite subject (Math)"*, *"you already tutored CS 101"*, *"description matches your profile"*, *"posted recently"*. The app shows them under each post.

## 4. Architecture and integration

The app talks to Firestore directly and has no backend of its own. Rather than rewrite it, we added a **stateless AI service**. The app sends the tutor's profile and the open posts, and the service returns a ranked list. It needs no database credentials, and **passwords are never sent**.

```mermaid
flowchart LR
    A["Study First app<br/>(BrowsePostsScreen)"] -- "POST /recommend<br/>tutor + open posts + history" --> B["AI service<br/>FastAPI + scikit-learn"]
    B -- "ranked posts + scores + reasons" --> A
```

If the service is unreachable, the app falls back to the original newest-first feed, so the feature degrades gracefully.

### 4.1 Files

```
ai/
├── app.py              FastAPI app (POST /recommend, GET /health, CORS)
├── matcher.py          Recommender: features, weighting, reasons
├── evaluate.py         Offline evaluation on synthetic data
├── tune.py             Weight search with a train/test split
├── requirements.txt    Python dependencies
└── sample_request.json Example request for testing

frontend/lib/services/ai_service.dart        Dart client for the AI service (new)
frontend/lib/screens/browse_posts_screen.dart  Sorts by AI score, shows reasons (edited)
frontend/pubspec.yaml                          Adds the `http` package (edited)
frontend/android/.../AndroidManifest.xml       INTERNET permission, cleartext HTTP for local dev (edited)
```

### 4.2 API contract

`POST /recommend`

```json
{
  "tutor": {"username": "sam", "favoriteSubjects": ["Computer Science", "Math"],
            "description": "Good at Python, data structures and calculus"},
  "history": [{"subject": "Computer Science", "course": "CS 101"}],
  "tutee_ratings": {"ana": 4.8},
  "posts": [{"id": "1", "tutee": "ana", "subject": "Computer Science", "course": "CS 101",
             "description": "Need help with Python loops", "createdAt": "2026-12-10T02:00:00Z"}],
  "top_k": 10
}
```

Response (sorted by score):

```json
[{"postId": "1", "score": 0.6859, "similarity": 0.3924,
  "reasons": ["matches your favorite subject (Computer Science)", "you already tutored CS 101"]}]
```

## 5. How to run

### 5.1 AI service

Requires Python 3.10 or newer.

```bash
cd ai
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --reload
```

Open <http://127.0.0.1:8000/docs>, choose **POST /recommend → Try it out**, paste `sample_request.json`, and press **Execute**.

> Activate the virtual environment in every new terminal before running any Python script.

### 5.2 Flutter app

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

Set the AI service address in `ai_service.dart` (`baseUrl`):

| Where the app runs | `baseUrl` |
|---|---|
| Chrome / desktop | `http://127.0.0.1:8000` |
| Android emulator | `http://10.0.2.2:8000` |
| Real phone on the same Wi-Fi | `http://<your PC's IP>:8000` |

**Demo note.** Without Firebase configured (for example on Chrome), the app has no accounts. For demos we started it with `AppState(seedDemoData: true)` in `main.dart`, which creates the demo users `alice`, `bob` and `charlie` (password `demo123`). This change is local only and is not part of our contribution.

### 5.3 Reproduce the experiments

```bash
cd ai
python evaluate.py     # compares our ranker against baselines
python tune.py         # weight search with train/test split
```

## 6. Evaluation

### 6.1 Method

The real app has very little data, so we evaluate offline on **synthetic data** that uses the same subjects and courses as the app (`frontend/lib/data/subjects.dart`).

- Each simulated tutor has hidden **expert courses** (2 to 3) that the model never sees.
- The model only sees a **noisy profile**: favorite subjects (20% wrong), a bio made of topic words plus noise, and a partial history (each expert course appears with 60% probability).
- **Relevance:** 2 if the post's course is one of the tutor's expert courses; 1 if only the subject area matches; 0 otherwise.
- Each tutor is evaluated on 40 open posts with random timestamps unrelated to relevance, so the original newest-first order behaves like a random order.

Metrics (K = 5): **Precision@5** (share of the top 5 that are fully relevant) and **NDCG@5** (rewards putting more relevant posts higher; `DCG = Σ (2^rel − 1) / log2(i + 1)`, normalized by the ideal ordering).

### 6.2 Results

297 tutors × 40 posts, seed 42:

| Ranker | Precision@5 | NDCG@5 |
|---|---|---|
| Random order | 0.121 | 0.206 |
| Newest first (original app) | 0.113 | 0.186 |
| Ours: subject match only | 0.327 | 0.549 |
| Ours: text similarity only | 0.668 | 0.871 |
| **Ours: full hybrid** | **0.647** | **0.881** |

The hybrid ranker places a fully relevant post in the top five about 5.7 times as often as the original feed (0.647 vs. 0.113).

## 7. Weight tuning

We searched 53 weight combinations on a **training** set (seeds 11–13, 745 tutors) and scored them on a separate **test** set (seeds 101–103, 743 tutors).

| Weights (sim / subject / history / recency / rating) | Test P@5 | Test NDCG@5 |
|---|---|---|
| Initial default (0.5 / 0.2 / 0.1 / 0.1 / 0.1) | 0.571 | 0.826 |
| Text similarity only | 0.640 | 0.860 |
| Best on train (0.6 / 0.1 / 0.3 / 0 / 0) | 0.625 | 0.880 |
| **Shipped (0.65 / 0.1 / 0.2 / 0.05 / 0)** | **0.627** | **0.879** |

Findings:

- Tuning raised NDCG@5 from 0.826 to 0.879 on held-out data.
- The best weights are **not sharply defined**: the top five combinations differ by about 0.002 NDCG, and the winner changed between runs. We therefore treat them as a plateau of near-equal settings.
- The search sets recency and rating to 0, but this is an artifact of the synthetic data, where post age and author rating are unrelated to relevance by design. We kept a small recency weight (0.05) because newer requests are more likely to still be open in the real app. **This choice is a design judgment, not a measured result.**
- Compared with text similarity alone, the hybrid is slightly better on NDCG and slightly lower on Precision@5, so the gain is small.

## 8. Limitations

- **Synthetic data and self-defined relevance.** Both the data and the relevance labels come from our own generator, so the numbers are likely optimistic and are not evidence of real-world performance.
- **Word matching.** TF-IDF only matches shared words; "recursion" and "recursive functions" are not recognized as related.
- **Recency and rating are unvalidated** (see section 7).
- **Small per-request corpus.** IDF values are computed from the open posts sent in each request, which is a noisy sample.
- **No feedback loop.** The system does not yet learn from which recommendations lead to accepted offers.
- **Security issues in the original app** (found while integrating, not changed by us): passwords are stored in plain text in Firestore, Firestore rules allow public read/write (`allow read, write: if true`), and `google-services.json` is committed. Our service never receives passwords.

## 9. Future work

- Collect real signals (offers sent, offers accepted) and **learn the weights** or train a learning-to-rank model.
- Replace TF-IDF with **embeddings** or LSA to capture meaning beyond exact words.
- Fit the vectorizer on a larger corpus of past posts for steadier IDF values.
- Add diversity so the top results are not all the same course.
- Host the service (for example on a cloud platform) instead of running it locally.

## 10. References
1. Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management, 24*(5), 513–523.
2. Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press.
3. Ricci, F., Rokach, L., & Shapira, B. (Eds.). (2022). *Recommender Systems Handbook* (3rd ed.). Springer.
4. Lops, P., de Gemmis, M., & Semeraro, G. (2011). Content-based recommender systems: State of the art and trends. In *Recommender Systems Handbook* (pp. 73–105). Springer.
5. Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems, 20*(4), 422–446.
6. Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830.
7. scikit-learn documentation: `TfidfVectorizer`, `cosine_similarity`. <https://scikit-learn.org>
8. FastAPI documentation. <https://fastapi.tiangolo.com>
9. Flutter documentation. <https://docs.flutter.dev>
10. Original project: Monay-mamon/Study-First. <https://github.com/Monay-mamon/Study-First>

## 11. Acknowledgments

Thanks to the 3rd-year *Study First* team for the app and for coordinating the integration: `Raymond F. Acuzar`, `Zyra M. Ballesteros`, and `Tremonti C. Canatuan`.
