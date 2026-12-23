# Architecture and implementation
## Problem and scope
Support agents repeatedly read symptoms, decide who owns them and search troubleshooting notes. A plausible unsupported answer creates rework. ResolveAI gives the analyst a suggested queue, an evidence trail and an explicit handoff. It supports English text plus optional screenshot OCR. It cannot change systems, verify a root cause or close a real ticket.

## Data flow
```mermaid
flowchart TD
 A[Text] --> C[Analyst confirms input]
 B[Screenshot] --> O[Tesseract OCR]
 O --> C
 C --> D[Validate and predict queue]
 D --> E{Outage or sensitive?}
 E -->|Yes| R[Manual review]
 E -->|No| F[TF-IDF guide search]
 F --> G{Evidence adequate?}
 G -->|No| R
 G -->|Yes| H{Ollama enabled?}
 H -->|No| I[Quote guide]
 H -->|Yes| J[Generate and verify ID]
 J -->|Invalid| R
 J -->|Valid| K[Analyst checks draft]
 I --> K
 R --> L[SQLite and ratings]
 K --> L
```
## Code map and build order
1. Read data/train.csv. Its grain is one example per row. There are six per queue. The guide corpus has one row per procedure. Each ID is stable. eval.csv holds a query and the expected guide, with blank meaning review.
2. Follow engine.py from read through predict. Tokenization converts Wi-Fi to wifi and extracts lowercase ASCII letters and numbers. Each category has a bag of token counts. Within each class, P(word) = (count + 1) / (total tokens + vocabulary size). This is Laplace smoothing. Adding logs avoids tiny probability products. Unknown words are skipped by the classifier. No known terms gives Unknown.
3. Read vector and search. TF is the term count. IDF = 1 + ln((1 + guide count)/(1 + guides containing term)). Divide each weighted vector by its Euclidean length. The dot product is cosine similarity. Search uses keywords only and returns three IDs, matched words and guide text. Query terms absent from the corpus still contribute to query length. Scores are rounded before gating.
4. Trace screen. Single user gives P3, a team P2 and an outage P1. The small sensitive-pattern list and P1 skip retrieval. The gate requires score at least 0.22, two distinct matching terms or a recognised code, margin at least 0.07 over second place and queue agreement. Candidate scores do not certify relevance.
5. Trace compose and generate. The best guide supplies two sentences in excerpt mode. Generated mode sends only the text and best guide with a versioned system prompt to a local model. The response must be a draft with an exact source ID and 1–800 nonblank characters after trimming. Bad responses or transport failures go to review. Citation presence does not prove entailment.
6. app.py serves web/index.html and dispatches local requests. JavaScript renders strings using textContent. The HTTP handler validates request size and a custom header. Optional OCR uses a subprocess with stdin and a timeout. The image is processed separately and the analyst edits the text before submission.
7. advanced.py uses a typed shared state, a screen node and a conditional edge to compose or END. The normal server executes the same Python functions directly. Each request has its own state. A new SQLite connection handles each operation. MLflow can log evaluation metrics, while the UI shows recent operational counts.
8. Read tests/test_app.py. Unit tests isolate the model call with mocks. A temporary database tests feedback without changing existing records. The CI workflow runs the core tests and prints evaluation on three operating systems. Evaluation scores do not automatically fail CI.

## API and persistence
Use POST with X-Resolve set to 1. The UI and both servers share these paths. In UCRT64 try the following while the server runs.
```
curl -H 'X-Resolve: 1' -H 'Content-Type: application/json' -d '{"text":"VPN error 809","impact":"single","llm":false,"version":"v1"}' http://127.0.0.1:8765/triage
```
- /triage accepts a 3–3000 character trimmed description, impact single/team/outage, Boolean llm and version v1/v2. Returns id, queue, priority, action, mode, answer, reason, source, hits and engine time ms.
- /ocr accepts raw PNG/JPEG bytes. Read text from the response. The native handler rejects oversized bodies before reading. The graph host checks size after buffering.
- /history accepts {} and returns the last 20 decisions, OCR detection and graph flag. /rate takes an integer id and Boolean helpful. A second rating replaces the first.
- decisions has one row per submission. id is an integer primary key, created is UTC. queue, priority, action, source, mode, ms and nullable helpful describe the outcome. The app database excludes raw inputs, images and generated answers. Duplicate submissions create separate rows. There is no stored full-text audit trail.

## Results and interpretation
Run python evaluate.py to reproduce docs/results.json. Of 25 supported cases, 23 had the right queue and 24 included the expected guide among three candidates. 20 produced the expected draft. Of 12 expected reviews, 11 were referred. Overall coverage was 21/37 and correct guide selection among drafts was 20/21. Macro F1 of 0.9374 is for the queue classifier across the supported subset only. No LLM or OCR quality is measured by these figures.

These 37 examples are synthetic, small, English-only and related to the vocabulary used in development. Five paraphrases went to review. An old VPN error in a new payroll incident produced an incorrect draft. The three optional scikit-learn pipelines each scored 23/25 queue predictions in the recorded run. That small tie is insufficient evidence to prefer a model.

## How to improve and measure
Add one issue family at a time. Write distinct realistic paraphrases and assign all variants of an incident to one split. Keep an untouched final set. Validate IDs, labels, duplicates and required columns before replacing CSVs. Restart the server and rerun tests. Use Git to roll back guide changes.
For prompts, keep model, source, ticket and settings fixed. Run v1 and v2 on the same cases, randomise review order, score source correctness, unsupported instructions and useful drafts separately. Measure warm and cold latency. For OCR compare exact error-code matches on clean and blurred screenshots. Never use the matching source ID alone as a correctness measure.
