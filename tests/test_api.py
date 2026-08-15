import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app.api.routes import app


@pytest.fixture
def client():
    return TestClient(app)


class TestAPI:
    def test_unsupported_file_type(self, client):
        response = client.post(
            "/process",
            files={"file": ("document.txt", b"Hello world", "text/plain")},
        )
        assert response.status_code == 415

    @patch("app.api.routes.extract_text")
    def test_empty_file_rejected(self, mock_extract, client):
        mock_extract.return_value = ""
        response = client.post(
            "/process",
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        assert response.status_code == 422

    @patch("app.api.routes.extract_text")
    @patch("app.api.routes.orchestrator")
    def test_valid_invoice_processing(self, mock_orchestrator, mock_extract, client):
        mock_extract.return_value = "INVOICE text"
        mock_orchestrator.process = AsyncMock(return_value={
            "document_type": "invoice",
            "routing_status": "accepted",
            "extracted_data": {
                "vendor_name": "Acme Supplies Inc.",
                "invoice_number": "INV-2024-001",
                "invoice_date": "2024-06-15",
                "due_date": "2024-07-15",
                "currency": "USD",
                "subtotal": 900.00,
                "tax": 90.00,
                "total": 990.00,
            },
            "validation": {
                "status": "valid",
                "missing_fields": [],
                "errors": [],
                "is_valid": True,
            },
            "filing": {
                "status": "filed",
                "n8n_response": {"status_code": 200},
                "error": None,
            },
        })

        response = client.post(
            "/process",
            files={"file": ("clean_invoice.pdf", b"dummy", "application/pdf")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["document_type"] == "invoice"
        assert data["routing_status"] == "accepted"
        assert data["filing"]["status"] == "filed"

    @patch("app.api.routes.extract_text")
    @patch("app.api.routes.orchestrator")
    def test_rejected_document_response(self, mock_orchestrator, mock_extract, client):
        mock_extract.return_value = "RECEIPT text"
        mock_orchestrator.process = AsyncMock(return_value={
            "document_type": "unknown",
            "routing_status": "rejected",
            "rejection_reason": "unsupported_document_type",
            "filing": {
                "status": "not_filed",
                "error": "Document rejected by router",
            },
        })

        response = client.post(
            "/process",
            files={"file": ("receipt.pdf", b"dummy", "application/pdf")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["document_type"] == "unknown"
        assert data["routing_status"] == "rejected"
        assert data["filing"]["status"] == "not_filed"
