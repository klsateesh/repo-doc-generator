#!/usr/bin/env python3
"""Test Confluence page creation with proper ContentId handling."""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.confluence_service import ConfluenceService
from config import get_settings

def test_confluence_page_creation():
    """Test creating Confluence pages with parent_id handling."""
    print("=" * 70)
    print("Testing Confluence Page Creation with ContentId Fix")
    print("=" * 70)
    
    settings = get_settings()
    
    # Check if Confluence is configured
    if not settings.confluence_url or not settings.confluence_user or not settings.confluence_api_token:
        print("\n[SKIP] Confluence not configured in environment")
        print("Set the following to test:")
        print("  - CONFLUENCE_URL")
        print("  - CONFLUENCE_USER")
        print("  - CONFLUENCE_API_TOKEN")
        print("  - CONFLUENCE_SPACE")
        return
    
    try:
        confluence_service = ConfluenceService()
        
        print(f"\n[INFO] Confluence configured:")
        print(f"  URL: {settings.confluence_url}")
        print(f"  Space: {settings.confluence_space}")
        
        # Test 1: Create a root page
        print("\n[1] Creating root test page...")
        root_title = "Test Documentation Root"
        root_body = "<h1>Test Documentation</h1><p>This is a test page.</p>"
        
        root_page = confluence_service.create_page(
            title=root_title,
            body=root_body
        )
        
        root_page_id = root_page.get('id')
        print(f"[OK] Root page created with ID: {root_page_id} (type: {type(root_page_id).__name__})")
        
        # Test 2: Create child page with parent_id as string
        print("\n[2] Creating child page with string parent_id...")
        child_title = "Test Child Page (String ID)"
        child_body = "<h2>Child Page</h2><p>Created with string parent_id.</p>"
        
        child_page_str = confluence_service.create_page(
            title=child_title,
            body=child_body,
            parent_id=str(root_page_id)  # Pass as string
        )
        
        print(f"[OK] Child page created with ID: {child_page_str.get('id')}")
        
        # Test 3: Create another child page with parent_id as integer
        print("\n[3] Creating child page with integer parent_id...")
        child_title_int = "Test Child Page (Integer ID)"
        child_body_int = "<h2>Another Child</h2><p>Created with integer parent_id.</p>"
        
        child_page_int = confluence_service.create_page(
            title=child_title_int,
            body=child_body_int,
            parent_id=int(root_page_id)  # Pass as integer
        )
        
        print(f"[OK] Child page created with ID: {child_page_int.get('id')}")
        
        # Test 4: Create nested hierarchy
        print("\n[4] Creating nested page hierarchy...")
        
        main_title = "Test Documentation Hierarchy"
        main_body = "<h1>Main Documentation</h1><ul><li>Child 1</li><li>Child 2</li></ul>"
        
        main_page = confluence_service.create_page(
            title=main_title,
            body=main_body
        )
        
        main_page_id = main_page.get('id')
        print(f"[OK] Main page created with ID: {main_page_id}")
        
        # Create multiple child pages
        for i in range(1, 3):
            child_title = f"Documentation Section {i}"
            child_body = f"<h2>Section {i}</h2><p>Content for section {i}.</p>"
            
            # Alternate between string and int parent_id
            parent_id = str(main_page_id) if i % 2 == 0 else main_page_id
            
            child_page = confluence_service.create_page(
                title=child_title,
                body=child_body,
                parent_id=parent_id
            )
            print(f"  [{i}] Created section with ID: {child_page.get('id')}")
        
        print("\n" + "=" * 70)
        print("SUCCESS: All Confluence page creation tests passed!")
        print("=" * 70)
        
        print("\n[INFO] Created pages:")
        print(f"  - Root: {root_title}")
        print(f"  - Child (string ID): {child_title}")
        print(f"  - Child (int ID): {child_title_int}")
        print(f"  - Main hierarchy: {main_title}")
        print(f"  - Sections: 2 child pages")
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    test_confluence_page_creation()
