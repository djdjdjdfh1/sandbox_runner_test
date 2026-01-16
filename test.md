````md
# Debug Gym PoC — Multi-File Debugging Execution Engine

## 1. Purpose

This PoC is NOT a coding test runner.

It is a **debugging training engine**.

The goal is to prove that:
> A user can receive a broken multi-file Python service,  
> inspect logs and behavior,  
> fix the real root cause,  
> and the system can verify that the service is now truly healthy.

We are NOT validating:
- algorithmic correctness
- pytest style unit tests
- single-function problems

We ARE validating:
- multi-file execution
- runtime behavior
- logs
- system-level correctness

---

## 2. Core Concept

A **Debug Scenario** is a small broken service.

It consists of:
- multiple Python files
- a runtime entrypoint
- input data
- expected runtime behavior
- current buggy behavior

The user edits the files.
The engine runs the project.
The engine decides whether the system is now healthy.

---

## 3. Input Format

The engine receives this JSON object:

```json
{
  "files": {
    "main.py": "...",
    "auth.py": "...",
    "cache.py": "...",
    "users.json": "..."
  },
  "run_command": "python main.py",
  "success_conditions": {
    "must_contain": ["LOGIN SUCCESS"],
    "must_not_contain": ["LOGIN FAILED", "ERROR"]
  }
}
````

`files` is the virtual project filesystem.
`run_command` is how the service is executed.
`success_conditions` defines what “healthy system” means.

---

## 4. Engine Responsibilities

You must implement a Python script called `debug_engine.py` that provides:

### `run_debug_session(project_data)`

This function must:

1. Create an isolated temp directory (`tempfile.TemporaryDirectory`)
2. Recreate the entire file tree from `project_data["files"]`
3. Execute `run_command` using `subprocess`
4. Capture:

   * stdout
   * stderr
   * exit code
5. Evaluate the result using `success_conditions`
6. Return:

```json
{
  "stdout": "...",
  "stderr": "...",
  "exit_code": 0,
  "pass": true | false
}
```

The engine MUST NOT rely on pytest or unit tests.
Only runtime behavior matters.

---

## 5. Debug Scenario (Mock Data)

You must include one real debug scenario:

### Story

A user login service is broken.

User with id=42 SHOULD be able to login.
But currently, login fails due to a bug in auth logic interacting with cache.

### Files

`main.py`

* Loads user 42 from users.json
* Calls auth.login(user)
* Prints either `LOGIN SUCCESS` or `LOGIN FAILED`

`auth.py`

* Contains a BUG: it incorrectly validates the cache token

`cache.py`

* Simulates token storage

`users.json`

* Contains a valid user with id=42

Running `python main.py` should currently output:

```
LOGIN FAILED
```

After the user fixes the bug in `auth.py`, it should output:

```
LOGIN SUCCESS
```

---

## 6. Demonstration

When `debug_engine.py` is executed directly:

1. It should run the scenario in its buggy state → FAIL
2. It should apply a corrected version of `auth.py`
3. It should run again → PASS
4. Print both results clearly

Example:

```
Running broken version...
PASS = false

Running fixed version...
PASS = true
```

---

## 7. What This PoC Proves

This PoC must prove that:

* The system runs a real multi-file service
* The result depends on real runtime behavior
* Print hacks do not bypass validation
* This is debugging, not coding tests

If this works, we have validated the core of Debug Gym.

```
