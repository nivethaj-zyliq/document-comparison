# Document comparison

This local prototype compares two fictional, single-page service agreements. The Reporting clause changes from “monthly” to “weekly”. FastAPI uses pdfplumber to extract word positions and Python’s SequenceMatcher to identify edits. React draws highlights over PDF.js previews using fractions of the page dimensions.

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

Open [the local preview](http://127.0.0.1:5173). Vite forwards API requests to port 8000. Try zooming in and check that the colored rectangles stay over the two changed words.

## Verify changes

```sh
.venv/bin/python -m pytest -q
npm run build --prefix frontend
```

To regenerate the bundled samples, run `.venv/bin/python sample-documents/generate.py`. Keep the two tracked sample files fictional. Never replace them with work documents.

## Next milestone

Add validated two-file upload and multi-page text comparison. The current demo only reads the bundled PDFs. DOCX, OCR and formatting comparison are unsupported.
