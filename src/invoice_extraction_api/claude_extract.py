from anthropic import Anthropic

from invoice_extraction_api.models import Invoice

client = Anthropic()

EXTRACTION_PROMPT = "Extract the invoice data from the text below. Use only values that appear in the text. If the invoice does not show an optional field, leave it empty. Copy every number exactly as written."


def extract_invoice(text: str) -> Invoice:
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        messages=[{"role": "user", "content": f"{EXTRACTION_PROMPT}\n\n{text}"}],
        output_format=Invoice,
    )

    if response.parsed_output is None:
        raise ValueError("Claude returned no invoice")

    return response.parsed_output
