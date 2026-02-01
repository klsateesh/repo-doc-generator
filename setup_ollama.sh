#!/bin/bash

# Ollama Setup Script for GitHub Repo Documentation Generator
# This script helps set up Ollama and pull required models

set -e  # Exit on error

echo "========================================="
echo "Ollama Setup for Repo Doc Generator"
echo "========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Ollama is installed
echo "Step 1: Checking if Ollama is installed..."
if command -v ollama &> /dev/null; then
    echo -e "${GREEN}✓ Ollama is already installed${NC}"
    ollama --version
else
    echo -e "${YELLOW}✗ Ollama is not installed${NC}"
    echo "Please install Ollama first:"
    echo ""
    echo "  macOS/Linux:"
    echo "    curl https://ollama.ai/install.sh | sh"
    echo ""
    echo "  Windows:"
    echo "    Download from https://ollama.ai/download/windows"
    echo ""
    exit 1
fi

echo ""

# Check if Ollama service is running
echo "Step 2: Checking if Ollama service is running..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Ollama service is running${NC}"
else
    echo -e "${YELLOW}✗ Ollama service is not running${NC}"
    echo "Starting Ollama service..."
    echo "Please run in a separate terminal: ollama serve"
    echo "Then run this script again."
    exit 1
fi

echo ""

# Pull LLM model
echo "Step 3: Pulling LLM model (llama3.1:8b)..."
echo "This may take a few minutes (model size: ~4.7GB)"
if ollama list | grep -q "llama3.1:8b"; then
    echo -e "${GREEN}✓ llama3.1:8b is already installed${NC}"
else
    echo "Pulling llama3.1:8b..."
    ollama pull llama3.1:8b
    echo -e "${GREEN}✓ Successfully pulled llama3.1:8b${NC}"
fi

echo ""

# Pull embedding model
echo "Step 4: Pulling embedding model (nomic-embed-text)..."
echo "This may take a minute (model size: ~274MB)"
if ollama list | grep -q "nomic-embed-text"; then
    echo -e "${GREEN}✓ nomic-embed-text is already installed${NC}"
else
    echo "Pulling nomic-embed-text..."
    ollama pull nomic-embed-text
    echo -e "${GREEN}✓ Successfully pulled nomic-embed-text${NC}"
fi

echo ""

# List installed models
echo "Step 5: Installed models:"
ollama list

echo ""

# Test LLM
echo "Step 6: Testing LLM model..."
echo "Sending test prompt to llama3.1:8b..."
TEST_RESPONSE=$(ollama run llama3.1:8b "Say 'Ollama is working!' and nothing else." 2>&1 | head -1)
echo "Response: $TEST_RESPONSE"

if [[ $TEST_RESPONSE == *"working"* ]] || [[ $TEST_RESPONSE == *"Ollama"* ]]; then
    echo -e "${GREEN}✓ LLM model is working${NC}"
else
    echo -e "${YELLOW}⚠ LLM model test inconclusive${NC}"
fi

echo ""

# Test embeddings
echo "Step 7: Testing embedding model..."
echo "Generating test embedding..."
EMBEDDING_TEST=$(curl -s http://localhost:11434/api/embeddings -d '{
  "model": "nomic-embed-text",
  "prompt": "test"
}' | grep -o "embedding" | wc -l)

if [ "$EMBEDDING_TEST" -gt 0 ]; then
    echo -e "${GREEN}✓ Embedding model is working${NC}"
else
    echo -e "${RED}✗ Embedding model test failed${NC}"
fi

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Install Python dependencies:"
echo "   pip install -r requirements.txt"
echo ""
echo "2. Update your .env file with Ollama settings"
echo ""
echo "3. Run the application:"
echo "   python -m src.main <github-url>"
echo ""
echo "Or start the API server:"
echo "   uvicorn src.api:app --reload"
echo ""
echo "========================================="
