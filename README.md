# ResolveAI · Local IT support desk

Triage a synthetic incident, inspect three matching guides and review a proposed response. An explicit review path handles outages and weak matches. The app never contacts an employee or changes a device.

**Start here.** Extract the entire ZIP into a new writable folder. Keep it separate from your learning repository. Install desktop Python 3.12 with SQLite support. No GPU, account, pip packages or network access required for the basic app.

- Windows: double-click start.cmd or run `py -3.12 app.py` in the extracted folder.
- macOS / Linux: open Terminal there and run `python3 app.py`.
- UCRT64 with Python active: `python app.py`.
- Open http://127.0.0.1:8765 if needed. Click VPN then Analyse incident, inspect VPN-809 and rate the result. Try Unknown and Outage. Stop with Ctrl+C.

![ResolveAI support desk](docs/desk.png)

## What ships

- Offline multinomial Naive Bayes queue classifier, TF-IDF search and evidence rules. The default draft quotes a guide.
- Optional generative RAG with local Ollama, two prompts and citation checks. Optional English Tesseract OCR for cropped screenshots.
- Optional FastAPI + LangGraph server with LangChain prompt formatting for generation. SQLite decisions, ratings and recent metrics. MLflow logging and scikit-learn comparisons are optional.
- [Setup, GitHub and operations](docs/OPERATIONS.md) · [Architecture and code walkthrough](docs/ARCHITECTURE.md) · [Interview guide](docs/INTERVIEW.md) · [Printable handbook](ResolveAI_Handbook.pdf)
- [Measured results and limitations](docs/results.json) · [Classifier comparison](docs/comparison.txt)

## Verify

Run `python -m unittest discover -s tests -v` and `python evaluate.py`. Substitute python3 or py -3.12 where appropriate. On 37 synthetic examples the baseline gave the right guide on 20/25 supported tickets and routed 11/12 unsupported cases to review. These are development checks only.

## Scope

English portfolio prototype for one local analyst. Use synthetic data and trusted screenshots. Always verify every recommendation. No production authentication, external ticketing integration, automatic remediation, live deployment or warranty. This standalone reference implementation was built with AI assistance. Document your own changes and experiments when sharing it.
