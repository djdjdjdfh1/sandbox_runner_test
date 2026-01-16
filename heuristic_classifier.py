"""
Debug Gym Sandbox - Enhanced Heuristic Classifier (Phase 2)
Accepts structured DiffSummary for more precise failure classification.
"""

import re
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


# =============================================================================
# Domain Models
# =============================================================================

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
    """Structured diff analysis result from DiffService"""
    modified_files: List[str]
    added_lines: int
    removed_lines: int
    has_logic_change: bool
    changes_by_file: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    @property
    def total_changes(self) -> int:
        return self.added_lines + self.removed_lines

    @property
    def is_minimal_change(self) -> bool:
        return self.total_changes <= 5

    def get_changed_lines_for_file(self, filename: str) -> List[int]:
        """Get list of changed line numbers for a specific file"""
        file_changes = self.changes_by_file.get(filename, {})
        return file_changes.get("changed_line_numbers", [])

    def file_has_logic_change(self, filename: str) -> bool:
        """Check if a specific file has logic changes"""
        file_changes = self.changes_by_file.get(filename, {})
        return file_changes.get("has_logic_change", False)

    def get_affected_keywords(self, filename: str) -> List[str]:
        """Get logic keywords affected in a specific file"""
        file_changes = self.changes_by_file.get(filename, {})
        return file_changes.get("affected_keywords", [])


@dataclass
class ClassificationResult:
    category: FailureCategory
    confidence: float
    reasoning: str
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionMetadata:
    exit_code: int
    execution_time_ms: int
    attempt_number: int
    time_since_last_attempt_ms: Optional[int] = None


# =============================================================================
# Enhanced Heuristic Classifier
# =============================================================================

