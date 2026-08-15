from decimal import Decimal
from typing import Optional
from datetime import date
from app.models.schemas import InvoiceData, ValidationResult, ValidationError


REQUIRED_FIELDS = [
    "vendor_name",
    "invoice_number",
    "invoice_date",
    "currency",
    "subtotal",
    "tax",
    "total",
]


class InvoiceValidator:
    def validate(self, invoice: InvoiceData) -> ValidationResult:
        missing_fields = []
        errors = []

        for field in REQUIRED_FIELDS:
            value = getattr(invoice, field)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                missing_fields.append(field)

        if missing_fields:
            return ValidationResult(
                status="needs_review",
                missing_fields=missing_fields,
                errors=errors,
                is_valid=False,
            )

        if not isinstance(invoice.vendor_name, str):
            errors.append(ValidationError(field="vendor_name", message="vendor_name must be a string"))
        if not isinstance(invoice.invoice_number, str):
            errors.append(ValidationError(field="invoice_number", message="invoice_number must be a string"))
        if not isinstance(invoice.invoice_date, date):
            errors.append(ValidationError(field="invoice_date", message="invoice_date must be a valid date"))
        if not isinstance(invoice.currency, str) or len(invoice.currency) != 3 or not invoice.currency.isalpha():
            errors.append(ValidationError(field="currency", message="currency must be a 3-letter code"))

        numeric_fields = ["subtotal", "tax", "total"]
        for field in numeric_fields:
            value = getattr(invoice, field)
            if not isinstance(value, (int, float, Decimal)):
                errors.append(ValidationError(field=field, message=f"{field} must be numeric"))
            elif value < 0:
                errors.append(ValidationError(field=field, message=f"{field} must be non-negative"))

        if invoice.due_date is not None and not isinstance(invoice.due_date, date):
            errors.append(ValidationError(field="due_date", message="due_date must be a valid date"))

        if invoice.due_date is not None and invoice.invoice_date is not None:
            if invoice.due_date < invoice.invoice_date:
                errors.append(
                    ValidationError(
                        field="due_date",
                        message="due_date must be >= invoice_date",
                    )
                )

        if all(isinstance(getattr(invoice, f), (int, float, Decimal)) for f in numeric_fields):
            expected = invoice.subtotal + invoice.tax
            actual = invoice.total
            tolerance = Decimal("0.02")
            if abs(expected - actual) > tolerance:
                errors.append(
                    ValidationError(
                        field="total",
                        message=f"Arithmetic mismatch: subtotal({invoice.subtotal}) + tax({invoice.tax}) = {expected}, but total is {actual}",
                    )
                )

        if errors:
            return ValidationResult(
                status="needs_review",
                missing_fields=missing_fields,
                errors=errors,
                is_valid=False,
            )

        return ValidationResult(
            status="valid",
            missing_fields=[],
            errors=errors,
            is_valid=True,
        )
