# Vendor Invoice Intake & Validation Agent

## Overview

A small business document intake system for vendor invoices. The system receives incoming documents, determines whether they are invoices, extracts structured fields from valid invoices, validates the data deterministically, and files validated invoices through n8n.

The point is **routing + extraction + validation + n8n glue** -- not an enterprise accounting platform.

## Why This Workflow

Accounts payable teams receive vendor invoices in many formats. Manually reading, extracting, validating, and filing each invoice is slow and error-prone. This system automates the repetitive parts while keeping humans in the loop for anything uncertain.

It is explicitly **not** responsible for:
- complete ERP functionality
- fraud detection
- tax compliance
- legal compliance
- full accounting
- full purchase-order matching
- payment execution
- vendor onboarding
- enterprise workflow management

## Architecture

```mermaid
Incoming Document
        |
        v
Document Router
   |          |
Invoice     Unknown
   |          |
   v          v
Invoice     Reject
Specialist
   |
   v
Structured Extraction
   |
   v
Deterministic Validator
   |              |
Valid         Invalid
   |              |
   v              v
n8n Filing     Needs Review
   |
   v
Filed Record
```

### Components

- **FastAPI App** (`app/main.py`, `app/api/routes.py`) -- HTTP endpoint with Swagger UI
- **Document Router** (`app/agents/router.py`) -- LLM-based classification: invoice or unknown
- **Invoice Specialist** (`app/agents/invoice_specialist.py`) -- LLM-based structured extraction
- **Deterministic Validator** (`app/validators/invoice_validator.py`) -- Pure-Python validation
- **n8n Integration** (`app/integrations/n8n.py`) -- Webhook client for filing
- **Orchestrator** (`app/services/orchestrator.py`) -- Ties the pipeline together

## LLM Provider

The system uses **ZhipuAI GLM-4.5** via its OpenAI-compatible API.

```
ZhipuAI / GLM-4.5
        ↓
Router / Invoice Specialist
        ↓
Pydantic structured output
        ↓
Deterministic validation
        ↓
n8n filing
```

## Routing

The router receives extracted document text and asks the LLM to classify it.

**Accepted:**
- Vendor invoice

**Refused:**
- Receipt
- Purchase order
- Quotation
- Delivery note
- Generic letter
- Random PDF
- Unrelated image
- Unsupported form
- Any document with insufficient evidence

A receipt is the most important look-alike to distinguish from an invoice.

If evidence is insufficient, the router returns `unknown` and processing stops.

## Extraction

The invoice specialist extracts these fields:

| Field | Type | Notes |
|-------|------|-------|
| vendor_name | string | Vendor/supplier name |
| invoice_number | string | Invoice identifier |
| invoice_date | date (YYYY-MM-DD) | Issue date |
| due_date | date (YYYY-MM-DD) | Payment due date |
| currency | 3-letter code | e.g. USD, EUR |
| subtotal | numeric | Amount before tax |
| tax | numeric | Tax amount |
| total | numeric | Final total |

The specialist is explicitly instructed to **never invent values**. If a field cannot be reliably extracted, it returns `null`.

## Validation

Deterministic Python validation (no LLM judgment) checks:

1. **Required fields** -- vendor_name, invoice_number, invoice_date, currency, subtotal, tax, total must be present
2. **Data types** -- strings are strings, dates are dates, numbers are numbers
3. **Numeric constraints** -- subtotal, tax, total >= 0
4. **Date sanity** -- due_date >= invoice_date (if present)
5. **Arithmetic sanity** -- subtotal + tax ≈ total (within 0.02 tolerance)

If any check fails, status is `needs_review` and the invoice is **not** filed.

## N8N

Validated invoices are sent to an n8n webhook for filing.

**Flow:**
```
FastAPI -> Router -> Specialist -> Validator
   |                                      |
   |                                  Valid
   |                                      |
   |                                      v
   |                                  n8n Webhook
   |                                      |
   |                                      v
   |                              Filing Operation
   |
Invalid / Rejected
   |
   v
Not Filed / Needs Review
```

Only invoices with `status: valid` reach the n8n webhook.

### n8n Workflow Setup

1. In n8n, create a new workflow.
2. Add a **Webhook** trigger.
   - Method: `POST`
   - Path: `/invoice-filing` (or your choice)
   - Copy the webhook URL.
3. Add a destination node (e.g. **Google Sheets**, **Airtable**, **HTTP Request** to your storage API, or **Write Binary File**).
4. Map the webhook body fields to your destination:
   - `vendor_name`
   - `invoice_number`
   - `invoice_date`
   - `due_date`
   - `currency`
   - `subtotal`
   - `tax`
   - `total`
   - `processing timestamp` (use an n8n **Date & Time** node)
   - `validation status` (hardcode `valid` since only valid invoices reach this node)
5. Activate the workflow.
6. Set `N8N_WEBHOOK_URL` in `.env` to the webhook URL.

## API

### Endpoint

`POST /process`

Accepts a multipart file upload.

Supported file types: `.pdf`, `.png`, `.jpg`, `.jpeg`

### Response States

| State | Meaning |
|-------|---------|
| `valid` | Invoice extracted and validated; filed via n8n |
| `needs_review` | Invoice extracted but validation failed |
| `rejected` | Document is not an invoice |
| `filing_failed` | Validated but n8n unavailable |

### Example Response (Valid)

```json
{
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
    "total": 990.00
  },
  "validation": {
    "status": "valid",
    "missing_fields": [],
    "errors": [],
    "is_valid": true
  },
  "filing": {
    "status": "filed",
    "n8n_response": {"status_code": 200},
    "error": null
  }
}
```

### Example Response (Rejected)

