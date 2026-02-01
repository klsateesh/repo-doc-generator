#!/usr/bin/env python3
"""
GitHub Repository Documentation Generator
Startup script that properly configures Python path
"""

import sys
import asyncio
from pathlib import Path

# Add project root to Python path so imports work correctly
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import and run main
from src.main import main

if __name__ == "__main__":
    asyncio.run(main())
