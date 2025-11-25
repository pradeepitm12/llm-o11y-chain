"""FastAPI application entry point."""
# IMPORTANT: Import Datadog setup FIRST, before other imports
# This ensures ddtrace patches are applied early
import lib.datadog_setup  # Initialize Datadog APM with LLM Observability

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import chat
import lib.otel_setup  # Initialize OpenTelemetry (for SigNoz)
import lib.langfuse_client  # Initialize Langfuse
import lib.braintrust_client  # Initialize Braintrust


# Create FastAPI app
app = FastAPI(
    title="LLM Observability with LangChain",
    description="Chat API with SigNoz, Datadog, Langfuse, and Braintrust observability",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "LLM Observability with LangChain",
        "version": "0.1.0",
        "endpoints": {
            "chat": "/api/chat",
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)





