FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TRILHA_DIR=/var/lib/trilha OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; python -m pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 trilha && install -d -m 700 -o trilha /var/lib/trilha
COPY --chown=10001:10001 trilha/ trilha/
USER trilha
EXPOSE 8000
HEALTHCHECK --interval=30s CMD python -c "from urllib.request import urlopen;urlopen('http://127.0.0.1:8000/health',timeout=5)"
CMD ["python","-m","uvicorn","trilha.api:app","--host","0.0.0.0","--no-access-log"]
