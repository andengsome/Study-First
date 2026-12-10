# Study First: Closing the Help Gap (Data Science Final Project)

**Team:** Sorry, Study First (Nina Rica A. Dimaano, Andrea Sophia D. Mercado, Mervin L. Debalucos)
**App studied:** [Study-First](https://github.com/Monay-mamon/Study-First), by our 3rd year collaborators
**Video:** [add link]

## Question
In which subjects do learners wait longest for help, or get none? (SDG 4, Target 4.3)

## Data
Stack Exchange API v2.3, 16,956 questions from 8 sites, 1 December 2025 to 30 November 2026.
This is a stand-in for tutoring demand, not Study First usage data.

## Results
| Subject | Questions | Median wait (hours) | Unanswered |
|---|---|---|---|
| Computer Science | 330 | 9.9 | 46.1% |
| Engineering | 353 | 8.1 | 37.1% |
| Math | 12,227 | 2.9 | 29.6% |
| Art | 167 | 4.3 | 29.3% |
| Science | 3,684 | 2.9 | 28.7% |
| History | 195 | 10.1 | 24.6% |

![Questions per subject](charts/finding1.png)
![Wait for first answer](charts/finding2.png)
![Unanswered share](charts/finding3.png)
![Posting times](charts/finding4.png)
![Monthly volume](charts/finding5.png)

## Recommendations
1. Recruit tutors for Computer Science and Engineering first, and check Biology (54% unanswered).
2. Rank tutor offers with content-based filtering (proposed; see the AI project).
3. Have Study First record time to first offer and requests with no offer.

## Files
- `Study First_DataScience.ipynb`: collects, cleans and charts the data
- `data/`: raw and summary CSV files
- `charts/`: the five graphs
- `docs/`: team study guide (PDF) and calculations (Excel)

## How to reproduce
Open the notebook in Google Colab, paste your own free API key from stackapps.com, and choose Runtime > Run all.
**Never commit your key.** Results may differ slightly on a later run, because answers and deletions change.

## Limitations
Users are worldwide and not all students; counts reflect site popularity; newer questions had less time to be answered; deleted questions and Architecture are not included.

## AI use
Claude (Anthropic) suggested the data source, wrote the notebook and drafted the analysis text and slides. The team ran the data collection. [Add how your team reviewed the work.]

## References
- Burtch, G., Lee, D., & Chen, Z. (2024). The consequences of generative AI for online knowledge communities. *Scientific Reports, 14*, 10413. https://www.nature.com/articles/s41598-024-61221-0
- Stack Exchange. (n.d.). *Stack Exchange API v2.3*. https://api.stackexchange.com/docs (user content licensed CC BY-SA)
- United Nations. (n.d.). *Goal 4: Quality education*. https://sdgs.un.org/goals/goal4