```json
{
  "document_type": "unknown",
  "routing_status": "rejected",
  "rejection_reason": "unsupported_document_type",
  "filing": {
    "status": "not_filed",
    "error": "Document rejected by router"
  }
}
```

### Example Response (Needs Review)

```json
{
  "document_type": "invoice",
  "routing_status": "accepted",
  "extracted_data": { ... },
  "validation": {
    "status": "needs_review",
    "missing_fields": ["invoice_number"],
    "errors": [],
    "is_valid": false
  },
  "filing": {
    "status": "not_filed",
    "error": "Validation failed"
  }
}
```

## Running Locally

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set ZHIPUAI_API_KEY to your ZhipuAI key

# Run the API
uvicorn app.main:app --reload
```

## OCR Setup

The application uses `pytesseract` for OCR on image files (`.png`, `.jpg`, `.jpeg`).

`pytesseract` requires the **Tesseract OCR executable** to be installed on the host machine.

### Windows

1. Download the installer from [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki).
2. Install it (default path is usually `C:\Program Files\Tesseract-OCR`).
3. Add the install directory to your `PATH`, or set the `TESSDATA_PREFIX` environment variable if needed.

### macOS

```bash
brew install tesseract
```

### Linux (Debian/Ubuntu)

```bash
sudo apt-get install tesseract-ocr
```

Without Tesseract installed, image uploads may fail text extraction and be routed to `needs_review` or rejected.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ZHIPUAI_API_KEY` | API key for ZhipuAI | (required) |
| `ZHIPUAI_BASE_URL` | Base URL for the ZhipuAI API | `https://open.bigmodel.cn/api/paas/v4` |
| `ZHIPUAI_MODEL` | Model identifier | `glm-4.5` |
| `N8N_WEBHOOK_URL` | n8n webhook endpoint for filing | (required for filing) |
| `API_HOST` | Bind host | `0.0.0.0` |
| `API_PORT` | Bind port | `8000` |

## Swagger Testing

1. Start the API: `uvicorn app.main:app --reload`
2. Open `http://localhost:8000/docs`
3. Use the `/process` endpoint to upload a test document.
4. Observe the routing, extracted fields, validation, and filing result.

### Manual Test Flow

1. Create `.env` from `.env.example` and set `ZHIPUAI_API_KEY` to your ZhipuAI key.
2. Start the API: `uvicorn app.main:app --reload`
3. Open `http://localhost:8000/docs`
4. Upload `tests/fixtures/clean_invoice.pdf`
   - Expected: `routing_status: accepted`, `validation: valid`, `filing: filed` (if n8n is configured)
5. Upload `tests/fixtures/receipt_lookalike.pdf`
   - Expected: `routing_status: rejected`, `filing: not_filed`
6. Upload `tests/fixtures/missing_invoice_number.pdf`
   - Expected: `validation: needs_review`, `missing_fields` includes `invoice_number`
7. Upload `tests/fixtures/wrong_total_invoice.pdf`
   - Expected: `validation: needs_review`, arithmetic error
8. Upload `tests/fixtures/blurry_invoice.png`
   - Expected: `validation: needs_review` (missing fields)

### End-to-End with n8n

1. In n8n, create a new workflow with a **Webhook** trigger (POST, path `/invoice-filing`).
2. Add a destination node (e.g. **Google Sheets**) and map the webhook body fields.
3. Activate the workflow and copy the webhook URL.
4. Set `N8N_WEBHOOK_URL` in `.env` to the copied webhook URL.
5. Restart the API if needed.
6. Upload `tests/fixtures/clean_invoice.pdf` via Swagger.
7. Confirm the response shows `filing: filed` and the record appears in your destination.

## Tests

Run the test suite:

```bash
pytest -v
```

### Test Categories

**Happy path:**
- `test_valid_invoice_is_accepted` -- clean invoice routes through extraction, validation, and filing

**Routing / refusal:**
- `test_unknown_document_is_rejected` -- random PDF is refused
- `test_receipt_is_not_force_fit_as_invoice` -- receipt is refused, not force-fitted

**Missing fields:**
- `test_missing_invoice_number_requires_review` -- missing number triggers review

**Wrong types / values:**
- `test_invalid_numeric_type_requires_review` -- non-numeric subtotal rejected
- `test_invalid_total_requires_review` -- arithmetic mismatch rejected
- `test_due_date_before_invoice_date_requires_review` -- invalid date range rejected
- `test_negative_tax_requires_review` -- negative tax rejected
- `test_invalid_currency_requires_review` -- non-3-letter currency rejected

**Ambiguous:**
- `test_blurry_invoice_requires_review` -- blurry document goes to review, no hallucination

**Negative paths:**
- `test_rejected_document_is_not_filed` -- rejected docs never reach n8n
- `test_invalid_invoice_is_not_filed` -- invalid invoices never reach n8n
- `test_n8n_failure_is_reported` -- n8n failure is honestly reported as `filing_failed`

**API layer:**
- `test_unsupported_file_type` -- `.txt` files are rejected safely
- `test_empty_file_rejected` -- empty PDFs are rejected
- `test_valid_invoice_processing` -- API returns correct response shape
- `test_rejected_document_response` -- API returns correct rejection shape

## Known Limitations / Blind Spots

- **OCR quality** -- blurry scans, handwritten text, and low-resolution images may fail to extract accurately
- **Blurry documents** -- intentionally routed to human review rather than guessed
- **Vendor identity** -- is not independently verified against a vendor master
- **Fraud detection** -- not implemented
- **Tax/legal compliance** -- not implemented
- **Full PO/3-way matching** -- not implemented
- **Payment execution** -- not implemented
- **Vendor onboarding** -- not implemented
- **Full ERP integration** -- not implemented
- **Jurisdiction-specific accounting rules** -- not implemented

Uncertain cases always go to review rather than being guessed or auto-corrected.
