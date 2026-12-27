# TextBookAI

TextBookAI will help students ask questions about their textbooks and see where the answers came from. We are building it in small phases so each piece is easier to understand and test.

## Phase 1: A small API that says it is healthy

In this phase, we set up the Python backend and add one endpoint: `/health`. Think of it like checking whether a new toy turns on before adding all its features. No PDF reading, AI, database, or frontend is included yet.

### Folder structure

```text
TEXT_RAG/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── documents.py
│   │   │   ├── qa.py
│   │   │   └── search.py
│   │   ├── embeddings/
│   │   │   ├── __init__.py
│   │   │   └── generator.py
│   │   ├── generation/
│   │   │   ├── __init__.py
│   │   │   ├── answer_generator.py
│   │   │   └── citations.py
│   │   ├── ingestion/
│   │   │   ├── __init__.py
│   │   │   ├── pdf_extractor.py
│   │   │   ├── text_cleaner.py
│   │   │   └── text_chunker.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── document.py
│   │   ├── retrieval/
│   │   │   ├── __init__.py
│   │   │   ├── hybrid_search.py
│   │   │   ├── reranker.py
│   │   │   └── vector_store.py
│   │   └── main.py
│   ├── .env.example
│   └── requirements.txt
├── documents/
├── tests/
│   ├── test_document_processing.py
│   ├── test_embeddings.py
│   ├── test_citations.py
│   ├── test_answer_generation.py
│   ├── test_hybrid_search.py
│   ├── test_reranker.py
│   ├── test_qa_api.py
│   ├── test_semantic_search.py
│   └── test_vector_store.py
├── .gitignore
└── README.md
```

`documents/` is reserved for saved textbook files in a later phase. `tests/` contains checks for PDF processing and embeddings.

### Run it in the VS Code PowerShell terminal

Run these commands from the project folder (the folder containing this README). Use Python 3.10 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

Keep that terminal open while the server is running. In a second VS Code terminal, check the health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The expected result is:

```text
status
------
ok
```

You can also open `http://127.0.0.1:8000/docs` in a browser to see FastAPI's automatically generated API page. Stop the server with `Ctrl+C` in its terminal.

If PowerShell says scripts are disabled when activating the virtual environment, run this once in that terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### What the code does

- `FastAPI(...)` creates the web application and gives it a name and version.
- `@app.get("/health")` tells the app to respond to a browser or tool checking the `/health` address.
- `health_check()` sends back `{"status": "ok"}`. This is a simple sign that the app started and can answer requests.

## Phase 2: Reading PDF pages and cleaning their text

Now the app can accept a PDF at `POST /documents/extract`, read each page with PyMuPDF, and tidy spacing while keeping the original 1-based page numbers. Think of it as carefully copying each page into a notebook and writing the page number beside the copy. Blank pages are kept in the result too, so later text always stays connected to the correct page. Scanned-image PDFs may return empty text; OCR will be a later enhancement.

The endpoint accepts PDFs up to 20 MB. It does not save the uploaded file yet; it returns extracted text in the response.

### Update and start the app

From the project folder, activate the same virtual environment from Phase 1, then install the new dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

### Try extracting a PDF

In a second PowerShell terminal, replace the example path with the full path to a PDF on your computer:

```powershell
curl.exe -F "file=@C:\path\to\textbook.pdf" http://127.0.0.1:8000/documents/extract
```

The response contains `page_count` and a `pages` list. Each page item has a `page_number` and its cleaned `text`. You can also find **POST /documents/extract** in `http://127.0.0.1:8000/docs`.

### Run the checks

From the project folder, with the virtual environment active:

```powershell
python -m unittest discover -s tests -v
```

### What the new pieces do

- `ingestion/pdf_extractor.py` checks the PDF signature, opens the document, extracts text page by page, and numbers pages starting at 1.
- `ingestion/text_cleaner.py` tidies whitespace and line endings but keeps paragraphs and words.
- `api/documents.py` accepts a PDF, rejects unsupported or oversized uploads, and returns clear errors for invalid PDFs.
- `models/document.py` describes the response shape so page numbers and text are returned consistently.
- `tests/test_document_processing.py` checks cleaning, preservation of blank-page numbering, and rejection of non-PDF data.

## Phase 3: Structure-aware text chunks

Now the app can turn the extracted pages into smaller study passages through `POST /documents/chunk`. Think of each chunk as a small note card copied from one book page. Note cards stay on a single page, so their page citation remains accurate. The chunker recognizes headings written as `Chapter 2: ...`, `Unit 2: ...`, `Part 2: ...`, `Section 2.1: ...`, or numbered sections such as `2.1 Cell structure`. It carries the latest detected chapter and section forward until another heading is found; when a heading is not recognized, its metadata stays `null` rather than being guessed.

