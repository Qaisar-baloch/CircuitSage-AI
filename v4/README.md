# CircuitSage V4 local preview

Run from the project root on Python 3.12. The React bundle is included.

    python -m pip install -e ".[app,rag,test]" fastapi uvicorn httpx
    python setup_model.py
    python -m uvicorn v4.server:app --host 127.0.0.1 --port 8510

Open http://127.0.0.1:8510/ and select New case. Try Home appliances, Microwave and Deep. Type “Mera microwave on nahi ho raha”. Microwave intake supports local interviews and optional Groq. The three demo cards are simulated. No live model or paid account is required for these cases. Connect a free Groq account for cloud conversations. Voice depends on browser support.

For frontend development run these from the root.

    npm ci --prefix v4
    v4/node_modules/.bin/esbuild.cmd v4/main.jsx --bundle --minify --outfile=v4/public/bundle.js
    v4/node_modules/.bin/tailwindcss.cmd -i v4/theme.css -o v4/public/style.css --minify
    python -m unittest v4.test_api

Local prototype only. History is unencrypted on this computer and uses a private key. Do not expose this service publicly. No validated diagnostic accuracy or market prices. Use HTML for Urdu. The legacy Streamlit entry point is app.py on port 8501.

Local profile: History > Create profile. Keep the recovery key private. Sign out after use. Restore on the same server with the key. Chats auto-save after each successful turn. Save quote separately. Passport snapshots are separate. No password reset, encryption at rest or hosted account sync.

## V4.4 regression check
Run python -m unittest discover -s v4 from the root. Groq tests use simulated responses.
Try 'Samsung MS23K microwave start nahi ho raha. Display chal rahi hai' in Auto mode.
Check the model and lock question offline. A lamp observation must not become Start feedback.
Pattern-based detection covers selected spellings and brands. Verify all model matches manually.
Before hosting, isolate accounts, secure history and uploads, enforce quotas, configure HTTPS and test recovery.
