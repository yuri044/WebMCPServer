import asyncio
from typing import Optional
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
# ^ Async Playwright API types and factory; we’ll control Chromium in async style.

class BrowserSession:
    """
    Manages a single Playwright browser/context/page for the MCP session.
    Tools reuse the same page for predictable flows (open → click → fill → screenshot).
    """

    def __init__(self, headless: bool = True):
        self._headless = headless             # Whether to show the browser UI
        self._playwright = None               # Handle to Playwright driver (starts/stops Chromium)
        self._browser: Optional[Browser] = None          # Chromium browser process
        self._ctx: Optional[BrowserContext] = None       # Browser context (like a clean profile)
        self._page: Optional[Page] = None                # A single tab we reuse
        self._lock = asyncio.Lock()           # Prevent concurrent start/stop collisions

    async def start(self) -> None:
        """Start Playwright and open one page if not already running."""
        async with self._lock:                # Only one coroutine can start at a time
            if self._browser:                 # If already started, do nothing
                return
            self._playwright = await async_playwright().start()   # Boot Playwright runtime
            self._browser = await self._playwright.chromium.launch(
                headless=self._headless
            )                                 # Launch Chromium (headed/headless)
            self._ctx = await self._browser.new_context()         # New isolated context
            self._page = await self._ctx.new_page()               # Open a fresh tab

    async def stop(self) -> None:
        """Close page/context/browser and stop Playwright cleanly."""
        async with self._lock:                # Serialize shutdown
            try:
                if self._ctx:
                    await self._ctx.close()   # Close context (tabs inside it too)
                if self._browser:
                    await self._browser.close()  # Kill Chromium process
                if self._playwright:
                    await self._playwright.stop() # Tear down Playwright runtime
            finally:
                # Ensure state is reset even if an exception happens above
                self._playwright = None
                self._browser = None
                self._ctx = None
                self._page = None

    async def page(self) -> Page:
        """Return a ready-to-use Page; auto-starts if needed."""
        if not self._page:                    # If not started yet…
            await self.start()                # …start it
        assert self._page is not None         # Type guard for static checkers
        return self._page                     # Hand back the shared tab
