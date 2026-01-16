"""
Debug Gym Sandbox - Backend (Phase 2)
Service Pattern Architecture with Causal Graph Support
"""

import os
import re
import sys
import json
import sqlite3
import tempfile
import subprocess
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, asdict, field
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# =============================================================================
# Domain Models
# =============================================================================

class Outcome(Enum):
    SUCCESS = "SUCCESS"
    PARTIAL = "PARTIAL"
    FAILURE = "FAILURE"


class FailureCategory(Enum):
    INTERFACE_MISMATCH = "INTERFACE_MISMATCH"
    LANGUAGE_UNFAMILIARITY = "LANGUAGE_UNFAMILIARITY"
    LOGIC_ERROR = "LOGIC_ERROR"
    RUNTIME_ERROR = "RUNTIME_ERROR"
    IMPORT_ERROR = "IMPORT_ERROR"
    ASSERTION_FAILURE = "ASSERTION_FAILURE"
    TIMEOUT = "TIMEOUT"
    UNKNOWN = "UNKNOWN"


@dataclass
class DiffSummary:
    """Structured diff analysis result"""
    modified_files: List[str]
    added_lines: int
    removed_lines: int
    has_logic_change: bool
    changes_by_file: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Clean execution output"""
    stdout: str
    stderr: str
    exit_code: int
    execution_time_ms: int


@dataclass
class ClassificationResult:
    category: FailureCategory
    confidence: float
    reasoning: str


@dataclass
class TriggerInfo:
    """User's explicit intent trigger"""
    type: str  # STACK_TRACE_LINE | MANUAL_SELECTION
    file: Optional[str]
    line: Optional[int]
    message: Optional[str]


@dataclass
class Attempt:
    id: Optional[int]
    scenario_id: str
    previous_attempt_id: Optional[int]
    files_snapshot: Dict[str, str]
    stdout: str
    stderr: str
    exit_code: int
    execution_time_ms: int
    outcome: Outcome
    failure_category: Optional[FailureCategory]
    heuristic_confidence: float
    heuristic_reasoning: str
    triggered_by_event: Optional[Dict]
    diff_metadata: Optional[Dict]
    intent_confidence: float
    created_at: str


# =============================================================================
# Request/Response Models (Pydantic)
# =============================================================================

class TriggerPayload(BaseModel):
    type: str
    file: Optional[str] = None
    line: Optional[int] = None
    message: Optional[str] = None


class SuccessConditions(BaseModel):
    stdout_contains: List[str] = []
    stdout_not_contains: List[str] = []
    exit_code: int = 0


class ExecuteRequest(BaseModel):
    scenario_id: str
    files: Dict[str, str]
    trigger: Optional[TriggerPayload] = None
    previous_attempt_id: Optional[int] = None
    success_conditions: Optional[SuccessConditions] = None


class ExecuteResponse(BaseModel):
    attempt_id: int
    stdout: str
    stderr: str
    exit_code: int
    outcome: str
    failure_category: Optional[str]
    diagnosis: str
    intent_confidence: float
    diff_summary: Optional[Dict] = None


# =============================================================================
# Scenario Configuration (In-memory for demo)
# =============================================================================

SCENARIOS = {
    "hello_world": {
        "id": "hello_world",
        "title": "Hello World",
        "success_conditions": {
            "stdout_contains": ["Hello, World!"],
            "exit_code": 0
        }
    },
    "login_debug": {
        "id": "login_debug",
        "title": "Login Debug Challenge",
        "success_conditions": {
            "stdout_contains": ["LOGIN SUCCESS"],
            "stdout_not_contains": ["LOGIN FAILED", "ERROR"],
            "exit_code": 0
        }
    }
}


# =============================================================================
# Service Layer
# =============================================================================

