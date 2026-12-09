from pathlib import Path
from src.ingestion.loader import load_document

ROOT = Path(__file__).resolve().parents[2]


def test_load_searchable_pdf():
    records = load_document(ROOT / "data/pdfs/HR-204_Leave_Policy.pdf")
    assert len(records) > 0
    assert all(record["text"].strip() for record in records)


def test_load_scanned_pdf():
    records = load_document(ROOT / "data/pdfs/HR-310_Parental_Leave.pdf")
    assert len(records) > 0
    assert any(record["text"].strip() for record in records)


def test_load_docx():
    records = load_document(ROOT / "data/documents/Employee_Handbook.docx")
    assert len(records) > 0
    assert any(record["text"].strip() for record in records)


def test_load_excel():
    records = load_document(ROOT / "data/excel/HR_Leave_Data.xlsx")
    assert len(records) > 0

    sections = [record["page_or_section"] for record in records]
    assert any("Employees" in section for section in sections)
    assert any("Leave_Balances" in section for section in sections)
