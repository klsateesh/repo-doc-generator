# GitHub Repository Documentation Generator

AI-powered tool that analyzes GitHub repositories and automatically generates comprehensive documentation, architecture diagrams, and dataflow diagrams in Confluence.

## Features

- **GitHub Repository Analysis**: Clone and analyze any GitHub repository
- **AI-Powered Documentation**: Uses LangChain agents with GPT-4 to generate detailed documentation
- **RAG with pgvector**: Semantic search over codebase for context-aware documentation
- **Architecture Diagrams**: Auto-generate system architecture diagrams
- **Dataflow Diagrams**: Create dataflow and sequence diagrams
- **Confluence Integration**: Automatically publish to Confluence with diagrams
- **Multi-Language Support**: Works with Python, JavaScript, Java, Go, and more

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     GitHub Repository                            │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              Repository Analyzer Service                         │
│  - Clone repo                                                    │
│  - Parse files                                                   │
│  - Extract dependencies                                          │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              Vector Database (pgvector)                          │
│  - Store code embeddings                                         │
│  - Semantic search                                               │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              LangChain Agents                                    │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Documentation Agent                                       │  │
│  │  - Overview, features, setup instructions                 │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Architecture Agent                                        │  │
│  │  - System design, components, patterns                    │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Diagram Generation Agent                                  │  │
│  │  - Mermaid diagrams, PlantUML                            │  │
│  └───────────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│              Confluence Publisher                                │
│  - Create/update pages                                           │
│  - Upload diagrams                                               │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

- **Language**: Python 3.11+
- **AI Framework**: LangChain
- **LLM**: OpenAI GPT-4 / Azure OpenAI
- **Vector DB**: PostgreSQL with pgvector
- **Embeddings**: OpenAI text-embedding-3-large
- **Diagrams**: Mermaid.js, PlantUML
- **API**: FastAPI
- **Deployment**: Docker, Docker Compose

## Prerequisites

- Python 3.11+
- PostgreSQL 15+ with pgvector extension
- OpenAI API key or Azure OpenAI credentials
- GitHub personal access token
- Confluence API token
- Docker & Docker Compose (optional)

## Quick Start

### 1. Clone the repository

```bash
git clone <repo-url>
cd repo-doc-generator
```

### 2. Set up environment variables

```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Run with Docker Compose

```bash
docker-compose up -d
```

### 4. Run the application

```bash
# Generate documentation for a repository
python src/main.py --repo-url https://github.com/user/repo --confluence-space DOC
```

## Configuration

Edit `.env` file:

```env
# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview

# GitHub
GITHUB_TOKEN=ghp_...

# Confluence
CONFLUENCE_URL=https://your-domain.atlassian.net
CONFLUENCE_USER=your-email@example.com
CONFLUENCE_API_TOKEN=...
CONFLUENCE_SPACE=DOC

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=repo_docs
POSTGRES_USER=postgres
POSTGRES_PASSWORD=...

# Application
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TEMPERATURE=0.7
```

## Usage

### CLI

```bash
# Basic usage
python src/main.py --repo-url https://github.com/user/repo

# Specify Confluence space
python src/main.py --repo-url https://github.com/user/repo --confluence-space MYSPACE

# Update existing documentation
python src/main.py --repo-url https://github.com/user/repo --update

# Skip diagrams
python src/main.py --repo-url https://github.com/user/repo --skip-diagrams
```

### API

Start the API server:

```bash
uvicorn src.api:app --reload
```

Generate documentation via API:

```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/user/repo",
    "confluence_space": "DOC",
    "include_diagrams": true
  }'
```

## Project Structure

```
repo-doc-generator/
├── src/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── documentation_agent.py
│   │   ├── architecture_agent.py
│   │   └── diagram_agent.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── github_service.py
│   │   ├── confluence_service.py
│   │   ├── rag_service.py
│   │   └── diagram_service.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── logger.py
│   │   └── helpers.py
│   ├── api.py
│   └── main.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── docker/
│   ├── Dockerfile
│   └── init.sql
├── tests/
│   └── ...
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Features in Detail

### 1. Repository Analysis
- Clones GitHub repository
- Identifies programming languages
- Extracts dependencies and package files
- Parses README, docs, and code structure

### 2. RAG with pgvector
- Chunks code files into semantic segments
- Generates embeddings using OpenAI
- Stores in PostgreSQL with pgvector
- Enables semantic search for context

### 3. LangChain Agents

#### Documentation Agent
- Generates overview and description
- Lists features and capabilities
- Creates setup/installation instructions
- Writes API documentation
- Generates usage examples

#### Architecture Agent
- Identifies architectural patterns
- Documents system components
- Describes data models
- Maps dependencies
- Explains design decisions

#### Diagram Agent
- Creates architecture diagrams (Mermaid)
- Generates dataflow diagrams
- Produces sequence diagrams
- Builds component diagrams

### 4. Confluence Publishing
- Creates hierarchical page structure
- Uploads and embeds diagrams
- Maintains version history
- Updates existing pages

## Generated Documentation Structure

```
Repository Name (Parent Page)
├── Overview
├── Getting Started
│   ├── Prerequisites
│   ├── Installation
│   └── Quick Start
├── Architecture
│   ├── System Overview
│   ├── Components
│   └── Architecture Diagram
├── Data Flow
│   ├── Flow Description
│   └── Dataflow Diagram
├── API Reference
└── Development Guide
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| OPENAI_API_KEY | OpenAI API key | Yes |
| OPENAI_MODEL | Model to use (gpt-4-turbo-preview) | No |
| GITHUB_TOKEN | GitHub personal access token | Yes |
| CONFLUENCE_URL | Confluence base URL | Yes |
| CONFLUENCE_USER | Confluence username/email | Yes |
| CONFLUENCE_API_TOKEN | Confluence API token | Yes |
| CONFLUENCE_SPACE | Default Confluence space key | No |
| POSTGRES_HOST | PostgreSQL host | Yes |
| POSTGRES_PORT | PostgreSQL port | No |
| POSTGRES_DB | Database name | Yes |
| POSTGRES_USER | Database user | Yes |
| POSTGRES_PASSWORD | Database password | Yes |

## Limitations

- Large repositories (>10K files) may take significant time
- Diagram generation quality depends on code clarity
- Private repositories require appropriate GitHub token permissions
- Confluence rate limits may affect large documentation sets

## Contributing

Contributions welcome! Please read CONTRIBUTING.md first.

## License

MIT License - see LICENSE file for details