class ExecutionService:
    """Handles isolated code execution"""

    TIMEOUT_SECONDS = 5

    def execute(self, files: Dict[str, str], entry_file: str = "main.py") -> ExecutionResult:
        """Execute code in isolated temporary environment"""
        start_time = datetime.now()

        with tempfile.TemporaryDirectory() as tmpdir:
            # Write files to temp directory
            for filename, content in files.items():
                filepath = os.path.join(tmpdir, filename)
                parent_dir = os.path.dirname(filepath)
                if parent_dir and not os.path.exists(parent_dir):
                    os.makedirs(parent_dir, exist_ok=True)
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(content)

            entry_path = os.path.join(tmpdir, entry_file)

            if not os.path.exists(entry_path):
                return ExecutionResult(
                    stdout="",
                    stderr=f"Entry file '{entry_file}' not found",
                    exit_code=1,
                    execution_time_ms=0
                )

            try:
                # Use sys.executable for cross-platform compatibility
                python_cmd = sys.executable
                cmd = [python_cmd, entry_path]

                # Network isolation (unshare -n) only on Linux
                if os.name == "posix":
                    try:
                        # Try with unshare for network isolation
                        cmd_with_unshare = ["unshare", "-n", "--"] + cmd
                        result = subprocess.run(
                            cmd_with_unshare,
                            capture_output=True,
                            text=True,
                            timeout=self.TIMEOUT_SECONDS,
                            cwd=tmpdir
                        )
                    except (PermissionError, FileNotFoundError):
                        # Fallback without unshare
                        result = subprocess.run(
                            cmd,
                            capture_output=True,
                            text=True,
                            timeout=self.TIMEOUT_SECONDS,
                            cwd=tmpdir
                        )
                else:
                    # Windows: run directly without isolation
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=self.TIMEOUT_SECONDS,
                        cwd=tmpdir
                    )

                execution_time = int((datetime.now() - start_time).total_seconds() * 1000)

                return ExecutionResult(
                    stdout=result.stdout,
                    stderr=result.stderr,
                    exit_code=result.returncode,
                    execution_time_ms=execution_time
                )

            except subprocess.TimeoutExpired:
                execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
                return ExecutionResult(
                    stdout="",
                    stderr="Execution timed out",
                    exit_code=-1,
                    execution_time_ms=execution_time
                )
            except Exception as e:
                execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
                return ExecutionResult(
                    stdout="",
                    stderr=f"Execution error: {str(e)}",
                    exit_code=-1,
                    execution_time_ms=execution_time
                )


class DiffService:
    """Generates structured diff summaries between attempts"""

    LOGIC_KEYWORDS = {"if", "else", "elif", "for", "while", "return", "break", "continue", "try", "except", "raise"}

    def generate_diff_summary(
        self,
        current_files: Dict[str, str],
        previous_files: Optional[Dict[str, str]]
    ) -> DiffSummary:
        """Compare current files with previous attempt's snapshot"""

        if not previous_files:
            total_lines = sum(len(c.splitlines()) for c in current_files.values())
            return DiffSummary(
                modified_files=list(current_files.keys()),
                added_lines=total_lines,
                removed_lines=0,
                has_logic_change=True,
                changes_by_file={}
            )

        modified_files = []
        total_added = 0
        total_removed = 0
        has_logic_change = False
        changes_by_file = {}

        all_files = set(current_files.keys()) | set(previous_files.keys())

        for filename in all_files:
            current_content = current_files.get(filename, "")
            previous_content = previous_files.get(filename, "")

            if current_content != previous_content:
                modified_files.append(filename)

                current_lines = current_content.splitlines()
                previous_lines = previous_content.splitlines()

                current_set = set(current_lines)
                previous_set = set(previous_lines)

                added = current_set - previous_set
                removed = previous_set - current_set

                added_count = len(added)
                removed_count = len(removed)

                total_added += added_count
                total_removed += removed_count

                # Check for logic changes
                file_has_logic = self._contains_logic_change(added, removed)
                if file_has_logic:
                    has_logic_change = True

                # Extract changed line numbers
                changed_lines = self._get_changed_line_numbers(
                    current_lines, previous_lines
                )

                changes_by_file[filename] = {
                    "added_lines": added_count,
                    "removed_lines": removed_count,
                    "has_logic_change": file_has_logic,
                    "affected_keywords": self._extract_affected_keywords(added | removed),
                    "changed_line_numbers": changed_lines
                }

        return DiffSummary(
            modified_files=modified_files,
            added_lines=total_added,
            removed_lines=total_removed,
            has_logic_change=has_logic_change,
            changes_by_file=changes_by_file
        )

    def _contains_logic_change(self, added: set, removed: set) -> bool:
        """Check if changes affect control flow"""
        all_changes = added | removed
        for line in all_changes:
            tokens = set(line.split())
            if tokens & self.LOGIC_KEYWORDS:
                return True
        return False

    def _extract_affected_keywords(self, lines: set) -> List[str]:
        """Extract which logic keywords were affected"""
        affected = set()
        for line in lines:
            tokens = set(line.split())
            affected |= (tokens & self.LOGIC_KEYWORDS)
        return list(affected)

    def _get_changed_line_numbers(
        self,
        current_lines: List[str],
        previous_lines: List[str]
    ) -> List[int]:
        """Get line numbers that changed (1-indexed)"""
        changed = []
        max_len = max(len(current_lines), len(previous_lines))

        for i in range(max_len):
            curr = current_lines[i] if i < len(current_lines) else None
            prev = previous_lines[i] if i < len(previous_lines) else None
            if curr != prev:
                changed.append(i + 1)

        return changed[:20]  # Limit to first 20 changes


