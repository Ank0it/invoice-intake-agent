import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.models.schemas import InvoiceData, FilingResult
from app.integrations.n8n import N8nClient


class TestN8n:
    @pytest.mark.asyncio
    async def test_successful_filing(self):
        with patch("app.integrations.n8n.settings") as mock_settings:
            mock_settings.n8n_webhook_url = "https://n8n.example.com/webhook/invoice"
            client = N8nClient()
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "OK"
            mock_response.raise_for_status.return_value = None

            mock_http_client = MagicMock()
            mock_http_client.post.return_value = mock_response

            with patch("httpx.AsyncClient") as MockClient:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client.__aenter__.return_value = mock_http_client
                MockClient.return_value.__aenter__.return_value = mock_client
                invoice = InvoiceData(
                    vendor_name="Acme",
                    invoice_number="INV-001",
                    invoice_date="2024-06-15",
                    due_date="2024-07-15",
                    currency="USD",
                    subtotal=100.00,
                    tax=10.00,
                    total=110.00,
                )
                result = await client.file_invoice(invoice)
        assert result.status == "filed"
        assert result.error is None

    @pytest.mark.asyncio
    async def test_n8n_failure_is_reported(self):
        with patch("app.integrations.n8n.settings") as mock_settings:
            mock_settings.n8n_webhook_url = "https://n8n.example.com/webhook/invoice"
            client = N8nClient()

            mock_response = MagicMock()
            mock_response.raise_for_status.side_effect = Exception("Connection refused")

            mock_http_client = MagicMock()
            mock_http_client.post.return_value = mock_response

            with patch("httpx.AsyncClient") as MockClient:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client.__aenter__.return_value = mock_http_client
                MockClient.return_value.__aenter__.return_value = mock_client
                invoice = InvoiceData(
                    vendor_name="Acme",
                    invoice_number="INV-001",
                    invoice_date="2024-06-15",
                    due_date="2024-07-15",
                    currency="USD",
                    subtotal=100.00,
                    tax=10.00,
                    total=110.00,
                )
                result = await client.file_invoice(invoice)
        assert result.status == "filing_failed"
        assert "Connection refused" in result.error

    @pytest.mark.asyncio
    async def test_missing_webhook_url_fails(self):
        with patch("app.integrations.n8n.settings") as mock_settings:
            mock_settings.n8n_webhook_url = ""
            client = N8nClient()
            invoice = InvoiceData(
                vendor_name="Acme",
                invoice_number="INV-001",
                invoice_date="2024-06-15",
                currency="USD",
                subtotal=100.00,
                tax=10.00,
                total=110.00,
            )
            result = await client.file_invoice(invoice)
        assert result.status == "filing_failed"