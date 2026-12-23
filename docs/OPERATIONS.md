# Installation and operating guide

## 1 · First run
1. Extract everything. On Windows right-click the ZIP, choose Extract All and select D:\Projects\ResolveAI-Reference. Open the folder containing app.py. Do not merge with D:\Projects\ResolveAI. On macOS or Linux use a writable home directory.
2. Install [Python 3.12](https://www.python.org/downloads/) if needed. Use a modern browser. Check with `py -3.12 -c "import sqlite3; print(sqlite3.sqlite_version)"` on Windows. Replace py -3.12 with python3 on macOS or Linux. The examples below use python for your selected interpreter.
3. From the folder containing app.py run `python app.py`. Alternatively use start.cmd on Windows or `sh start.sh` on Unix. Keep the terminal open. Visit http://127.0.0.1:8765. The exact host matters for local request checks.
4. Choose VPN, keep One person selected, leave Ollama off and click Analyse incident. Expect Network, P3, VPN-809. Expand evidence and confirm the recommended check appears in the source. Rate it and verify the recent row. Select Unknown and submit again. Expect manual review. Select Outage and verify P1.
5. Ctrl+C stops the server. Restart to see stored ratings. To reset, stop both hosts and move runtime/tickets.db to a backup outside the repository. A new database is created on the next request.

## 2 · Optional screenshot support
Install [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English training data. On Windows use the Windows installer linked from that page and add the directory with tesseract.exe to PATH. The app also checks the standard Program Files location. On macOS with Homebrew run `brew install tesseract`. On Debian or Ubuntu run `sudo apt install tesseract-ocr tesseract-ocr-eng`.

Open a new terminal and run `tesseract --list-langs`. Look for eng. Restart the server. Upload data/example.png with an empty description. Confirm the digits 809 before analysing. Only trusted PNG/JPEG files up to 3 MB. A compressed size check alone cannot guarantee safe decoding. If OCR is missing, type the text. Clear the description when switching incidents. New OCR text appends to existing text.

## 3 · Enable real local generation
Install [Ollama](https://ollama.com/download). The first download needs internet, disk space and memory. On a 16 GB machine start with the smaller suggested model. Verify the model licence before redistribution. No weights are in this ZIP.

```
ollama pull qwen2.5:1.5b
ollama list
ollama run qwen2.5:1.5b "Reply with ready"
```
Exit the interactive prompt with /bye. Keep the Ollama app running. If no service is active start ollama serve separately. In ResolveAI select VPN, enable Ollama, choose v1 and analyse. Look for Ollama v1 and the correct source. Repeat with v2. Review is a valid response on refusal, bad JSON, wrong citation or timeout. A guide excerpt is never labelled generated. The service receives the confirmed text and top guide at 127.0.0.1:11434/api/chat. Review its own logging settings before use.

To select another installed model in UCRT64 run `RESOLVE_MODEL=qwen2.5:3b python app.py`. PowerShell users set `$env:RESOLVE_MODEL="qwen2.5:3b"` before launch. Use the same method with RESOLVE_PORT=8877 if port 8765 is busy. NO_BROWSER=1 disables automatic opening. No .env file is needed.

## 4 · Advanced server
The standard version and advanced version use the same front end, data and policy. Stop the first server before switching. Python 3.12 is recommended. Create a disposable virtual environment. In UCRT64 on Windows use the following.
```
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m pip check
python -m uvicorn advanced:api --host 127.0.0.1 --port 8765
```
On macOS/Linux create it with python3 and activate using `source .venv/bin/activate`. In Windows PowerShell use `.\.venv\Scripts\python.exe` instead of python without activating. Visit the same URL manually. Check the LangGraph label. The graph routes directly to END on review. LangChain Core formats the JSON evidence for the optional model path. For reproducibility save the tested environment with `python -m pip freeze > environment-local.txt` and review paths before sharing. Dependencies are range-constrained, not fully locked.

## 5 · Developer checks
```
python -m unittest discover -s tests -v
python evaluate.py
python -m pip install scikit-learn
python compare.py
```
The last two commands are optional. Compare macro F1 on the same labelled queries. To track a run, install mlflow in a separate environment, run `python evaluate.py --track` then `mlflow ui --host 127.0.0.1` in the same folder. Inspect ResolveAI at http://127.0.0.1:5000. Use local tracking settings and synthetic CSVs only. The tracker logs all files in data. Disable any remote tracking URI before use.

## 6 · Docker alternative
With Docker Desktop or Docker Engine running, execute these commands from the project root.
```
docker build -t resolveai:local .
docker run --rm -p 127.0.0.1:8765:8765 -v resolve-data:/desk/runtime resolveai:local
```
This runs the advanced text workflow. OCR binaries and Ollama are outside this image. Use native mode for those features. The named volume keeps ratings across containers. Stop with Ctrl+C. Keep the service private.

## 7 · Upload to GitHub
Use the extracted reference folder only. Install Git and sign in to GitHub. Create a new empty private repository named ResolveAI. Leave the README, licence and ignore template unchecked. Copy its HTTPS URL. For details see [GitHub’s local code guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github).
```
git init -b main
git status --short
git add .
git diff --cached --stat
git diff --cached --name-only
git check-ignore -v runtime/tickets.db .env .venv/
```
Inspect every staged filename. Exclude secrets, real tickets, personal screenshots, virtual environments, local paths and databases. Check that .github/workflows/checks.yml is included. If Git requests your identity, configure user.name and user.email locally. Use a GitHub no-reply address if desired. Replace YOUR_USERNAME below.
```
git commit -m "Add ResolveAI triage app, tests and documentation"
git remote add origin https://github.com/YOUR_USERNAME/ResolveAI.git
git remote -v
git push -u origin main
```
Complete browser or credential-manager authentication. Never paste a token into a remote URL. Visit the repository, check the README, open Actions and inspect each job. Clone into another directory and run the smoke test before making it public. If origin exists inspect it with git remote -v. If the remote contains other commits, clone it separately and copy the intended files there. Avoid a force push.

For later changes create a branch with `git switch -c improve-routing`, edit, test, stage specific paths, commit and run `git push -u origin improve-routing`. Open a pull request. Explain the observed failure and include before/after results. GitHub stores code. It does not execute this Python server via GitHub Pages.

## 8 · Troubleshooting
- Python missing or Windows Store opens. Use py -0p to list interpreters and select py -3.12. On Linux install the OS Python and venv packages.
- Missing files. Confirm app.py, web, prompts and data are siblings. Extract all files before launching.
- Browser blank. Open the printed URL including the port. Avoid opening index.html directly. For HTTP 403 use 127.0.0.1 and the original port. If you disabled JavaScript, allow it for this local page.
- Database locked or read-only. Stop duplicate processes, move to a writable non-synced directory and restart.
- All queries review. Start with VPN error 809, one person and Ollama disabled. Check the CSV headers and restart after changing training data. Inspect queue disagreement and matched terms.
- Missing optional modules. Run python -m pip --version in the active environment. Use the same interpreter for pip and uvicorn. The core app still runs without them.
- OCR digits wrong. Use a clearer crop and correct them manually. Enter only the relevant line.
- Slow local AI. Check ollama list and the service separately. Reduce model size and close memory-heavy processes. A timeout sends the result to review.