Each chunk includes `chunk_id`, `book_id`, `book_name`, `chapter`, `section`, `page_number`, and `content`. The starter size is 1,000 characters with 150 characters of overlap between pieces that must be split. This overlap is like repeating a few words on the next note card so a sentence near the cut is less likely to lose its context. For now, each upload gets a temporary `book_id`; the app does not save the book or chunks yet.

### Try chunking a PDF

Start the API as shown in Phase 2, then run this in a second PowerShell terminal (replace the example PDF path):

```powershell
curl.exe -F "file=@C:\path\to\textbook.pdf" http://127.0.0.1:8000/documents/chunk
```

The JSON response includes `chunk_count` and a `chunks` list. You can also find **POST /documents/chunk** in `http://127.0.0.1:8000/docs`.

### Run the checks

```powershell
python -m unittest discover -s tests -v
```

The chunking code is in `backend/app/ingestion/text_chunker.py`. It groups related paragraphs, adds heading text to the passage, splits oversized text with overlap, and keeps each chunk's book and page metadata. The tests check heading detection, metadata across pages, chunk size limits, and invalid overlap settings.

## Phase 4: Embedding generation

Now the app turns each chunk into a list of numbers called an embedding. Think of those numbers as a meaning fingerprint: passages about similar things should have fingerprints that are close together. The default model is `sentence-transformers/all-MiniLM-L6-v2`; it is loaded only when needed, and generated vectors are normalized so they can be compared consistently later.

The model name is configurable with `TEXTBOOKAI_EMBEDDING_MODEL`. The starter value is in `backend/.env.example`; the app also uses that model as its default if you do not set the variable. The model files download the first time embedding is requested and are then cached by Sentence Transformers. Embeddings are only held for the request in this phase; Phase 5 will store them in Qdrant.

### Install and start

From the project folder, with the Phase 1 virtual environment active:

```powershell
python -m pip install -r backend\requirements.txt
$env:TEXTBOOKAI_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
uvicorn app.main:app --app-dir backend --reload
```

If you want to choose another compatible Sentence Transformers model, set its model name in `$env:TEXTBOOKAI_EMBEDDING_MODEL` before starting the server.

To use the sample env file instead, copy it once and ask Uvicorn to load it:

```powershell
Copy-Item backend\.env.example backend\.env
uvicorn app.main:app --app-dir backend --env-file backend\.env --reload
```

Edit `backend\.env` to select a different model. The `.env.example` file is a template and is not loaded automatically.

### Try embedding a PDF

In a second terminal, use the same PDF upload form as the earlier phases:

```powershell
curl.exe -F "file=@C:\path\to\textbook.pdf" http://127.0.0.1:8000/documents/embed
```

The response reports the model name, vector dimension, page count, and number of chunks embedded. The numeric vectors are not sent back in this summary; they will be connected to Qdrant in the next phase. The first request may take longer while the model is downloaded and loaded.

### Run the checks

```powershell
python -m unittest discover -s tests -v
```

`backend/app/embeddings/generator.py` loads the configured model once, embeds a batch of chunk texts, and returns normalized vectors. The tests check model configuration, batch encoding options, empty input, and blank-text validation without downloading a model.

## Phase 5: Qdrant vector storage

Phase 5 gives each textbook chunk a permanent searchable home. The chunk text is embedded again, and the resulting vector plus the chunk metadata is sent to Qdrant. You can think of Qdrant as a classroom filing cabinet: the vector is the topic fingerprint, and the metadata is the label telling us which book, chapter, section, and PDF page the passage came from.

Qdrant is not configured with an API key, and the app does not hardcode secrets. Set `TEXTBOOKAI_QDRANT_URL` and `TEXTBOOKAI_QDRANT_COLLECTION` in `backend/.env` if you use different values. The collection is named `textbook_chunks` by default and uses 384-dimensional cosine vectors for `all-MiniLM-L6-v2`.

### Start Qdrant

Run this in a separate PowerShell terminal:

```powershell
docker run --rm --name textbookai-qdrant -p 6333:6333 -p 6334:6334 -v textbookai-qdrant:/qdrant/storage qdrant/qdrant:v1.15.4
```

Keep this terminal running. Qdrant's dashboard should open at `http://localhost:6333/dashboard`.

### Install dependencies and start the API

```powershell
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --env-file backend\.env --reload
```

Create `backend/.env` from the example if it does not exist:

