FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir google-adk requests pydantic uvicorn fastapi pyyaml

# Copy application code and resources
COPY app/ app/
COPY knowledge/ knowledge/
COPY agents-cli-manifest.yaml .
COPY SDD.md .

ENV PORT=8080
EXPOSE 8080

CMD ["python3", "app/main.py"]
