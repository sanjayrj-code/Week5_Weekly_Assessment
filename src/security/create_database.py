
import sqlite3
from pathlib import Path
from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[2]

EXCEL_PATH = ROOT / "data" / "excel" / "HR_Leave_Data.xlsx"
DB_PATH = ROOT / "data" / "enterprise.db"


def create_database():
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(EXCEL_PATH)

    workbook = load_workbook(
        EXCEL_PATH,
        data_only=True
    )

    employees_sheet = workbook["Employees"]
    leave_sheet = workbook["Leave_Balances"]

    employees = list(employees_sheet.values)
    leave_balances = list(leave_sheet.values)

    employee_rows = employees[1:]
    leave_rows = leave_balances[1:]

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Employees (
                emp_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Leave_Balances (
                emp_id INTEGER PRIMARY KEY,
                annual_leave_balance INTEGER NOT NULL,
                FOREIGN KEY (emp_id) REFERENCES Employees(emp_id)
            )
        """)

        # Refresh data from the source workbook.
        cursor.execute("DELETE FROM Leave_Balances")
        cursor.execute("DELETE FROM Employees")

        cursor.executemany("""
            INSERT INTO Employees
            (emp_id, name, department, role)
            VALUES (?, ?, ?, ?)
        """, employee_rows)

        cursor.executemany("""
            INSERT INTO Leave_Balances
            (emp_id, annual_leave_balance)
            VALUES (?, ?)
        """, leave_rows)

        connection.commit()

    workbook.close()

    print("Database created successfully!")
    print("Database:", DB_PATH)
    print("Employees:", len(employee_rows))
    print("Leave balances:", len(leave_rows))


if __name__ == "__main__":
    create_database()