class ClassificationService:
    """Heuristic-based failure classification using DiffSummary"""

    ERROR_PATTERNS = {
        FailureCategory.INTERFACE_MISMATCH: [
            r"TypeError:.*argument",
            r"TypeError:.*missing \d+ required",
            r"TypeError:.*got an unexpected keyword argument",
            r"TypeError:.*takes \d+ positional arguments? but \d+ (?:was|were) given",
        ],
        FailureCategory.LANGUAGE_UNFAMILIARITY: [
            r"SyntaxError:",
            r"IndentationError:",
            r"TabError:",
        ],
        FailureCategory.IMPORT_ERROR: [
            r"ModuleNotFoundError:",
            r"ImportError:",
        ],
        FailureCategory.RUNTIME_ERROR: [
            r"ZeroDivisionError:",
            r"IndexError:",
            r"KeyError:",
            r"AttributeError:",
            r"ValueError:",
            r"NameError:",
        ],
        FailureCategory.ASSERTION_FAILURE: [
            r"AssertionError:",
        ],
    }

    def __init__(self):
        self._compiled_patterns = {
            category: [re.compile(p) for p in patterns]
            for category, patterns in self.ERROR_PATTERNS.items()
        }

    def classify(
        self,
        stderr: str,
        diff_summary: DiffSummary,
        execution_time_ms: int,
        exit_code: int
    ) -> ClassificationResult:
        """Classify failure using structured DiffSummary and stderr analysis"""

        # 1. Timeout detection
        if execution_time_ms > 5000 or exit_code == -1:
            return ClassificationResult(
                category=FailureCategory.TIMEOUT,
                confidence=0.95,
                reasoning="Execution exceeded timeout threshold"
            )

        # 2. Pattern-based stderr classification
        stderr_result = self._match_stderr_patterns(stderr)

        if stderr_result:
            confidence = stderr_result.confidence
            reasoning_parts = [stderr_result.reasoning]

            # INTERFACE_MISMATCH + function signature changes
            if stderr_result.category == FailureCategory.INTERFACE_MISMATCH:
                if diff_summary.modified_files:
                    for fname, changes in diff_summary.changes_by_file.items():
                        if changes.get("has_logic_change"):
                            confidence = min(0.95, confidence + 0.1)
                            reasoning_parts.append(f"call-site modification in {fname}")
                            break

            # LANGUAGE_UNFAMILIARITY + minimal changes = likely typo
            elif stderr_result.category == FailureCategory.LANGUAGE_UNFAMILIARITY:
                total_changes = diff_summary.added_lines + diff_summary.removed_lines
                if total_changes <= 5:
                    confidence = min(0.95, confidence + 0.1)
                    reasoning_parts.append("minimal change pattern (likely typo fix)")

            # RUNTIME_ERROR + specific line in diff
            elif stderr_result.category == FailureCategory.RUNTIME_ERROR:
                error_line = self._extract_error_line(stderr)
                if error_line:
                    for fname, changes in diff_summary.changes_by_file.items():
                        if error_line in changes.get("changed_line_numbers", []):
                            confidence = min(0.95, confidence + 0.15)
                            reasoning_parts.append(f"error line {error_line} was recently modified in {fname}")
                            break

            return ClassificationResult(
                category=stderr_result.category,
                confidence=confidence,
                reasoning=" | ".join(reasoning_parts)
            )

        # 3. LOGIC_ERROR: No stderr error but exit_code != 0 or output mismatch
        if not stderr.strip() and diff_summary.has_logic_change:
            affected_files = [
                f for f, c in diff_summary.changes_by_file.items()
                if c.get("has_logic_change")
            ]
            return ClassificationResult(
                category=FailureCategory.LOGIC_ERROR,
                confidence=0.75,
                reasoning=f"No runtime error but logic changes in: {', '.join(affected_files)}"
            )

        # 4. Clean exit but failed success conditions
        if exit_code == 0 and not stderr.strip():
            return ClassificationResult(
                category=FailureCategory.LOGIC_ERROR,
                confidence=0.7,
                reasoning="Code ran without errors but did not meet success conditions"
            )

        # 5. Fallback - LLM would be invoked here asynchronously
        # TODO: Async LLM fallback when heuristics fail
        return ClassificationResult(
            category=FailureCategory.UNKNOWN,
            confidence=0.3,
            reasoning="No matching heuristic pattern - LLM fallback recommended"
        )

    def _match_stderr_patterns(self, stderr: str) -> Optional[ClassificationResult]:
        """Match stderr against known error patterns"""
        for category, patterns in self._compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(stderr):
                    return ClassificationResult(
                        category=category,
                        confidence=0.8,
                        reasoning=f"Matched pattern: {pattern.pattern}"
                    )
        return None

    def _extract_error_line(self, stderr: str) -> Optional[int]:
        """Extract line number from Python traceback"""
        match = re.search(r'line (\d+)', stderr)
        if match:
            return int(match.group(1))
        return None


