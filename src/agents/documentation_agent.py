"""
Documentation Agent using LangChain
Generates comprehensive documentation including overview, setup instructions, and API documentation
"""

from typing import Dict, List, Any, Optional
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
import logging

from config.settings import get_settings
settings = get_settings()
from src.services.rag_service import RAGService
from src.models.schemas import RepositoryInfo, SearchResult

logger = logging.getLogger(__name__)


class DocumentationAgent:
    """Agent for generating comprehensive repository documentation"""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
        self.llm = ChatOllama(
            model=settings.ollama_model,
            temperature=0.3,  # Lower temperature for more focused documentation
            base_url=settings.ollama_base_url
        )
    
    def _search_code_sync(self, query: str) -> str:
        """Synchronous wrapper for semantic code search"""
        import asyncio
        try:
            results = asyncio.run(self._search_code(query))
            return self._format_search_results(results)
        except Exception as e:
            logger.error(f"Error searching code: {e}")
            return f"Error searching code: {str(e)}"
    
    async def _search_code(self, query: str, repo_id: int = None) -> List[SearchResult]:
        """Search code using RAG service"""
        if not hasattr(self, 'current_repo_id') or self.current_repo_id is None:
            return []
        return await self.rag_service.semantic_search(
            repo_id=self.current_repo_id,
            query=query,
            top_k=5
        )
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        """Format search results for the agent"""
        if not results:
            return "No relevant code found."
        
        formatted = []
        for i, result in enumerate(results, 1):
            formatted.append(
                f"\n--- Result {i} (Similarity: {result.similarity_score:.2f}) ---\n"
                f"File: {result.file_path} (Line {result.start_line})\n"
                f"Language: {result.language}\n"
                f"Code:\n{result.content}\n"
            )
        return "\n".join(formatted)
    
    def _get_file_content_sync(self, file_path: str) -> str:
        """Synchronous wrapper for getting file content"""
        import asyncio
        try:
            chunks = asyncio.run(self._get_file_chunks(file_path))
            return self._format_file_chunks(chunks)
        except Exception as e:
            logger.error(f"Error getting file content: {e}")
            return f"Error getting file: {str(e)}"
    
    async def _get_file_chunks(self, file_path: str):
        """Get file chunks from RAG service"""
        if not hasattr(self, 'current_repo_id') or self.current_repo_id is None:
            return []
        return await self.rag_service.get_file_chunks(
            repo_id=self.current_repo_id,
            file_path=file_path
        )
    
    def _format_file_chunks(self, chunks) -> str:
        """Format file chunks into readable content"""
        if not chunks:
            return "File not found or empty."
        
        # Sort by chunk index and concatenate
        sorted_chunks = sorted(chunks, key=lambda x: x.chunk_index)
        content = "\n".join([chunk.content for chunk in sorted_chunks])
        return f"File: {sorted_chunks[0].file_path}\n\n{content}"
    
    async def generate_overview(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate repository overview documentation
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Generated overview documentation in markdown
        """
        self.current_repo_id = repo_id
        
        prompt = f"""
Generate a comprehensive overview documentation for this GitHub repository.

Repository Information:
- Name: {repo_info.name}
- Description: {repo_info.description or 'No description provided'}
- Primary Language: {repo_info.language}
- Stars: {repo_info.stars}
- Forks: {repo_info.forks}
- License: {repo_info.license or 'Not specified'}
- Topics: {', '.join(repo_info.topics) if repo_info.topics else 'None'}

Use the search_code tool to explore the codebase and understand its purpose, features, and structure.

Generate documentation with the following sections:

1. **Overview**: Brief description of what the project does and its main purpose
2. **Key Features**: List of main features and capabilities
3. **Technology Stack**: Technologies, frameworks, and languages used
4. **Project Structure**: High-level overview of the codebase organization
5. **Getting Started**: Quick start guide for developers

Format the output in clean Markdown suitable for Confluence.
Be specific and reference actual code/files where relevant.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert technical writer creating comprehensive software documentation."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating overview: {e}")
            raise
    
    async def generate_setup_guide(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate setup and installation guide
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Generated setup guide in markdown
        """
        self.current_repo_id = repo_id
        
        prompt = f"""
Generate a detailed setup and installation guide for this repository.

Repository: {repo_info.name}
Primary Language: {repo_info.language}

Use the search_code tool to find:
- Package/dependency files (package.json, requirements.txt, pom.xml, go.mod, etc.)
- Configuration files
- Environment setup files (.env.example, config files)
- Build scripts (Makefile, build scripts)
- Docker files

Generate documentation with the following sections:

1. **Prerequisites**: Required tools, languages, and versions
2. **Installation**: Step-by-step installation instructions
3. **Configuration**: How to configure the application (environment variables, config files)
4. **Database Setup**: If applicable, how to set up databases
5. **Running the Application**: Commands to start/run the application
6. **Running Tests**: How to run tests
7. **Building for Production**: Build commands and deployment considerations
8. **Troubleshooting**: Common issues and solutions

Format as clean Markdown with code blocks for commands.
Be specific with actual file names and paths from the repository.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert DevOps engineer creating setup documentation."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating setup guide: {e}")
            raise
    
    async def generate_api_documentation(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate API/interface documentation
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Generated API documentation in markdown
        """
        self.current_repo_id = repo_id
        
        prompt = f"""
Generate comprehensive API documentation for this repository.

Repository: {repo_info.name}
Language: {repo_info.language}

Use the search_code tool to find:
- API endpoints (REST, GraphQL, etc.)
- Public functions and classes
- Exported modules/packages
- CLI commands
- SDK/library interfaces

Generate documentation with the following sections:

1. **API Overview**: Type of API (REST, GraphQL, CLI, Library, etc.)
2. **Authentication**: If applicable, how to authenticate
3. **Endpoints/Functions**: Detailed documentation of each endpoint/function including:
   - Purpose and description
   - Parameters/arguments
   - Return values
   - Example usage
   - Error handling
4. **Request/Response Examples**: Real code examples
5. **Rate Limits**: If applicable
6. **Error Codes**: Common error responses

Format as clean Markdown with code blocks for examples.
If this is not an API/library project, document the main public interfaces and usage patterns.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert API documentation writer."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating API documentation: {e}")
            raise
    
    async def generate_usage_examples(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate usage examples and tutorials
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Generated usage examples in markdown
        """
        self.current_repo_id = repo_id
        
        prompt = f"""
Generate practical usage examples and tutorials for this repository.

Repository: {repo_info.name}
Language: {repo_info.language}

Use the search_code tool to find:
- Example code in the repository
- Test files that show usage patterns
- Main entry points
- Common use cases

Generate documentation with:

1. **Basic Usage**: Simple "Hello World" style examples
2. **Common Use Cases**: 3-5 practical examples covering typical scenarios
3. **Advanced Usage**: More complex examples showing advanced features
4. **Best Practices**: Recommended patterns and practices
5. **Code Snippets**: Fully functional code examples with explanations

For each example include:
- Clear description of what it does
- Complete, runnable code
- Expected output
- Explanation of key concepts

Format as clean Markdown with well-commented code blocks.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert tutorial writer creating practical coding examples."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating usage examples: {e}")
            raise
    
    async def generate_full_documentation(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> Dict[str, str]:
        """
        Generate all documentation sections
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Dictionary with all documentation sections
        """
        logger.info(f"Generating full documentation for repository {repo_info.name}")
        
        try:
            overview = await self.generate_overview(repo_id, repo_info)
            setup_guide = await self.generate_setup_guide(repo_id, repo_info)
            api_docs = await self.generate_api_documentation(repo_id, repo_info)
            usage_examples = await self.generate_usage_examples(repo_id, repo_info)
            
            return {
                "overview": overview,
                "setup_guide": setup_guide,
                "api_documentation": api_docs,
                "usage_examples": usage_examples
            }
            
        except Exception as e:
            logger.error(f"Error generating full documentation: {e}")
            raise
