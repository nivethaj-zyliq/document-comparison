# Document comparison

This local prototype compares two 20-page fictional operations handbooks, pairing pages by number. There are 17 edits. Pages 4, 10 and 15 are unchanged. FastAPI uses pdfplumber to extract word positions and Python’s SequenceMatcher to identify edits. React draws highlights over PDF.js previews using fractions of the page dimensions.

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
