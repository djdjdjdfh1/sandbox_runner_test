# 🎯 Debug Gym Sandbox - Project Documentation

**프로젝트명**: Debug Gym Sandbox MVP (+ Phase 2 개선)  
**작성일**: 2026-01-16  
**상태**: MVP 완성 + Phase 2 설계 중

---

## 📋 목차

1. [프로젝트 개요](#프로젝트-개요)
2. [핵심 비전](#핵심-비전)
3. [전체 구조](#전체-구조)
4. [기술 스택](#기술-스택)
5. [디렉토리 구조](#디렉토리-구조)
6. [구현된 기능 (MVP)](#구현된-기능-mvp)
7. [Phase 2 설계](#phase-2-설계)
8. [API 아키텍처](#api-아키텍처)
9. [데이터 모델](#데이터-모델)
10. [실행 및 배포](#실행-및-배포)

---

## 🎯 프로젝트 개요

**Debug Gym Sandbox**는 다중 파일 Python 디버깅 시나리오에서 사용자의 **문제 해결 과정(Problem-Solving Journey)**을 추적하고, **인지 프로세스를 데이터로 복원**하는 교육용 웹 플랫폼입니다.

### 핵심 혁신
- ✅ 단순 실행 결과가 아닌 **사용자의 시도 과정** 추적
- ✅ **인과관계 그래프(Causal Graph)** 기반 디버깅 분석
- ✅ **휴리스틱 분류기(Heuristic Classifier)**로 실패 원인 자동 진단
- ✅ **다중 시나리오** 관리 및 학습 프로세스 메트릭 수집

---

## 💡 핵심 비전

### Phase 1 (MVP): 기본 디버깅 환경
> "사용자가 받은 **깨진 다중 파일 Python 서비스**를 분석하고,  
> 실제 버그를 찾아 수정했을 때,  
> 시스템이 **런타임 동작**으로 해결 여부를 자동 검증한다."

### Phase 2 (고도화): 인지 프로세스 추적
> "사용자의 **모든 시도(Attempts), 변경(Diffs), 실패 원인(Failure Causes)**을 기록하여,  
> 개발자의 문제 해결 방식을 **인과관계로 복원**하고,  
> 난이도별 학습 추적 및 힌트 엔진 제공한다."

### 평가 기준

| 항목 | 평가 대상 ✅ | 평가 대상 아님 ❌ |
|------|----------|------------|
| 코드 정확성 | ✅ 런타임 동작 | ❌ 알고리즘 효율성 |
| 타입 안전성 | ✅ 실제 버그 근원 | ❌ 스타일 가이드 |
| 데이터 수집 | ✅ 시도 과정 추적 | ❌ 코드 커버리지 |

---

## 🏗️ 전체 구조

```
┌──────────────────────────────────────────────────────────┐
│              User Journey Tracking Layer                  │
│  (EVENT_LOG: FILE_EDIT, FILE_SWITCH, RUN_SUBMIT)        │
└─────────────────────────┬────────────────────────────────┘
                          │
┌─────────────────────────▼────────────────────────────────┐
│            Frontend (React + Monaco Editor)               │
│  - Multi-file Editor State                               │
│  - Trigger Intent Capture                                │
│  - Event Logging                                         │
│  - Terminal Output Display                               │
└─────────────────────────┬────────────────────────────────┘
                          │ HTTP/JSON
                          │ POST /execute
                          │
┌─────────────────────────▼────────────────────────────────┐
│          Backend API Layer (FastAPI)                     │
│  ┌──────────────────────────────────────────────────┐   │
│  │ ExecutionService    → Subprocess Runner          │   │
│  │ DiffService         → File Comparison & Analysis │   │
│  │ ClassificationService → Heuristic Diagnosis      │   │
│  │ AttemptRepository   → Persistence Layer          │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────┬────────────────────────────────┘
                          │
┌─────────────────────────▼────────────────────────────────┐
│          Data Persistence Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ SQLite DB    │  │ Attempt Graph│  │ Heuristic    │  │
│  │ (Causal Data)│  │ (Inference)  │  │ Cache        │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└──────────────────────────────────────────────────────────┘
```

---

## 🛠️ 기술 스택

### Frontend Stack
| 기술 | 버전 | 목적 |
|------|------|------|
| React | 18.x | UI 프레임워크 |
| TypeScript | 4.9.5 | 타입 안전성 |
| Monaco Editor | 최신 | 코드 편집 (VSCode 기반) |
| UUID (v4) | 최신 | 세션/시도 ID 생성 |

**특징:**
- 실시간 다중 파일 편집
- Python/JSON 문법 강조
- 에러 라인 강조
- 트리거 의도 캡처

### Backend Stack
| 기술 | 버전 | 목적 |
|------|------|------|
| FastAPI | 0.100+ | API 프레임워크 |
| Python | 3.9+ | 런타임 |
| Pydantic | 2.x | 데이터 검증 |
| SQLite | 3.x | 영속 데이터 저장소 |
| subprocess | 네이티브 | 프로세스 격리 실행 |
| difflib | 네이티브 | 파일 비교 |
| regex (re) | 네이티브 | 스택 트레이스 파싱 |

**특징:**
- 서비스 패턴 기반 책임 분리
- 상태 비저장(Stateless) 실행
- 구조화된 에러 분류
- 인과관계 그래프 저장

---

## 📁 디렉토리 구조

```
test/
├── 📄 README.md                     [프로젝트 개요]
├── 📄 test.md                       [PoC 요구사항 명세]
├── 📄 advanced.md                   [Phase 1 아키텍처]
├── 📄 additional_advance.md         [Phase 2 구현 가이드]
├── 📄 final_advance.md              [Phase 2 스펙 업데이트]
├── 📄 project.md                    [이 파일]
│
├── 🐍 debug_engine.py               [스탠드얼론 실행 엔진]
├── 🐍 heuristic_classifier.py       [Phase 2: 휴리스틱 분류기]
├── 📋 schema.sql                    [SQLite 데이터베이스 스키마]
│
├── 📁 frontend/                     [React 프론트엔드]
│   ├── public/
│   │   ├── index.html
│   │   └── favicon.ico
│   ├── src/
│   │   ├── App.tsx                  [메인 컴포넌트]
│   │   ├── index.tsx
│   │   └── App.css
│   ├── package.json
│   ├── tsconfig.json
│   └── .gitignore
│
├── 📁 backend/                      [FastAPI 백엔드]
│   ├── app.py                       [API 서버 (Phase 1)]
│   ├── requirements.txt
│   └── __pycache__/
│
├── 📁 .claude/
│   └── settings.local.json
└── 📁 .git/                         [Git 저장소]
```

---

## ✨ 구현된 기능 (MVP - Phase 1)

### A. Frontend (React)

#### 1️⃣ Multi-File Editor
```typescript
// 특징
- files 객체가 단일 진실 공급원
- 파일별 독립적 상태 관리
- 실시간 변경 추적
```

- **파일 탐색기**: 모든 프로젝트 파일 브라우징
- **Monaco Editor**: 
  - Python/JSON 문법 강조
  - 라인 번호, 미니맵
  - 실시간 편집
- **현재 파일 표시**: 탭 형식
- **에러 파일 강조**: 빨간색 강조 (스택 트레이스 파일)

#### 2️⃣ Event Logging System
```typescript
interface SessionLog {
  timestamp: ISO-8601,
  event_type: FILE_SWITCH | FILE_EDIT | RUN_SUBMIT,
  file_name: string | null,
  diff: string | null,
  execution_result: { pass, error_type } | null
}
```

| 이벤트 | 발생 조건 | 로그 항목 |
|--------|----------|----------|
| `FILE_SWITCH` | 파일 탭 클릭 | 파일명, 타임스탐프 |
| `FILE_EDIT` | Ctrl+S 저장 | 파일명, diff, 타임스탐프 |
| `RUN_SUBMIT` | Run 버튼 클릭 | 결과(pass/fail), 에러타입 |

**로그 패널**: 최근 20개 이벤트를 역순으로 색상 구분 표시

#### 3️⃣ Terminal
- **stdout/stderr** 실시간 표시
- **종료 코드** 표시
- **PASS/FAIL 배지**
- **실행 시간** (밀리초 단위)

#### 4️⃣ Session Management
```typescript
const sessionId = useRef<string>(uuidv4());
// UUID-4 기반 세션 ID 자동 생성
// 모든 요청에 포함되어 백엔드에서 추적
```

---

### B. Backend (FastAPI - Phase 1)

#### 1️⃣ ExecutionService
**책임**: 코드 실행 및 결과 캡처

```python
def run_in_sandbox(files: dict, run_command: str):
    # 1. 임시 디렉토리 생성 (자동 정리)
    # 2. 파일 배포 (JSON → 파일시스템)
    # 3. subprocess 실행 (timeout=5초)
    # 4. stdout/stderr/exit_code 캡처
    # 5. 결과 구조화
    
    return ExecutionResult(
        stdout=...,
        stderr=...,
        exit_code=...,
        execution_time_ms=...
    )
```

#### 2️⃣ Success Evaluation
```python
def evaluate_success(stdout, stderr, conditions):
    combined = stdout + stderr
    
    # must_contain: 모두 포함되어야 함
    for phrase in conditions["must_contain"]:
        if phrase not in combined:
            return False
    
    # must_not_contain: 모두 제외되어야 함
    for phrase in conditions["must_not_contain"]:
        if phrase in combined:
            return False
    
    return True
```

#### 3️⃣ Stack Trace Parsing
```python
def parse_stack_trace(stderr: str):
    # 정규식으로 Python 에러 추출
    # 에러 타입: NameError, TypeError, ValueError, ...
    # 파일명, 줄번호, 함수명 추출
    
    return StackTraceInfo(
        error_type="TypeError",
        error_message="...",
        file_name="auth.py",
        line_number=13,
        function_name="login",
        full_trace="..."
    )
```

#### 4️⃣ Session Logging (In-Memory)
```python
session_logs: dict[str, list[SessionLogEntry]] = {}

# 세션별 이벤트 히스토리 저장
session_logs[session_id].append(log_entry)
```

#### 5️⃣ CORS Setup
```python
CORSMiddleware(
    allow_origins=["*"],     # 개발 환경
    allow_methods=["*"],
    allow_headers=["*"]
)
# localhost:3000 → localhost:8000 통신 가능
```

---

## 🚀 Phase 2 설계

> **목표**: 사용자의 **인지 프로세스 추적** 및 **실패 원인 자동 진단**

### Phase 2-1: Backend 책임 분리 (Service Pattern)

#### 1️⃣ DiffService (새로 추가)
```python
class DiffService:
    """파일 변경 분석 및 구조화된 비교"""
    
    def get_previous_snapshot(session_id, attempt_id) -> dict:
        # 이전 시도의 파일 스냅샷 조회
        return previous_files
    
    def compute_diff_summary(
        previous_files: dict,
        current_files: dict
    ) -> DiffSummary:
        # 구조화된 diff 계산
        return DiffSummary(
            modified_files=["auth.py"],
            added_lines=2,
            removed_lines=1,
            has_logic_change=True,  # if/for/while 등 제어문 변경
            changes_by_file={
                "auth.py": {
                    "changed_line_numbers": [13],
                    "logic_patterns": ["function_call_change"]
                }
            }
        )
```

**구현 예:**
```python
from difflib import unified_diff
import ast  # AST 분석으로 logic_change 감지

def has_logic_change(prev_code, current_code):
    # AST 파싱 후 제어문 노드 비교
    prev_ast = ast.parse(prev_code)
    curr_ast = ast.parse(current_code)
    
    prev_control_flow = extract_control_flow(prev_ast)
    curr_control_flow = extract_control_flow(curr_ast)
    
    return prev_control_flow != curr_control_flow
```

#### 2️⃣ ClassificationService (새로 추가)
```python
class ClassificationService:
    """휴리스틱 기반 실패 원인 분류"""
    
    def diagnose_failure(
        stderr: str,
        diff_summary: DiffSummary,
        scenario_context: dict
    ) -> FailureClassification:
        # 휴리스틱 규칙 적용
        classifier = HeuristicClassifier()
        
        return FailureClassification(
            category="INTERFACE_MISMATCH",  # 분류 카테고리
            confidence=0.95,
            reasoning="Function signature mismatch: expected (token, user_id) but got (token, username)",
            suggested_hints=["Check the function signature", "Compare parameter names"]
        )
```

**Heuristic Classifier Categories:**
```python
class FailureCategory(Enum):
    INTERFACE_MISMATCH = "인터페이스 미스매치 (함수 호출 오류)"
    LANGUAGE_UNFAMILIARITY = "언어 문법 미숙"
    LOGIC_ERROR = "비즈니스 로직 오류"
    RUNTIME_ERROR = "런타임 에러"
    IMPORT_ERROR = "임포트 오류"
    ASSERTION_FAILURE = "조건 검증 실패"
    TIMEOUT = "실행 시간 초과"
    UNKNOWN = "분류 불가"
```

#### 3️⃣ AttemptRepository (새로 추가)
```python
class AttemptRepository:
    """SQLite 기반 데이터 영속성"""
    
    def save_attempt(
        user_id: UUID,
        problem_id: UUID,
        execution_result: ExecutionResult,
        diff_summary: DiffSummary,
        classification: FailureClassification,
        previous_attempt_id: UUID | None
    ) -> UUID:
        # 새 시도 레코드 저장
        attempt = Attempt(
            id=uuid4(),
            user_id=user_id,
            problem_id=problem_id,
            previous_attempt_id=previous_attempt_id,  # 인과관계 연결
            
            exit_code=execution_result.exit_code,
            stdout=execution_result.stdout,
            stderr=execution_result.stderr,
            execution_time_ms=execution_result.execution_time_ms,
            
            failure_category=classification.category,
            heuristic_confidence=classification.confidence,
            heuristic_reasoning=classification.reasoning,
            
            diff_summary_json=diff_summary.to_json(),
            
            outcome="SUCCESS" | "PARTIAL" | "FAILURE",  # 결과 판정
            created_at=datetime.utcnow()
        )
        
        db.save(attempt)
        return attempt.id
    
    def get_attempt_chain(problem_id: UUID, user_id: UUID):
        # 시도 인과관계 그래프 조회
        # previous_attempt_id를 따라가며 전체 시도 체인 구성
        return attempt_chain
```

#### 4️⃣ Success Definition (개선)
```python
class SuccessOutcome(Enum):
    SUCCESS = "모든 success_conditions 만족"
    PARTIAL = "일부 conditions 만족, 부분 진행"
    FAILURE = "conditions 미충족"

def evaluate_outcome(
    stdout: str,
    stderr: str,
    conditions: dict
) -> SuccessOutcome:
    combined = stdout + stderr
    
    must_contain_count = 0
    for phrase in conditions["must_contain"]:
        if phrase in combined:
            must_contain_count += 1
    
    must_not_contain_violations = 0
    for phrase in conditions["must_not_contain"]:
        if phrase in combined:
            must_not_contain_violations += 1
    
    if must_not_contain_violations > 0:
        return SuccessOutcome.FAILURE
    elif must_contain_count == len(conditions["must_contain"]):
        return SuccessOutcome.SUCCESS
    else:
        return SuccessOutcome.PARTIAL
```

### Phase 2-2: Frontend 개선 (Intent Capture)

#### 1️⃣ Trigger Intent Management
```typescript
interface Trigger {
  type: "STACK_TRACE_LINE" | "MANUAL_SELECTION";
  file: string;
  line: number;
  message: string;
}

const [activeTrigger, setActiveTrigger] = useState<Trigger | null>(null);

// 스택 트레이스 클릭 시
const handleStackTraceClick = (file, line, message) => {
  setActiveTrigger({
    type: "STACK_TRACE_LINE",
    file,
    line,
    message
  });
};
```

#### 2️⃣ Enriched Payload
```typescript
const handleRun = async () => {
  const payload = {
    files: files,
    run_command: "python main.py",
    action_metadata: {
      session_id: sessionId.current,
      event_type: "RUN_SUBMIT",
      trigger_file: currentFile,
    },
    trigger: activeTrigger,  // ← 새로 추가
    success_conditions: { ... }
  };
  
  const response = await fetch("/execute", {
    method: "POST",
    body: JSON.stringify(payload)
  });
};
```

#### 3️⃣ Diff Visualization (선택사항)
```typescript
import { createPatch } from 'diff';

const computeDiff = (prev: string, current: string) => {
  return createPatch(
    currentFile,
    prev,
    current,
    "previous",
    "current"
  );
};

// 에디터에서 변경된 라인 시각화
const decorations = [{
  range: new Range(13, 1, 13, 50),
  options: {
    isWholeLine: true,
    className: 'modified-line',
    glyphMarginClassName: 'diff-modified'
  }
}];
```

---

## 📡 API 아키텍처

### Phase 1 (현재)

#### POST /execute
**요청:**
```json
{
  "files": {
    "main.py": "...",
    "auth.py": "...",
    "cache.py": "...",
    "users.json": "..."
  },
  "run_command": "python main.py",
  "action_metadata": {
    "session_id": "uuid-4",
    "event_type": "RUN_SUBMIT",
    "trigger_file": "auth.py"
  },
  "success_conditions": {
    "must_contain": ["LOGIN SUCCESS"],
    "must_not_contain": ["LOGIN FAILED", "ERROR"]
  }
}
```

**응답 (성공):**
```json
{
  "stdout": "LOGIN SUCCESS\n",
  "stderr": "",
  "exit_code": 0,
  "passed": true,
  "stack_trace": null,
  "execution_time_ms": 45,
  "timestamp": "2026-01-16T12:00:00Z"
}
```

**응답 (실패):**
```json
{
  "stdout": "",
  "stderr": "TypeError: is_valid_token() takes 2 positional arguments but 3 were given",
  "exit_code": 1,
  "passed": false,
  "stack_trace": {
    "error_type": "TypeError",
    "error_message": "...",
    "file_name": "auth.py",
    "line_number": 13,
    "function_name": "login"
  },
  "execution_time_ms": 32,
  "timestamp": "2026-01-16T12:00:00Z"
}
```

### Phase 2 (계획)

#### POST /execute (확장)
**추가 요청 필드:**
```json
{
  "files": { ... },
  "run_command": "python main.py",
  "trigger": {
    "type": "STACK_TRACE_LINE",
    "file": "auth.py",
    "line": 13,
    "message": "TypeError: ..."
  },
  "success_conditions": { ... }
}
```

**추가 응답 필드:**
```json
{
  ...
  "diff_summary": {
    "modified_files": ["auth.py"],
    "added_lines": 0,
    "removed_lines": 1,
    "has_logic_change": false,
    "changes_by_file": {
      "auth.py": {
        "changed_line_numbers": [13]
      }
    }
  },
  "classification": {
    "category": "INTERFACE_MISMATCH",
    "confidence": 0.95,
    "reasoning": "Function parameter mismatch: expected user_id but received username",
    "suggested_hints": [...]
  },
  "outcome": "SUCCESS" | "PARTIAL" | "FAILURE",
  "attempt_id": "uuid-4",
  "previous_attempt_id": "uuid-4" | null
}
```

#### GET /attempts/{problem_id}/{user_id}
**응답:**
```json
{
  "attempts": [
    {
      "id": "uuid-4",
      "attempt_number": 1,
      "created_at": "...",
      "outcome": "FAILURE",
      "failure_category": "INTERFACE_MISMATCH",
      "diff_summary": { ... },
      "execution_time_ms": 32
    },
    {
      "id": "uuid-4",
      "attempt_number": 2,
      "created_at": "...",
      "outcome": "SUCCESS",
      "diff_summary": { ... },
      "execution_time_ms": 45
    }
  ],
  "attempt_chain": [
    {
      "from": "attempt_1_id",
      "to": "attempt_2_id",
      "changes": ["auth.py"]
    }
  ]
}
```

---

## 📊 데이터 모델

### Phase 1 (In-Memory)
```python
@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    exit_code: int
    passed: Optional[bool] = None
    stack_trace: Optional[StackTraceInfo] = None
    execution_time_ms: int = 0
    timestamp: str = ""

@dataclass
class SessionLog:
    timestamp: str
    event_type: Literal["FILE_EDIT", "FILE_SWITCH", "RUN_SUBMIT"]
    file_name: Optional[str] = None
    diff: Optional[str] = None
    execution_result: Optional[dict] = None
```

### Phase 2 (SQLite)
```sql
CREATE TABLE attempts (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    problem_id UUID NOT NULL,
    previous_attempt_id UUID,  -- 인과관계 연결
    
    -- Execution Data
    exit_code INTEGER,
    stdout TEXT,
    stderr TEXT,
    execution_time_ms INTEGER,
    
    -- Heuristic Results
    failure_category VARCHAR(50),
    heuristic_confidence FLOAT,
    heuristic_reasoning TEXT,
    
    -- Diff Analysis
    diff_summary_json TEXT,
    
    -- Outcome
    outcome VARCHAR(20),  -- SUCCESS, PARTIAL, FAILURE
    
    -- Metadata
    created_at TIMESTAMP,
    trigger_json TEXT
);

CREATE TABLE attempt_chains (
    id UUID PRIMARY KEY,
    problem_id UUID,
    user_id UUID,
    from_attempt_id UUID,
    to_attempt_id UUID,
    changes_json TEXT
);
```

---

## 🌳 Heuristic Classifier 구현

### HeuristicClassifier (heuristic_classifier.py)

```python
class HeuristicClassifier:
    """
    실패 원인을 규칙 기반으로 분류
    stderr + DiffSummary → FailureCategory
    """
    
    def classify(
        stderr: str,
        diff_summary: DiffSummary,
        scenario_context: dict
    ) -> FailureClassification:
        
        # Rule 1: Error Type 기반 분류
        if "ModuleNotFoundError" in stderr:
            return FailureClassification(
                category=FailureCategory.IMPORT_ERROR,
                confidence=0.99,
                reasoning="Module import failed"
            )
        
        # Rule 2: Function Signature 미스매치
        if "takes" in stderr and "positional argument" in stderr:
            return FailureClassification(
                category=FailureCategory.INTERFACE_MISMATCH,
                confidence=0.95,
                reasoning="Function parameter count mismatch"
            )
        
        # Rule 3: 제어문 변경 없음 + 런타임 에러 = 로직 오류 가능성
        if not diff_summary.has_logic_change and "is not" in stderr:
            return FailureClassification(
                category=FailureCategory.LOGIC_ERROR,
                confidence=0.70,
                reasoning="Logic error likely (minimal changes)"
            )
        
        # Rule 4: Timeout
        if "timed out" in stderr:
            return FailureClassification(
                category=FailureCategory.TIMEOUT,
                confidence=0.99,
                reasoning="Execution exceeded 5s timeout"
            )
        
        # Default
        return FailureClassification(
            category=FailureCategory.UNKNOWN,
            confidence=0.0,
            reasoning="Unable to classify"
        )
```

**구조:**
```python
@dataclass
class FailureClassification:
    category: FailureCategory
    confidence: float  # 0.0 ~ 1.0
    reasoning: str
    suggested_hints: List[str] = field(default_factory=list)
```

---

## 🚀 실행 및 배포

### 개발 환경 설정

#### Step 1: Backend 시작
```bash
cd backend

# 의존성 설치
pip install -r requirements.txt

# 서버 실행
python app.py
# 출력: Uvicorn running on http://0.0.0.0:8000
```

#### Step 2: Frontend 시작 (새 터미널)
```bash
cd frontend

# 의존성 설치 (처음 한 번)
npm install --legacy-peer-deps

# 개발 서버 실행
npm start
# 자동으로 http://localhost:3000 열림
```

### 디버깅 워크플로우

1. **초기 상태**: auth.py에 버그 있음
   ```
   Line 13: return is_valid_token(token, user["username"])
   ```

2. **사용자 수정**: auth.py 편집
   ```
   Line 13: return is_valid_token(token, user_id)
   ```

3. **Ctrl+S로 저장**: FILE_EDIT 이벤트 로깅

4. **Run 클릭**: 
   - Backend에서 코드 실행
   - DiffService: 변경 분석
   - ClassificationService: 정상/오류 판정
   - 결과 반환

5. **결과 표시**:
   - ✅ PASS: "LOGIN SUCCESS" 출력
   - ❌ FAIL: 에러 메시지 + 줄 강조

6. **이벤트 로그 기록**: RUN_SUBMIT 이벤트 저장

---

## 📈 프로젝트 성숙도

| 영역 | Phase 1 | Phase 2 | 상태 |
|------|---------|---------|------|
| Frontend UI | 95% | 100% | ✅ 진행 중 |
| Backend 실행 엔진 | 100% | - | ✅ 완성 |
| 데이터 스키마 | 85% (In-Memory) | 100% (SQLite) | 🚀 설계 중 |
| 이벤트 로깅 | 90% | 95% | ⚠️ Diff 개선 필요 |
| 휴리스틱 분류기 | - | 85% | 🚀 구현 중 |
| 인과관계 그래프 | - | 60% | 🚀 설계 중 |

### Phase 1 완성도: **⭐⭐⭐⭐☆ (4/5)**
- ✅ 기본 디버깅 환경 완성
- ✅ 다중 파일 실행 및 검증
- ⚠️ Diff 정확도 개선 필요

### Phase 2 예상 완성도: **⭐⭐⭐⭐⭐ (5/5)**
- 🚀 인지 프로세스 추적
- 🚀 자동 실패 원인 진단
- 🚀 학습 효과 측정

---

## 📚 참고 자료

| 문서 | 목적 |
|------|------|
| [test.md](test.md) | PoC 초기 요구사항 명세 |
| [advanced.md](advanced.md) | Phase 1 아키텍처 설계 |
| [additional_advance.md](additional_advance.md) | Phase 2 구현 가이드 |
| [final_advance.md](final_advance.md) | Phase 2 상세 스펙 |
| [heuristic_classifier.py](heuristic_classifier.py) | 휴리스틱 분류기 구현 |
| [schema.sql](schema.sql) | SQLite 데이터베이스 스키마 |
| [debug_engine.py](debug_engine.py) | 스탠드얼론 실행 엔진 |

---

## 🎓 학습 포인트

### Frontend 개발
- React 상태 관리 (단일 진실 공급원)
- TypeScript 타입 안전성
- 실시간 이벤트 로깅
- Monaco Editor 통합

### Backend 개발
- FastAPI 서비스 패턴
- Subprocess 격리 실행
- 정규식 기반 파싱
- SQLite 데이터 모델링

### 소프트웨어 아키텍처
- 책임 분리 (Service Pattern)
- 상태 비저장 설계
- 인과관계 그래프 모델링
- 휴리스틱 기반 분류

---

**작성자**: Debug Gym 팀  
**최종 업데이트**: 2026-01-16  
**상태**: MVP 완성 + Phase 2 진행 중
