"""GitHub repository service for cloning and analyzing repositories."""
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any
from collections import defaultdict
import logging

from github import Github, Repository
from git import Repo
from radon.complexity import cc_visit
from radon.metrics import mi_visit

from config import get_settings
from src.models.schemas import RepositoryInfo, AnalysisResult

logger = logging.getLogger(__name__)
settings = get_settings()


class GitHubService:
    """Service for interacting with GitHub repositories."""
    
    def __init__(self):
        self.github = Github(settings.github_token)
        self.clone_dir = Path("repos")
        self.clone_dir.mkdir(exist_ok=True)
        
        # File extensions to analyze
        self.code_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go', '.rs',
            '.cpp', '.c', '.h', '.hpp', '.cs', '.rb', '.php', '.swift',
            '.kt', '.scala', '.r', '.m', '.sh', '.sql', '.yml', '.yaml',
            '.json', '.xml', '.html', '.css', '.scss', '.md'
        }
        
        # Files to skip
        self.skip_patterns = {
            'node_modules', '.git', '__pycache__', '.venv', 'venv',
            'dist', 'build', '.next', '.cache', 'target', 'bin', 'obj'
        }
    
    def get_repo_info(self, repo_url: str) -> RepositoryInfo:
        """Get repository information from GitHub."""
        try:
            # Parse owner and repo name from URL
            parts = repo_url.rstrip('/').split('/')
            owner, repo_name = parts[-2], parts[-1]
            
            # Get repository from GitHub API
            gh_repo = self.github.get_repo(f"{owner}/{repo_name}")
            
            # Get topics (tags)
            topics = list(gh_repo.get_topics()) if hasattr(gh_repo, 'get_topics') else []
            
            # Get license
            license_name = gh_repo.license.name if gh_repo.license else None
            
            return RepositoryInfo(
                repo_url=repo_url,
                repo_name=gh_repo.name,
                repo_owner=gh_repo.owner.login,
                name=gh_repo.name,
                description=gh_repo.description,
                primary_language=gh_repo.language,
                language=gh_repo.language,
                stars=gh_repo.stargazers_count,
                forks=gh_repo.forks_count,
                license=license_name,
                topics=topics
            )
            
        except Exception as e:
            logger.error(f"Error fetching repo info: {e}")
            raise
    
    def clone_repository(self, repo_url: str, repo_name: str) -> Path:
        """Clone a GitHub repository."""
        repo_path = self.clone_dir / repo_name
        
        try:
            # Remove existing clone if present
            if repo_path.exists():
                logger.info(f"Removing existing clone at: {repo_path}")
                # Windows-safe removal with error handler for locked files
                def handle_remove_readonly(func, path, exc):
                    """Error handler for Windows readonly files."""
                    import stat
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                
                shutil.rmtree(repo_path, onerror=handle_remove_readonly)
            
            logger.info(f"Cloning repository: {repo_url}")
            
            # Try to clone with different methods
            try:
                # Method 1: Try with GitPython (with timeout)
                Repo.clone_from(
                    repo_url,
                    repo_path,
                    depth=1,  # Shallow clone for faster downloads
                    kill_after_timeout=settings.clone_timeout
                )
            except Exception as git_error:
                logger.warning(f"GitPython clone failed: {git_error}")
                
                # Method 2: Try direct git command as fallback
                logger.info("Trying direct git command...")
                try:
                    result = subprocess.run(
                        ['git', 'clone', '--depth', '1', repo_url, str(repo_path)],
                        capture_output=True,
                        text=True,
                        timeout=settings.clone_timeout
                    )
                    
                    if result.returncode != 0:
                        error_msg = result.stderr or result.stdout
                        logger.error(f"Git clone failed: {error_msg}")
                        raise RuntimeError(f"Git clone failed: {error_msg}")
                        
                except subprocess.TimeoutExpired:
                    logger.error(f"Clone timeout after {settings.clone_timeout} seconds")
                    raise RuntimeError(f"Repository clone timed out after {settings.clone_timeout} seconds")
                except FileNotFoundError:
                    logger.error("Git is not installed or not in PATH")
                    raise RuntimeError(
                        "Git is not installed or not in PATH. "
                        "Please install Git: https://git-scm.com/downloads"
                    )
            
            logger.info(f"Repository cloned successfully to: {repo_path}")
            return repo_path
            
        except RuntimeError:
            # Re-raise RuntimeError from above
            raise
        except Exception as e:
            logger.error(f"Error cloning repository: {e}")
            raise RuntimeError(f"Failed to clone repository: {str(e)}")
    
    def clone_and_analyze(self, repo_url: str) -> Dict[str, Any]:
        """Clone a repository and analyze it, returning combined results.
        
        Args:
            repo_url: GitHub repository URL
            
        Returns:
            Dictionary containing repo_info and analysis results
        """
        try:
            # Get repository info from GitHub API
            repo_info = self.get_repo_info(repo_url)
            
            # Clone the repository
            repo_path = self.clone_repository(repo_url, repo_info.repo_name)
            
            # Analyze the cloned repository
            analysis = self.analyze_repository(repo_path)
            
            # Return combined results as dictionary for backwards compatibility
            return {
                'repo_url': repo_info.repo_url,
                'repo_name': repo_info.repo_name,
                'repo_owner': repo_info.repo_owner,
                'name': repo_info.repo_name,
                'description': repo_info.description,
                'primary_language': repo_info.primary_language,
                'language': repo_info.primary_language,
                'stars': repo_info.stars,
                'forks': repo_info.forks,
                'license': None,  # Need to fetch from API
                'topics': [],  # Need to fetch from API
                'local_path': str(repo_path),
                'file_count': analysis.file_count,
                'total_lines': analysis.total_lines,
                'languages': analysis.languages,
                'dependencies': analysis.dependencies,
                'file_structure': analysis.file_structure,
                'entry_points': analysis.entry_points
            }
            
        except Exception as e:
            logger.error(f"Error in clone_and_analyze: {e}")
            raise
    
    def analyze_repository(self, repo_path: Path) -> AnalysisResult:
        """Analyze repository structure and content."""
        try:
            logger.info(f"Analyzing repository: {repo_path}")
            
            file_count = 0
            total_lines = 0
            languages = defaultdict(int)
            dependencies = []
            file_structure = {}
            entry_points = []
            
            # Walk through repository
            for root, dirs, files in os.walk(repo_path):
                # Skip ignored directories
                dirs[:] = [d for d in dirs if d not in self.skip_patterns]
                
                rel_root = Path(root).relative_to(repo_path)
                
                for file in files:
                    file_path = Path(root) / file
                    rel_path = file_path.relative_to(repo_path)
                    
                    # Count code files
                    if file_path.suffix in self.code_extensions:
                        file_count += 1
                        
                        # Count lines
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                lines = sum(1 for _ in f)
                                total_lines += lines
                                
                            # Track language
                            ext = file_path.suffix
                            languages[ext] += 1
                            
                        except Exception as e:
                            logger.warning(f"Error reading file {rel_path}: {e}")
                    
                    # Identify entry points
                    if file in ['main.py', 'app.py', 'index.js', 'index.ts', 
                                'main.go', 'Main.java', 'main.rs']:
                        entry_points.append(str(rel_path))
                    
                    # Extract dependencies
                    if file in ['requirements.txt', 'package.json', 'go.mod', 
                                'pom.xml', 'build.gradle', 'Cargo.toml']:
                        deps = self._extract_dependencies(file_path, file)
                        dependencies.extend(deps)
            
            # Build file structure tree
            file_structure = self._build_file_tree(repo_path)
            
            # Get repository info
            repo_url = self._get_repo_url_from_path(repo_path)
            repo_info = self.get_repo_info(repo_url) if repo_url else RepositoryInfo(
                repo_url="",
                repo_name=repo_path.name,
                repo_owner="unknown"
            )
            
            return AnalysisResult(
                repo_info=repo_info,
                file_count=file_count,
                total_lines=total_lines,
                languages=dict(languages),
                dependencies=list(set(dependencies)),
                file_structure=file_structure,
                entry_points=entry_points
            )
            
        except Exception as e:
            logger.error(f"Error analyzing repository: {e}")
            raise
    
    def _extract_dependencies(self, file_path: Path, filename: str) -> List[str]:
        """Extract dependencies from package files."""
        dependencies = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
                if filename == 'requirements.txt':
                    for line in content.split('\n'):
                        line = line.strip()
                        if line and not line.startswith('#'):
                            dep = line.split('==')[0].split('>=')[0].split('<=')[0].strip()
                            dependencies.append(dep)
                
                elif filename == 'package.json':
                    import json
                    data = json.loads(content)
                    if 'dependencies' in data:
                        dependencies.extend(data['dependencies'].keys())
                    if 'devDependencies' in data:
                        dependencies.extend(data['devDependencies'].keys())
                
                # Add more parsers as needed
                
        except Exception as e:
            logger.warning(f"Error extracting dependencies from {filename}: {e}")
        
        return dependencies
    
    def _build_file_tree(self, repo_path: Path, max_depth: int = 3) -> Dict[str, Any]:
        """Build a tree representation of the repository structure."""
        tree = {}
        
        def add_to_tree(parts: List[str], current_dict: Dict, depth: int = 0):
            if depth >= max_depth or not parts:
                return
            
            part = parts[0]
            if part not in current_dict:
                current_dict[part] = {} if len(parts) > 1 else None
            
            if len(parts) > 1:
                add_to_tree(parts[1:], current_dict[part], depth + 1)
        
        try:
            for root, dirs, files in os.walk(repo_path):
                # Skip ignored directories
                dirs[:] = [d for d in dirs if d not in self.skip_patterns]
                
                rel_path = Path(root).relative_to(repo_path)
                
                # Add directories
                for dir_name in dirs:
                    parts = list((rel_path / dir_name).parts)
                    if parts[0] != '.':
                        add_to_tree(parts, tree)
                
                # Add files (only code files)
                for file in files:
                    if Path(file).suffix in self.code_extensions:
                        parts = list((rel_path / file).parts)
                        if parts[0] != '.':
                            add_to_tree(parts, tree)
        
        except Exception as e:
            logger.warning(f"Error building file tree: {e}")
        
        return tree
    
    def _get_repo_url_from_path(self, repo_path: Path) -> Optional[str]:
        """Try to get repository URL from git config."""
        try:
            repo = Repo(repo_path)
            url = repo.remotes.origin.url
            # Convert git URL to https URL
            if url.startswith('git@'):
                url = url.replace(':', '/').replace('git@', 'https://')
            if url.endswith('.git'):
                url = url[:-4]
            return url
        except:
            return None
    
    def get_file_content(self, repo_path: Path, file_path: str) -> str:
        """Get content of a specific file."""
        try:
            full_path = repo_path / file_path
            with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return ""
    
    def cleanup_repository(self, repo_path: Path):
        """Remove cloned repository with Windows-compatible handling."""
        try:
            if repo_path.exists():
                # Windows-safe removal with error handler for locked files
                def handle_remove_readonly(func, path, exc):
                    """Error handler for Windows readonly files."""
                    import stat
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                
                shutil.rmtree(repo_path, onerror=handle_remove_readonly)
                logger.info(f"Cleaned up repository: {repo_path}")
        except Exception as e:
            logger.warning(f"Error cleaning up repository: {e}")
