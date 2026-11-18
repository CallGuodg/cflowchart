# cflowchart web UI, offline.  Build with:  docker compose up -d --build
#
# python:3.12 rather than 3.13 on purpose: tree-sitter 0.23.2 publishes a
# manylinux wheel for 3.12, so the image builds without a compiler.  See
# docs/limitations.md -- the version is pinned for a reason.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Only the wheel is needed; the dependency comes from PyPI.
COPY cflowchart-*.whl /tmp/
RUN pip install /tmp/cflowchart-*.whl && rm -f /tmp/cflowchart-*.whl

# Run as a normal user: nothing here needs root.
RUN useradd --create-home --uid 10001 cflowchart
USER cflowchart

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=2).status==200 else 1)"

CMD ["cflowchart", "serve", "--host", "0.0.0.0", "--port", "8765", "--no-browser"]
