#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify Git clone functionality
"""

import sys
import io
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.services.github_service import GitHubService
import logging

logging.basicConfig(level=logging.INFO)

def test_clone():
    """Test cloning a small public repository"""
    print("="*60)
    print("Testing GitHub Clone Functionality")
    print("="*60)
    
    # Use a very small public repo for testing
    test_repo_url = "https://github.com/octocat/Hello-World"
    
    try:
        print(f"\nAttempting to clone: {test_repo_url}")
        
        github_service = GitHubService()
        
        # Test getting repo info
        print("\nStep 1: Fetching repository info...")
        repo_info = github_service.get_repo_info(test_repo_url)
        print(f"[OK] Repository: {repo_info.repo_name}")
        print(f"[OK] Owner: {repo_info.repo_owner}")
        print(f"[OK] Language: {repo_info.language}")
        
        # Test cloning
        print("\nStep 2: Cloning repository...")
        repo_path = github_service.clone_repository(test_repo_url, repo_info.repo_name)
        print(f"[OK] Cloned to: {repo_path}")
        
        # Verify clone
        if repo_path.exists() and (repo_path / '.git').exists():
            print("\n" + "="*60)
            print("SUCCESS: Repository cloned successfully!")
            print("="*60)
            
            # Cleanup
            print("\nCleaning up test clone...")
            github_service.cleanup_repository(repo_path)
            print("[OK] Cleanup complete")
            
            return True
        else:
            print("\n" + "="*60)
            print("ERROR: Clone directory exists but .git not found")
            print("="*60)
            return False
            
    except Exception as e:
        print("\n" + "="*60)
        print(f"ERROR: {type(e).__name__}: {e}")
        print("="*60)
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_clone()
    sys.exit(0 if success else 1)
