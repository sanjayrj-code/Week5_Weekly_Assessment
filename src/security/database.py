
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "enterprise.db"


def get_connection():
    """Open a read-only SQLite connection."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    connection = sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row
    return connection


def get_leave_balance(emp_id):
    """Get annual leave balance using a parameterized query."""
    query = """
        SELECT emp_id, annual_leave_balance
        FROM Leave_Balances
        WHERE emp_id = ?
    """

    with get_connection() as connection:
        result = connection.execute(
            query,
            (emp_id,)
        ).fetchone()

    if result is None:
        return {
            "success": False,
            "message": f"Employee {emp_id} not found"
        }

    return {
        "success": True,
        "emp_id": result["emp_id"],
        "annual_leave_balance": result["annual_leave_balance"]
    }


def count_employees(department):
    """Count employees in a department using a parameterized query."""
    query = """
        SELECT COUNT(*) AS employee_count
        FROM Employees
        WHERE department = ?
    """

    with get_connection() as connection:
        result = connection.execute(
            query,
            (department,)
        ).fetchone()

    return {
        "success": True,
        "department": department,
        "employee_count": result["employee_count"]
    }


def execute_safe_query(query, parameters=()):
    """Allow only read-only SELECT queries."""
    normalized = query.strip().lower()

    if not normalized.startswith("select"):
        raise ValueError("Only SELECT queries are permitted.")

    forbidden = [
        "drop", "delete", "update", "insert",
        "alter", "create", "replace", "attach",
        "detach", "pragma", "vacuum"
    ]

    words = normalized.replace(";", " ").split()

    if any(word in forbidden for word in words):
        raise ValueError("Unsafe SQL operation blocked.")

    if ";" in normalized.rstrip(";"):
        raise ValueError("Multiple SQL statements are not permitted.")

    with get_connection() as connection:
        result = connection.execute(
            query,
            parameters
        )

        return [dict(row) for row in result.fetchall()]
