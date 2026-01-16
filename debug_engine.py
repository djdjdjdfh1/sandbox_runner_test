"""
Debug Gym PoC - Multi-File Debugging Execution Engine

A debugging training engine that runs broken multi-file Python services,
evaluates runtime behavior, and verifies system health.
"""

import json
import os
import subprocess
import tempfile
from typing import Any


def run_debug_session(project_data: dict[str, Any]) -> dict[str, Any]:
    """
    Run a debug session for a given project.

    Args:
        project_data: Dictionary containing:
            - files: dict mapping filename to content
            - run_command: command to execute
            - success_conditions: dict with must_contain and must_not_contain lists

    Returns:
        Dictionary with stdout, stderr, exit_code, and pass status
    """
    files = project_data["files"]
    run_command = project_data["run_command"]
    success_conditions = project_data["success_conditions"]

    with tempfile.TemporaryDirectory() as temp_dir:
        # Recreate the file tree
        for filename, content in files.items():
            file_path = os.path.join(temp_dir, filename)
            os.makedirs(os.path.dirname(file_path), exist_ok=True) if os.path.dirname(file_path) else None
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

        # Execute the run command
        result = subprocess.run(
            run_command,
            shell=True,
            cwd=temp_dir,
            capture_output=True,
            text=True,
            timeout=30
        )

        stdout = result.stdout
        stderr = result.stderr
        exit_code = result.returncode

        # Evaluate success conditions
        combined_output = stdout + stderr

        must_contain = success_conditions.get("must_contain", [])
        must_not_contain = success_conditions.get("must_not_contain", [])

        passed = True

        # Check must_contain conditions
        for phrase in must_contain:
            if phrase not in combined_output:
                passed = False
                break

        # Check must_not_contain conditions
        if passed:
            for phrase in must_not_contain:
                if phrase in combined_output:
                    passed = False
                    break

        return {
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": exit_code,
            "pass": passed
        }


# Debug Scenario: Broken User Login Service
BUGGY_SCENARIO = {
    "files": {
        "main.py": '''import json
from auth import login

def main():
    with open("users.json", "r") as f:
        users = json.load(f)

    user = next((u for u in users if u["id"] == 42), None)

    if user is None:
        print("USER NOT FOUND")
        return

    if login(user):
        print("LOGIN SUCCESS")
    else:
        print("LOGIN FAILED")

if __name__ == "__main__":
    main()
''',
        "auth.py": '''from cache import get_token, is_valid_token

def login(user):
    """
    Authenticate user by checking their cached token.
    BUG: Incorrectly validates the token - compares with wrong field.
    """
    user_id = user["id"]
    token = get_token(user_id)

    if token is None:
        return False

    # BUG: Should check is_valid_token(token, user_id) but checks with username instead
    return is_valid_token(token, user["username"])
''',
        "cache.py": '''# Simulated token storage
_token_store = {
    42: "valid_token_for_42"
}

def get_token(user_id):
    """Get cached token for user."""
    return _token_store.get(user_id)

def is_valid_token(token, user_id):
    """
    Validate token against user_id.
    Returns True if token matches the stored token for user_id.
    """
    expected_token = _token_store.get(user_id)
    return token == expected_token
''',
        "users.json": '''[
    {
        "id": 42,
        "username": "debuguser",
        "email": "debug@example.com"
    }
]
'''
    },
    "run_command": "python main.py",
    "success_conditions": {
        "must_contain": ["LOGIN SUCCESS"],
        "must_not_contain": ["LOGIN FAILED", "ERROR"]
    }
}


# Fixed version of auth.py
FIXED_AUTH_PY = '''from cache import get_token, is_valid_token

def login(user):
    """
    Authenticate user by checking their cached token.
    FIXED: Now correctly validates token with user_id.
    """
    user_id = user["id"]
    token = get_token(user_id)

    if token is None:
        return False

    # FIXED: Now correctly passes user_id instead of username
    return is_valid_token(token, user_id)
'''


def demonstrate():
    """Demonstrate the debug engine with buggy and fixed scenarios."""
    print("=" * 50)
    print("Debug Gym PoC - Demonstration")
    print("=" * 50)

    # Run broken version
    print("\nRunning broken version...")
    result_broken = run_debug_session(BUGGY_SCENARIO)
    print(f"stdout: {result_broken['stdout'].strip()}")
    print(f"stderr: {result_broken['stderr'].strip()}" if result_broken['stderr'] else "stderr: (empty)")
    print(f"exit_code: {result_broken['exit_code']}")
    print(f"PASS = {str(result_broken['pass']).lower()}")

    # Create fixed scenario
    fixed_scenario = BUGGY_SCENARIO.copy()
    fixed_scenario["files"] = BUGGY_SCENARIO["files"].copy()
    fixed_scenario["files"]["auth.py"] = FIXED_AUTH_PY

    # Run fixed version
    print("\nRunning fixed version...")
    result_fixed = run_debug_session(fixed_scenario)
    print(f"stdout: {result_fixed['stdout'].strip()}")
    print(f"stderr: {result_fixed['stderr'].strip()}" if result_fixed['stderr'] else "stderr: (empty)")
    print(f"exit_code: {result_fixed['exit_code']}")
    print(f"PASS = {str(result_fixed['pass']).lower()}")

    print("\n" + "=" * 50)
    print("Demonstration complete.")
    print("=" * 50)


if __name__ == "__main__":
    demonstrate()
