# Document comparison

Review text changes side by side in the original PDF layout. This prototype compares two fictional 20-page handbooks with **17 edits**. Use **Next change** to skip unchanged pages or zoom in to inspect the wording.

## Screenshots

**Page 1 · Replacement** — The response time drops from four hours to two. Red marks the original wording and green marks the revision.

![Original and revised request intake policies with four and two highlighted](docs/screenshots/replacement.jpg)

| Page 3 · Addition | Page 5 · Deletion |
| --- | --- |
| The shift log now requires the local time zone. | The instruction to print a receipt is gone. |
| ![New time zone instruction highlighted in green](docs/screenshots/addition.jpg) | ![Removed receipt instruction highlighted in red](docs/screenshots/deletion.jpg) |

Select any screenshot to enlarge it. You can also open the [original handbook](sample-documents/handbook-original.pdf) and [revised handbook](sample-documents/handbook-revised.pdf).

## How it works

The demo pairs pages by number. FastAPI uses pdfplumber to extract word positions and Python’s SequenceMatcher to identify edits. React draws highlights over PDF.js previews using fractions of the page dimensions.

## Run locally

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

Add validated two-file upload and alignment across page breaks. The current demo only reads the bundled PDFs. DOCX, OCR and formatting comparison are unsupported.
