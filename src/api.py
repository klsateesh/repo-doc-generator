"""
FastAPI application for GitHub Repository Documentation Generator
Provides REST API and WebSocket endpoints for documentation generation
"""

from fastapi import FastAPI, BackgroundTasks, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import asyncio
import logging
import uuid
from datetime import datetime

from src.main import DocumentationOrchestrator
from src.models.schemas import RepositoryRequest, GenerationStatus

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="GitHub Repo Documentation Generator",
    description="AI-powered documentation generation for GitHub repositories",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
orchestrator: Optional[DocumentationOrchestrator] = None
generation_jobs: Dict[str, Dict] = {}  # job_id -> job_info
websocket_connections: Dict[str, WebSocket] = {}  # job_id -> websocket


# Request/Response models
class GenerationRequest(BaseModel):
    repo_url: str
    confluence_parent_id: Optional[str] = None
    skip_diagrams: bool = False
    skip_confluence: bool = False


class GenerationResponse(BaseModel):
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    message: str
    results: Optional[Dict] = None
    error: Optional[str] = None


class SearchRequest(BaseModel):
    repo_id: int
    query: str
    top_k: int = 5


# Startup/Shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize orchestrator on startup"""
    global orchestrator
    logger.info("Starting up API server...")
    orchestrator = DocumentationOrchestrator()
    await orchestrator.initialize()
    logger.info("API server ready")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global orchestrator
    logger.info("Shutting down API server...")
    if orchestrator:
        await orchestrator.close()
    logger.info("API server shut down")


# Helper functions
async def send_progress_update(job_id: str, status: str, progress: int, message: str):
    """Send progress update via WebSocket if connected"""
    if job_id in websocket_connections:
        try:
            await websocket_connections[job_id].send_json({
                "job_id": job_id,
                "status": status,
                "progress": progress,
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception as e:
            logger.error(f"Error sending progress update: {e}")


async def run_documentation_generation(
    job_id: str,
    repo_url: str,
    confluence_parent_id: Optional[str],
    skip_diagrams: bool,
    skip_confluence: bool
):
    """Background task to run documentation generation"""
    try:
        # Update job status
        generation_jobs[job_id]["status"] = "running"
        generation_jobs[job_id]["progress"] = 0
        await send_progress_update(job_id, "running", 0, "Starting generation...")
        
        # Step 1: Clone repository
        await send_progress_update(job_id, "running", 10, "Cloning repository...")
        
        # Run generation
        results = await orchestrator.generate_documentation(
            repo_url=repo_url,
            confluence_parent_id=confluence_parent_id,
            skip_diagrams=skip_diagrams,
            skip_confluence=skip_confluence
        )
        
        # Update progress throughout (this is simplified - you'd add more granular updates)
        await send_progress_update(job_id, "running", 50, "Processing code...")
        await send_progress_update(job_id, "running", 75, "Generating documentation...")
        await send_progress_update(job_id, "running", 90, "Publishing to Confluence...")
        
        # Complete
        generation_jobs[job_id]["status"] = "completed"
        generation_jobs[job_id]["progress"] = 100
        generation_jobs[job_id]["results"] = results
        generation_jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
        
        await send_progress_update(job_id, "completed", 100, "Documentation generation complete!")
        
    except Exception as e:
        logger.error(f"Error in generation job {job_id}: {e}", exc_info=True)
        generation_jobs[job_id]["status"] = "failed"
        generation_jobs[job_id]["error"] = str(e)
        generation_jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
        
        await send_progress_update(job_id, "failed", 0, f"Error: {str(e)}")


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "GitHub Repo Documentation Generator",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "orchestrator_ready": orchestrator is not None
    }


@app.post("/generate", response_model=GenerationResponse)
async def generate_documentation(
    request: GenerationRequest,
    background_tasks: BackgroundTasks
):
    """
    Start documentation generation for a GitHub repository
    
    Returns a job ID for tracking progress
    """
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    # Create job
    job_id = str(uuid.uuid4())
    generation_jobs[job_id] = {
        "job_id": job_id,
        "repo_url": request.repo_url,
        "status": "pending",
        "progress": 0,
        "created_at": datetime.utcnow().isoformat(),
        "results": None,
        "error": None
    }
    
    # Start background task
    background_tasks.add_task(
        run_documentation_generation,
        job_id,
        request.repo_url,
        request.confluence_parent_id,
        request.skip_diagrams,
        request.skip_confluence
    )
    
    logger.info(f"Created documentation generation job: {job_id} for {request.repo_url}")
    
    return GenerationResponse(
        job_id=job_id,
        status="pending",
        message="Documentation generation started. Use job ID to check status."
    )


@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get status of a documentation generation job"""
    if job_id not in generation_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = generation_jobs[job_id]
    
    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        message=f"Job status: {job['status']}",
        results=job.get("results"),
        error=job.get("error")
    )


@app.get("/jobs", response_model=List[JobStatusResponse])
async def list_jobs(limit: int = 10):
    """List recent documentation generation jobs"""
    jobs = list(generation_jobs.values())
    jobs.sort(key=lambda x: x["created_at"], reverse=True)
    
    return [
        JobStatusResponse(
            job_id=job["job_id"],
            status=job["status"],
            progress=job["progress"],
            message=f"Job status: {job['status']}",
            results=job.get("results"),
            error=job.get("error")
        )
        for job in jobs[:limit]
    ]


@app.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a job from history"""
    if job_id not in generation_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    del generation_jobs[job_id]
    
    return {"message": f"Job {job_id} deleted"}


@app.post("/search")
async def search_code(request: SearchRequest):
    """
    Search code in a processed repository
    
    Returns semantic search results from the vector database
    """
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    
    try:
        results = await orchestrator.search_code(
            repo_id=request.repo_id,
            query=request.query,
            top_k=request.top_k
        )
        
        return {
            "query": request.query,
            "repo_id": request.repo_id,
            "results": [
                {
                    "file_path": r.file_path,
                    "content": r.content,
                    "language": r.language,
                    "similarity_score": r.similarity_score
                }
                for r in results
            ]
        }
        
    except Exception as e:
        logger.error(f"Error searching code: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    """
    WebSocket endpoint for real-time job progress updates
    
    Connect with job_id to receive real-time updates for that job
    """
    await websocket.accept()
    websocket_connections[job_id] = websocket
    
    logger.info(f"WebSocket connected for job {job_id}")
    
    try:
        # Send initial status
        if job_id in generation_jobs:
            job = generation_jobs[job_id]
            await websocket.send_json({
                "job_id": job_id,
                "status": job["status"],
                "progress": job["progress"],
                "message": f"Connected to job {job_id}",
                "timestamp": datetime.utcnow().isoformat()
            })
        else:
            await websocket.send_json({
                "error": "Job not found",
                "job_id": job_id
            })
            await websocket.close()
            return
        
        # Keep connection alive and handle messages
        while True:
            # Wait for messages (ping/pong to keep alive)
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                # Echo back (for keepalive)
                await websocket.send_json({"ping": "pong"})
            except asyncio.TimeoutError:
                # Send keepalive
                await websocket.send_json({
                    "type": "keepalive",
                    "timestamp": datetime.utcnow().isoformat()
                })
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
    except Exception as e:
        logger.error(f"WebSocket error for job {job_id}: {e}")
    finally:
        # Cleanup
        if job_id in websocket_connections:
            del websocket_connections[job_id]


# Run with: uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
