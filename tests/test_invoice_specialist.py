import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.models.schemas import InvoiceData
from app.agents.invoice_specialist import InvoiceSpecialist


class TestInvoiceSpecialist:
    @pytest.mark.asyncio
    async def test_extracts_required_fields(self):
        with patch("app.agents.invoice_specialist.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "test-key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            specialist = InvoiceSpecialist()
            mock_response_data = {
                "choices": [{"message": {"content": '{"vendor_name": "Acme Supplies Inc.", "invoice_number": "INV-2024-001", "invoice_date": "2024-06-15", "due_date": "2024-07-15", "currency": "USD", "subtotal": 900.00, "tax": 90.00, "total": 990.00}'}}]
            }
            mock_response = MagicMock()
            mock_response.json.return_value = mock_response_data
            mock_response.raise_for_status.return_value = None

            mock_http_client = MagicMock()
            mock_http_client.post.return_value = mock_response

            with patch("httpx.AsyncClient") as MockClient:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client.__aenter__.return_value = mock_http_client
                MockClient.return_value.__aenter__.return_value = mock_client
                result = await specialist.extract("INVOICE\nVendor: Acme\nInvoice Number: INV-2024-001")
        assert result.vendor_name == "Acme Supplies Inc."
        assert result.invoice_number == "INV-2024-001"
        assert result.subtotal == 900.00
        assert result.total == 990.00

    @pytest.mark.asyncio
    async def test_returns_null_for_missing_fields(self):
        with patch("app.agents.invoice_specialist.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "test-key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            specialist = InvoiceSpecialist()
            mock_response_data = {
                "choices": [{"message": {"content": '{"vendor_name": "Acme Supplies Inc.", "invoice_number": null, "invoice_date": "2024-06-15", "due_date": null, "currency": "USD", "subtotal": 900.00, "tax": 90.00, "total": 990.00}'}}]
            }
            mock_response = MagicMock()
            mock_response.json.return_value = mock_response_data
            mock_response.raise_for_status.return_value = None

            mock_http_client = MagicMock()
            mock_http_client.post.return_value = mock_response

            with patch("httpx.AsyncClient") as MockClient:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client.__aenter__.return_value = mock_http_client
                MockClient.return_value.__aenter__.return_value = mock_client
                result = await specialist.extract("INVOICE\nVendor: Acme\nInvoice Number: [ILLEGIBLE]")
        assert result.invoice_number is None
        assert result.due_date is None