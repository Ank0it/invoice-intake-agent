import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.models.schemas import RoutingResult
from app.agents.router import DocumentRouter


class TestRouter:
    @pytest.mark.asyncio
    async def test_clean_invoice_is_accepted(self):
        with patch("app.agents.router.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "test-key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            router = DocumentRouter()
            mock_response_data = {
                "choices": [{"message": {"content": '{"document_type": "invoice", "status": "accepted", "reason": null}'}}]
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
                result = await router.route("INVOICE\nVendor: Acme\nInvoice Number: INV-001")
        assert result.document_type == "invoice"
        assert result.status == "accepted"

    @pytest.mark.asyncio
    async def test_receipt_is_rejected(self):
        with patch("app.agents.router.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "test-key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            router = DocumentRouter()
            mock_response_data = {
                "choices": [{"message": {"content": '{"document_type": "unknown", "status": "rejected", "reason": "unsupported_document_type"}'}}]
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
                result = await router.route("RECEIPT\nMerchant: Quick Shop\nTotal: 42.00")
        assert result.document_type == "unknown"
        assert result.status == "rejected"

    @pytest.mark.asyncio
    async def test_random_pdf_is_rejected(self):
        with patch("app.agents.router.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "test-key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            router = DocumentRouter()
            mock_response_data = {
                "choices": [{"message": {"content": '{"document_type": "unknown", "status": "rejected", "reason": "insufficient_evidence"}'}}]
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
                result = await router.route("Dear Sir, this is a random letter about nothing.")
        assert result.document_type == "unknown"
        assert result.status == "rejected"