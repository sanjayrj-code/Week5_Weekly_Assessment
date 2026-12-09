
import re


def route_question(question):
    """Route questions to RAG, SQL, or both."""
    text = question.lower()

    # Detect SQL/data questions.
    sql_patterns = [
        r"leave balance",
        r"balance of employee",
        r"employee.*balance",
        r"how many employees",
        r"count employees",
        r"employee count",
        r"which department",
        r"department of employee",
        r"employee id",
        r"emp_id"
    ]

    # Detect policy/document questions.
    policy_keywords = [
        "policy",
        "procedure",
        "guidelines",
        "working hours",
        "parental leave",
        "annual leave",
        "password",
        "security",
        "handbook"
    ]

    is_sql = any(
        re.search(pattern, text)
        for pattern in sql_patterns
    )

    is_policy = any(
        keyword in text
        for keyword in policy_keywords
    )

    if is_sql and is_policy:
        return "BOTH"

    if is_sql:
        return "SQL"

    return "RAG"


if __name__ == "__main__":
    questions = [
        "What is the annual leave policy?",
        "What is employee 101's leave balance?",
        "How many employees work in Engineering?",
        "Explain the annual leave policy and employee 101's balance.",
        "How should employees protect their passwords?",
        "Which department does employee 103 belong to?"
    ]

    for question in questions:
        print(f"{question} -> {route_question(question)}")
