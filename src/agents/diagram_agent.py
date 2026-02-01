"""
Diagram Agent using LangChain
Generates Mermaid and PlantUML diagrams for architecture visualization
"""

from typing import Dict, List
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
import logging

from config.settings import get_settings
settings = get_settings()
from src.services.rag_service import RAGService
from src.models.schemas import RepositoryInfo, SearchResult

logger = logging.getLogger(__name__)


class DiagramAgent:
    """Agent for generating architectural diagrams"""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
        self.llm = ChatOllama(
            model=settings.ollama_model,
            temperature=0.1,  # Very low temperature for precise diagram generation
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
        """Format search results for diagram generation"""
        if not results:
            return "No relevant code found."
        
        formatted = []
        for result in results:
            formatted.append(
                f"File: {result.file_path}\n"
                f"Code:\n{result.content[:400]}...\n"
            )
        return "\n---\n".join(formatted)
    
    async def generate_architecture_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate high-level architecture diagram in Mermaid format
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Mermaid diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for architectural components
        api_results = await self._search_code("API routes endpoints")
        service_results = await self._search_code("service business logic")
        data_results = await self._search_code("database repository data access")
        
        context = f"""
Repository: {repo_info.name}
Language: {repo_info.language}

API Layer:
{self._format_search_results(api_results[:3])}

Service Layer:
{self._format_search_results(service_results[:3])}

Data Layer:
{self._format_search_results(data_results[:3])}
"""
        
        prompt = f"""
Generate a high-level architecture diagram in Mermaid format showing the main components and their relationships.

{context}

Create a Mermaid graph (use 'graph TB' for top-to-bottom) that shows:
1. Main architectural layers (e.g., Presentation, API, Business Logic, Data Access)
2. Key components within each layer
3. External dependencies (databases, external APIs, etc.)
4. Data flow between components (use arrows)

Use clear, concise labels. Use subgraphs for logical grouping.
Output ONLY the Mermaid diagram syntax, nothing else.

Example format:
```mermaid
graph TB
    subgraph "Presentation Layer"
        A[Web UI]
        B[Mobile App]
    end
    subgraph "API Layer"
        C[REST API]
    end
    A --> C
    B --> C
```

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear, accurate Mermaid diagrams."),
                HumanMessage(content=prompt)
            ])
            
            # Extract mermaid code from response
            content = response.content
            if isinstance(content, str):
                # Remove markdown code blocks if present
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating architecture diagram: {e}")
            raise
    
    async def generate_sequence_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo,
        use_case: str = "typical user request"
    ) -> str:
        """
        Generate sequence diagram showing interaction flow
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            use_case: Specific use case to diagram
            
        Returns:
            Mermaid sequence diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for flow-related code
        flow_results = await self._search_code(f"{use_case} flow handler")
        
        context = f"""
Repository: {repo_info.name}
Use Case: {use_case}

Relevant Code:
{self._format_search_results(flow_results[:5])}
"""
        
        prompt = f"""
Generate a sequence diagram in Mermaid format showing the flow for: {use_case}

{context}

Create a Mermaid sequence diagram that shows:
1. Actors/participants involved
2. Step-by-step message flow
3. Key operations and responses
4. Async operations if applicable

Use 'sequenceDiagram' format.
Output ONLY the Mermaid diagram syntax.

Example:
```mermaid
sequenceDiagram
    participant User
    participant API
    participant Service
    participant Database
    
    User->>API: POST /login
    API->>Service: authenticate(credentials)
    Service->>Database: findUser(email)
    Database-->>Service: user data
    Service-->>API: auth token
    API-->>User: 200 OK + token
```

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear sequence diagrams."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            if isinstance(content, str):
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating sequence diagram: {e}")
            raise
    
    async def generate_class_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate class diagram showing main classes and relationships
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Mermaid class diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for class definitions
        class_results = await self._search_code("class definition inheritance", top_k=15)
        
        context = f"""
Repository: {repo_info.name}
Language: {repo_info.language}

Key Classes:
{self._format_search_results(class_results)}
"""
        
        prompt = f"""
Generate a class diagram in Mermaid format showing the main classes and their relationships.

{context}

Create a Mermaid class diagram that shows:
1. Main classes with key attributes and methods
2. Inheritance relationships (--|>)
3. Composition relationships (--*)
4. Association relationships (-->)

Use 'classDiagram' format.
Output ONLY the Mermaid diagram syntax.

Example:
```mermaid
classDiagram
    class User {{
        +String email
        +String password
        +login()
        +logout()
    }}
    class Admin {{
        +deleteUser()
    }}
    Admin --|> User
```

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear class diagrams."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            if isinstance(content, str):
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating class diagram: {e}")
            raise
    
    async def generate_component_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate component diagram showing system modules
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Mermaid component diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for module/component structure
        component_results = await self._search_code("module component package", top_k=10)
        
        context = f"""
Repository: {repo_info.name}

Components/Modules:
{self._format_search_results(component_results)}
"""
        
        prompt = f"""
Generate a component diagram in Mermaid format showing the system's modular structure.

{context}

Create a Mermaid graph showing:
1. Main modules/components (use rectangles)
2. Sub-components within each module
3. Dependencies between modules (arrows)
4. External systems (databases, APIs)

Use 'graph TB' with subgraphs for modules.
Output ONLY the Mermaid diagram syntax.

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear component diagrams."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            if isinstance(content, str):
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating component diagram: {e}")
            raise
    
    async def generate_er_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate Entity-Relationship diagram for database schema
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Mermaid ER diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for database models/schemas
        model_results = await self._search_code("model schema entity database table", top_k=10)
        
        context = f"""
Repository: {repo_info.name}

Database Models/Entities:
{self._format_search_results(model_results)}
"""
        
        prompt = f"""
Generate an Entity-Relationship diagram in Mermaid format showing the database schema.

{context}

Create a Mermaid ER diagram that shows:
1. Main entities/tables
2. Key attributes
3. Relationships (one-to-one, one-to-many, many-to-many)
4. Primary and foreign keys

Use 'erDiagram' format.
Output ONLY the Mermaid diagram syntax.

Example:
```mermaid
erDiagram
    USER ||--o{{ ORDER : places
    USER {{
        int id PK
        string email
        string name
    }}
    ORDER {{
        int id PK
        int user_id FK
        date created_at
    }}
```

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear ER diagrams."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            if isinstance(content, str):
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating ER diagram: {e}")
            raise
    
    async def generate_deployment_diagram(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> str:
        """
        Generate deployment diagram showing infrastructure
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Mermaid deployment diagram syntax
        """
        self.current_repo_id = repo_id
        
        # Search for deployment/infrastructure code
        deploy_results = await self._search_code("docker kubernetes deployment infrastructure")
        
        context = f"""
Repository: {repo_info.name}

Deployment/Infrastructure:
{self._format_search_results(deploy_results[:5])}
"""
        
        prompt = f"""
Generate a deployment diagram in Mermaid format showing how the system is deployed.

{context}

Create a Mermaid graph showing:
1. Deployment nodes (servers, containers, cloud services)
2. Application components running on each node
3. Network connections
4. External services

Use 'graph TB' format with clear grouping.
Output ONLY the Mermaid diagram syntax.

Generate the complete diagram now:
"""
        
        try:
            response = await self.llm.ainvoke([
                SystemMessage(content="You are an expert at creating clear deployment diagrams."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            if isinstance(content, str):
                if "```mermaid" in content:
                    content = content.split("```mermaid")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating deployment diagram: {e}")
            raise
    
    async def generate_all_diagrams(
        self,
        repo_id: int,
        repo_info: RepositoryInfo
    ) -> Dict[str, str]:
        """
        Generate all diagram types
        
        Args:
            repo_id: Repository ID
            repo_info: Repository metadata
            
        Returns:
            Dictionary with all diagram types and their Mermaid syntax
        """
        logger.info(f"Generating all diagrams for repository {repo_info.name}")
        
        try:
            architecture = await self.generate_architecture_diagram(repo_id, repo_info)
            sequence = await self.generate_sequence_diagram(repo_id, repo_info)
            class_diagram = await self.generate_class_diagram(repo_id, repo_info)
            component = await self.generate_component_diagram(repo_id, repo_info)
            er_diagram = await self.generate_er_diagram(repo_id, repo_info)
            deployment = await self.generate_deployment_diagram(repo_id, repo_info)
            
            return {
                "architecture": architecture,
                "sequence": sequence,
                "class": class_diagram,
                "component": component,
                "er_diagram": er_diagram,
                "deployment": deployment
            }
            
        except Exception as e:
            logger.error(f"Error generating all diagrams: {e}")
            raise
