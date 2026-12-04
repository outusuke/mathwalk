FROM docker.io/library/python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "sympy>=1.12,<2" && useradd --system --no-create-home app
COPY mathwalk ./mathwalk
USER app
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["python", "-m", "mathwalk.server", "--host", "0.0.0.0"]