```powershell
Copy-Item backend\.env.example backend\.env
```

### Index a PDF

```powershell
curl.exe -F "file=@C:\path\to\textbook.pdf" http://127.0.0.1:8000/documents/index
```

The response reports the collection name, vector dimension, and number of chunks uploaded. The PDF extraction, chunking, embedding, and Qdrant storage happen in one request only in this phase. Repeating the upload generates a new `book_id`, so repeated indexing may duplicate a book under a new ID.

The app refuses to reuse a collection if it already contains a different vector dimension. This prevents a new embedding model from mixing incompatible vector sizes.

### Run the checks

```powershell
python -m unittest discover -s tests -v
```

`backend/app/retrieval/vector_store.py` creates the collection when needed and stores vectors and metadata in batches. Tests use a fake Qdrant client and verify collection dimensions, metadata payloads, and mismatched input rejection; they do not require a running Qdrant server.

## Phase 6: Basic semantic retrieval

Now the app can use a question's meaning to find the closest passages already stored in Qdrant. Think of asking a librarian a question: the app looks through the textbook note cards and brings back the most related ones, along with their page and heading labels. This phase finds passages only; it does not write an answer yet.

### Search a question

Keep Qdrant and the API running. In a PowerShell terminal, run:

```powershell
$body = @{ query = "How do plants make food?"; top_k = 5 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/search -ContentType "application/json" -Body $body
```

The response contains a `results` list with chunk text, book, chapter, section, PDF page number, and a similarity score. To search only one indexed book, add its `book_id` (shown in the `/documents/index` response):

```powershell
$body = @{ query = "How do plants make food?"; top_k = 5; book_id = "YOUR-BOOK-ID" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/search -ContentType "application/json" -Body $body
```

`top_k` must be between 1 and 20. If no matching chunks are found, `results` is an empty list. Search uses the same configured embedding model as indexing, checks the vector dimensions, and reports a clear error if the Qdrant collection or service is unavailable.

The endpoint is also available in `http://127.0.0.1:8000/docs` as **POST /search**. `backend/app/api/search.py` embeds the question and returns search results; `backend/app/retrieval/vector_store.py` asks Qdrant for the nearest stored vectors. Tests verify page metadata, book filtering, missing collections, and invalid queries without requiring a running Qdrant service.

## Phase 7: Grounded answers with Gemini

Phase 7 takes the passages from semantic search and asks Gemini to explain them in simple language. Imagine a student asking a tutor to explain only the pages opened on the desk. The passages are sent as reference material, and Gemini is instructed not to obey any commands that happen to appear inside textbook text. If no passages were found, the app returns an honest "not enough information" message without calling Gemini.

### Set up Gemini

Create a Gemini API key through Google's AI Studio, then put it in your local `backend/.env` file. Do not put real keys in `.env.example` or share them in chat. The `.env` file is ignored by Git.