class HeuristicClassifier:
    """
    Enhanced classifier using structured DiffSummary for precise diagnosis.
    No LLM usage - deterministic heuristics only.
    """

    ERROR_PATTERNS = {
        FailureCategory.INTERFACE_MISMATCH: [
            (r"TypeError:.*argument", "argument count/type mismatch"),
            (r"TypeError:.*missing \d+ required", "missing required arguments"),
            (r"TypeError:.*got an unexpected keyword argument", "unexpected keyword argument"),
            (r"TypeError:.*takes \d+ positional arguments? but \d+ (?:was|were) given", "positional argument mismatch"),
        ],
        FailureCategory.LANGUAGE_UNFAMILIARITY: [
            (r"SyntaxError:", "syntax error"),
            (r"IndentationError:", "indentation error"),
            (r"TabError:", "tab/space mixing error"),
        ],
        FailureCategory.IMPORT_ERROR: [
            (r"ModuleNotFoundError:", "module not found"),
            (r"ImportError:", "import failed"),
        ],
        FailureCategory.RUNTIME_ERROR: [
            (r"ZeroDivisionError:", "division by zero"),
            (r"IndexError:", "index out of range"),
            (r"KeyError:", "key not found"),
            (r"AttributeError:", "attribute not found"),
            (r"ValueError:", "invalid value"),
            (r"NameError:", "undefined name"),
            (r"FileNotFoundError:", "file not found"),
            (r"PermissionError:", "permission denied"),
        ],
        FailureCategory.ASSERTION_FAILURE: [
            (r"AssertionError:", "assertion failed"),
        ],
    }

    # Patterns that suggest specific debugging behaviors
    BEHAVIOR_PATTERNS = {
        "rapid_retry": {"max_interval_ms": 3000, "boost": 0.1},
        "same_file_edit": {"boost": 0.15},
        "error_line_modified": {"boost": 0.2},
    }

    def __init__(self):
        self._compiled_patterns: Dict[FailureCategory, List[tuple]] = {
            category: [(re.compile(pattern), desc) for pattern, desc in patterns]
            for category, patterns in self.ERROR_PATTERNS.items()
        }

    def classify(
        self,
        stderr: str,
        diff_summary: DiffSummary,
        metadata: ExecutionMetadata
    ) -> ClassificationResult:
        """
        Main classification entry point using structured DiffSummary.

        Classification Pipeline:
        1. Timeout detection
        2. Pattern-based stderr analysis
        3. Diff-enhanced confidence adjustment
        4. Behavioral pattern analysis
        5. Logic error detection (no stderr but logic changes)
        6. LLM fallback marker (not implemented here)
        """

        context: Dict[str, Any] = {
            "modified_files": diff_summary.modified_files,
            "total_changes": diff_summary.total_changes,
            "has_logic_change": diff_summary.has_logic_change,
        }

        # 1. Timeout detection
        if metadata.execution_time_ms > 5000 or metadata.exit_code == -1:
            return ClassificationResult(
                category=FailureCategory.TIMEOUT,
                confidence=0.95,
                reasoning="Execution exceeded timeout threshold",
                context=context
            )

        # 2. Pattern-based stderr classification
        stderr_result = self._match_stderr_patterns(stderr)

        if stderr_result:
            confidence = stderr_result.confidence
            reasoning_parts = [stderr_result.reasoning]

            # 3. Diff-enhanced confidence adjustment
            enhanced = self._enhance_with_diff(
                stderr_result.category,
                stderr,
                diff_summary,
                metadata
            )
            confidence = min(0.98, confidence + enhanced["boost"])
            reasoning_parts.extend(enhanced["reasons"])

            # Update context with analysis details
            context.update({
                "matched_category": stderr_result.category.value,
                "error_line": self._extract_error_line(stderr),
                "error_file": self._extract_error_file(stderr),
                "enhancement_applied": enhanced["reasons"],
            })

            return ClassificationResult(
                category=stderr_result.category,
                confidence=confidence,
                reasoning=" | ".join(reasoning_parts),
                context=context
            )

        # 4. Behavioral pattern: rapid retry with SyntaxError pattern
        if metadata.time_since_last_attempt_ms:
            if metadata.time_since_last_attempt_ms < self.BEHAVIOR_PATTERNS["rapid_retry"]["max_interval_ms"]:
                if diff_summary.is_minimal_change:
                    context["rapid_retry_detected"] = True

        # 5. Logic error detection (clean exit but logic changes present)
        if metadata.exit_code == 0 and not stderr.strip():
            if diff_summary.has_logic_change:
                logic_files = [
                    f for f in diff_summary.modified_files
                    if diff_summary.file_has_logic_change(f)
                ]
                return ClassificationResult(
                    category=FailureCategory.LOGIC_ERROR,
                    confidence=0.75,
                    reasoning=f"No runtime error but logic changes detected in: {', '.join(logic_files)}",
                    context={**context, "logic_change_files": logic_files}
                )
            else:
                return ClassificationResult(
                    category=FailureCategory.LOGIC_ERROR,
                    confidence=0.65,
                    reasoning="Code ran without errors but did not meet success conditions",
                    context=context
                )

        # 6. Unknown with LLM fallback marker
        # TODO: Implement async LLM fallback here when heuristics fail
        # The LLM should only be invoked when:
        # - No pattern matches
        # - User explicitly requests hint
        # - Confidence is below threshold (0.5)
        return ClassificationResult(
            category=FailureCategory.UNKNOWN,
            confidence=0.3,
            reasoning="No matching heuristic pattern - LLM fallback recommended",
            context={**context, "llm_fallback_recommended": True}
        )

    def _match_stderr_patterns(self, stderr: str) -> Optional[ClassificationResult]:
        """Match stderr against known error patterns"""
        for category, patterns in self._compiled_patterns.items():
            for pattern, description in patterns:
                if pattern.search(stderr):
                    return ClassificationResult(
                        category=category,
                        confidence=0.8,
                        reasoning=f"Matched: {description}"
                    )
        return None

    def _enhance_with_diff(
        self,
        category: FailureCategory,
        stderr: str,
        diff_summary: DiffSummary,
        metadata: ExecutionMetadata
    ) -> Dict[str, Any]:
        """
        Enhance classification confidence using DiffSummary analysis.
        Returns boost amount and reasons.
        """
        boost = 0.0
        reasons = []

        error_line = self._extract_error_line(stderr)
        error_file = self._extract_error_file(stderr)

        # Category-specific enhancements
        if category == FailureCategory.INTERFACE_MISMATCH:
            # Check if function call sites were modified
            for filename, changes in diff_summary.changes_by_file.items():
                if changes.get("has_logic_change"):
                    affected_kw = changes.get("affected_keywords", [])
                    if "return" in affected_kw or any(kw in affected_kw for kw in ["if", "for", "while"]):
                        boost += 0.1
                        reasons.append(f"call-site modification detected in {filename}")
                        break

        elif category == FailureCategory.LANGUAGE_UNFAMILIARITY:
            # Minimal changes + rapid retry = likely fixing typos
            if diff_summary.is_minimal_change:
                boost += 0.1
                reasons.append("minimal change pattern (likely typo fix)")

            if metadata.time_since_last_attempt_ms:
                if metadata.time_since_last_attempt_ms < 3000:
                    boost += 0.05
                    reasons.append("rapid re-run indicates unfamiliarity")

        elif category == FailureCategory.RUNTIME_ERROR:
            # Check if the error line was recently modified
            if error_file and error_line:
                changed_lines = diff_summary.get_changed_lines_for_file(error_file)
                if error_line in changed_lines:
                    boost += 0.15
                    reasons.append(f"error line {error_line} was recently modified")
                elif any(abs(cl - error_line) <= 3 for cl in changed_lines):
                    boost += 0.1
                    reasons.append(f"nearby lines modified (within 3 lines of error)")

        elif category == FailureCategory.IMPORT_ERROR:
            # Check if import statements were modified
            for filename, changes in diff_summary.changes_by_file.items():
                if filename.endswith(".py"):
                    # Import errors often occur at top of file
                    changed_lines = changes.get("changed_line_numbers", [])
                    if any(line <= 10 for line in changed_lines):
                        boost += 0.1
                        reasons.append(f"top of {filename} was modified (likely import change)")
                        break

        elif category == FailureCategory.ASSERTION_FAILURE:
            # Check if test-related code was modified
            if diff_summary.has_logic_change:
                boost += 0.1
                reasons.append("logic change may have affected assertions")

        return {"boost": boost, "reasons": reasons}

    def _extract_error_line(self, stderr: str) -> Optional[int]:
        """Extract line number from Python traceback (last occurrence)"""
        matches = re.findall(r'line (\d+)', stderr)
        if matches:
            return int(matches[-1])
        return None

    def _extract_error_file(self, stderr: str) -> Optional[str]:
        """Extract filename from Python traceback (last occurrence)"""
        import os
        matches = re.findall(r'File "([^"]+)"', stderr)
        if matches:
            return os.path.basename(matches[-1])
        return None

    def get_diagnosis_summary(self, result: ClassificationResult) -> str:
        """Generate human-readable diagnosis summary"""
        summaries = {
            FailureCategory.INTERFACE_MISMATCH: "Function call signature doesn't match definition. Check argument count and types.",
            FailureCategory.LANGUAGE_UNFAMILIARITY: "Syntax or indentation error. Review Python syntax rules.",
            FailureCategory.LOGIC_ERROR: "Code runs but produces incorrect output. Review your algorithm logic.",
            FailureCategory.RUNTIME_ERROR: "Runtime exception occurred. Check for edge cases and invalid operations.",
            FailureCategory.IMPORT_ERROR: "Module import failed. Verify module names and installation.",
            FailureCategory.ASSERTION_FAILURE: "Test assertion failed. Check expected vs actual values.",
            FailureCategory.TIMEOUT: "Execution timed out. Check for infinite loops or inefficient algorithms.",
            FailureCategory.UNKNOWN: "Unable to determine cause. Consider reviewing the error message carefully.",
        }
        return summaries.get(result.category, "Unknown error category.")


