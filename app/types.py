from dataclasses import dataclass             # Lightweight, immutable-style containers
from typing import Optional                   # For optional type hints
from app.playwright_session import BrowserSession  # Our Playwright lifecycle wrapper

@dataclass
class AppContext:
    """Shared resources available to tools during a session."""
    browser: BrowserSession                   # We expose one BrowserSession to all tools
