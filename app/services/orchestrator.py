from pydantic import ValidationError as PydanticValidationError
from app.models.schemas import InvoiceData, ValidationResult, RoutingResult, FilingResult, ProcessingResponse, ValidationError
from app.agents.router import DocumentRouter
from app.agents.invoice_specialist import InvoiceSpecialist
from app.validators.invoice_validator import InvoiceValidator
from app.integrations.n8n import N8nClient


class Orchestrator:
    def __init__(self):
        self.router = DocumentRouter()
        self.specialist = InvoiceSpecialist()
        self.validator = InvoiceValidator()
        self.n8n = N8nClient()

    async def process(self, document_text: str) -> ProcessingResponse:
        routing = await self.router.route(document_text)

        if routing.document_type != "invoice" or routing.status == "rejected":
            return ProcessingResponse(
                document_type=routing.document_type,
                routing_status=routing.status,
                rejection_reason=routing.reason,
                filing=FilingResult(status="not_filed", error="Document rejected by router"),
            )

        try:
            extracted = await self.specialist.extract(document_text)
        except PydanticValidationError as e:
            return ProcessingResponse(
                document_type=routing.document_type,
                routing_status=routing.status,
                validation=ValidationResult(
                    status="needs_review",
                    missing_fields=[],
                    errors=[ValidationError(field="extraction", message=str(e))],
                    is_valid=False,
                ),
                filing=FilingResult(status="not_filed", error="Extraction validation failed"),
            )

        validation = self.validator.validate(extracted)

        if not validation.is_valid:
            return ProcessingResponse(
                document_type=routing.document_type,
                routing_status=routing.status,
                extracted_data=extracted,
                validation=validation,
                filing=FilingResult(status="not_filed", error="Validation failed"),
            )

        filing = await self.n8n.file_invoice(extracted)

        return ProcessingResponse(
            document_type=routing.document_type,
            routing_status=routing.status,
            extracted_data=extracted,
            validation=validation,
            filing=filing,
        )
