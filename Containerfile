FROM docker.io/library/python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir sympy
COPY mathwalk ./mathwalk
EXPOSE 8000
CMD ["python", "-m", "mathwalk.server", "--host", "0.0.0.0"]
