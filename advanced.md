# Project: Debug Gym Sandbox MVP (Focus: Data & Interaction)

## 1. Project Vision
Build a debugging training platform that captures the user's "problem-solving journey." The focus is not on high-end infrastructure (like Docker), but on **State Management** and **Event Logging**.

## 2. Core Evaluation Principles
1. **Topic Suitability**: Multi-file Python debugging scenarios.
2. **Data Collection**: Capture not just the result, but "how" the user got there (Diffs, File Swaps).
3. **Topic Necessity**: Provide an environment better than a local IDE for tracing system-level errors.
4. **Expected Difficulties**: Implement a "Stateless Execution" model instead of complex Docker orchestration.

## 3. Key Requirements & Architecture

### A. Frontend: "The Sensor" (React)
- **State Management**: Maintain a `files` object as a single source of truth.
- **Event-Driven Logging**: Generate a log entry whenever:
    - A user switches files in the File Explorer.
    - A user saves a change (capture the `diff`).
    - A user clicks the 'Run' button.
- **UI Components**:
    - Monaco Editor (with error line highlighting if possible).
    - Terminal for real-time `stdout/stderr` display.

### B. Backend: "The Stateless Runner" (FastAPI/Python)
- **Execution Pipeline**:
    1. Receive `files` JSON + `action_metadata`.
    2. Deploy files to a `tempfile.TemporaryDirectory`.
    3. Execute via `subprocess.run` with `timeout=5s` and resource limits.
- **Standardized Data Output**:
    - Return a structured JSON containing: `stdout`, `stderr`, `exit_code`, and a parsed `stack_trace` (if an error occurs).

### C. Data Schema (Standardization)
- **Session Log**: 
  ```json
  {
    "timestamp": "ISO-8601",
    "event_type": "FILE_EDIT | RUN_SUBMIT",
    "file_name": "auth.py",
    "diff": "+ line 10, - line 10",
    "execution_result": { "pass": false, "error_type": "NameError" }
  }