import sys
from pathlib import Path
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter

FIXTURES_DIR = Path(__file__).parent.parent / "tests" / "fixtures"
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)


class CleanInvoicePDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.cell(0, 10, "INVOICE", ln=True, align="C")
        self.ln(5)

    def body(self):
        self.set_font("Helvetica", "", 11)
        self.cell(0, 8, "Vendor: Acme Supplies Inc.", ln=True)
        self.cell(0, 8, "Invoice Number: INV-2024-001", ln=True)
        self.cell(0, 8, "Invoice Date: 2024-06-15", ln=True)
        self.cell(0, 8, "Due Date: 2024-07-15", ln=True)
        self.cell(0, 8, "Currency: USD", ln=True)
        self.ln(5)
        self.cell(0, 8, "Description                  Qty    Price    Amount", ln=True)
        self.cell(0, 8, "Widget A                     10     50.00    500.00", ln=True)
        self.cell(0, 8, "Widget B                     5      80.00    400.00", ln=True)
        self.ln(5)
        self.cell(0, 8, "Subtotal: 900.00", ln=True)
        self.cell(0, 8, "Tax (10%): 90.00", ln=True)
        self.cell(0, 8, "Total: 990.00", ln=True)


class ReceiptPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.cell(0, 10, "RECEIPT", ln=True, align="C")
        self.ln(5)

    def body(self):
        self.set_font("Helvetica", "", 11)
        self.cell(0, 8, "Merchant: Quick Shop LLC", ln=True)
        self.cell(0, 8, "Date: 2024-06-15", ln=True)
        self.cell(0, 8, "Payment Method: Credit Card ending 4242", ln=True)
        self.ln(5)
        self.cell(0, 8, "Item                     Price", ln=True)
        self.cell(0, 8, "Item A                   25.00", ln=True)
        self.cell(0, 8, "Item B                   15.00", ln=True)
        self.ln(5)
        self.cell(0, 8, "Tax (5%): 2.00", ln=True)
        self.cell(0, 8, "Total: 42.00", ln=True)


class MissingInvoiceNumberPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.cell(0, 10, "INVOICE", ln=True, align="C")
        self.ln(5)

    def body(self):
        self.set_font("Helvetica", "", 11)
        self.cell(0, 8, "Vendor: Beta Corp", ln=True)
        self.cell(0, 8, "Invoice Number: [ILLEGIBLE / MISSING]", ln=True)
        self.cell(0, 8, "Invoice Date: 2024-06-15", ln=True)
        self.cell(0, 8, "Due Date: 2024-07-15", ln=True)
        self.cell(0, 8, "Currency: USD", ln=True)
        self.ln(5)
        self.cell(0, 8, "Subtotal: 1000.00", ln=True)
        self.cell(0, 8, "Tax (10%): 100.00", ln=True)
        self.cell(0, 8, "Total: 1100.00", ln=True)


class WrongTotalPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.cell(0, 10, "INVOICE", ln=True, align="C")
        self.ln(5)

    def body(self):
        self.set_font("Helvetica", "", 11)
        self.cell(0, 8, "Vendor: Gamma Industries", ln=True)
        self.cell(0, 8, "Invoice Number: INV-2024-555", ln=True)
        self.cell(0, 8, "Invoice Date: 2024-06-15", ln=True)
        self.cell(0, 8, "Due Date: 2024-07-15", ln=True)
        self.cell(0, 8, "Currency: USD", ln=True)
        self.ln(5)
        self.cell(0, 8, "Subtotal: 1000.00", ln=True)
        self.cell(0, 8, "Tax (10%): 100.00", ln=True)
        self.cell(0, 8, "Total: 2500.00", ln=True)


def generate_pdfs():
    pdf = CleanInvoicePDF()
    pdf.add_page()
    pdf.body()
    pdf.output(str(FIXTURES_DIR / "clean_invoice.pdf"))

    pdf = ReceiptPDF()
    pdf.add_page()
    pdf.body()
    pdf.output(str(FIXTURES_DIR / "receipt_lookalike.pdf"))

    pdf = MissingInvoiceNumberPDF()
    pdf.add_page()
    pdf.body()
    pdf.output(str(FIXTURES_DIR / "missing_invoice_number.pdf"))

    pdf = WrongTotalPDF()
    pdf.add_page()
    pdf.body()
    pdf.output(str(FIXTURES_DIR / "wrong_total_invoice.pdf"))


def generate_blurry_image():
    width, height = 800, 600
    img = Image.new("RGB", (width, height), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((50, 50), "INVOICE", fill="black")
    draw.text((50, 100), "Vendor: Delta Supplies", fill="black")
    draw.text((50, 130), "Invoice Number: INV-99", fill="black")
    draw.text((50, 160), "Date: 2024-06-15", fill="black")
    draw.text((50, 190), "Total: 500.00", fill="black")
    img = img.filter(ImageFilter.GaussianBlur(radius=8))
    img.save(str(FIXTURES_DIR / "blurry_invoice.png"))


if __name__ == "__main__":
    generate_pdfs()
    generate_blurry_image()
    print("Fixtures generated successfully.")