class OutcomeService:
    """Determines SUCCESS/PARTIAL/FAILURE based on scenario conditions"""

    def evaluate(
        self,
        scenario_id: str,
        execution_result: ExecutionResult,
        custom_conditions: Optional[SuccessConditions] = None
    ) -> Outcome:
        """Evaluate execution result against success conditions"""

        # Use custom conditions if provided, otherwise lookup scenario
        if custom_conditions:
            conditions = {
                "stdout_contains": custom_conditions.stdout_contains,
                "stdout_not_contains": custom_conditions.stdout_not_contains,
                "exit_code": custom_conditions.exit_code
            }
        else:
            scenario = SCENARIOS.get(scenario_id)
            if not scenario:
                return Outcome.SUCCESS if execution_result.exit_code == 0 else Outcome.FAILURE
            conditions = scenario.get("success_conditions", {})

        # Check exit code
        expected_exit = conditions.get("exit_code", 0)
        exit_code_ok = execution_result.exit_code == expected_exit

        # Check stdout contains
        stdout_contains = conditions.get("stdout_contains", [])
        stdout_contains_ok = all(s in execution_result.stdout for s in stdout_contains)

        # Check stdout not contains
        stdout_not_contains = conditions.get("stdout_not_contains", [])
        stdout_not_contains_ok = all(s not in execution_result.stdout for s in stdout_not_contains)

        stdout_ok = stdout_contains_ok and stdout_not_contains_ok

        # Determine outcome
        if exit_code_ok and stdout_ok:
            return Outcome.SUCCESS
        elif exit_code_ok or stdout_contains_ok:
            return Outcome.PARTIAL
        else:
            return Outcome.FAILURE


