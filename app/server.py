# app/server.py
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging, sys

from mcp.server.fastmcp import FastMCP, Context
from mcp.server.session import ServerSession

from pydantic import BaseModel, Field
from app.playwright_session import BrowserSession
from app.types import AppContext

# --- Logging to STDERR (safe for MCP stdio) ---
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
log = logging.getLogger("playwright-mcp")

# ----- Create MCP server -----
mcp = FastMCP("playwright-mcp")

# ----- Lifespan: init/cleanup shared Playwright session -----
@asynccontextmanager
async def lifespan(_server: FastMCP) -> AsyncIterator[AppContext]:
    log.info("Starting Playwright browser...")           # OK here
    browser = BrowserSession(headless=True)
    await browser.start()
    try:
        yield AppContext(browser=browser)
    finally:
        log.info("Stopping Playwright browser...")
        await browser.stop()

mcp.settings.lifespan = lifespan

# ----- Tool input models -----
class OpenArgs(BaseModel):
    url: str = Field(..., description="URL to open")

class ClickArgs(BaseModel):
    selector: str = Field(..., description="CSS selector to click")

class FillArgs(BaseModel):
    selector: str = Field(..., description="CSS selector of input/textarea")
    text: str = Field(..., description="Text to type")

class ShotArgs(BaseModel):
    path: str = Field(default="shot.png", description="Output image path")
    full_page: bool = Field(default=True, description="Capture full page")

# ----- Tools -----
@mcp.tool()
async def open_url(args: OpenArgs, ctx: Context[ServerSession, AppContext]) -> str:
    # args is defined HERE, so logging that references args goes HERE
    log.info(f"open_url: url={args.url}")
    page = await ctx.request_context.lifespan_context.browser.page()
    await page.goto(args.url)
    title = await page.title()
    log.info(f"open_url: navigated title={title!r}, current_url={page.url}")
    return title

@mcp.tool()
async def click(args: ClickArgs, ctx: Context[ServerSession, AppContext]) -> str:
    log.info(f"click: selector={args.selector}")
    page = await ctx.request_context.lifespan_context.browser.page()
    await page.click(args.selector)
    log.info("click: done")
    return "clicked"

@mcp.tool()
async def fill(args: FillArgs, ctx: Context[ServerSession, AppContext]) -> str:
    log.info(f"fill: selector={args.selector} text_len={len(args.text)}")
    page = await ctx.request_context.lifespan_context.browser.page()
    await page.fill(args.selector, args.text)
    log.info("fill: done")
    return "filled"

@mcp.tool()
async def screenshot(args: ShotArgs, ctx: Context[ServerSession, AppContext]) -> str:
    log.info(f"screenshot: path={args.path} full_page={args.full_page}")
    page = await ctx.request_context.lifespan_context.browser.page()
    await page.screenshot(path=args.path, full_page=args.full_page)
    log.info(f"screenshot: saved -> {args.path}")
    return args.path

# ----- Entrypoint -----
def main() -> None:
    mcp.run()   # stdio transport; do not print to stdout

if __name__ == "__main__":
    main()
