# Studio developer guide

The [root README](../README.md) covers setup and the live application. Run these commands from the repository root in an activated Python 3.12 environment.

## Verify the studio

Install the server and test dependencies from the repository root:

```bash
python -m pip install -e ".[server,test]"
python -m unittest discover -s v4
```

These tests exercise the API, accounts, safety screening, multilingual interviews and evidence handling. Simulated model replies keep the tests independent of hosted AI quotas.

## Enable semantic PDF retrieval and run the core suite

```bash
python -m pip install -e ".[server,rag,agents,test]"
python setup_model.py
python -m unittest discover -s tests
```

The setup script downloads the MiniLM tokenizer and ONNX model from Hugging Face into the ignored `work/model/` directory. The standard container omits these assets and supports keyword retrieval.

## Rebuild the React client

Use Node.js with npm. From the repository root, install the locked dependencies and rebuild both tracked assets.

```bash
npm ci --prefix v4
npm run build --prefix v4
npm run test:inspection --prefix v4
```

Check the changes in `v4/public/` before committing. FastAPI serves this directory directly.

## Smoke test

1. Open a guest case and report a Samsung washing machine showing 5C. Check the family reference and the uncertainty about the failed part.
2. In a separate case, describe smoke from a charger. The safety warning should interrupt the interview.
3. Enter a sample quote with one PKR 3,000 part, PKR 1,000 labour and zero fees. Expect a repair total of PKR 4,000. Clear the labour field and check that the quote becomes incomplete.
4. Save a synthetic case, sign out, then verify that another account cannot access it.

See the [hosting checklist](../docs/PRIVATE_PREVIEW.md) before publishing.
