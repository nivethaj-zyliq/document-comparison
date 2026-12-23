# Document comparison

Review text changes side by side in the original PDF layout. Choose an original and a revised text-based PDF, then select **Compare PDFs**. The viewer opens with two fictional 20-page handbooks containing **20 edits**. The first four are on page 1.

Use **Previous change** and **Next change** to move one edit at a time. A dark outline marks the active edit. Green indicates additions, red indicates removals, and yellow indicates modified wording. Use the page selector to inspect unchanged pages, or **Reset to sample** to clear both file selections.

## Screenshots

**Four edits on page 1** — Select **Next change** three times from the first edit. The counter advances to **4 of 20** while both previews stay on page 1. The revised text adds “business”, removes “existing”, changes “four” to “two” and replaces “first” with “original”.

![Page 1 showing all four edits with the fourth selected in the Example section](docs/screenshots/same-page.jpg)

**Page 1 · Replacement** — The response time drops from four hours to two. Change 3 of 20 is highlighted in yellow in both PDFs.

![Original and revised request intake policies with four and two highlighted](docs/screenshots/replacement.jpg)

| Page 3 · Addition | Page 5 · Deletion |
| --- | --- |
| The shift log now requires the local time zone. | The instruction to print a receipt is gone. |
| ![New time zone instruction highlighted in green](docs/screenshots/addition.jpg) | ![Removed receipt instruction highlighted in red](docs/screenshots/deletion.jpg) |

Select any screenshot to enlarge it. You can also open the [original handbook](sample-documents/handbook-original.pdf) and [revised handbook](sample-documents/handbook-revised.pdf).

## How it works

FastAPI extracts visible words and coordinates with pdfplumber. RapidFuzz finds the longest common subsequence of words across the two documents. Whitespace and page breaks alone do not count as edits. Each contiguous span of changed words counts as one difference, split across pages when needed. PDF.js renders the selected pages locally. The two page numbers may differ after a page insertion.

The local API accepts multipart fields named `original` and `revised` at `POST /api/compare`. It returns page counts and ordered changes with IDs, types, text and page-relative word boxes. Open [API documentation](http://127.0.0.1:8000/docs) while the backend is running.

### File handling and limits

Use trusted, text-based PDFs. By default each upload is limited to 10 MB, 50 pages and 50,000 words. Set `MAX_FILE_MB` and `MAX_PAGES` in the API environment to adjust the first two limits. FastAPI may temporarily spool files to disk and closes the uploads after the request. The app does not save comparisons. Keep work documents outside this public repository.

Encrypted documents and files without selectable text are rejected. Image-only regions, formatting changes and blank page insertions are not text edits. Multiple columns, repeated passages and unusual font encodings can affect reading order or alignment.

## Run with Docker Compose

With Docker Desktop running, stop any local servers occupying ports 5173 and 8000. From the repository root, run

```sh
docker compose up --build
```

Open [the comparison viewer](http://127.0.0.1:5173). The frontend starts after the backend health check passes. Both host ports are bound to loopback. Stop the services with `docker compose down` from the repository root. Rebuild after changing code. This configuration runs a development server for local use.

## Run without Docker

Use Node.js 24 and Python 3.9–3.12. From the repository root, set up both environments once.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
```

Start the API in one terminal.

```sh
.venv/bin/python -m uvicorn backend.main:app --reload
```

In a second terminal at the repository root, start the frontend.

```sh
npm run dev --prefix frontend -- --host 127.0.0.1
```

Open [the local preview](http://127.0.0.1:5173). Vite forwards API requests to port 8000. Try Next change on page 3. It skips unchanged page 4 and highlights the deleted sentence on page 5.

## Verify changes

```sh
.venv/bin/python -m pytest -q
npm run build --prefix frontend
```

To regenerate the bundled samples, run `.venv/bin/python sample-documents/handbook.py`. The original one-page fixtures used by the API tests come from `sample-documents/generate.py`. Keep all samples fictional. Never replace them with work documents.

## Next milestone

Add synchronized scrolling and DOCX conversion. OCR and formatting comparison remain outside the current scope.
