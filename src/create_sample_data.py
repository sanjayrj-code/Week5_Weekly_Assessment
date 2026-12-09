
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from openpyxl import Workbook

# Project directories
ROOT = Path(__file__).resolve().parent.parent

PDF_DIR = ROOT / "data" / "pdfs"
DOC_DIR = ROOT / "data" / "documents"
EXCEL_DIR = ROOT / "data" / "excel"

for folder in [PDF_DIR, DOC_DIR, EXCEL_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


# Create searchable PDF
def create_text_pdf(path, title, lines):
    pdf = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, height - 60, title)

    pdf.setFont("Helvetica", 11)
    y = height - 100

    for line in lines:
        pdf.drawString(50, y, line)
        y -= 25

    pdf.save()


# PDF 1: Annual leave policy
create_text_pdf(
    PDF_DIR / "HR-204_Leave_Policy.pdf",
    "HR-204 Annual Leave Policy",
    [
        "Employees are entitled to annual leave according to their grade.",
        "Employees must submit leave requests through the HR portal.",
        "Manager approval is required before taking annual leave.",
        "Unused leave carry-forward requires manager approval.",
        "HR is responsible for maintaining leave records.",
    ],
)


# PDF 2: Create scanned image-only PDF
scan_text = [
    "HR-310 PARENTAL LEAVE POLICY",
    "Employees may request parental leave.",
    "Notify your manager and HR early.",
    "HR must review and approve the request.",
]

image = Image.new("RGB", (1240, 1754), "white")
draw = ImageDraw.Draw(image)

try:
    font = ImageFont.truetype("arial.ttf", 34)
except OSError:
    font = ImageFont.load_default(size=34)

y = 150
for line in scan_text:
    draw.text((100, y), line, fill="black", font=font)
    y += 100

image_path = PDF_DIR / "scanned_policy.png"
image.save(image_path)

pdf = canvas.Canvas(
    str(PDF_DIR / "HR-310_Parental_Leave.pdf"),
    pagesize=A4,
)

pdf.drawImage(
    str(image_path),
    0, 0,
    width=A4[0],
    height=A4[1],
)
pdf.save()

image_path.unlink()


# DOCX: Employee handbook
doc = Document()
doc.add_heading("Employee Handbook", 0)

doc.add_heading("Working Hours", level=1)
doc.add_paragraph(
    "Employees should follow their assigned working hours. "
    "Attendance must be recorded using the company system."
)

doc.add_heading("Information Security", level=1)
doc.add_paragraph(
    "Employees must use strong and unique passwords. "
    "Company credentials must never be shared. "
    "Security incidents must be reported to IT."
)

doc.add_heading("Employee Support", level=1)
doc.add_paragraph(
    "Employees may contact HR for questions about company policies."
)

doc.save(DOC_DIR / "Employee_Handbook.docx")


# Excel: Two worksheets
wb = Workbook()

ws1 = wb.active
ws1.title = "Employees"

ws1.append(["emp_id", "name", "department", "role"])
ws1.append([101, "Asha", "Engineering", "employee"])
ws1.append([102, "Ravi", "HR", "hr"])
ws1.append([103, "Meena", "Engineering", "employee"])
ws1.append([104, "Arun", "Finance", "employee"])

ws2 = wb.create_sheet("Leave_Balances")

ws2.append(["emp_id", "annual_leave_balance"])
ws2.append([101, 12])
ws2.append([102, 18])
ws2.append([103, 8])
ws2.append([104, 15])

wb.save(EXCEL_DIR / "HR_Leave_Data.xlsx")

print("Sample assessment data created successfully.")
print("PDF files:", len(list(PDF_DIR.glob("*.pdf"))))
print("DOCX files:", len(list(DOC_DIR.glob("*.docx"))))
print("Excel files:", len(list(EXCEL_DIR.glob("*.xlsx"))))
