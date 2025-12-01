"""
Static file serving routes for the frontend.
"""
import os
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)


def setup_static_routes(app: FastAPI):
    """
    Setup routes for serving the frontend static files.

    This must be called AFTER all API routes are registered,
    otherwise it will catch everything.

    Args:
        app: FastAPI application instance
    """
    try:
        frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "frontend")
        index_html = os.path.join(frontend_path, "index.html")

        if os.path.exists(frontend_path) and os.path.exists(index_html):

            # Serve CSS, JS, etc. from /static
            app.mount("/static", StaticFiles(directory=frontend_path), name="static")

            @app.get("/")
            async def serve_root():
                """Serve the index.html for the root path"""
                return FileResponse(index_html)

            @app.get("/play/{match_id}")
            async def serve_game(match_id: str):
                """
                SPA fallback: always return index.html, JS handles the match_id.
                This allows the frontend to handle routing.
                """
                return FileResponse(index_html)

            logger.info(f"✅ Serving frontend from: {frontend_path}")
        else:
            logger.warning(f"⚠️  Frontend directory or index.html not found: {frontend_path}")
    except Exception as e:
        logger.error(f"❌ Could not mount frontend: {e}")
