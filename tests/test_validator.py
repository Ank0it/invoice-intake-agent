import pytest
from app.models.schemas import InvoiceData, ValidationResult
from app.validators.invoice_validator import InvoiceValidator


@pytest.fixture
def validator():
    return InvoiceValidator()


class TestValidator:
    def test_valid_invoice_passes(self, validator):
        invoice = InvoiceData(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            due_date="2024-07-15",
            currency="USD",
            subtotal="900.00",
            tax="90.00",
            total="990.00",
        )
        result = validator.validate(invoice)
        assert result.status == "valid"
        assert result.is_valid is True
        assert result.missing_fields == []

    def test_missing_invoice_number_requires_review(self, validator):
        invoice = InvoiceData(
            vendor_name="Acme Supplies Inc.",
            invoice_number=None,
            invoice_date="2024-06-15",
            currency="USD",
            subtotal="900.00",
            tax="90.00",
            total="990.00",
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert "invoice_number" in result.missing_fields

    def test_invalid_numeric_type_requires_review(self, validator):
        invoice = InvoiceData.model_construct(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            currency="USD",
            subtotal="one thousand",
            tax="90.00",
            total="1090.00",
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert any(err.field == "subtotal" and "must be numeric" in err.message for err in result.errors)

    def test_invalid_total_requires_review(self, validator):
        invoice = InvoiceData.model_construct(
            vendor_name="Gamma Industries",
            invoice_number="INV-2024-555",
            invoice_date="2024-06-15",
            due_date="2024-07-15",
            currency="USD",
            subtotal=1000.00,
            tax=100.00,
            total=2500.00,
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert any("Arithmetic mismatch" in err.message for err in result.errors)

    def test_due_date_before_invoice_date_requires_review(self, validator):
        invoice = InvoiceData.model_construct(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            due_date="2024-06-01",
            currency="USD",
            subtotal=900.00,
            tax=90.00,
            total=990.00,
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert any("due_date must be >=" in err.message for err in result.errors)

    def test_negative_tax_requires_review(self, validator):
        invoice = InvoiceData.model_construct(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            currency="USD",
            subtotal=900.00,
            tax=-50.00,
            total=850.00,
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert any("non-negative" in err.message for err in result.errors)

    def test_invalid_currency_requires_review(self, validator):
        invoice = InvoiceData.model_construct(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            currency="USDD",
            subtotal=900.00,
            tax=90.00,
            total=990.00,
        )
        result = validator.validate(invoice)
        assert result.status == "needs_review"
        assert any("3-letter code" in err.message for err in result.errors)
