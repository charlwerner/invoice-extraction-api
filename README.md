# Invoice Extraction API

A FastAPI service that takes an invoice PDF and returns its contents as validated, typed JSON.

> **Status:** work in progress. The upload checks, the PDF-to-text step and the extraction step work. The extraction step sends the PDF's text to Claude (Anthropic API), so the server needs the `ANTHROPIC_API_KEY` environment variable. There is no hosted version: every request is a paid API call, so you run it yourself with your own key.

For what it does and why it is built this way, see the [write-up](WRITEUP.md).

## Run with Docker

Build the image from the repo root:

```
docker build -t invoice-extraction-api .
```

Start a container, passing your own Anthropic API key in when it starts:

```
docker run --rm -e ANTHROPIC_API_KEY -p 127.0.0.1:8000:8000 invoice-extraction-api
```

`-e ANTHROPIC_API_KEY` copies the variable from your shell into the container, so set it in your shell first. The key is not stored in the image. `127.0.0.1` makes the container reachable from your own machine only.

Then open http://127.0.0.1:8000/docs and upload a PDF to `POST /extract`.

## Endpoint

`POST /extract`

### Input

One invoice PDF, sent as a file upload (`multipart/form-data`) in the form field `file`.

### Success: 200

Returns an `Invoice`:

| field            | type           | required |
|------------------|----------------|----------|
| vendor_name      | str            | yes      |
| vendor_address   | str            | no       |
| invoice_number   | str            | yes      |
| invoice_date     | date           | yes      |
| due_date         | date           | no       |
| customer_name    | str            | no       |
| customer_address | str            | no       |
| line_items       | list[LineItem] | yes      |
| subtotal         | Decimal        | no       |
| tax              | Decimal        | no       |
| total            | Decimal        | yes      |
| currency         | str            | no       |

Each `LineItem`:

| field       | type    | required |
|-------------|---------|----------|
| description | str     | yes      |
| quantity    | Decimal | yes      |
| unit_price  | Decimal | yes      |
| amount      | Decimal | yes      |

Dates are returned as `YYYY-MM-DD` strings and decimals as strings (for example `"5.00"`).

Validation rules:
- line item amounts add up to `subtotal` (skipped if `subtotal` is missing)
- `subtotal + tax = total` (skipped if either is missing)

### Errors

| problem                                   | code | detail                                                   |
|-------------------------------------------|------|----------------------------------------------------------|
| no file attached                          | 422  | FastAPI's default message                                |
| file is not a PDF                         | 415  | Only PDF files allowed                                   |
| file is empty (0 bytes)                   | 400  | File is empty                                            |
| file too big (> 2 MB)                     | 413  | File is too large                                        |
| file is not a valid PDF                   | 400  | File is not a valid PDF                                  |
| valid PDF, no text                        | 422  | PDF contains no text                                     |
| call to Claude fails                      | 502  | Extraction service unavailable                           |
| Claude's reply fails the validation rules | 502  | Could not extract a valid invoice (totals may not match) |
| Claude returns no invoice                 | 502  | Could not extract an invoice from this document          |