class IntentAnalyzer:
    """Calculates confidence that user's fix matches the actual error"""

    def calculate_intent_confidence(
        self,
        trigger: Optional[TriggerInfo],
        diff_summary: DiffSummary,
        stderr: str
    ) -> float:
        """
        Calculate how well the user's intended fix location
        matches where the actual error occurred
        """
        if not trigger:
            return 0.0

        # No line info - low confidence
        if not trigger.line:
            if trigger.file and trigger.file in diff_summary.modified_files:
                return 0.4  # At least modified the right file
            return 0.1

        # Extract error line from stderr if possible
        error_line = self._extract_error_line(stderr)
        error_file = self._extract_error_file(stderr)

        # Check file match
        file_matches = trigger.file == error_file if error_file else False

        # Check if trigger file was modified
        if trigger.file and trigger.file in diff_summary.modified_files:
            file_changes = diff_summary.changes_by_file.get(trigger.file, {})
            changed_lines = file_changes.get("changed_line_numbers", [])

            # High confidence: clicked on error, modified that exact line
            if error_line and trigger.line == error_line:
                if error_line in changed_lines or any(abs(cl - error_line) <= 2 for cl in changed_lines):
                    return 0.95

            # Good confidence: clicked near error, modified nearby
            if error_line and abs(trigger.line - error_line) <= 5:
                return 0.8

            # Moderate: file matches and was modified
            if file_matches:
                return 0.6

            # Modified triggered file but line mismatch
            return 0.5

        # Trigger file not modified
        if file_matches:
            return 0.3

        return 0.1

    def _extract_error_line(self, stderr: str) -> Optional[int]:
        """Extract line number from Python traceback"""
        matches = re.findall(r'line (\d+)', stderr)
        if matches:
            return int(matches[-1])  # Last line number is usually the actual error
        return None

    def _extract_error_file(self, stderr: str) -> Optional[str]:
        """Extract filename from Python traceback"""
        matches = re.findall(r'File "([^"]+)"', stderr)
        if matches:
            return os.path.basename(matches[-1])
        return None


