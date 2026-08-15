import httpx
import json
from app.core.config import settings
from app.models.schemas import InvoiceData, FilingResult


class N8nClient:
    def __init__(self):
        self.webhook_url = settings.n8n_webhook_url

    async def file_invoice(self, invoice: InvoiceData) -> FilingResult:
        if not self.webhook_url:
            return FilingResult(
                status="filing_failed",
                error="N8N_WEBHOOK_URL is not configured",
            )

        payload = {
            "vendor_name": invoice.vendor_name,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
            "due_date": invoice.due_date.isoformat() if invoice.due_date else None,
            "currency": invoice.currency,
            "subtotal": float(invoice.subtotal) if invoice.subtotal is not None else None,
            "tax": float(invoice.tax) if invoice.tax is not None else None,
            "total": float(invoice.total) if invoice.total is not None else None,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                return FilingResult(
                    status="filed",
                    n8n_response={"status_code": response.status_code, "body": response.text[:500]},
                )
        except httpx.HTTPStatusError as e:
            return FilingResult(
                status="filing_failed",
                error=f"n8n returned HTTP {e.response.status_code}: {e.response.text[:200]}",
            )
        except Exception as e:
            return FilingResult(
                status="filing_failed",
                error=str(e),
            )
