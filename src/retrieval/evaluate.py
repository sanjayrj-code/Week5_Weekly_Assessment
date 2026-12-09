
import json
from pathlib import Path

from src.retrieval.search import HybridSearch


ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "results" / "task2"

QUESTIONS = [
    {
        "question": "What is the annual leave policy?",
        "expected_source": "HR-204_Leave_Policy.pdf"
    },
    {
        "question": "How do employees request annual leave?",
        "expected_source": "HR-204_Leave_Policy.pdf"
    },
    {
        "question": "Who approves annual leave requests?",
        "expected_source": "HR-204_Leave_Policy.pdf"
    },
    {
        "question": "What is the parental leave procedure?",
        "expected_source": "HR-310_Parental_Leave.pdf"
    },
    {
        "question": "Who must be notified about parental leave?",
        "expected_source": "HR-310_Parental_Leave.pdf"
    },
    {
        "question": "What are the employee working hours?",
        "expected_source": "Employee_Handbook.docx"
    },
    {
        "question": "How should employees protect their passwords?",
        "expected_source": "Employee_Handbook.docx"
    },
    {
        "question": "What is employee 101's annual leave balance?",
        "expected_source": "HR_Leave_Data.xlsx"
    },
    {
        "question": "Which department does employee 103 belong to?",
        "expected_source": "HR_Leave_Data.xlsx"
    },
    {
        "question": "What is the annual leave balance of employee 104?",
        "expected_source": "HR_Leave_Data.xlsx"
    }
]


def hit_at_3(results, expected_source):
    """Return 1 if the expected source appears in the top 3."""
    top_three_sources = [
        result["metadata"]["source"]
        for result in results[:3]
    ]

    return int(expected_source in top_three_sources)


def evaluate():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    engine = HybridSearch()

    methods = {
        "BM25": engine.bm25_search,
        "Vector": engine.vector_search,
        "Hybrid_RRF": engine.hybrid_search,
        "Hybrid_RRF_Reranked": engine.search
    }

    detailed_results = []
    summary = {}

    for method_name, search_function in methods.items():
        hits = 0

        print(f"\n========== {method_name} ==========")

        for item in QUESTIONS:
            question = item["question"]
            expected = item["expected_source"]

            results = search_function(question, top_k=20) if (
                method_name != "Hybrid_RRF_Reranked"
            ) else search_function(question)

            hit = hit_at_3(results, expected)
            hits += hit

            print(
                f"Hit@3={hit} | {question} | Expected: {expected}"
            )

            detailed_results.append({
                "method": method_name,
                "question": question,
                "expected_source": expected,
                "retrieved_sources": [
                    result["metadata"]["source"]
                    for result in results[:3]
                ],
                "hit_at_3": hit
            })

        score = hits / len(QUESTIONS)

        summary[method_name] = {
            "hits": hits,
            "total_questions": len(QUESTIONS),
            "hit_at_3": round(score, 4)
        }

        print(f"{method_name} Hit@3: {hits}/{len(QUESTIONS)} = {score:.2%}")

    with open(
        RESULTS_DIR / "retrieval_evaluation.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            {
                "summary": summary,
                "details": detailed_results
            },
            file,
            indent=4
        )

    print("\n========== FINAL SUMMARY ==========")

    for method, metrics in summary.items():
        print(
            f"{method}: "
            f"{metrics['hits']}/{metrics['total_questions']} "
            f"({metrics['hit_at_3']:.2%})"
        )

    print("\nSaved: results/task2/retrieval_evaluation.json")


if __name__ == "__main__":
    evaluate()
