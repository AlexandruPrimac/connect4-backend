FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ ./backend/
COPY connect4_game/ ./connect4_game/
COPY connect4_ai/ ./connect4_ai/

# Create models directory (mount as volume for large model files)
RUN mkdir -p models

# Expose the FastAPI port
EXPOSE 8000

# Run the application with platform integration (FastAPI + RabbitMQ consumer)
CMD ["python", "-m", "backend.run_with_platform"]