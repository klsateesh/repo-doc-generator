FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    gcc \
    g++ \
    postgresql-client \
    libpq-dev \
    graphviz \
    default-jre \
    && rm -rf /var/lib/apt/lists/*

# Install PlantUML
RUN mkdir -p /opt/plantuml && \
    cd /opt/plantuml && \
    wget https://github.com/plantuml/plantuml/releases/download/v1.2024.4/plantuml-1.2024.4.jar && \
    ln -s /opt/plantuml/plantuml-1.2024.4.jar /opt/plantuml/plantuml.jar

ENV PLANTUML_JAR=/opt/plantuml/plantuml.jar

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/repos /app/logs /app/diagrams

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
