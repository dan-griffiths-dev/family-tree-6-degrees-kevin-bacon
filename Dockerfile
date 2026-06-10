# Use an official lightweight Python image
FROM python:3.11-slim

# Set system environment variables to optimize Python inside a container
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # uv to compile Python bytecode for faster container startup
    UV_COMPILE_BYTECODE=1 \
    # Tell uv not to look for a virtual environment, use system Python
    UV_SYSTEM_PYTHON=1

# Copy uv binary from Astral image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY requirements.txt .

# Install dependencies using uv instead of pip (blazing fast, no cache needed)
RUN uv pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY src/ ./src/

CMD ["python", "src/imdb_to_azure.py"]