class AttemptRepository:
    """SQLite-based persistence for Attempt Graph"""

    def __init__(self, db_path: str = "debug_gym.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize database schema"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scenario_id TEXT NOT NULL,
                    previous_attempt_id INTEGER REFERENCES attempts(id),
                    files_snapshot TEXT NOT NULL,
                    stdout TEXT,
                    stderr TEXT,
                    exit_code INTEGER,
                    execution_time_ms INTEGER,
                    outcome TEXT NOT NULL,
                    failure_category TEXT,
                    heuristic_confidence REAL,
                    heuristic_reasoning TEXT,
                    triggered_by_event TEXT,
                    diff_metadata TEXT,
                    intent_confidence REAL,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_scenario ON attempts(scenario_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_causal ON attempts(previous_attempt_id)")
            conn.commit()

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def save(self, attempt: Attempt) -> int:
        """Save attempt and return generated ID"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO attempts (
                    scenario_id, previous_attempt_id, files_snapshot,
                    stdout, stderr, exit_code, execution_time_ms,
                    outcome, failure_category, heuristic_confidence,
                    heuristic_reasoning, triggered_by_event, diff_metadata,
                    intent_confidence, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt.scenario_id,
                attempt.previous_attempt_id,
                json.dumps(attempt.files_snapshot),
                attempt.stdout,
                attempt.stderr,
                attempt.exit_code,
                attempt.execution_time_ms,
                attempt.outcome.value,
                attempt.failure_category.value if attempt.failure_category else None,
                attempt.heuristic_confidence,
                attempt.heuristic_reasoning,
                json.dumps(attempt.triggered_by_event) if attempt.triggered_by_event else None,
                json.dumps(attempt.diff_metadata) if attempt.diff_metadata else None,
                attempt.intent_confidence,
                attempt.created_at
            ))
            conn.commit()
            return cursor.lastrowid

    def get_by_id(self, attempt_id: int) -> Optional[Dict]:
        """Retrieve attempt by ID"""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM attempts WHERE id = ?", (attempt_id,)
            ).fetchone()
            if row:
                return dict(row)
        return None

    def get_files_snapshot(self, attempt_id: int) -> Optional[Dict[str, str]]:
        """Get files snapshot from previous attempt"""
        attempt = self.get_by_id(attempt_id)
        if attempt:
            return json.loads(attempt["files_snapshot"])
        return None

    def get_attempt_chain(self, attempt_id: int) -> List[Dict]:
        """Get full chain of attempts (for debugging journey reconstruction)"""
        chain = []
        current_id = attempt_id

        while current_id:
            attempt = self.get_by_id(current_id)
            if not attempt:
                break
            chain.append(attempt)
            current_id = attempt.get("previous_attempt_id")

        return list(reversed(chain))


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(title="Debug Gym Sandbox", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service instances
execution_service = ExecutionService()
diff_service = DiffService()
classification_service = ClassificationService()
outcome_service = OutcomeService()
intent_analyzer = IntentAnalyzer()
attempt_repository = AttemptRepository()


@app.post("/execute", response_model=ExecuteResponse)
async def execute_code(request: ExecuteRequest):
    """
    Execute code and record attempt with causal analysis.

    Pipeline:
    1. Retrieve previous attempt's files (if exists)
    2. Execute code in isolated environment
    3. Generate structured diff summary
    4. Evaluate outcome against success conditions
    5. Classify failure using heuristics + diff context
    6. Calculate intent confidence
    7. Persist attempt with full metadata
    """

    # 1. Get previous attempt's files for diff
    previous_files = None
    if request.previous_attempt_id:
        previous_files = attempt_repository.get_files_snapshot(request.previous_attempt_id)

    # 2. Execute code
    exec_result = execution_service.execute(request.files)

    # 3. Generate structured diff
    diff_summary = diff_service.generate_diff_summary(request.files, previous_files)

    # 4. Determine outcome
    outcome = outcome_service.evaluate(
        request.scenario_id,
        exec_result,
        request.success_conditions
    )

    # 5. Classify failure (if not success)
    classification = None
    if outcome != Outcome.SUCCESS:
        classification = classification_service.classify(
            exec_result.stderr,
            diff_summary,
            exec_result.execution_time_ms,
            exec_result.exit_code
        )

    # 6. Parse trigger info
    trigger_info = None
    if request.trigger:
        trigger_info = TriggerInfo(
            type=request.trigger.type,
            file=request.trigger.file,
            line=request.trigger.line,
            message=request.trigger.message
        )

    # 7. Calculate intent confidence
    intent_confidence = intent_analyzer.calculate_intent_confidence(
        trigger_info,
        diff_summary,
        exec_result.stderr
    )

    # 8. Build and save attempt
    attempt = Attempt(
        id=None,
        scenario_id=request.scenario_id,
        previous_attempt_id=request.previous_attempt_id,
        files_snapshot=request.files,
        stdout=exec_result.stdout,
        stderr=exec_result.stderr,
        exit_code=exec_result.exit_code,
        execution_time_ms=exec_result.execution_time_ms,
        outcome=outcome,
        failure_category=classification.category if classification else None,
        heuristic_confidence=classification.confidence if classification else 1.0,
        heuristic_reasoning=classification.reasoning if classification else "Success",
        triggered_by_event=asdict(trigger_info) if trigger_info else None,
        diff_metadata=asdict(diff_summary),
        intent_confidence=intent_confidence,
        created_at=datetime.now().isoformat()
    )

    attempt_id = attempt_repository.save(attempt)

    # 9. Return response
    return ExecuteResponse(
        attempt_id=attempt_id,
        stdout=exec_result.stdout,
        stderr=exec_result.stderr,
        exit_code=exec_result.exit_code,
        outcome=outcome.value,
        failure_category=classification.category.value if classification else None,
        diagnosis=classification.reasoning if classification else "Code executed successfully",
        intent_confidence=intent_confidence,
        diff_summary=asdict(diff_summary)
    )


@app.get("/attempts/{attempt_id}")
async def get_attempt(attempt_id: int):
    """Retrieve attempt details"""
    attempt = attempt_repository.get_by_id(attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return attempt


@app.get("/attempts/{attempt_id}/chain")
async def get_attempt_chain(attempt_id: int):
    """Retrieve full debugging journey chain for an attempt"""
    chain = attempt_repository.get_attempt_chain(attempt_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return {"attempt_id": attempt_id, "chain_length": len(chain), "chain": chain}


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "service": "Debug Gym Sandbox", "version": "2.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "2.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
