FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir . 'psycopg[binary]>=3.2,<4' 'fastapi>=0.115,<1' 'uvicorn>=0.30,<1' && useradd --create-home studio && mkdir -p data/private && chown studio data/private
COPY v4/*.py v4/
COPY v4/public/ v4/public/
USER studio
ENV PORT=7860 PYTHONDONTWRITEBYTECODE=1
CMD ["sh","-c","exec python -m uvicorn v4.server:app --host 0.0.0.0 --port $PORT --no-access-log"]