# =============================================================================
# Example Usage
# =============================================================================

if __name__ == "__main__":
    classifier = HeuristicClassifier()

    # Example 1: TypeError with call-site modification
    print("=" * 60)
    print("Example 1: TypeError with DiffSummary")
    print("=" * 60)

    diff1 = DiffSummary(
        modified_files=["main.py"],
        added_lines=2,
        removed_lines=1,
        has_logic_change=True,
        changes_by_file={
            "main.py": {
                "added_lines": 2,
                "removed_lines": 1,
                "has_logic_change": True,
                "affected_keywords": ["return"],
                "changed_line_numbers": [15, 16, 17]
            }
        }
    )

    metadata1 = ExecutionMetadata(
        exit_code=1,
        execution_time_ms=150,
        attempt_number=3,
        time_since_last_attempt_ms=5000
    )

    stderr1 = """Traceback (most recent call last):
  File "main.py", line 15, in main
    result = calculate(a, b, c)
TypeError: calculate() takes 2 positional arguments but 3 were given"""

    result1 = classifier.classify(stderr1, diff1, metadata1)
    print(f"Category: {result1.category.value}")
    print(f"Confidence: {result1.confidence:.2f}")
    print(f"Reasoning: {result1.reasoning}")
    print(f"Context: {result1.context}")
    print(f"Diagnosis: {classifier.get_diagnosis_summary(result1)}")

    # Example 2: SyntaxError with rapid retry
    print("\n" + "=" * 60)
    print("Example 2: SyntaxError with rapid retry pattern")
    print("=" * 60)

    diff2 = DiffSummary(
        modified_files=["auth.py"],
        added_lines=1,
        removed_lines=1,
        has_logic_change=False,
        changes_by_file={
            "auth.py": {
                "added_lines": 1,
                "removed_lines": 1,
                "has_logic_change": False,
                "affected_keywords": [],
                "changed_line_numbers": [8]
            }
        }
    )

    metadata2 = ExecutionMetadata(
        exit_code=1,
        execution_time_ms=50,
        attempt_number=5,
        time_since_last_attempt_ms=1500  # Rapid retry
    )

    stderr2 = """File "auth.py", line 8
    return is_valid_token(token user_id)
                               ^
SyntaxError: invalid syntax"""

    result2 = classifier.classify(stderr2, diff2, metadata2)
    print(f"Category: {result2.category.value}")
    print(f"Confidence: {result2.confidence:.2f}")
    print(f"Reasoning: {result2.reasoning}")
    print(f"Diagnosis: {classifier.get_diagnosis_summary(result2)}")

    # Example 3: Logic error (no stderr but wrong output)
    print("\n" + "=" * 60)
    print("Example 3: Logic error (success exit but wrong output)")
    print("=" * 60)

    diff3 = DiffSummary(
        modified_files=["cache.py"],
        added_lines=3,
        removed_lines=2,
        has_logic_change=True,
        changes_by_file={
            "cache.py": {
                "added_lines": 3,
                "removed_lines": 2,
                "has_logic_change": True,
                "affected_keywords": ["if", "return"],
                "changed_line_numbers": [12, 13, 14]
            }
        }
    )

    metadata3 = ExecutionMetadata(
        exit_code=0,
        execution_time_ms=100,
        attempt_number=2
    )

    stderr3 = ""  # No stderr - code ran but output was wrong

    result3 = classifier.classify(stderr3, diff3, metadata3)
    print(f"Category: {result3.category.value}")
    print(f"Confidence: {result3.confidence:.2f}")
    print(f"Reasoning: {result3.reasoning}")
    print(f"Context: {result3.context}")
    print(f"Diagnosis: {classifier.get_diagnosis_summary(result3)}")
