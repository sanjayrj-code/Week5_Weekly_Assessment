
import os
import re
import json
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from ragas import EvaluationDataset, evaluate
from ragas.metrics import Faithfulness, AnswerRelevancy
from ragas.llms import llm_factory
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.run_config import RunConfig

from langchain_huggingface import HuggingFaceEmbeddings

from src.retrieval.search import HybridSearch
from src.security.database import (
    get_leave_balance,
    count_employees,
    execute_safe_query,
)


ROOT = Path(__file__).resolve().parents[2]
GOLDEN_PATH = ROOT / "data" / "golden" / "golden_questions.json"
RESULTS_DIR = ROOT / "results" / "task4"

MODEL = "openai/gpt-4o-mini"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CONFIGURATIONS = [
    "hybrid_rrf",
    "hybrid_rrf_reranked",
]

METRIC_COLUMNS = [
    "faithfulness",
    "answer_relevancy",
]

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise ValueError("API key missing. Check the assessment .env file.")

client = OpenAI(
    api_key=API_KEY,
    base_url="https://openrouter.ai/api/v1",
)

ragas_llm = llm_factory(
    model=MODEL,
    provider="openai",
    client=client,
)

embedding_model = HuggingFaceEmbeddings(
    model=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)

ragas_embeddings = LangchainEmbeddingsWrapper(embedding_model)


def load_questions():
    with open(GOLDEN_PATH, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def sql_context(question):
    """Execute only the required read-only SQL tools."""
    text = question.lower()

    balance_match = re.search(r"employee\s+(\d+)", text)

    if "balance" in text and balance_match:
        emp_id = int(balance_match.group(1))
        result = get_leave_balance(emp_id)
        return str(result)

    if "how many employees" in text:
        department_match = re.search(
            r"in\s+([A-Za-z]+)", question, re.IGNORECASE
        )
        if department_match:
            department = department_match.group(1)
            result = count_employees(department)
            return str(result)

    if "department" in text and balance_match:
        emp_id = int(balance_match.group(1))
        result = execute_safe_query(
            "SELECT emp_id, name, department "
            "FROM Employees WHERE emp_id = ?",
            (emp_id,),
        )
        return str(result)

    return "No matching SQL tool was found."


def generate_answer(question, contexts):
    """Generate an answer using only the supplied evidence."""
    context_text = "\n\n".join(contexts)

    prompt = f"""
You are an enterprise HR assistant.

Answer the question using only the supplied context.
Do not invent facts or use outside knowledge.
If the context does not contain the answer, say:
"I don't know based on the available information."

Context:
{context_text}

Question:
{question}

Answer:
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "Answer accurately using only the supplied evidence.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        max_tokens=500,
    )

    return response.choices[0].message.content.strip()


def prepare_sample(question_data, engine, configuration):
    question = question_data["question"]
    expected_source = question_data["expected_source"]

    if expected_source == "enterprise.db":
        context = sql_context(question)
        contexts = [context]
        answer = generate_answer(question, contexts)

    else:
        if configuration == "hybrid_rrf":
            retrieved = engine.hybrid_search(question, top_k=20)[:5]
        else:
            candidates = engine.hybrid_search(question, top_k=20)
            retrieved = engine.rerank(
                question,
                candidates,
                top_k=5,
            )

        contexts = [item["text"] for item in retrieved]
        answer = generate_answer(question, contexts)

    return {
        "user_input": question,
        "retrieved_contexts": contexts,
        "response": answer,
        "reference": question_data["reference"],
    }


def calculate_scores(result_df):
    """Calculate metric averages and report missing values."""
    scores = {}

    for column in METRIC_COLUMNS:
        if column not in result_df.columns:
            scores[column] = None
            continue

        valid = result_df[column].dropna()

        scores[column] = (
            float(valid.mean()) if len(valid) > 0 else None
        )

    return scores


def evaluate_configuration(engine, questions, configuration):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output_csv = RESULTS_DIR / f"{configuration}_answers.csv"
    output_json = RESULTS_DIR / f"{configuration}_metrics.json"

    # Reuse only a complete evaluation.
    if output_csv.exists():
        cached_df = pd.read_csv(output_csv)

        cache_is_valid = (
            len(cached_df) == len(questions)
            and all(
                column in cached_df.columns
                for column in METRIC_COLUMNS
            )
            and cached_df[METRIC_COLUMNS].notna().all().all()
        )

        if cache_is_valid:
            scores = calculate_scores(cached_df)

            print(f"\nReusing complete evaluation: {configuration}")
            print("METRICS:", scores)

            return {
                "configuration": configuration,
                "questions_evaluated": len(cached_df),
                "metrics": scores,
                "missing_scores": 0,
                "status": "complete",
            }

        print(
            f"\nExisting evaluation is incomplete. "
            f"Recalculating: {configuration}"
        )

    print(f"\nEvaluating configuration: {configuration}")

    samples = []

    for index, question_data in enumerate(questions, start=1):
        print(
            f"Processing question {index}/{len(questions)}: "
            f"{question_data['question']}"
        )

        sample = prepare_sample(
            question_data,
            engine,
            configuration,
        )

        samples.append(sample)

    # Save answers before scoring, so API scoring failures
    # do not require generating all answers again.
    answers_df = pd.DataFrame(samples)
    answers_df.to_csv(output_csv, index=False)

    dataset = EvaluationDataset.from_list(samples)

    metrics = [
        Faithfulness(llm=ragas_llm),
        AnswerRelevancy(
            llm=ragas_llm,
            embeddings=ragas_embeddings,
        ),
    ]

    try:
        result = evaluate(
            dataset=dataset,
            metrics=metrics,
            run_config=RunConfig(
                timeout=180,
                max_retries=2,
                max_wait=15,
                max_workers=1,
            ),
            raise_exceptions=False,
            show_progress=True,
            batch_size=1,
        )

        result_df = result.to_pandas()

        # Preserve the generated answers even if scoring is partial.
        result_df.to_csv(output_csv, index=False)

    except Exception as error:
        print("\nRAGAS evaluation encountered an error:")
        print(str(error))

        result_df = pd.read_csv(output_csv)

        for column in METRIC_COLUMNS:
            if column not in result_df.columns:
                result_df[column] = float("nan")

        result_df.to_csv(output_csv, index=False)

    scores = calculate_scores(result_df)

    missing_scores = {
        column: int(result_df[column].isna().sum())
        if column in result_df.columns
        else len(result_df)
        for column in METRIC_COLUMNS
    }

    complete = all(value == 0 for value in missing_scores.values())

    summary = {
        "configuration": configuration,
        "questions_evaluated": len(result_df),
        "metrics": scores,
        "missing_scores": missing_scores,
        "status": "complete" if complete else "partial",
    }

    with open(output_json, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    print("\nEVALUATION SUMMARY")
    print(json.dumps(summary, indent=2))
    print("Saved:", output_csv)
    print("Saved:", output_json)

    return summary


def main():
    questions = load_questions()

    print("Golden questions:", len(questions))
    print(
        "Answerable:",
        sum(item["answerable"] for item in questions),
    )
    print(
        "Unanswerable:",
        sum(not item["answerable"] for item in questions),
    )

    engine = HybridSearch()
    results = {}

    for configuration in CONFIGURATIONS:
        results[configuration] = evaluate_configuration(
            engine,
            questions,
            configuration,
        )

    summary_path = RESULTS_DIR / "ragas_comparison.json"

    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    print("\nFINAL COMPARISON")
    print(json.dumps(results, indent=2))
    print("\nSaved comparison:", summary_path)


if __name__ == "__main__":
    main()
