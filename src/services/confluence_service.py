"""
Confluence Service for publishing documentation
"""

from typing import Dict, List, Optional, Union
from atlassian import Confluence
import logging
from pathlib import Path

from config.settings import get_settings
settings = get_settings()

logger = logging.getLogger(__name__)


class ConfluenceService:
    """Service for publishing documentation to Confluence"""
    
    def __init__(self):
        self.confluence = Confluence(
            url=settings.confluence_url,
            username=settings.confluence_user,
            password=settings.confluence_api_token,
            cloud=True  # Set to False for Confluence Server
        )
        self.space_key = settings.confluence_space
        
    def create_page(
        self,
        title: str,
        body: str,
        parent_id: Optional[Union[str, int]] = None,
        space_key: Optional[str] = None
    ) -> Dict:
        """
        Create a new Confluence page
        
        Args:
            title: Page title
            body: Page content in Confluence storage format (HTML)
            parent_id: Parent page ID (optional) - can be string or int
            space_key: Space key (defaults to configured space)
            
        Returns:
            Created page information
        """
        space = space_key or self.space_key
        
        try:
            # Check if page already exists
            existing_page = self.get_page_by_title(title, space)
            
            if existing_page:
                logger.info(f"Page '{title}' already exists, updating instead")
                return self.update_page(
                    page_id=existing_page['id'],
                    title=title,
                    body=body
                )
            
            
            # Convert parent_id to integer if provided
            # Confluence API requires parent_id to be an integer
            converted_parent_id = None
            if parent_id:
                try:
                    converted_parent_id = int(parent_id)
                    logger.debug(f"Using parent_id: {converted_parent_id} (type: {type(converted_parent_id).__name__})")
                except (ValueError, TypeError) as e:
                    logger.warning(f"Invalid parent_id '{parent_id}': {e}. Creating as root page.")
                    converted_parent_id = None
            
            logger.debug(f"Creating page '{title}' in space '{space}' with parent_id={converted_parent_id}")
            
            # Create new page
            page = self.confluence.create_page(
                space=space,
                title=title,
                body=body,
                parent_id=converted_parent_id
            )
            
            # Verify response has id field
            if not page or 'id' not in page:
                raise ValueError(f"Invalid response from Confluence API: {page}")
            
            logger.info(f"Created Confluence page: {title} (ID: {page['id']} - type: {type(page['id']).__name__})")
            return page
            
        except Exception as e:
            logger.error(f"Error creating Confluence page '{title}': {e}", exc_info=True)
            raise
    
    def update_page(
        self,
        page_id: str,
        title: str,
        body: str
    ) -> Dict:
        """
        Update existing Confluence page
        
        Args:
            page_id: Page ID
            title: Page title
            body: Page content in Confluence storage format (HTML)
            
        Returns:
            Updated page information
        """
        try:
            page = self.confluence.update_page(
                page_id=page_id,
                title=title,
                body=body
            )
            
            logger.info(f"Updated Confluence page: {title} (ID: {page_id})")
            return page
            
        except Exception as e:
            logger.error(f"Error updating Confluence page '{title}': {e}")
            raise
    
    def get_page_by_title(
        self,
        title: str,
        space_key: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Get page by title
        
        Args:
            title: Page title
            space_key: Space key (defaults to configured space)
            
        Returns:
            Page information if found, None otherwise
        """
        space = space_key or self.space_key
        
        try:
            page = self.confluence.get_page_by_title(
                space=space,
                title=title
            )
            return page
        except Exception:
            return None
    
    def attach_file(
        self,
        page_id: str,
        file_path: str,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Attach a file to a Confluence page
        
        Args:
            page_id: Page ID
            file_path: Path to file to attach
            comment: Optional comment
            
        Returns:
            Attachment information
        """
        try:
            attachment = self.confluence.attach_file(
                filename=file_path,
                page_id=page_id,
                comment=comment
            )
            
            logger.info(f"Attached file {file_path} to page {page_id}")
            return attachment
            
        except Exception as e:
            logger.error(f"Error attaching file {file_path}: {e}")
            raise
    
    def markdown_to_confluence_storage(self, markdown: str) -> str:
        """
        Convert Markdown to Confluence storage format (HTML)
        
        Args:
            markdown: Markdown content
            
        Returns:
            Confluence storage format HTML
        """
        try:
            import markdown2
            
            # Convert markdown to HTML
            html = markdown2.markdown(
                markdown,
                extras=[
                    "fenced-code-blocks",
                    "tables",
                    "header-ids",
                    "task_list",
                    "strike"
                ]
            )
            
            # Confluence-specific adjustments
            # Convert code blocks to Confluence code macro
            import re
            
            # Replace <pre><code class="language-X"> with Confluence code macro
            def replace_code_block(match):
                language = match.group(1) or ""
                code = match.group(2)
                return f'<ac:structured-macro ac:name="code"><ac:parameter ac:name="language">{language}</ac:parameter><ac:plain-text-body><![CDATA[{code}]]></ac:plain-text-body></ac:structured-macro>'
            
            html = re.sub(
                r'<pre><code(?:\s+class="language-(\w+)")?>(.+?)</code></pre>',
                replace_code_block,
                html,
                flags=re.DOTALL
            )
            
            # Replace simple <code> tags with Confluence inline code
            html = re.sub(
                r'<code>(.+?)</code>',
                r'<code>\1</code>',  # Keep as-is for now, Confluence supports this
                html
            )
            
            return html
            
        except ImportError:
            logger.warning("markdown2 not installed, using basic HTML conversion")
            # Basic conversion - just wrap in <p> tags
            return f"<p>{markdown.replace('\n\n', '</p><p>').replace('\n', '<br/>')}</p>"
    
    def publish_documentation(
        self,
        repo_name: str,
        documentation: Dict[str, str],
        architecture: Dict[str, str],
        diagrams: Dict[str, str],
        diagram_files: Optional[Dict[str, str]] = None,
        parent_id: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Publish complete documentation to Confluence
        
        Args:
            repo_name: Repository name
            documentation: Dictionary of documentation sections
            architecture: Dictionary of architecture analysis sections
            diagrams: Dictionary of diagram types and their Mermaid syntax
            diagram_files: Optional dictionary of rendered diagram file paths
            parent_id: Parent page ID (optional)
            
        Returns:
            Dictionary of created page IDs
        """
        page_ids = {}
        
        try:
            # Create main repository page
            main_title = f"{repo_name} - Documentation"
            main_body = f"""
            <h1>{repo_name}</h1>
            <p>Automatically generated documentation for {repo_name}</p>
            <h2>Contents</h2>
            <ul>
                <li><a href="#overview">Overview</a></li>
                <li><a href="#setup">Setup Guide</a></li>
                <li><a href="#api">API Documentation</a></li>
                <li><a href="#architecture">Architecture</a></li>
                <li><a href="#diagrams">Diagrams</a></li>
            </ul>
            """
            
            main_page = self.create_page(
                title=main_title,
                body=main_body,
                parent_id=parent_id
            )
            
            # Extract and convert ID
            main_page_id = main_page.get('id')
            if main_page_id:
                try:
                    main_page_id = int(main_page_id)
                except (ValueError, TypeError):
                    logger.warning(f"Could not convert main_page id to int: {main_page_id}")
            
            page_ids['main'] = main_page_id
            logger.debug(f"Main page created with ID: {main_page_id} (type: {type(main_page_id).__name__})")
            
            # Create documentation pages
            if 'overview' in documentation:
                overview_page = self.create_page(
                    title=f"{repo_name} - Overview",
                    body=self.markdown_to_confluence_storage(documentation['overview']),
                    parent_id=main_page_id
                )
                page_ids['overview'] = overview_page.get('id')
            
            if 'setup_guide' in documentation:
                setup_page = self.create_page(
                    title=f"{repo_name} - Setup Guide",
                    body=self.markdown_to_confluence_storage(documentation['setup_guide']),
                    parent_id=main_page_id
                )
                page_ids['setup'] = setup_page.get('id')
            
            if 'api_documentation' in documentation:
                api_page = self.create_page(
                    title=f"{repo_name} - API Documentation",
                    body=self.markdown_to_confluence_storage(documentation['api_documentation']),
                    parent_id=main_page_id
                )
                page_ids['api'] = api_page.get('id')
            
            if 'usage_examples' in documentation:
                examples_page = self.create_page(
                    title=f"{repo_name} - Usage Examples",
                    body=self.markdown_to_confluence_storage(documentation['usage_examples']),
                    parent_id=main_page_id
                )
                page_ids['examples'] = examples_page.get('id')
            
            # Create architecture page
            if architecture:
                arch_body = "<h1>Architecture Documentation</h1>"
                
                for section_name, content in architecture.items():
                    arch_body += f"<h2>{section_name.replace('_', ' ').title()}</h2>"
                    arch_body += self.markdown_to_confluence_storage(content)
                
                arch_page = self.create_page(
                    title=f"{repo_name} - Architecture",
                    body=arch_body,
                    parent_id=main_page_id
                )
                page_ids['architecture'] = arch_page.get('id')
            
            # Create diagrams page
            if diagrams:
                diagram_body = "<h1>System Diagrams</h1>"
                
                for diagram_name, diagram_syntax in diagrams.items():
                    diagram_body += f"<h2>{diagram_name.replace('_', ' ').title()}</h2>"
                    
                    # Embed Mermaid diagram
                    diagram_body += f"""
                    <ac:structured-macro ac:name="html">
                        <ac:plain-text-body><![CDATA[
                        <div class="mermaid">
                        {diagram_syntax}
                        </div>
                        <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
                        <script>mermaid.initialize({{startOnLoad:true}});</script>
                        ]]></ac:plain-text-body>
                    </ac:structured-macro>
                    """
                
                diagram_page = self.create_page(
                    title=f"{repo_name} - Diagrams",
                    body=diagram_body,
                    parent_id=main_page_id
                )
                page_ids['diagrams'] = diagram_page.get('id')
                
                # Attach rendered diagram files if provided
                if diagram_files:
                    for diagram_name, file_path in diagram_files.items():
                        if Path(file_path).exists():
                            self.attach_file(
                                page_id=diagram_page['id'],
                                file_path=file_path,
                                comment=f"{diagram_name} diagram"
                            )
            
            logger.info(f"Successfully published documentation for {repo_name}")
            return page_ids
            
        except Exception as e:
            logger.error(f"Error publishing documentation: {e}")
            raise
    
    def delete_page(self, page_id: str) -> bool:
        """
        Delete a Confluence page
        
        Args:
            page_id: Page ID to delete
            
        Returns:
            True if successful
        """
        try:
            self.confluence.remove_page(page_id)
            logger.info(f"Deleted page {page_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting page {page_id}: {e}")
            return False
    
    def create_page_hierarchy(
        self,
        root_title: str,
        pages: List[Dict[str, any]],
        parent_id: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Create a hierarchy of pages
        
        Args:
            root_title: Root page title
            pages: List of page dictionaries with 'title', 'body', and optional 'children'
            parent_id: Parent page ID
            
        Returns:
            Dictionary mapping titles to page IDs
        """
        page_ids = {}
        
        try:
            # Create root page
            root_page = self.create_page(
                title=root_title,
                body="<p>Documentation root page</p>",
                parent_id=parent_id
            )
            page_ids[root_title] = root_page['id']
            
            # Create child pages
            for page_info in pages:
                page = self.create_page(
                    title=page_info['title'],
                    body=page_info['body'],
                    parent_id=root_page['id']
                )
                page_ids[page_info['title']] = page['id']
                
                # Recursively create nested children
                if 'children' in page_info and page_info['children']:
                    for child_info in page_info['children']:
                        child_page = self.create_page(
                            title=child_info['title'],
                            body=child_info['body'],
                            parent_id=page['id']
                        )
                        page_ids[child_info['title']] = child_page['id']
            
            return page_ids
            
        except Exception as e:
            logger.error(f"Error creating page hierarchy: {e}")
            raise
