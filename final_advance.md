# 🏗️ Spec Update: The Causal Debugging Engine (Phase 2)

**Context:**
당신은 Debug Gym Sandbox의 아키텍처를 고도화하는 시니어 엔지니어입니다. 본 프로젝트의 핵심은 단순한 코드 실행이 아니라, **사용자의 인지 프로세스(Problem-solving Journey)를 데이터로 복원하는 것**입니다. 

제시된 비판적 개선 사항을 반영하여 기존의 `backend/app.py`와 `frontend/src/App.tsx`를 재설계하십시오.

---

## 1. Backend: Responsibility Decoupling (Service Pattern)

`/execute` 엔드포인트가 모든 로직을 처리하는 'God Function'이 되는 것을 방지하기 위해, 다음 구조로 책임을 분리하여 구현하십시오.

- **ExecutionService**: 
    - 임시 디렉토리 생성, 파일 배치 및 `subprocess` 실행 담당.
    - `stdout`, `stderr`, `exit_code`를 정제된 형태로 반환.
- **DiffService**: 
    - DB에서 직전 시도(`Attempt`)의 파일 스냅샷을 조회.
    - 현재 코드와 비교하여 **구조화된 `DiffSummary`** 생성.
    - `DiffSummary` 포함 항목: `modified_files`, `added_lines`, `removed_lines`, `has_logic_change` (if/for/while 등 제어문 변경 여부).
- **ClassificationService**: 
    - `HeuristicClassifier`를 내장.
    - `stderr`와 `DiffSummary`를 조합해 실패 원인을 결정론적으로 진단.
- **AttemptRepository**: 
    - SQLite를 활용한 데이터 영속성 계층.
    - `previous_attempt_id`를 통한 인과 관계 연결(Attempt Graph) 및 모든 메타데이터 저장.

**[핵심 추가 과업]**
- **Success Definition**: `outcome` 필드를 `SUCCESS | PARTIAL | FAILURE`로 세분화하십시오. 
- 시나리오에 정의된 `success_conditions`와 실제 `stdout`을 비교하여 자동 판정하는 로직을 서비스 레이어에 포함하십시오.

---

## 2. Frontend: Rich Intent Sensor (React)

사용자의 단순 클릭을 넘어, **'확정된 의도(Confirmed Intent)'**를 캡처할 수 있도록 수정하십시오.

- **Trigger State Management**: 
    - 에러 라인이나 스택 트레이스 클릭 시 즉시 로그를 남기지 않고, 프론트엔드 내 `active_trigger` 상태로 관리하십시오.
- **Payload Enrichment**: 
    - `RUN` 버튼 클릭 시, 현재 활성화된 트리거 정보를 아래 구조로 백엔드에 전송하십시오.
    ```json
    "trigger": {
      "type": "STACK_TRACE_LINE | MANUAL_SELECTION",
      "file": "string",
      "line": "number",
      "message": "original_error_message"
    }
    ```

---

## 3. Data Model: Causal Graph Enrichment

`Attempt` 테이블의 데이터 밀도를 높여 사고 흐름 분석이 가능하게 하십시오.

- **`triggered_by_event`**: 프론트엔드에서 명시적으로 보낸 트리거 정보를 JSON으로 저장.
- **`diff_metadata`**: `DiffService`가 추출한 구조화된 변경 요약을 저장.
- **`intent_confidence`**: 발생한 에러와 사용자가 수정한 위치의 일치 여부를 바탕으로 시스템이 판단한 확신도 저장.

---

## 🛠️ Tasks (Concrete Deliverables)

1. **Refactored `app.py`**: 위 서비스 패턴(Execution, Diff, Classification, Repository)이 적용된 전체 백엔드 코드를 작성하십시오.
2. **Advanced `App.tsx`**: `active_trigger` 상태 관리 및 풍부한 페이로드(Rich Payload) 전송 로직이 구현된 프론트엔드 코드를 작성하십시오.
3. **Enhanced `HeuristicClassifier`**: 기존 문자열 `diff` 대신, 구조화된 `DiffSummary` 객체를 입력받아 훨씬 정교하게 판단하도록 로직을 업데이트하십시오.

---

## ⚠️ Constraints
- **Separation of Concerns**: 모든 로직은 최소 4개 이상의 독립된 클래스 또는 함수로 분리되어야 함.
- **Data Integrity**: 성공/실패 판정 로직이 누락되지 않아야 함.
- **Strict Heuristics**: LLM은 오직 휴리스틱 분류가 불가능할 때만 사용되는 비동기 Fallback으로 설계할 것 (구현 시 주석으로 위치 표기).
- **Accuracy over Elegance**: 결과 데이터의 정확성과 결정론적 성격이 코드의 우아함보다 우선함.