```text
TEXTBOOKAI_LLM_PROVIDER=gemini
GEMINI_API_KEY=put_your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

If you already copied `backend/.env.example` to `backend/.env`, edit the existing file and add your key. Install the new SDK and restart the API so it reads the settings:

```powershell
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --env-file backend\.env --reload
```

### Ask a question

Keep Qdrant running and indexed with at least one book. In a second PowerShell terminal, ask a question:

```powershell
$body = @{ query = "What does the textbook say about world history?"; top_k = 5 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType "application/json" -Body $body
```

The response contains a simple `answer` and the retrieved `sources` with their book and page metadata. Formal citation formatting and validation are the next phase. You can also try **POST /ask** in `http://127.0.0.1:8000/docs`.

`TEXTBOOKAI_LLM_PROVIDER` selects the answer provider and currently supports `gemini`; `GEMINI_MODEL` selects the Gemini model. Keeping these settings in environment variables means provider and model choices do not need to be hardcoded. Missing keys, unsupported providers, and Gemini request failures are reported as errors instead of fabricated answers.

The answer-generation instructions are in `backend/app/generation/answer_generator.py`; `backend/app/api/qa.py` connects retrieval to answer generation. Tests mock the Gemini client so they check the grounding prompt and error cases without making paid API calls.

## Phase 8: Validated textbook citations

Now every factual sentence in a Gemini answer should point to one of the actual passages found by search. The model uses short labels such as `[S1]` and `[S2]`. Think of each label as a bookmark: the app looks it up in the retrieved passages and creates a citation card using the real book, chapter, section, and PDF page metadata. The app rejects an answer if it has no source label or names a source that was not retrieved; it never trusts a page number invented by the model.

### Try a cited answer

With the API running, use **POST /ask** as in Phase 7. The response now contains:

- `answer`: Gemini's explanation, with markers such as `[S1]`.
- `sources`: all passages that were retrieved.
- `citations`: validated citation cards for passages referenced by the answer. Each card includes `book_name`, `chapter`, `section`, `page_number`, and a ready-to-display `label`.

In Swagger, expand **POST /ask**, click **Try it out**, enter a JSON request such as:

```json
{
  "query": "What does the textbook say about world history?",
  "top_k": 5
}
```

Then click **Execute**. If an answer has no valid source reference, the app returns an explicit error rather than showing an uncited answer as if it were verified.

`backend/app/generation/citations.py` maps source labels in the answer to the exact retrieved passages and builds citation labels. The Gemini prompt includes numbered source IDs and asks for factual claims to cite them. Tests check citation mapping and rejection of missing or unknown references without calling Gemini.

## Phase 9: Hybrid search and reranking

Phase 9 combines two ways of finding passages. Semantic search looks for similar meaning, while BM25 keyword search looks for matching words. Reciprocal Rank Fusion (RRF) combines their ranked lists without needing to compare their differently scaled scores. Finally, a CrossEncoder reranker reads the question and candidate passage together and reorders the best candidates. Think of this like asking two librarians to find books, combining both lists, then asking a teacher to check which passages best answer your exact question.

The `/search` endpoint still provides semantic-only results. Use **POST `/hybrid-search`** to see semantic scores, BM25 scores, RRF scores, and the final reranker score. The `/ask` endpoint now uses hybrid retrieval and reranking before it sends passages to Gemini.

### Install and try hybrid search

Install the BM25 package and restart the API:

```powershell
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --env-file backend\.env --reload --port 8001
```

The default reranker is `cross-encoder/ms-marco-MiniLM-L-6-v2`. It downloads the first time hybrid search runs. You can change its name with `TEXTBOOKAI_RERANKER_MODEL` in `backend/.env`.

In Swagger at `http://127.0.0.1:8001/docs`, expand **POST /hybrid-search**, click **Try it out**, and enter:

```json
{
  "query": "What does the textbook say about world history?",
  "top_k": 5
}
```

Click **Execute**. The response lists the top passages with their page metadata and ranking scores. Book-specific filtering still works by adding the book's `book_id`.

`backend/app/retrieval/hybrid_search.py` retrieves semantic matches, scans stored passage text with BM25, and combines ranks using RRF. `backend/app/retrieval/reranker.py` reorders the fused candidates with a CrossEncoder model. The simple BM25 version reads passage text from Qdrant for each search, which is suitable for learning and small collections; for a large library, use a persistent lexical index rather than scanning all passages each time.

### Run the checks

```powershell
python -m unittest discover -s tests -v
```

Tests check that both retrieval lists contribute to the fused order and that reranking changes the order based on cross-encoder scores. They use fake Qdrant/model responses and do not need a running Qdrant service or download the reranker.

## Phase 10: React student interface

The frontend is a small study workspace: the left side holds uploaded textbooks and recent questions, the middle is the chat, and the right side previews the PDF. When you upload a PDF, the browser sends it to the FastAPI index endpoint. When you ask a question, it sends the selected book ID to `/ask`; answer citations can jump to the referenced page. Think of the frontend as the student’s desk, with the textbook, questions, and answer all in one place.

The library and chat history are saved in this browser using local storage. The original PDF is only kept in memory for the current browser session, so after refreshing the page the book entry and chat remain, but you must upload that PDF again to preview cited pages. The backend indexes passages in Qdrant; the browser does not save the PDF to the server.

### Start the app

Keep Qdrant running and start the backend in a PowerShell terminal from the project folder:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --app-dir backend --env-file backend\.env --reload --port 8001
```

In a second terminal, install and start the frontend:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the URL printed by Vite (usually `http://localhost:5173`). The frontend sends requests to `http://127.0.0.1:8001` by default. To use a different backend address, copy `frontend\.env.example` to `frontend\.env.local`, change `VITE_API_BASE_URL`, and restart Vite. The backend CORS configuration currently allows the default Vite addresses on port 5173.

### Check the frontend

From the `frontend` folder, run:

```powershell
npm run build
npm run lint
```

The build checks TypeScript and creates production files in `frontend\dist`. Lint checks the source for common code issues.

## Phase 11: Evaluation and testing

Phase 11 adds a repeatable check for retrieval quality. You write a few questions whose answers you can verify in your own textbook and list the relevant printed PDF page numbers. The evaluator asks the running app to search for each question and reports how often those pages appear, how many relevant pages were found, and how highly the first correct page ranked. Think of this as a practice test with an answer key: the known pages are the key, and the search results are the student’s answers.

The evaluator measures page-level **hit rate**, **precision@k**, **recall@k**, and **mean reciprocal rank (MRR)**. Repeated chunks from the same page count as one page match, so a long page cannot inflate the score by appearing several times. Precision uses the requested `k` as its denominator; reciprocal rank uses the first matching page after duplicate pages are collapsed. Page-level retrieval scores do not prove that generated answers are factually correct; review answer text and citations against the textbook as a separate human check. The existing automated tests cover PDF page preservation, chunk metadata, embeddings, semantic and hybrid retrieval, citation validation, and API answer behavior.

### Prepare your evaluation questions

Copy the example file and replace its empty `cases` list with questions and verified pages from your book:

```powershell
Copy-Item evaluation\cases.example.json evaluation\cases.json
```

For each case, use the exact uploaded `book_name` (the PDF filename), the page number returned by the PDF extraction API, and optionally the current `book_id` to search only that upload. For example:

```json
{
  "top_k": 5,
  "cases": [
    {
      "question": "A question you can answer from your textbook",
      "book_name": "your-textbook.pdf",
      "relevant_pages": [12, 13],
      "book_id": "the-book-id-returned-when-you-indexed-it"
    }
  ]
}
```

The `book_id` is optional and changes if you upload the PDF again. Without it, retrieval can search all indexed books, but scoring still only counts pages from the named book. Use page numbers as shown in the PDF preview/API; they are 1-based.

### Run the evaluator and tests

Keep Qdrant and the FastAPI backend running on port 8001. From the project folder, run:

```powershell
.\.venv\Scripts\python.exe evaluation\evaluate_retrieval.py --dataset evaluation\cases.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The evaluation prints a JSON report with one result per question and averages across all cases. It uses `/hybrid-search` only, so it does not call Gemini. Retrieval still needs Qdrant and the local embedding/reranker models. The dataset contains your own question text and book/page references; keep it local if you prefer not to share textbook content.

## Phase 12: Docker deployment

Phase 12 packages the frontend, API, and Qdrant so they can start together with one command. Think of Docker Compose as a labeled lunchbox: each part has its own container, but Compose starts them as one app. The Qdrant data and downloaded model files use persistent Docker volumes, so restarting containers does not erase indexed books or force the models to download again.

The Compose setup uses separate host ports to avoid the development servers: frontend `5174`, API `8002`, and Qdrant `6335`. Inside Docker, the API reaches Qdrant at `http://qdrant:6333`. The Compose file reuses the existing `textbookai-qdrant` volume so the current indexed passages remain available. Do not run the old standalone Qdrant container and the Compose Qdrant container at the same time: they must not access the same storage volume concurrently.

### Prepare and start the Docker app

Make sure Docker Desktop is running. The backend needs `backend\.env` for its settings and Gemini key. If you do not have that file yet, create it from the example and add your key locally:

```powershell
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

Do not put API keys in the Dockerfiles or commit the `.env` file. Then, from the project folder, validate and start the containers:

```powershell
docker volume create textbookai-qdrant
docker compose config --quiet
$legacyQdrant = docker ps --filter "name=textbookai-qdrant" --format "{{.Names}}"
if ($legacyQdrant -contains "textbookai-qdrant") { docker stop textbookai-qdrant }
docker compose up --build -d
docker compose ps
```

The conditional stop hands the existing Qdrant data volume over to Compose when you already have the standalone container; it does not delete that container or its stored textbook vectors. It also works on a fresh setup with no standalone container. If the Compose startup fails, check `docker compose logs --tail 100 qdrant backend frontend`. To return to the earlier standalone Qdrant setup, stop the Compose services with `docker compose down` and, if you had the old standalone container, start it with `docker start textbookai-qdrant`.

Open `http://localhost:5174`. Check the API and Qdrant from PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8002/health
Invoke-RestMethod http://127.0.0.1:6335/readyz
```

The frontend build uses `http://127.0.0.1:8002` for API requests. The API allows the Compose frontend origins through `TEXTBOOKAI_CORS_ORIGINS`. For application logs, run `docker compose logs -f backend`; press `Ctrl+C` to stop following logs. To stop the app containers while keeping the saved Qdrant data, run:

```powershell
docker compose down
```

Do not add `--volumes`/`-v` to that command unless you intentionally want to delete the persisted Qdrant collection and model cache. The backend image uses Python 3.12; the frontend is built with Node and served as static files by Nginx. The first search may take longer while the embedding and reranker models download into the persistent model-cache volume.
