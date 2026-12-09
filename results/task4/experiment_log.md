# Task 4 - Experiment Log

## 1. Objective
Evaluate the enterprise RAG application using a 15-question golden dataset containing 12 answerable and 3 unanswerable questions.

Compare:
- Hybrid RRF retrieval.
- Hybrid RRF retrieval with Cross-Encoder reranking.

Evaluation metrics planned:
- Faithfulness
- Answer relevancy
- Context precision
- Context recall

## 2. Experimental configurations

| Setting | Hybrid RRF | Hybrid RRF + Reranking |
|---|---|---|
| BM25 retrieval | Enabled | Enabled |
| Vector retrieval | Enabled | Enabled |
| Reciprocal Rank Fusion | Enabled | Enabled |
| Cross-Encoder reranking | Disabled | Enabled |
| Candidate retrieval | Top 20 | Top 20 |
| Final results | Top 5 | Top 5 |

## 3. Retrieval experiment results

Previously recorded Task 2 Hit@3 results:

| Retrieval method | Hit@3 |
|---|---:|
| BM25 | 8/10 (80%) |
| Vector | 10/10 (100%) |
| Hybrid RRF | 10/10 (100%) |
| Hybrid RRF + Reranking | 9/10 (90%) |

The hybrid RRF approach achieved the best recorded Hit@3 result. Reranking did not improve the aggregate Hit@3 result in this experiment.

## 4. Issues identified and improvements

### Issue 1: Hybrid RRF chunk identification
- Category: Retrieval failure.
- Problem: Using source and chunk number as the unique key caused collisions because chunk numbers repeat across documents.
- Improvement: Changed the unique key to include chunk text, source, page or section, and chunk number.
- Verification: Security-related queries subsequently retrieved the relevant security content, and reranking placed the correct security chunk first in the tested queries.

### Issue 2: SQL answers in the non-reranked evaluation
- Category: SQL context / answer-generation path.
- Problem: An earlier non-reranked answer file contained "I don't know" for employee leave-balance questions, while a later reranked answer file contained the correct balances.
- Improvement: Reviewed the SQL context preparation and answer-generation path. Verified the SQL functions independently.
- Verification: Employee 101 returned 12 days and employee 102 returned 18 days through the SQL tool. The exact cause of the earlier inconsistent answer files was not conclusively isolated.

### Issue 3: RAGAS scoring failure
- Category: Evaluation infrastructure, not retrieval or generation.
- Problem: OpenRouter returned HTTP 402 because the account had insufficient available credits.
- Improvement: Reduced RAGAS concurrency and scoring metrics to lower API usage.
- Outcome: Both configurations generated 15 answers, but RAGAS scoring remained incomplete. All 15 rows had missing Faithfulness and AnswerRelevancy scores.
- Decision: Do not report null or incomplete RAGAS scores as valid measurements.

## 5. Golden dataset

- Total questions: 15
- Answerable questions: 12
- Unanswerable questions: 3
- The dataset covers HR policies, parental leave, information security, employee leave balances, employee counts, and employee departments.

## 6. Security and SQL validation

Verified:
- Read-only SQLite access.
- Parameterized SQL queries.
- Employee leave-balance retrieval.
- Department employee-count retrieval.
- Role-based access filtering.
- Destructive SQL statements such as DROP TABLE are rejected.
- Employee access to HR-only content is restricted.

## 7. Final observations

The hybrid retrieval pipeline, SQL tools, routing, ingestion, and security checks were implemented and tested.

Hybrid RRF achieved 100% Hit@3 in the recorded 10-question retrieval experiment. Reranking achieved 90% Hit@3, so it should not be described as an improvement in aggregate retrieval accuracy.

RAGAS scoring could not be completed because of insufficient OpenRouter credits. A complete numerical RAGAS comparison remains outstanding.
