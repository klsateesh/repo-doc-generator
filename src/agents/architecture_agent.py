"""
Architecture Agent using LangChain
Analyzes codebase architecture, identifies patterns, and documents system design
"""

from typing import Dict, List, Any
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
import logging

from config.settings import get_settings
settings = get_settings()
from src.services.rag_service import RAGService
from src.models.schemas import RepositoryInfo, SearchResult

logger = logging.getLogger(__name__)


class ArchitectureAgent:
    """Agent for analyzing and documenting software architecture"""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
        self.llm = ChatOllama(
            model=settings.ollama_model,
            temperature=0.2,  # Low temperature for analytical tasks
            base_url=settings.ollama_base_url
        )
        self.current_repo_id = None
        
    async def _search_code(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """Search code using RAG service"""
        if self.current_repo_id is None:
            return []
        return await self.rag_service.semantic_search(
            repo_id=self.current_repo_id,
            query=query,
            top_k=top_k
        )
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        """Format search results for analysis"""
        if not results:
            return "No relevant code found."
        
        formatted = []
        for result in results:
            formatted.append(
                f"File: {result.file_path}\n"
                f"Language: {result.language}\n"
                f"Code:\n{result.content[:500]}...\n"
            )
        return "\n---\n".join(formatted)
    
    async def analyze_architecture_patterns(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Identify and document architectural patterns used in the codebase
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Architecture patterns documentation in markdown
        """
        self.current_repo_id = repo_id
        
        # Search for different architectural components
        mvc_results = await self._search_code("model view controller MVC")
        api_results = await self._search_code("API routes endpoints handlers")
        db_results = await self._search_code("database repository DAO data access")
        service_results = await self._search_code("service business logic")
        
        context = f"""
Repository: {repo_info.name}
Language: {repo_info.language}

Analyzing architectural patterns...

MVC/Separation of Concerns:
{self._format_search_results(mvc_results[:3])}

API Layer:
{self._format_search_results(api_results[:3])}

Data Access Layer:
{self._format_search_results(db_results[:3])}

Service/Business Logic Layer:
{self._format_search_results(service_results[:3])}
"""
        
        prompt = f"""
Based on the code analysis, identify and document the architectural patterns used in this repository.

{context}

Generate documentation covering:

1. **Architectural Style**: What overall architecture style is used (MVC, Microservices, Layered, Event-Driven, etc.)
2. **Design Patterns**: Specific design patterns identified (Singleton, Factory, Repository, Strategy, etc.)
3. **Layer Separation**: How the code is organized into layers (presentation, business logic, data access)
4. **Key Components**: Main architectural components and their responsibilities
5. **Communication Patterns**: How components interact (REST, messaging, events, etc.)
6. **Data Flow**: How data flows through the system

Be specific and reference actual files/code from the search results.
Format as clean Markdown.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are a software architect analyzing codebase architecture."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error analyzing architecture patterns: {e}")
            raise
    
    async def analyze_components(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Identify and document major system components
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Components documentation in markdown
        """
        self.current_repo_id = repo_id
        
        # Search for different types of components
        components_results = await self._search_code("class component module service", top_k=15)
        
        context = f"""
Repository: {repo_info.name}
Language: {repo_info.language}

Major Components Found:
{self._format_search_results(components_results)}
"""
        
        prompt = f"""
Identify and document the major components/modules in this system.

{context}

For each major component, document:

1. **Component Name**: Clear name of the component
2. **Purpose**: What this component is responsible for
3. **Key Classes/Modules**: Main classes or modules within this component
4. **Dependencies**: What other components it depends on
5. **Interfaces**: Public APIs or interfaces it exposes
6. **Location**: File paths where this component is implemented

Organize components into logical categories (e.g., Core, Infrastructure, UI, API, etc.).
Format as clean Markdown with clear headings.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are a software architect documenting system components."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error analyzing components: {e}")
            raise
    
    async def analyze_data_flow(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Document data flow through the system
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Data flow documentation in markdown
        """
        self.current_repo_id = repo_id
        
        # Search for data flow related code
        request_results = await self._search_code("request handler endpoint")
        data_results = await self._search_code("data transformation mapping")
        storage_results = await self._search_code("database storage persistence")
        
        context = f"""
Repository: {repo_info.name}

Request Handling:
{self._format_search_results(request_results[:3])}

Data Processing:
{self._format_search_results(data_results[:3])}

Data Storage:
{self._format_search_results(storage_results[:3])}
"""
        
        prompt = f"""
Document how data flows through this system from input to output.

{context}

Document the following:

1. **Entry Points**: Where data enters the system (API endpoints, CLI commands, file uploads, etc.)
2. **Processing Pipeline**: Steps data goes through (validation, transformation, business logic)
3. **Data Transformations**: How data is transformed at each stage
4. **Storage**: How and where data is persisted
5. **Output**: How processed data is returned or exposed
6. **Error Handling**: How errors in data flow are handled

Include specific examples from the code.
Format as clean Markdown.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are a system analyst documenting data flows."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error analyzing data flow: {e}")
            raise
    
    async def analyze_dependencies(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Analyze and document system dependencies
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Dependencies documentation in markdown
        """
        self.current_repo_id = repo_id
        
        # Search for dependency-related files
        deps_results = await self._search_code("dependencies imports requirements")
        external_results = await self._search_code("external service API client")
        
        context = f"""
Repository: {repo_info.name}
Language: {repo_info.language}

Dependencies and Imports:
{self._format_search_results(deps_results[:5])}

External Services:
{self._format_search_results(external_results[:3])}
"""
        
        prompt = f"""
Document the dependencies and external integrations for this system.

{context}

Create documentation covering:

1. **Core Dependencies**: Main libraries/frameworks the project depends on
2. **Purpose of Each Dependency**: Why each major dependency is used
3. **External Services**: Third-party services or APIs integrated
4. **Database Dependencies**: Database systems used
5. **Build/Development Dependencies**: Tools needed for development
6. **Version Requirements**: Important version constraints

Group dependencies by category (e.g., Web Framework, Database, Testing, etc.).
Format as clean Markdown with tables where appropriate.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are analyzing software dependencies and integrations."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error analyzing dependencies: {e}")
            raise
    
    async def analyze_security_patterns(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Analyze security patterns and practices
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Security patterns documentation in markdown
        """
        self.current_repo_id = repo_id
        
        # Search for security-related code
        auth_results = await self._search_code("authentication authorization login")
        crypto_results = await self._search_code("encryption hashing security")
        validation_results = await self._search_code("validation sanitization input")
        
        context = f"""
Repository: {repo_info.name}

Authentication/Authorization:
{self._format_search_results(auth_results[:3])}

Cryptography/Security:
{self._format_search_results(crypto_results[:3])}

Input Validation:
{self._format_search_results(validation_results[:3])}
"""
        
        prompt = f"""
Document the security patterns and practices implemented in this codebase.

{context}

Document:

1. **Authentication**: How users/services authenticate
2. **Authorization**: How access control is implemented
3. **Data Protection**: Encryption, hashing, sensitive data handling
4. **Input Validation**: How user input is validated and sanitized
5. **Security Best Practices**: Security patterns identified
6. **Potential Security Considerations**: Areas that may need attention

Be objective and factual. If security mechanisms aren't clearly implemented, note that.
Format as clean Markdown.
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are a security engineer analyzing security implementations."),
                HumanMessage(content=prompt)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error analyzing security patterns: {e}")
            raise
    
    async def generate_full_architecture_analysis(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> Dict[str, str]:
        """
        Generate complete architecture analysis
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Dictionary with all architecture analysis sections
        """
        logger.info(f"Generating architecture analysis for repository {repo_info.name}")
        
        try:
            patterns = await self.analyze_architecture_patterns(repo_id, repo_info)
            components = await self.analyze_components(repo_id, repo_info)
            data_flow = await self.analyze_data_flow(repo_id, repo_info)
            dependencies = await self.analyze_dependencies(repo_id, repo_info)
            security = await self.analyze_security_patterns(repo_id, repo_info)
            
            return {
                "architecture_patterns": patterns,
                "components": components,
                "data_flow": data_flow,
                "dependencies": dependencies,
                "security": security
            }
            
        except Exception as e:
            logger.error(f"Error generating architecture analysis: {e}")
            raise
