"""
Debug Gym Sandbox MVP - Backend (FastAPI)
Stateless execution runner with structured data output.
"""

import os
import re
import subprocess
import tempfile
import traceback
from datetime import datetime
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


app = FastAPI(
    title="Debug Gym Sandbox",
    description="Stateless debugging execution runner",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ Data Models ============

class ActionMetadata(BaseModel):
    """Metadata about the user action that triggered execution."""
    session_id: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    event_type: str = "RUN_SUBMIT"
    trigger_file: Optional[str] = None


class ExecutionRequest(BaseModel):
    """Request body for code execution."""
    files: dict[str, str]
    run_command: str = "python main.py"
    action_metadata: Optional[ActionMetadata] = None
    success_conditions: Optional[dict[str, list[str]]] = None


class StackTraceInfo(BaseModel):
    """Parsed stack trace information."""
    error_type: str
    error_message: str
    file_name: Optional[str] = None
    line_number: Optional[int] = None
    function_name: Optional[str] = None
    full_trace: str


class ExecutionResult(BaseModel):
    """Standardized execution result."""
    stdout: str
    stderr: str
    exit_code: int
    passed: Optional[bool] = None
    stack_trace: Optional[StackTraceInfo] = None
    execution_time_ms: int
    timestamp: str


class SessionLogEntry(BaseModel):
    """Session log entry for tracking user actions."""
    timestamp: str
    event_type: str  # FILE_EDIT | RUN_SUBMIT | FILE_SWITCH
    file_name: Optional[str] = None
    diff: Optional[str] = None
    execution_result: Optional[dict[str, Any]] = None


# In-memory session logs (for MVP)
session_logs: dict[str, list[SessionLogEntry]] = {}


# ============ Helper Functions ============

def parse_stack_trace(stderr: str) -> Optional[StackTraceInfo]:
    """Parse Python stack trace from stderr."""
    if not stderr:
        return None

    # Match Python error pattern
    error_match = re.search(r'(\w+Error|\w+Exception): (.+)$', stderr, re.MULTILINE)
    if not error_match:
        return None

    error_type = error_match.group(1)
    error_message = error_match.group(2)

    # Match file location
    file_match = re.search(
        r'File "([^"]+)", line (\d+), in (\w+)',
        stderr,
        re.MULTILINE
    )

    file_name = None
    line_number = None
    function_name = None

    if file_match:
        file_name = os.path.basename(file_match.group(1))
        line_number = int(file_match.group(2))
        function_name = file_match.group(3)

    return StackTraceInfo(
        error_type=error_type,
        error_message=error_message,
        file_name=file_name,
        line_number=line_number,
        function_name=function_name,
        full_trace=stderr
    )


def evaluate_success(
    stdout: str,
    stderr: str,
    conditions: Optional[dict[str, list[str]]]
) -> Optional[bool]:
    """Evaluate success based on conditions."""
    if conditions is None:
        return None

    combined = stdout + stderr
    must_contain = conditions.get("must_contain", [])
    must_not_contain = conditions.get("must_not_contain", [])

    for phrase in must_contain:
        if phrase not in combined:
            return False

    for phrase in must_not_contain:
        if phrase in combined:
            return False

    return True


# ============ API Endpoints ============

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "Debug Gym Sandbox"}


@app.post("/execute", response_model=ExecutionResult)
async def execute_code(request: ExecutionRequest):
    """
    Execute code in an isolated environment.

    Pipeline:
    1. Receive files JSON + action_metadata
    2. Deploy files to tempfile.TemporaryDirectory
    3. Execute via subprocess.run with timeout=5s
    4. Return structured JSON with stdout, stderr, exit_code, stack_trace
    """
    start_time = datetime.utcnow()

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Deploy files
            for filename, content in request.files.items():
                file_path = os.path.join(temp_dir, filename)
                dir_path = os.path.dirname(file_path)
                if dir_path:
                    os.makedirs(dir_path, exist_ok=True)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)

            # Execute with timeout and resource limits
            try:
                result = subprocess.run(
                    request.run_command,
                    shell=True,
                    cwd=temp_dir,
                    capture_output=True,
                    text=True,
                    timeout=5  # 5 second timeout
                )
                stdout = result.stdout
                stderr = result.stderr
                exit_code = result.returncode
            except subprocess.TimeoutExpired:
                stdout = ""
                stderr = "Execution timed out (5s limit)"
                exit_code = -1

        # Calculate execution time
        end_time = datetime.utcnow()
        execution_time_ms = int((end_time - start_time).total_seconds() * 1000)

        # Parse stack trace if error
        stack_trace = parse_stack_trace(stderr) if exit_code != 0 else None

        # Evaluate success conditions
        passed = evaluate_success(stdout, stderr, request.success_conditions)

        # Log session event
        if request.action_metadata:
            session_id = request.action_metadata.session_id
            if session_id not in session_logs:
                session_logs[session_id] = []

            log_entry = SessionLogEntry(
                timestamp=datetime.utcnow().isoformat(),
                event_type=request.action_metadata.event_type,
                file_name=request.action_metadata.trigger_file,
                execution_result={
                    "pass": passed,
                    "error_type": stack_trace.error_type if stack_trace else None
                }
            )
            session_logs[session_id].append(log_entry)

        return ExecutionResult(
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            passed=passed,
            stack_trace=stack_trace,
            execution_time_ms=execution_time_ms,
            timestamp=datetime.utcnow().isoformat()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/log")
async def log_event(entry: SessionLogEntry, session_id: str):
    """Log a session event (file edit, file switch, etc.)."""
    if session_id not in session_logs:
        session_logs[session_id] = []

    session_logs[session_id].append(entry)
    return {"status": "logged", "session_id": session_id}


@app.get("/logs/{session_id}")
async def get_session_logs(session_id: str):
    """Retrieve all logs for a session."""
    if session_id not in session_logs:
        return {"session_id": session_id, "logs": []}

    return {
        "session_id": session_id,
        "logs": [log.model_dump() for log in session_logs[session_id]]
    }


@app.delete("/logs/{session_id}")
async def clear_session_logs(session_id: str):
    """Clear logs for a session."""
    if session_id in session_logs:
        del session_logs[session_id]
    return {"status": "cleared", "session_id": session_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
