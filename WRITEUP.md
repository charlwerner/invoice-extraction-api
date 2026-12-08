# Write-up: Invoice Extraction API

## What it does

You upload an invoice PDF to `POST /extract` and get the invoice back as typed JSON: vendor, invoice number, dates, line items, subtotal, tax, total and currency.

A request goes through four steps:

1. **Check the upload.** Anything that is not a PDF, is empty, or is over 2 MB is rejected before any work is done.
2. **Turn the PDF into text** with pypdf. A broken PDF or one with no text is rejected here.
3. **Send the text to Claude** using structured outputs, with a Pydantic `Invoice` model as the required output shape.
4. **Validate the result.** The line item amounts must add up to the subtotal, and subtotal plus tax must equal the total. An invoice that fails either check is not returned.

Every failure has its own status code and message, listed in the [README](README.md). The idea behind the whole service is that it fails loudly: you get a validated invoice or a clear error, and never a plausible-looking invoice with wrong numbers.

The code is type-checked with mypy in strict mode, linted with Ruff and tested with pytest in CI. The tests replace the Claude call with a fake, so they are free and repeatable. There is a Dockerfile, and no hosted version: each request is a paid API call, so you run it with your own key.

## A design decision: no streaming

The Claude API can stream its reply piece by piece, and a streaming endpoint is a common feature in LLM services. I left it out on purpose.

An HTTP response sends its status code first, and the code cannot change once the body has started. This service only knows whether an extraction is good after the whole invoice has arrived and the totals have been checked. A streaming endpoint would have to send `200` first, and could then discover that the line items do not add up. By that point the client already holds the unchecked numbers.

I considered streaming the fields and ending with a final "valid" or "invalid" message. That moves the check onto every client: each one has to remember to wait for the last message and throw the data away if it says "invalid". A client that forgets will use bad numbers, which is the exact failure the service exists to prevent.

Streaming helps when a person is watching text appear. The callers here are programs that need a complete invoice before they can do anything with it. So the endpoint waits, validates, and answers once: `200` with a checked invoice, or `502` with the reason.

The cost is that the caller gets no progress signal while the Claude call runs.

## What I would do differently

I would send the PDF itself to Claude, not text extracted from it.

The current design extracts text first, which has two weaknesses. A scanned invoice contains only an image, so it has no text and is rejected with `422`. And text extraction drops the layout, so a table of line items reaches the model as a run of loose words and numbers. Claude accepts PDFs directly and reads each page as both text and image, which covers scans and keeps the table structure.

I chose text extraction because it let me build and test the PDF step and the model step separately. That made the service easier to build, and it is also what narrows the range of invoices it can handle.

A related limit: the real model has been run end to end on one sample invoice. A set of real invoices with known correct answers is the next thing this project needs, so that accuracy is a measured number.
