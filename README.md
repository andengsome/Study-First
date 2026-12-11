# StudyFirst Help Gap

**In which subjects do learners wait longest for help, or get none at all?**

Data Science Final Project, built with the 3rd-year team behind
[**Study First**](https://github.com/Monay-mamon/Study-First), a campus peer tutoring app.
Data: Stack Exchange API v2.3, 1 December 2025 to 30 November 2026.

| | |
|---|---|
| **Fourth-year team** | **Sorry, Study First:** Mervin L. Debalucos, Nina Rica A. Dimaano, Andrea Sophia D. Mercado |
| **Third-year collaborators** | Raymond F. Acuzar, Zyra M. Ballesteros, Tremonti C. Canatuan |
| **Course** | CS 414 & CS 412 · CS-4102 |
| **Instructor** | Dr. Francis Jesmar Montalbo |
| **Date** | December 2026 |
| **Companion AI project** | [Study First AI Post Recommender](https://github.com/nina-dimaano/Study-First/tree/ai-recommendation) |
| **Video** | [Watch the video presentation](https://drive.google.com/file/d/1WF_wE1PwKr7m8Ap6Ec3xc0fx5NaLj9Eb/view?usp=drive_link) |

---

## Contents

1. [Summary](#1-summary)
2. [Background: the Study First app](#2-background-the-study-first-app)
3. [Problem statement and objectives](#3-problem-statement-and-objectives)
4. [Dataset](#4-dataset)
5. [Methodology](#5-methodology)
6. [Findings](#6-findings)
7. [Recommendations for Study First](#7-recommendations-for-study-first)
8. [Reusing the API and method](#8-reusing-the-api-and-method)
9. [How to run](#9-how-to-run)
10. [Output files and data dictionary](#10-output-files-and-data-dictionary)
11. [Limitations](#11-limitations)
12. [Project structure](#12-project-structure)
13. [AI use](#13-ai-use)
14. [References](#14-references)

---

## 1. Summary

Study First lets a student post a help request and lets peer tutors offer to help. We had no
real usage data from the app, so we used public questions on Stack Exchange as a **stand-in**:
a question is like a help request, and its first answer is like the first tutor offer.
We analysed **16,956 questions** from 8 sites mapped to 6 Study First subjects.

**Key findings:**

1. **Math had the most questions:** 12,227, or **72%** of the total.
2. **History and Computer Science waited longest:** a median of **10.1** and **9.9 hours**,
   against **2.9** for Math and Science.
3. **Computer Science had the biggest help gap:** **46.1%** of questions had no answer,
   followed by Engineering at **37.1%**.
4. **Posting peaked at night in Philippine time:** 8 PM to 2 AM had **twice** the posts of
   8 AM to 2 PM. Askers are worldwide, so this is not a Filipino study pattern.
5. **Question volume fell 63%**, from 2,053 in December 2025 to 755 in November 2026.

**Recommendation:** recruit tutors for the subjects with the largest gaps, show tutors the
requests that suit them, and have the app record its own waiting times.

---

## 2. Background: the Study First app

Study First is a Flutter + Firebase mobile app. A student posts a request with a subject,
course and description. Tutors see open requests on the **Browse Posts** screen and send
offers (up to 3 pending at a time). Accepting one creates a tutoring session.
Sessions can then be rated.

The app has these subjects: Math, Science, Art, History, Computer Science, Architecture and
Engineering. It records each request, but it does not yet show which subjects are short of
tutors. This project looks for that gap using public data.

---

## 3. Problem statement and objectives

**Problem.** A tutoring app only works if someone answers. If some subjects have too few
tutors, those students wait longer or get no help.

**Research questions**

1. Which subjects receive the most help requests?
2. Which subjects wait longest for a first answer?
3. Which subjects most often get no answer?
4. When are requests posted?
5. How does demand change over a year?

**Objectives**

- Find a public, reusable **API** dataset relevant to Study First.
- Build a repeatable notebook that collects, cleans and analyses it.
- Turn the findings into suggestions for the app team.

**Related goal:** UN SDG 4 (Quality Education), Target 4.3: equal access to affordable and
quality technical, vocational and tertiary education.

---

## 4. Dataset

### 4.1 Source

The **Stack Exchange API v2.3** gives programs access to Stack Exchange question-and-answer
sites. A free API key is needed to collect this much data.

| Endpoint | Used for |
|---|---|
| `GET /2.3/questions` | Questions posted in the period |
| `GET /2.3/questions/{ids}/answers` | Answers, to find the first one |

**Why this dataset fits**

- **Relevant to the app:** it records requests for help and when help arrived.
- **Reusable:** changing the site name or dates collects different data with the same code.
- **Timestamped:** waiting time can be measured directly.

### 4.2 Mapping subjects to sites

| Study First subject | Stack Exchange site | Questions |
|---|---|---|
| Math | `math` | 12,227 |
| Science | `physics` | 2,936 |
| Science | `chemistry` | 491 |
| Science | `biology` | 257 |
| Engineering | `engineering` | 353 |
| Computer Science | `cs` | 330 |
| History | `history` | 195 |
| Art | `graphicdesign` | 167 |
| Architecture | not covered | 0 |

---

## 5. Methodology

### 5.1 Pipeline

```
Stack Exchange API --> 1. Collect --> 2. Clean --> 3. Analyse --> 4. Visualise --> 5. Recommend
```

1. **Collect:** request one year of questions for each site, then their answers, obeying
   the API's `backoff` rate limit.
2. **Clean:** remove duplicates by site and question ID (none were found) and convert Unix
   time to dates.
3. **Analyse:** compute the measures below for each subject.
4. **Visualise:** draw five charts in the Study First colors.
5. **Recommend:** turn the findings into suggestions for the app.

### 5.2 Measures

| Measure | Formula | Meaning |
|---|---|---|
| Wait (hours) | (first answer time − question time) ÷ 3600 | How long help took |
| Median wait | middle value of all waits | Typical wait, not distorted by very late answers |
| Unanswered (%) | questions with 0 answers ÷ all questions × 100 | How often no help arrived |
| No answer within 24 h (%) | questions not answered in 24 h ÷ all questions × 100 | How often help was slow or missing |
| Monthly index | month's count ÷ subject's monthly average × 100 | 100 is a normal month for that subject |

Unanswered questions are not part of the median wait. Posting hours use Philippine time
(UTC+8); months use UTC.

---

## 6. Findings

Overall, **29.8%** of questions had no answer, **44%** had no answer within 24 hours, and the
median wait among answered questions was **3.1 hours**.

### Finding 1: Math has the most questions

![Questions asked per subject](ds/charts/finding1.png)

Math had 72% of all questions. This also reflects how popular that site is, so volume alone
does not show which subject is hardest.

### Finding 2: History and Computer Science wait longest

![Median wait for a first answer](ds/charts/finding2.png)

History's median wait was about 3.5 times Math's.

### Finding 3: Computer Science has the biggest help gap

![Share of questions with no answer](ds/charts/finding3.png)

**This is the central finding.** Almost half of Computer Science questions had no answer.
History waited longest but was the least likely to go unanswered. The combined Science
figure hides **Biology**, where **53.7%** (138 of 257) had no answer.

### Finding 4: Posting peaks late at night in Philippine time

![When questions are posted](ds/charts/finding4.png)

33.7% of questions were posted from 8 PM to 2 AM, against 16.8% from 8 AM to 2 PM. Our night
is daytime in Europe and the Americas, so app tutor hours should not be set from this alone.

### Finding 5: Question volume is falling

![Monthly question index by subject](ds/charts/finding5.png)

Total monthly questions fell from 2,053 to 755. History rose again late in the year. Wider
use of AI tools may be one reason ([Burtch et al., 2024](https://www.nature.com/articles/s41598-024-61221-0)
studied Stack Overflow), but our data cannot show the cause.

### 6.6 Full results

**By subject**

| Subject | Questions | Median wait (h) | Unanswered | Answered within 24 h |
|---|---|---|---|---|
| Computer Science | 330 | 9.9 | 46.1% | 38.2% |
| Engineering | 353 | 8.1 | 37.1% | 47.6% |
| Math | 12,227 | 2.9 | 29.6% | 55.9% |
| Art | 167 | 4.3 | 29.3% | 57.5% |
| Science | 3,684 | 2.9 | 28.7% | 58.8% |
| History | 195 | 10.1 | 24.6% | 52.8% |
| **All** | **16,956** | **3.1** | **29.8%** | **56.0%** |

**Inside Science**

| Site | Questions | Median wait (h) | Unanswered |
|---|---|---|---|
| Biology | 257 | 32.1 | 53.7% |
| Chemistry | 491 | 8.1 | 33.8% |
| Physics | 2,936 | 2.2 | 25.6% |

**By month**

| Month | Math | Science | Eng. | CS | History | Art | Total |
|---|---|---|---|---|---|---|---|
| 2025-12 | 1493 | 430 | 48 | 50 | 17 | 15 | 2053 |
| 2026-01 | 1475 | 381 | 30 | 66 | 19 | 24 | 1995 |
| 2026-02 | 1314 | 346 | 41 | 36 | 19 | 17 | 1773 |
| 2026-03 | 1277 | 371 | 29 | 23 | 13 | 14 | 1727 |
| 2026-04 | 1230 | 343 | 39 | 28 | 24 | 19 | 1683 |
| 2026-05 | 1113 | 297 | 29 | 22 | 17 | 11 | 1489 |
| 2026-06 | 976 | 315 | 41 | 20 | 17 | 21 | 1390 |
| 2026-07 | 926 | 259 | 33 | 22 | 17 | 13 | 1270 |
| 2026-08 | 654 | 221 | 15 | 22 | 5 | 8 | 925 |
| 2026-09 | 650 | 271 | 21 | 19 | 7 | 9 | 977 |
| 2026-10 | 637 | 235 | 12 | 14 | 15 | 6 | 919 |
| 2026-11 | 482 | 215 | 15 | 8 | 25 | 10 | 755 |

---

## 7. Recommendations for Study First

| # | Suggestion | Based on | What it does |
|---|---|---|---|
| 1 | **Recruit tutors where gaps are** | Findings 2 and 3 | Start with Computer Science and Engineering, and check Biology. Confirm with a short campus survey. |
| 2 | **Rank help requests for each tutor** | Finding 3 | Show tutors the requests that fit them best. Built in our [AI project](https://github.com/nina-dimaano/Study-First/tree/ai-recommendation). |
| 3 | **Record local data** | Limitations | Measure time to first offer and requests with no offer. |

Ranking helps suitable tutors find requests, but it does not add tutors. That is why
recommendations 1 and 2 work together.

### How this connects to the AI project

| | Data Science (this repo) | [AI project](https://github.com/nina-dimaano/Study-First/tree/ai-recommendation) |
|---|---|---|
| Question | Where is help slow or missing? | Which open requests suit each tutor? |
| Data | Real public questions from Stack Exchange (a stand-in) | Synthetic tutors and posts for evaluation |
| Method | Descriptive analysis | Content-based hybrid recommender (TF-IDF similarity, subject, history, recency) |
| Output | Findings and recommendations | Ranked posts with reasons in the app |

The findings here motivate better matching. They are **not** used as inputs to the
recommender, which does not currently give extra priority to high-gap subjects.

---

## 8. Reusing the API and method

**Request**

```
GET https://api.stackexchange.com/2.3/questions
    ?site=cs&fromdate=<unix>&todate=<unix>&sort=creation&order=asc
    &pagesize=100&page=1&key=<YOUR_KEY>
```

**Response** (shortened to the fields we use)

```json
{
  "items": [
    {"question_id": 174899, "creation_date": 1764751852, "answer_count": 1}
  ],
  "has_more": true
}
```

**Using the same measures inside the app** (a suggestion, not yet built): the app already
stores `createdAt` on both `HelpPost` and `TutorOffer`, so

- **time to first offer** = earliest offer `createdAt` − post `createdAt`
- **no-offer rate** = posts without any offer ÷ all posts

grouped by `subject`. This would replace the stand-in with real Study First data. Offers sent
and accepted are also the signals the AI project proposes for learning its weights.

**Before collecting real data:** the AI project reports that the original app stores
passwords in plain text and allows public read and write access to Firestore. These should
be fixed first.

---

## 9. How to run

Open [`ds/StudyFirst_DataSci.ipynb`](ds/StudyFirst_DataSci.ipynb) in [Google Colab](https://colab.research.google.com).

**Redraw the charts from our saved data (no API key):**

1. Upload `ds/data/studyfirst_raw.csv` using the folder icon on the left.
2. Choose **Runtime > Run all**.

**Collect new data:**

1. Get a free API key at [stackapps.com](https://stackapps.com/apps/oauth/register).
2. Paste it into `API_KEY` in the first code cell. **Never commit your key.**
3. Make sure no `studyfirst_raw.csv` is uploaded, then choose **Runtime > Run all**.

Newly collected results may differ slightly, because answers are added and posts deleted.

---

## 10. Output files and data dictionary

**`ds/data/studyfirst_raw.csv`**: one row per question (16,956 rows)

| Column | Description |
|---|---|
| `site` | Stack Exchange site |
| `subject` | Matching Study First subject |
| `question_id` | Question number on that site |
| `created` | Posting time (Unix seconds, UTC) |
| `answer_count` | Number of answers when collected |
| `first_answer` | Time of first answer (Unix seconds); blank if none |

**`ds/data/summary.csv`**: one row per subject

| Column | Description |
|---|---|
| `subject` | Study First subject |
| `questions` | Number of questions |
| `median_wait_hours` | Median hours to first answer |
| `unanswered_pct` | Share with no answer (%) |

---

## 11. Limitations

- **A stand-in, not app data.** Users are worldwide and not all are students.
- **Site popularity** affects question counts.
- **Newer questions** had less time to be answered.
- **Deleted questions** and **Architecture** are not included.
- **An answer is not always a solution.**
- **Small groups** such as Art, History and Biology are less reliable than Math.
- **One timing oddity:** one physics question has a first answer dated before the question.
  We have not confirmed why; it does not change the medians.

---

## 12. Project structure

```
Study-First/  (data-science branch)
├── README.md                          this documentation
└── ds/
    ├── StudyFirst_DataSci.ipynb       collect, clean, analyse, chart
    ├── StudyFirst_data_explained.xlsx calculations behind the results
    ├── charts/                        finding1.png ... finding5.png
    ├── data/                          studyfirst_raw.csv, summary.csv
    └── docs/                          Study First DSE PPT.pdf
```

- [Presentation slides (PDF)](ds/docs/Study%20First%20DSE%20PPT.pdf)
- [Calculations (Excel)](ds/StudyFirst_data_explained.xlsx)

---

## 13. AI use

Claude (Anthropic) suggested the data source, wrote the notebook and drafted the analysis
text, slides and this README. The team ran the data collection.

---

## 14. References

- Burtch, G., Lee, D., & Chen, Z. (2024). The consequences of generative AI for online
  knowledge communities. *Scientific Reports, 14*, 10413.
  https://www.nature.com/articles/s41598-024-61221-0
- Stack Exchange. (n.d.). *Stack Exchange API v2.3*. https://api.stackexchange.com/docs
  (user content licensed CC BY-SA)
- United Nations. (n.d.). *Goal 4: Quality education*. https://sdgs.un.org/goals/goal4
- Monay-mamon. (2026). *Study-First* [Source code]. https://github.com/Monay-mamon/Study-First
- ASEAN Foundation. *ASEAN Data Science Explorers Regional Finals 2021* (presentation format
  reference). https://www.youtube.com/watch?v=q91e75WxGD4
