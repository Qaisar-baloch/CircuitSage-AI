# CircuitSage AI 4.4

A Pakistan pilot for guided electronics troubleshooting. Describe a fault in English, Urdu or Roman Urdu, compare repair, used and new quotes in PKR, and export a repair passport.

## React and FastAPI preview

Use Python 3.12 in a virtual environment. The browser bundle is included.

```sh
python -m pip install -e ".[app,rag,test]" fastapi uvicorn httpx
python -m uvicorn v4.server:app --host 127.0.0.1 --port 8510
```

Open http://127.0.0.1:8510 and try a simulated case. Groq is optional. Use only a free plan with billing disabled. Never commit keys or upload identifiable photos. Run python -m unittest discover -s v4 for API and interview tests.

Local preview only. History is unencrypted. Assessments are preliminary. Do not use for live electrical work. See [development notes](v4/README.md).

## Legacy Streamlit preview

# CircuitSage AI | Pakistan pilot

Run on Windows with Python 3.12 from the extracted project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[app,rag,test]"
.\.venv\Scripts\python.exe setup_model.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Internet is required for installation and the first model download. Test data is synthetic. No API key is required for the local demo. The optional Groq flow needs an account on the free plan. Only send non-sensitive, consented text and images. No account credentials belong in the repository.

Assistant supports six device families, custom intake, local examples, optional Groq conversation, observed symptoms, quotes and passport export. Workshop has the five curated profiles, model-specific manual retrieval and technical comparisons. Virtual Lab is educational only. History is private to the recovery key on this installation, stored in unencrypted local SQLite. The operator of the machine can access data. Do not deploy publicly without security review.

Local language support is partial. Online responses and keyword safety checks can be wrong. No hardware testing, verified repair outcomes, market pricing or certification is implied. See Demo-Guide.md for the presentation flow.
