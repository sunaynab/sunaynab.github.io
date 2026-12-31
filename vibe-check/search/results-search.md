# Does Ask find the right question?

1,000 questions that Stack Exchange users marked as duplicates, searched against 58,360. A hit means finding the question they were matched to.

| Search | Right one first | In the top 3 | In the top 5 | Average 1/rank | Time per search |
|---|---|---|---|---|---|
| Keyword | 20% | 32% | 38% | 0.28 | 0.00s |
| Meaning | 27% | 42% | 49% | 0.36 | 0.04s |
| Meaning, titles count extra (used) | 32% | 47% | 54% | 0.41 | 0.04s |
| ... plus keyword | 28% | 43% | 49% | 0.37 | 0.04s |
| ... plus re-ranking | 28% | 42% | 49% | 0.37 | 0.32s |

Difference in top 5 (95% range):

- Meaning, titles count extra vs. meaning: +2.9 to +6.9 points
- ... plus keyword vs. meaning, titles count extra: -7.1 to -2.6 points
- ... plus re-ranking vs. meaning, titles count extra: -6.9 to -2.5 points
