"""
FastAPI Main Application for Hybrid Quantum-Classical Concept/Distribution Drift Detection Framework.
Serves API endpoints and static React frontend bundle directly.
"""

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.app.api.routes import router

app = FastAPI(
    title="Hybrid Quantum-Classical Concept/Distribution Drift Detection Framework",
    description="Real-Time Network Stream Concept Drift Detection combining Statistical & Quantum Density Matrix Measures",
    version="1.0.0"
)

# CORS middleware for local React frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include core API routes
app.include_router(router)

# Automatic background startup for the Flask Target Web Application on port 8001
# and auto-start the stream pipeline so it's instantly RUNNING
import asyncio
import threading
from fastapi import Request
from fastapi.responses import Response

@app.middleware("http")
async def catch_cancelled_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except (asyncio.CancelledError, KeyboardInterrupt):
        return Response(status_code=499)

@app.on_event("startup")
def startup_services():
    # Target Flask app runs on port 8001
    # Streaming pipeline stays STOPPED on launch until user clicks 'Start Stream'
    def _run_flask():
        try:
            from backend.app.flask_app.app import create_flask_app, FLASK_AVAILABLE
            if FLASK_AVAILABLE:
                flask_app = create_flask_app()
                if flask_app:
                    import logging
                    log = logging.getLogger("werkzeug")
                    log.setLevel(logging.ERROR)
                    flask_app.run(host="0.0.0.0", port=8001, debug=False, use_reloader=False)
        except Exception as e:
            print(f"Flask target app notice: {e}")

    threading.Thread(target=_run_flask, daemon=True).start()

@app.on_event("shutdown")
def shutdown_services():
    try:
        from backend.app.pipeline import pipeline_instance
        pipeline_instance.stop()
        print("Backend streaming loop stopped gracefully.")
    except Exception:
        pass


# Mount and serve built React frontend from frontend/dist if available
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIST_DIR = os.path.join(BASE_DIR, "frontend", "dist")

if os.path.exists(DIST_DIR):
    assets_dir = os.path.join(DIST_DIR, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # Do not intercept API or Swagger docs
        if full_path.startswith("api/") or full_path in ["docs", "redoc", "openapi.json"]:
            raise HTTPException(status_code=404, detail="Not Found")
        
        target_file = os.path.join(DIST_DIR, full_path)
        if full_path and os.path.exists(target_file) and os.path.isfile(target_file):
            return FileResponse(target_file)
        
        index_file = os.path.join(DIST_DIR, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        
        return {"status": "online", "docs": "/docs"}
else:
    @app.get("/")
    def root():
        return {
            "title": "Hybrid Quantum-Classical Concept/Distribution Drift Detection API",
            "status": "online",
            "docs": "/docs"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
