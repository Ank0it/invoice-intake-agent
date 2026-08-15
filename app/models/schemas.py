from pydantic import BaseModel, Field, field_validator
from datetime import date
from decimal import Decimal
from typing import Optional
import re


class InvoiceData(BaseModel):
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    currency: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    total: Optional[Decimal] = None

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip().upper()
        if not re.match(r"^[A-Z]{3}$", v):
            raise ValueError(f"Currency must be a 3-letter code, got: {v}")
        return v

    @field_validator("subtotal", "tax", "total", mode="before")
    @classmethod
    def validate_numeric_fields(cls, v):
        if v is None:
            return None
        if isinstance(v, (int, float, str)):
            try:
                return Decimal(str(v))
            except Exception:
                raise ValueError(f"Invalid numeric value: {v}")
        if isinstance(v, Decimal):
            return v
        raise ValueError(f"Invalid numeric type: {type(v)}")

    @field_validator("subtotal", "tax", "total")
    @classmethod
    def validate_non_negative(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is None:
            return None
        if v < 0:
            raise ValueError(f"Value must be non-negative, got: {v}")
        return v


class ValidationError(BaseModel):
    field: str
    message: str


class ValidationResult(BaseModel):
    status: str
    missing_fields: list[str] = []
    errors: list[ValidationError] = []
    is_valid: bool = False


class RoutingResult(BaseModel):
    document_type: str
    status: str
    reason: Optional[str] = None


class FilingResult(BaseModel):
    status: str
    n8n_response: Optional[dict] = None
    error: Optional[str] = None


class ProcessingResponse(BaseModel):
    document_type: str
    routing_status: str
    rejection_reason: Optional[str] = None
    extracted_data: Optional[InvoiceData] = None
    validation: Optional[ValidationResult] = None
    filing: Optional[FilingResult] = None
