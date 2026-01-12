"""FastAPI application for archmap."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    RepositoryInfo,
    AnalysisResult,
    DiagramOutput,
)
from app.scanners.repo_scanner import RepositoryScanner
from app.analyzers.analysis_orchestrator import AnalysisOrchestrator
from app.formatters import FormatterFactory

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "Automatic system architecture diagram generation from code",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_repository(request: AnalyzeRequest):
    """Analyze a repository and generate architecture diagram.

    This endpoint:
    1. Clones the repository
    2. Scans the code structure
    3. Analyzes with LLM
    4. Generates diagram in requested format

    Args:
        request: Analysis request with repo URL and options

    Returns:
        Analysis result with generated diagram
    """
    scanner = RepositoryScanner()
    orchestrator = AnalysisOrchestrator()

    try:
        # Step 1: Clone repository
        repo_path = await scanner.clone_repository(
            request.repo_url, request.branch
        )

        # Step 2: Scan structure
        repo_structure = await scanner.scan_structure(repo_path)

        # Step 3: Read key files and code samples
        key_files = await scanner.read_key_files(repo_path)

        # Determine code sample size based on repo size
        total_files = len(repo_structure.get("files", []))
        if total_files > 5000:
            # Very large repos: 50 files
            max_files = 50
        elif total_files > 1000:
            # Large repos: 30 files
            max_files = 30
        elif total_files > 500:
            # Medium-large repos: 20 files
            max_files = 20
        else:
            # Standard repos: 10 files
            max_files = 10

        code_samples = await scanner.get_code_samples(repo_path, max_files=max_files)

        # Step 4: Comprehensive analysis with all analyzers
        comprehensive_analysis = await orchestrator.analyze_repository(
            repo_path, repo_structure, key_files, code_samples
        )

        # Extract LLM synthesis for response
        llm_analysis = comprehensive_analysis.get("llm_synthesis", {})

        # Step 5: Generate diagram
        formatter = FormatterFactory.get_formatter(request.output_format)
        diagram_content = formatter.format(llm_analysis)

        # Build response
        repo_info = RepositoryInfo(
            url=request.repo_url,
            branch=request.branch or "main",
            total_files=len(repo_structure.get("files", [])),
            analyzed_files=len(code_samples),
            languages=dict(repo_structure.get("languages", {})),
        )

        analysis_result = AnalysisResult(
            repository=repo_info,
            architecture_summary=llm_analysis.get(
                "architecture_summary", ""
            ),
            components=llm_analysis.get("components", []),
            relationships=llm_analysis.get("relationships", []),
        )

        diagram_output = DiagramOutput(
            format=request.output_format,
            content=diagram_content,
        )

        # Cleanup
        scanner.cleanup(repo_path)

        return AnalyzeResponse(
            success=True,
            repository=repo_info,
            analysis=analysis_result,
            diagram=diagram_output,
            message="Analysis completed successfully",
        )

    except Exception as e:
        # Cleanup on error
        try:
            scanner.cleanup(repo_path)
        except:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}",
        )


@app.get("/formats")
async def list_formats():
    """List supported output formats."""
    return {
        "formats": [
            {
                "name": "mermaid",
                "description": "Mermaid diagram format (works in GitHub, GitLab, Notion)",
                "status": "active",
            },
            {
                "name": "lucid",
                "description": "Lucid Standard Import JSON (for Lucidchart)",
                "status": "coming_soon",
            },
            {
                "name": "plantuml",
                "description": "PlantUML format (enterprise standard)",
                "status": "coming_soon",
            },
        ]
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
