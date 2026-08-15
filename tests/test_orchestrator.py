import pytest
from unittest.mock import AsyncMock
from pydantic import ValidationError as PydanticValidationError
from app.models.schemas import InvoiceData, ValidationResult, RoutingResult, FilingResult, ProcessingResponse
from app.services.orchestrator import Orchestrator


@pytest.fixture
def mock_router():
    router = AsyncMock()
    return router


@pytest.fixture
def mock_specialist():
    specialist = AsyncMock()
    return specialist


@pytest.fixture
def mock_n8n():
    n8n = AsyncMock()
    return n8n


@pytest.fixture
def orchestrator(mock_router, mock_specialist, mock_n8n):
    orch = Orchestrator.__new__(Orchestrator)
    orch.router = mock_router
    orch.specialist = mock_specialist
    orch.validator = InvoiceValidator()
    orch.n8n = mock_n8n
    return orch


from app.validators.invoice_validator import InvoiceValidator


class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_valid_invoice_is_accepted(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.return_value = InvoiceData(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            due_date="2024-07-15",
            currency="USD",
            subtotal=900.00,
            tax=90.00,
            total=990.00,
        )
        orchestrator.n8n.file_invoice.return_value = FilingResult(status="filed")

        result = await orchestrator.process("INVOICE text")
        assert result.routing_status == "accepted"
        assert result.validation.status == "valid"
        assert result.filing.status == "filed"
        orchestrator.specialist.extract.assert_called_once()
        orchestrator.n8n.file_invoice.assert_called_once()

    @pytest.mark.asyncio
    async def test_unknown_document_is_rejected(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="unknown", status="rejected", reason="unsupported_document_type"
        )

        result = await orchestrator.process("Random text")
        assert result.document_type == "unknown"
        assert result.routing_status == "rejected"
        assert result.rejection_reason == "unsupported_document_type"
        assert result.extracted_data is None
        assert result.validation is None
        assert result.filing.status == "not_filed"
        orchestrator.specialist.extract.assert_not_called()
        orchestrator.n8n.file_invoice.assert_not_called()

    @pytest.mark.asyncio
    async def test_receipt_is_not_force_fit_as_invoice(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="unknown", status="rejected", reason="unsupported_document_type"
        )

        result = await orchestrator.process("RECEIPT\nMerchant: Quick Shop\nTotal: 42.00")
        assert result.document_type == "unknown"
        assert result.routing_status == "rejected"
        orchestrator.specialist.extract.assert_not_called()
        orchestrator.n8n.file_invoice.assert_not_called()

    @pytest.mark.asyncio
    async def test_missing_invoice_number_requires_review(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.return_value = InvoiceData(
            vendor_name="Acme Supplies Inc.",
            invoice_number=None,
            invoice_date="2024-06-15",
            currency="USD",
            subtotal=900.00,
            tax=90.00,
            total=990.00,
        )

        result = await orchestrator.process("INVOICE text")
        assert result.validation.status == "needs_review"
        assert "invoice_number" in result.validation.missing_fields
        assert result.filing.status == "not_filed"
        orchestrator.n8n.file_invoice.assert_not_called()

    @pytest.mark.asyncio
    async def test_invalid_total_requires_review(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.return_value = InvoiceData(
            vendor_name="Gamma Industries",
            invoice_number="INV-2024-555",
            invoice_date="2024-06-15",
            due_date="2024-07-15",
            currency="USD",
            subtotal=1000.00,
            tax=100.00,
            total=2500.00,
        )

        result = await orchestrator.process("INVOICE text")
        assert result.validation.status == "needs_review"
        assert any("Arithmetic mismatch" in err.message for err in result.validation.errors)
        assert result.filing.status == "not_filed"
        orchestrator.n8n.file_invoice.assert_not_called()

    @pytest.mark.asyncio
    async def test_blurry_invoice_requires_review(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.return_value = InvoiceData(
            vendor_name=None,
            invoice_number=None,
            invoice_date=None,
            currency=None,
            subtotal=None,
            tax=None,
            total=None,
        )

        result = await orchestrator.process("Blurry document text")
        assert result.validation.status == "needs_review"
        assert len(result.validation.missing_fields) > 0
        assert result.filing.status == "not_filed"
        orchestrator.n8n.file_invoice.assert_not_called()

    @pytest.mark.asyncio
    async def test_n8n_failure_is_reported(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.return_value = InvoiceData(
            vendor_name="Acme Supplies Inc.",
            invoice_number="INV-2024-001",
            invoice_date="2024-06-15",
            due_date="2024-07-15",
            currency="USD",
            subtotal=900.00,
            tax=90.00,
            total=990.00,
        )
        orchestrator.n8n.file_invoice.return_value = FilingResult(
            status="filing_failed", error="Connection refused"
        )

        result = await orchestrator.process("INVOICE text")
        assert result.validation.status == "valid"
        assert result.filing.status == "filing_failed"
        assert result.filing.error == "Connection refused"
        orchestrator.n8n.file_invoice.assert_called_once()

    @pytest.mark.asyncio
    async def test_malformed_llm_output_requires_review_and_does_not_file(self, orchestrator):
        orchestrator.router.route.return_value = RoutingResult(
            document_type="invoice", status="accepted", reason=None
        )
        orchestrator.specialist.extract.side_effect = PydanticValidationError.from_exception_data(
            "InvoiceData", [{"type": "missing", "loc": ("vendor_name",), "msg": "Field required", "input": {}}]
        )

        result = await orchestrator.process("INVOICE text")
        assert result.validation.status == "needs_review"
        assert result.filing.status == "not_filed"
        orchestrator.n8n.file_invoice.assert_not_called()
