from unittest.mock import MagicMock

import pytest

from invoice_extraction_api import claude_extract
from invoice_extraction_api.models import Invoice

ACME_INVOICE = Invoice.model_validate(
    {
        "vendor_name": "Acme Supplies Ltd",
        "invoice_number": "INV-1001",
        "invoice_date": "2026-10-01",
        "line_items": [
            {
                "description": "Printer paper",
                "quantity": "10",
                "unit_price": "5.00",
                "amount": "50.00",
            },
            {
                "description": "Toner cartridge",
                "quantity": "2",
                "unit_price": "35.00",
                "amount": "70.00",
            },
        ],
        "subtotal": "120.00",
        "tax": "18.00",
        "total": "138.00",
        "currency": "ZAR",
    }
)


def test_claude_extract(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = MagicMock()
    fake_client.messages.parse.return_value.parsed_output = ACME_INVOICE
    monkeypatch.setattr(claude_extract, "client", fake_client)
    result = claude_extract.extract_invoice("any text")
    assert result == ACME_INVOICE


def test_claude_extract_none(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = MagicMock()
    fake_client.messages.parse.return_value.parsed_output = None
    monkeypatch.setattr(claude_extract, "client", fake_client)
    with pytest.raises(ValueError, match="Claude returned no invoice"):
        claude_extract.extract_invoice("any text")
