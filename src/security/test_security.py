import pytest

from src.security.database import (
    get_leave_balance,
    count_employees,
    execute_safe_query
)
from src.security.router import route_question
from src.security.access_control import retrieve_for_role


def test_get_leave_balance():
    result = get_leave_balance(101)
    assert result["success"] is True
    assert result["emp_id"] == 101
    assert result["annual_leave_balance"] == 12


def test_count_engineering_employees():
    result = count_employees("Engineering")
    assert result["success"] is True
    assert result["employee_count"] == 2


def test_parameterized_sql_blocks_injection():
    result = get_leave_balance("101 OR 1=1")
    assert result["success"] is False


def test_read_only_sql_blocks_drop():
    with pytest.raises(ValueError):
        execute_safe_query("DROP TABLE Leave_Balances")


def test_read_only_sql_allows_select():
    result = execute_safe_query(
        "SELECT emp_id FROM Employees WHERE emp_id = ?",
        (101,)
    )
    assert len(result) == 1
    assert result[0]["emp_id"] == 101


def test_route_policy_question_to_rag():
    assert route_question("What is the annual leave policy?") == "RAG"


def test_route_balance_question_to_sql():
    assert route_question("What is employee 101 leave balance?") == "SQL"


def test_route_mixed_question_to_both():
    question = "Explain annual leave policy and employee 101 leave balance."
    assert route_question(question) == "BOTH"


def test_invalid_role_is_rejected():
    with pytest.raises(ValueError):
        retrieve_for_role("parental leave policy", "guest")


def test_employee_cannot_access_hr_only_documents():
    employee_results = retrieve_for_role(
        "parental leave policy",
        "employee"
    )

    assert all(
        "employee" in result["metadata"]["allowed_roles"]
        for result in employee_results
    )

    assert all(
        result["metadata"]["allowed_roles"] != ["hr"]
        for result in employee_results
    )


def test_hr_can_access_hr_only_documents():
    hr_results = retrieve_for_role(
        "parental leave policy",
        "hr"
    )

    assert any(
        result["metadata"]["allowed_roles"] == ["hr"]
        for result in hr_results
    )
