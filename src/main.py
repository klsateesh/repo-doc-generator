"""
Main orchestrator for GitHub Repository Documentation Generator
Coordinates all services and agents to generate and publish documentation
"""

import asyncio
import argparse
import logging
import sys
from pathlib import Path
from typing import Optional, Dict
import asyncpg

import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import get_settings
from src.services.github_service import GitHubService
from src.services.rag_service import RAGService
from src.services.diagram_service import DiagramService
from src.services.confluence_service import ConfluenceService
from src.agents.documentation_agent import DocumentationAgent
from src.agents.architecture_agent import ArchitectureAgent
from src.agents.diagram_agent import DiagramAgent
from src.models.schemas import RepositoryRequest

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('repo_doc_generator.log')
    ]
)

logger = logging.getLogger(__name__)


class DocumentationOrchestrator:
    """Main orchestrator for the documentation generation workflow"""
    
    def __init__(self):
        self.github_service = GitHubService()
        self.rag_service = RAGService()
        self.diagram_service = DiagramService()
        self.confluence_service = ConfluenceService()
        
        # Agents (will be initialized after RAG service)
        self.doc_agent = None
        self.arch_agent = None
        self.diagram_agent = None
        
        self.pool: Optional[asyncpg.Pool] = None
        
    async def initialize(self):
        """Initialize all services"""
        logger.info("Initializing Documentation Orchestrator...")
        
        # Initialize RAG service (creates DB connection pool)
        await self.rag_service.initialize()
        
        # Initialize agents with RAG service
        self.doc_agent = DocumentationAgent(self.rag_service)
        self.arch_agent = ArchitectureAgent(self.rag_service)
        self.diagram_agent = DiagramAgent(self.rag_service)
        
        # Create database pool for repository management
        self.pool = await asyncpg.create_pool(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password,
            database=settings.postgres_db,
            min_size=2,
            max_size=10
        )
        
        logger.info("Orchestrator initialized successfully")
        
    async def close(self):
        """Close all connections"""
        logger.info("Closing orchestrator connections...")
        
        if self.pool:
            await self.pool.close()
        
        await self.rag_service.close()
        
        logger.info("Orchestrator closed")
    
    async def _store_repository_metadata(self, repo_info: dict) -> int:
        """Store repository metadata in database"""
        async with self.pool.acquire() as conn:
            repo_id = await conn.fetchval(
                """
                INSERT INTO repositories (
                    repo_url,
                    repo_name, 
                    repo_owner,
                    description,  
                    primary_language, 
                    license, 
                    stars, 
                    forks,
                    topics
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                RETURNING id
                """,
                repo_info['repo_url'],
                repo_info['repo_name'],
                repo_info['repo_owner'],
                repo_info.get('description'),
                repo_info.get('primary_language'),
                repo_info.get('license'),
                repo_info.get('stars', 0),
                repo_info.get('forks', 0),
                #repo_info.get('open_issues', 0),
                repo_info.get('topics', []),
                #repo_info.get('default_branch', 'main')
            )
        
        logger.info(f"Stored repository metadata with ID: {repo_id}")
        return repo_id
    
    async def generate_documentation(
        self,
        repo_url: str,
        confluence_parent_id: Optional[str] = None,
        skip_diagrams: bool = False,
        skip_confluence: bool = False
    ) -> Dict:
        """
        Main workflow to generate and publish documentation
        
        Args:
            repo_url: GitHub repository URL
            confluence_parent_id: Parent page ID in Confluence
            skip_diagrams: Skip diagram generation
            skip_confluence: Skip publishing to Confluence
            
        Returns:
            Results dictionary with generated content and page IDs
        """
        logger.info(f"Starting documentation generation for: {repo_url}")
        results = {}
        
        try:
            # Step 1: Clone and analyze repository
            logger.info("Step 1/7: Cloning and analyzing repository...")
            repo_info = self.github_service.clone_and_analyze(repo_url)
            results['repo_info'] = repo_info
            logger.info(f"Cloned repository: {repo_info['repo_name']} "
                       f"({repo_info.get('language', 'Unknown')}), "
                       f"Stars: {repo_info.get('stars', 0)}")
            logger.info(f"Repository info {repo_info}")
            # Store repository metadata
            repo_id = await self._store_repository_metadata(repo_info)
            results['repo_id'] = repo_id
            
            # Step 2: Process repository with RAG
            logger.info("Step 2/7: Processing code and generating embeddings...")
            rag_stats = await self.rag_service.process_repository(
                repo_id=repo_id,
                repo_path=repo_info['local_path']
            )
            results['rag_stats'] = rag_stats
            logger.info(f"Processed {rag_stats['processed_files']} files, "
                       f"generated {rag_stats['stored_chunks']} code chunks")
            
            # Step 3: Generate documentation
            logger.info("Step 3/7: Generating documentation with AI agents...")
            from src.models.schemas import RepositoryInfo
            repo_info_obj = RepositoryInfo(**repo_info)
            
            documentation = await self.doc_agent.generate_full_documentation(
                repo_id=repo_id,
                repo_info=repo_info_obj
            )
            results['documentation'] = documentation
            logger.info("Documentation generation complete")
            
            # Step 4: Generate architecture analysis
            logger.info("Step 4/7: Analyzing architecture...")
            architecture = await self.arch_agent.generate_full_architecture_analysis(
                repo_id=repo_id,
                repo_info=repo_info_obj
            )
            results['architecture'] = architecture
            logger.info("Architecture analysis complete")
            
            # Step 5: Generate diagrams
            diagrams = {}
            diagram_files = {}
            
            if not skip_diagrams:
                logger.info("Step 5/7: Generating diagrams...")
                diagrams = await self.diagram_agent.generate_all_diagrams(
                    repo_id=repo_id,
                    repo_info=repo_info_obj
                )
                results['diagrams'] = diagrams
                logger.info(f"Generated {len(diagrams)} diagrams")
                
                # Step 6: Render diagrams
                logger.info("Step 6/7: Rendering diagrams to images...")
                output_dir = Path("output") / repo_info['name'] / "diagrams"
                diagram_files = self.diagram_service.batch_render_diagrams(
                    diagrams=diagrams,
                    output_dir=str(output_dir),
                    diagram_type='mermaid',
                    use_online=True  # Use online service for reliability
                )
                results['diagram_files'] = diagram_files
                logger.info(f"Rendered {len(diagram_files)} diagram images")
            else:
                logger.info("Step 5/7 & 6/7: Skipping diagram generation")
            
            # Step 7: Publish to Confluence
            if not skip_confluence:
                logger.info("Step 7/7: Publishing to Confluence...")
                page_ids = self.confluence_service.publish_documentation(
                    repo_name=repo_info['name'],
                    documentation=documentation,
                    architecture=architecture,
                    diagrams=diagrams,
                    diagram_files=diagram_files,
                    parent_id=confluence_parent_id
                )
                results['confluence_pages'] = page_ids
                logger.info(f"Published {len(page_ids)} pages to Confluence")
            else:
                logger.info("Step 7/7: Skipping Confluence publication")
            
            logger.info("Documentation generation workflow completed successfully!")
            return results
            
        except Exception as e:
            logger.error(f"Error during documentation generation: {e}", exc_info=True)
            raise
    
    async def search_code(
        self,
        repo_id: int,
        query: str,
        top_k: int = 5
    ) -> list:
        """
        Search code in a repository
        
        Args:
            repo_id: Repository ID
            query: Search query
            top_k: Number of results
            
        Returns:
            List of search results
        """
        results = await self.rag_service.semantic_search(
            repo_id=repo_id,
            query=query,
            top_k=top_k
        )
        return results


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Generate AI-powered documentation for GitHub repositories"
    )
    parser.add_argument(
        "repo_url",
        help="GitHub repository URL (e.g., https://github.com/user/repo)"
    )
    parser.add_argument(
        "--confluence-parent-id",
        help="Confluence parent page ID (optional)"
    )
    parser.add_argument(
        "--skip-diagrams",
        action="store_true",
        help="Skip diagram generation"
    )
    parser.add_argument(
        "--skip-confluence",
        action="store_true",
        help="Skip publishing to Confluence"
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Output directory for generated files"
    )
    
    args = parser.parse_args()
    
    # Create orchestrator
    orchestrator = DocumentationOrchestrator()
    
    try:
        # Initialize
        await orchestrator.initialize()
        
        # Generate documentation
        results = await orchestrator.generate_documentation(
            repo_url=args.repo_url,
            confluence_parent_id=args.confluence_parent_id,
            skip_diagrams=args.skip_diagrams,
            skip_confluence=args.skip_confluence
        )
        
        # Print summary
        print("\n" + "="*80)
        print("DOCUMENTATION GENERATION SUMMARY")
        print("="*80)
        print(f"\nRepository: {results['repo_info']['repo_name']}")
        print(f"Language: {results['repo_info'].get('language', 'Unknown')}")
        print(f"\nProcessed Files: {results['rag_stats']['processed_files']}")
        print(f"Code Chunks: {results['rag_stats']['stored_chunks']}")
        print(f"\nDocumentation Sections: {len(results['documentation'])}")
        print(f"Architecture Sections: {len(results['architecture'])}")
        
        if 'diagrams' in results:
            print(f"Diagrams Generated: {len(results['diagrams'])}")
        
        if 'confluence_pages' in results:
            print(f"\nConfluence Pages Created: {len(results['confluence_pages'])}")
            for page_name, page_id in results['confluence_pages'].items():
                page_url = f"{settings.confluence_url}/pages/viewpage.action?pageId={page_id}"
                print(f"  - {page_name}: {page_url}")
        
        print("\n" + "="*80)
        print("Documentation generation completed successfully!")
        print("="*80 + "\n")
        
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup
        await orchestrator.close()


if __name__ == "__main__":
    asyncio.run(main())
