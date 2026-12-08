from collections.abc import Callable
from typing import Annotated

import anthropic
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import ValidationError

from invoice_extraction_api.claude_extract import extract_invoice
from invoice_extraction_api.models import Invoice
from invoice_extraction_api.pdf_text import pdf_to_text


def get_extractor() -> Callable[[str], Invoice]:
    return extract_invoice


app = FastAPI()

MAX_FILE_SIZE = 2 * 1024 * 1024


@app.post("/extract")
async def extract(
    file: UploadFile,
    extractor: Annotated[Callable[[str], Invoice], Depends(get_extractor)],
) -> Invoice:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Only PDF files allowed")
    contents = await file.read()
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="File is empty")
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File is too large")
    try:
        text = pdf_to_text(contents)
    except ValueError as err:
        raise HTTPException(status_code=400, detail="File is not a valid PDF") from err
    if text.strip() == "":
        raise HTTPException(status_code=422, detail="PDF contains no text")

    try:
        return extractor(text)
    except anthropic.AnthropicError as err:
        raise HTTPException(
            status_code=502, detail="Extraction service unavailable"
        ) from err
    except ValidationError as err:
        raise HTTPException(
            status_code=502,
            detail="Could not extract a valid invoice (totals may not match)",
        ) from err
    except ValueError as err:
        raise HTTPException(
            status_code=502, detail="Could not extract an invoice from this document"
        ) from err
