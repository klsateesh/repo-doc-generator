# Ollama Setup Script for GitHub Repo Documentation Generator (Windows)
# PowerShell script to help set up Ollama and pull required models

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Ollama Setup for Repo Doc Generator" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check if Ollama is installed
Write-Host "Step 1: Checking if Ollama is installed..." -ForegroundColor Yellow
$ollamaInstalled = Get-Command ollama -ErrorAction SilentlyContinue
if ($ollamaInstalled) {
    Write-Host "✓ Ollama is already installed" -ForegroundColor Green
    ollama --version
} else {
    Write-Host "✗ Ollama is not installed" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install Ollama first:" -ForegroundColor Yellow
    Write-Host "  Download from: https://ollama.ai/download/windows" -ForegroundColor White
    Write-Host ""
    exit 1
}

Write-Host ""

# Step 2: Check if Ollama service is running
Write-Host "Step 2: Checking if Ollama service is running..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -UseBasicParsing -ErrorAction SilentlyContinue
    Write-Host "✓ Ollama service is running" -ForegroundColor Green
} catch {
    Write-Host "✗ Ollama service is not running" -ForegroundColor Red
    Write-Host "Starting Ollama service..." -ForegroundColor Yellow
    Write-Host "Please run in a separate terminal: ollama serve" -ForegroundColor White
    Write-Host "Then run this script again." -ForegroundColor White
    exit 1
}

Write-Host ""

# Step 3: Pull LLM model
Write-Host "Step 3: Pulling LLM model (llama3.1:8b)..." -ForegroundColor Yellow
Write-Host "This may take a few minutes (model size: ~4.7GB)" -ForegroundColor Gray

$models = ollama list
if ($models -match "llama3.1:8b") {
    Write-Host "✓ llama3.1:8b is already installed" -ForegroundColor Green
} else {
    Write-Host "Pulling llama3.1:8b..." -ForegroundColor Gray
    ollama pull llama3.1:8b
    Write-Host "✓ Successfully pulled llama3.1:8b" -ForegroundColor Green
}

Write-Host ""

# Step 4: Pull embedding model
Write-Host "Step 4: Pulling embedding model (nomic-embed-text)..." -ForegroundColor Yellow
Write-Host "This may take a minute (model size: ~274MB)" -ForegroundColor Gray

if ($models -match "nomic-embed-text") {
    Write-Host "✓ nomic-embed-text is already installed" -ForegroundColor Green
} else {
    Write-Host "Pulling nomic-embed-text..." -ForegroundColor Gray
    ollama pull nomic-embed-text
    Write-Host "✓ Successfully pulled nomic-embed-text" -ForegroundColor Green
}

Write-Host ""

# Step 5: List installed models
Write-Host "Step 5: Installed models:" -ForegroundColor Yellow
ollama list

Write-Host ""

# Step 6: Test LLM
Write-Host "Step 6: Testing LLM model..." -ForegroundColor Yellow
Write-Host "Sending test prompt to llama3.1:8b..." -ForegroundColor Gray
$testResponse = ollama run llama3.1:8b "Say 'Ollama is working!' and nothing else." 2>&1 | Select-Object -First 1
Write-Host "Response: $testResponse" -ForegroundColor White

if ($testResponse -match "working|Ollama") {
    Write-Host "✓ LLM model is working" -ForegroundColor Green
} else {
    Write-Host "⚠ LLM model test inconclusive" -ForegroundColor Yellow
}

Write-Host ""

# Step 7: Test embeddings
Write-Host "Step 7: Testing embedding model..." -ForegroundColor Yellow
Write-Host "Generating test embedding..." -ForegroundColor Gray

$body = @{
    model = "nomic-embed-text"
    prompt = "test"
} | ConvertTo-Json

try {
    $embeddingTest = Invoke-RestMethod -Uri "http://localhost:11434/api/embeddings" -Method Post -Body $body -ContentType "application/json"
    if ($embeddingTest.embedding) {
        Write-Host "✓ Embedding model is working" -ForegroundColor Green
    } else {
        Write-Host "✗ Embedding model test failed" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Embedding model test failed" -ForegroundColor Red
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Install Python dependencies:" -ForegroundColor White
Write-Host "   pip install -r requirements.txt" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Update your .env file with Ollama settings" -ForegroundColor White
Write-Host ""
Write-Host "3. Run the application:" -ForegroundColor White
Write-Host "   python -m src.main <github-url>" -ForegroundColor Gray
Write-Host ""
Write-Host "Or start the API server:" -ForegroundColor White
Write-Host "   uvicorn src.api:app --reload" -ForegroundColor Gray
Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
