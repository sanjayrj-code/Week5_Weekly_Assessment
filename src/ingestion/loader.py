
from pathlib import Path
from datetime import datetime, timezone

import fitz
import pytesseract
from PIL import Image
from docx import Document
from openpyxl import load_workbook
from bs4 import BeautifulSoup


# Windows Tesseract executable
TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if TESSERACT_PATH.exists():
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)


def load_pdf(path):
    """Load normal and scanned PDF documents."""
    results = []

    pdf = fitz.open(path)

    for page_number, page in enumerate(pdf, start=1):
        text = page.get_text("text").strip()

        # OCR fallback for scanned pages
        if not text:
            pix = page.get_pixmap(
                matrix=fitz.Matrix(2, 2),
                alpha=False
            )

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            text = pytesseract.image_to_string(
                image,
                config="--psm 6"
            ).strip()

        if text:
            results.append({
                "text": text,
                "source": Path(path).name,
                "page_or_section": f"Page {page_number}"
            })

    pdf.close()
    return results


def load_docx(path):
    """Load Word documents."""
    results = []
    document = Document(path)

    current_section = "General"

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if not text:
            continue

        if paragraph.style.name.startswith("Heading"):
            current_section = text
        else:
            results.append({
                "text": text,
                "source": Path(path).name,
                "page_or_section": current_section
            })

    # Include tables in the Word document
    for table_number, table in enumerate(
        document.tables, start=1
    ):
        for row_number, row in enumerate(table.rows, start=1):
            text = " | ".join(
                cell.text.strip() for cell in row.cells
            )

            if text.strip():
                results.append({
                    "text": text,
                    "source": Path(path).name,
                    "page_or_section": (
                        f"Table {table_number}, Row {row_number}"
                    )
                })

    return results


def load_excel(path):
    """Load every worksheet in an Excel workbook."""
    results = []

    workbook = load_workbook(
        path,
        read_only=True,
        data_only=True
    )

    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))

        if not rows:
            continue

        headers = [
            str(value) if value is not None else ""
            for value in rows[0]
        ]

        for row_number, row in enumerate(rows[1:], start=2):
            values = []

            for header, value in zip(headers, row):
                if value is not None:
                    values.append(f"{header}: {value}")

            if values:
                results.append({
                    "text": " | ".join(values),
                    "source": Path(path).name,
                    "page_or_section": (
                        f"Sheet: {sheet.title}, Row {row_number}"
                    )
                })

    workbook.close()
    return results


def load_html(path):
    """Load HTML documents."""
    with open(path, "r", encoding="utf-8") as file:
        soup = BeautifulSoup(file.read(), "lxml")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)

    if not text:
        return []

    return [{
        "text": text,
        "source": Path(path).name,
        "page_or_section": "HTML Document"
    }]


def load_document(path):
    """
    Universal document loader.

    Returns a list of dictionaries containing:
    text, source and page_or_section.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    extension = path.suffix.lower()

    if extension == ".pdf":
        results = load_pdf(path)

    elif extension == ".docx":
        results = load_docx(path)

    elif extension in [".xlsx", ".xlsm"]:
        results = load_excel(path)

    elif extension in [".html", ".htm"]:
        results = load_html(path)

    else:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    # Add synchronization timestamp to every record
    for item in results:
        item["last_synced_at"] = (
            datetime.now(timezone.utc).isoformat()
        )

    return results
