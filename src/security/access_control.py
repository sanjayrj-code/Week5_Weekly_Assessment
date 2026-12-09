
from src.ingestion.pipeline import ROOT


INDEX_PATH = ROOT / "results" / "indexed_chunks.json"


def retrieve_for_role(question, role):
    """Retrieve only chunks authorized for the user's role."""
    import json

    if role not in ["employee", "hr", "manager"]:
        raise ValueError("Invalid user role.")

    with open(INDEX_PATH, "r", encoding="utf-8") as file:
        documents = json.load(file)

    results = []
    query_words = set(question.lower().split())

    for chunks in documents.values():
        for chunk in chunks:
            metadata = chunk["metadata"]
            allowed_roles = metadata.get("allowed_roles", [])

            if role not in allowed_roles:
                continue

            text = chunk["text"]
            text_words = set(text.lower().split())

            score = len(query_words.intersection(text_words))

            if score > 0:
                results.append({
                    "text": text,
                    "metadata": metadata,
                    "score": score
                })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results


if __name__ == "__main__":
    question = "What is the parental leave policy?"

    print("EMPLOYEE RESULTS:")
    employee_results = retrieve_for_role(question, "employee")
    print("Results:", len(employee_results))

    print("\nHR RESULTS:")
    hr_results = retrieve_for_role(question, "hr")
    print("Results:", len(hr_results))
