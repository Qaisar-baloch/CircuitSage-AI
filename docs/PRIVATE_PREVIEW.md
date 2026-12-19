# Private demo preparation

Keep behind access control. Do not publish this container on a public endpoint.
Build with docker build -t circuitsage-preview . and run with docker run --rm -p 127.0.0.1:7860:7860 circuitsage-preview.
Use /api/catalog as the readiness check. Use simulated cases only. Container history disappears on removal.
The small image omits optional dense retrieval weights. Verify keyword search separately.
Before any free hosting selection verify zero billing, private access, memory and storage limits.
Before public use add authentication, request quotas, upload limits, TLS, per-user storage and deletion tests. Never embed API keys.
