import React, { useState, useCallback, useRef, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { v4 as uuidv4 } from 'uuid';

// =============================================================================
// Types
// =============================================================================

interface TriggerInfo {
  type: 'STACK_TRACE_LINE' | 'MANUAL_SELECTION';
  file: string | null;
  line: number | null;
  message: string | null;
}

interface DiffSummary {
  modified_files: string[];
  added_lines: number;
  removed_lines: number;
  has_logic_change: boolean;
}

interface ExecutionResult {
  attempt_id: number;
  stdout: string;
  stderr: string;
  exit_code: number;
  outcome: 'SUCCESS' | 'PARTIAL' | 'FAILURE';
  failure_category: string | null;
  diagnosis: string;
  intent_confidence: number;
  diff_summary: DiffSummary | null;
}

interface StackTraceInfo {
  error_type: string;
  error_message: string;
  file_name: string | null;
  line_number: number | null;
}

interface SessionLog {
  timestamp: string;
  event_type: 'FILE_EDIT' | 'FILE_SWITCH' | 'RUN_SUBMIT' | 'TRIGGER_SET' | 'TRIGGER_CLEAR';
  file_name: string | null;
  trigger?: TriggerInfo | null;
  execution_result?: {
    outcome: string;
    failure_category: string | null;
    intent_confidence: number;
  } | null;
}

interface FilesState {
  [filename: string]: string;
}

// =============================================================================
// Initial Scenario
// =============================================================================

const INITIAL_FILES: FilesState = {
  'main.py': `import json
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
`,
  'auth.py': `from cache import get_token, is_valid_token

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
`,
  'cache.py': `# Simulated token storage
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
`,
  'users.json': `[
    {
        "id": 42,
        "username": "debuguser",
        "email": "debug@example.com"
    }
]
`
};

// =============================================================================
// Styles
// =============================================================================

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    height: '100vh',
    backgroundColor: '#1e1e1e',
    color: '#d4d4d4',
  },
  header: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '10px 20px',
    backgroundColor: '#323233',
    borderBottom: '1px solid #404040',
  },
  title: {
    fontSize: '18px',
    fontWeight: 'bold',
    color: '#ffffff',
  },
  headerRight: {
    display: 'flex',
    alignItems: 'center',
    gap: '15px',
  },
  triggerIndicator: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '6px 12px',
    backgroundColor: '#3c3c3c',
    borderRadius: '4px',
    fontSize: '12px',
  },
  triggerActive: {
    backgroundColor: '#4a3f00',
    border: '1px solid #ffcc00',
  },
  clearTriggerBtn: {
    background: 'none',
    border: 'none',
    color: '#ff6b6b',
    cursor: 'pointer',
    fontSize: '14px',
    padding: '2px 6px',
  },
  runButton: {
    padding: '8px 20px',
    backgroundColor: '#0e639c',
    color: '#ffffff',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: 'bold',
  },
  main: {
    display: 'flex',
    flex: 1,
    overflow: 'hidden',
  },
  sidebar: {
    width: '200px',
    backgroundColor: '#252526',
    borderRight: '1px solid #404040',
    overflow: 'auto',
  },
  sidebarHeader: {
    padding: '10px',
    fontSize: '12px',
    color: '#888',
    textTransform: 'uppercase' as const,
  },
  fileItem: {
    padding: '8px 15px',
    cursor: 'pointer',
    fontSize: '13px',
    display: 'flex',
    alignItems: 'center',
  },
  editorContainer: {
    flex: 1,
    display: 'flex',
    flexDirection: 'column',
  },
  editorTab: {
    padding: '8px 15px',
    backgroundColor: '#2d2d2d',
    borderBottom: '1px solid #404040',
    fontSize: '13px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  terminal: {
    height: '220px',
    backgroundColor: '#1e1e1e',
    borderTop: '1px solid #404040',
    display: 'flex',
    flexDirection: 'column',
  },
  terminalHeader: {
    padding: '8px 15px',
    backgroundColor: '#323233',
    fontSize: '12px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  terminalOutput: {
    flex: 1,
    padding: '10px 15px',
    fontFamily: 'Consolas, Monaco, monospace',
    fontSize: '13px',
    overflow: 'auto',
    whiteSpace: 'pre-wrap',
  },
  logPanel: {
    width: '280px',
    backgroundColor: '#252526',
    borderLeft: '1px solid #404040',
    overflow: 'auto',
  },
  logEntry: {
    padding: '8px 10px',
    borderBottom: '1px solid #333',
    fontSize: '11px',
  },
  statusBadge: {
    padding: '2px 6px',
    borderRadius: '3px',
    fontSize: '10px',
    fontWeight: 'bold',
  },
  errorLine: {
    backgroundColor: '#5a1d1d',
    cursor: 'pointer',
    padding: '4px 10px',
    margin: '5px 0',
    borderRadius: '3px',
    fontSize: '12px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  diagnosisPanel: {
    padding: '10px',
    backgroundColor: '#2d2d2d',
    borderTop: '1px solid #404040',
    fontSize: '12px',
  },
};

// =============================================================================
// Helper Functions
// =============================================================================

function parseStackTrace(stderr: string): StackTraceInfo | null {
  if (!stderr) return null;

  const errorMatch = stderr.match(/(\w+Error|\w+Exception): (.+)$/m);
  if (!errorMatch) return null;

  const fileMatch = stderr.match(/File "([^"]+)", line (\d+)/);

  return {
    error_type: errorMatch[1],
    error_message: errorMatch[2],
    file_name: fileMatch ? fileMatch[1].split('/').pop() || null : null,
    line_number: fileMatch ? parseInt(fileMatch[2], 10) : null,
  };
}

// =============================================================================
// App Component
// =============================================================================

function App() {
  // Core state
  const [files, setFiles] = useState<FilesState>(INITIAL_FILES);
  const [currentFile, setCurrentFile] = useState<string>('main.py');
  const [sessionLogs, setSessionLogs] = useState<SessionLog[]>([]);
  const [terminalOutput, setTerminalOutput] = useState<string>('');
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [lastResult, setLastResult] = useState<ExecutionResult | null>(null);

  // Phase 2: Active Trigger State (Confirmed Intent)
  const [activeTrigger, setActiveTrigger] = useState<TriggerInfo | null>(null);

  // Attempt chain tracking
  const [lastAttemptId, setLastAttemptId] = useState<number | null>(null);

  const sessionId = useRef<string>(uuidv4());
  const previousContent = useRef<string>(files[currentFile]);

  const API_URL = 'http://localhost:8000';

  // ---------------------------------------------------------------------------
  // Event Logging
  // ---------------------------------------------------------------------------

  const logEvent = useCallback((
    eventType: SessionLog['event_type'],
    fileName: string | null = null,
    trigger: TriggerInfo | null = null,
    executionResult: SessionLog['execution_result'] = null
  ) => {
    const entry: SessionLog = {
      timestamp: new Date().toISOString(),
      event_type: eventType,
      file_name: fileName,
      trigger: trigger,
      execution_result: executionResult,
    };
    setSessionLogs(prev => [...prev, entry]);
  }, []);

  // ---------------------------------------------------------------------------
  // Trigger Management (Phase 2: Confirmed Intent Capture)
  // ---------------------------------------------------------------------------

  const setTrigger = useCallback((
    type: TriggerInfo['type'],
    file: string | null,
    line: number | null,
    message: string | null
  ) => {
    const newTrigger: TriggerInfo = { type, file, line, message };
    setActiveTrigger(newTrigger);
    logEvent('TRIGGER_SET', file, newTrigger);
  }, [logEvent]);

  const clearTrigger = useCallback(() => {
    setActiveTrigger(null);
    logEvent('TRIGGER_CLEAR', null);
  }, [logEvent]);

  // Handle clicking on error line in terminal (sets trigger)
  const handleErrorLineClick = useCallback((stackTrace: StackTraceInfo) => {
    setTrigger(
      'STACK_TRACE_LINE',
      stackTrace.file_name,
      stackTrace.line_number,
      `${stackTrace.error_type}: ${stackTrace.error_message}`
    );

    // Navigate to the error file if different
    if (stackTrace.file_name && stackTrace.file_name !== currentFile) {
      if (files[stackTrace.file_name]) {
        setCurrentFile(stackTrace.file_name);
      }
    }
  }, [currentFile, files, setTrigger]);

  // Handle manual line selection in editor
  const handleEditorLineSelect = useCallback((lineNumber: number) => {
    setTrigger(
      'MANUAL_SELECTION',
      currentFile,
      lineNumber,
      null
    );
  }, [currentFile, setTrigger]);

  // ---------------------------------------------------------------------------
  // File Operations
  // ---------------------------------------------------------------------------

  const handleFileSwitch = useCallback((filename: string) => {
    if (filename !== currentFile) {
      logEvent('FILE_SWITCH', filename);
      setCurrentFile(filename);
      previousContent.current = files[filename];
    }
  }, [currentFile, files, logEvent]);

  const handleEditorChange = useCallback((value: string | undefined) => {
    if (value === undefined) return;

    setFiles(prev => ({
      ...prev,
      [currentFile]: value,
    }));
  }, [currentFile]);

  // Save handler (Ctrl+S)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        const currentContent = files[currentFile];
        if (currentContent !== previousContent.current) {
          logEvent('FILE_EDIT', currentFile);
          previousContent.current = currentContent;
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentFile, files, logEvent]);

  // ---------------------------------------------------------------------------
  // Code Execution (Phase 2: Rich Payload)
  // ---------------------------------------------------------------------------

  const handleRun = useCallback(async () => {
    setIsRunning(true);
    setTerminalOutput('Running...\n');

    try {
      // Build rich payload with trigger info
      const payload = {
        scenario_id: 'login_debug',
        files: files,
        trigger: activeTrigger ? {
          type: activeTrigger.type,
          file: activeTrigger.file,
          line: activeTrigger.line,
          message: activeTrigger.message,
        } : null,
        previous_attempt_id: lastAttemptId,
        success_conditions: {
          stdout_contains: ['LOGIN SUCCESS'],
          stdout_not_contains: ['LOGIN FAILED', 'ERROR'],
          exit_code: 0,
        },
      };

      const response = await fetch(`${API_URL}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const result: ExecutionResult = await response.json();
      setLastResult(result);
      setLastAttemptId(result.attempt_id);

      // Format terminal output
      let output = '';
      if (result.stdout) output += result.stdout;
      if (result.stderr) output += '\n[stderr]\n' + result.stderr;
      output += `\n\n--- Attempt #${result.attempt_id} | Exit: ${result.exit_code} ---`;
      output += `\nOutcome: ${result.outcome}`;
      if (result.failure_category) {
        output += ` | Category: ${result.failure_category}`;
      }
      output += `\nIntent Confidence: ${(result.intent_confidence * 100).toFixed(0)}%`;

      setTerminalOutput(output);

      // Log the run event
      logEvent('RUN_SUBMIT', currentFile, activeTrigger, {
        outcome: result.outcome,
        failure_category: result.failure_category,
        intent_confidence: result.intent_confidence,
      });

      // Clear trigger after successful submission
      if (activeTrigger) {
        clearTrigger();
      }

    } catch (error) {
      setTerminalOutput(`Error: ${error}`);
    } finally {
      setIsRunning(false);
    }
  }, [files, activeTrigger, lastAttemptId, currentFile, logEvent, clearTrigger]);

  // ---------------------------------------------------------------------------
  // Derived State
  // ---------------------------------------------------------------------------

  const parsedStackTrace = lastResult?.stderr ? parseStackTrace(lastResult.stderr) : null;
  const errorFile = parsedStackTrace?.file_name || null;

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div style={styles.container}>
      {/* Header */}
      <div style={styles.header}>
        <span style={styles.title}>Debug Gym Sandbox v2</span>
        <div style={styles.headerRight}>
          {/* Active Trigger Indicator */}
          <div style={{
            ...styles.triggerIndicator,
            ...(activeTrigger ? styles.triggerActive : {}),
          }}>
            {activeTrigger ? (
              <>
                <span>Trigger: {activeTrigger.file}:{activeTrigger.line}</span>
                <button style={styles.clearTriggerBtn} onClick={clearTrigger}>
                  ✕
                </button>
              </>
            ) : (
              <span style={{ color: '#888' }}>No trigger set</span>
            )}
          </div>

          <button
            style={{
              ...styles.runButton,
              opacity: isRunning ? 0.6 : 1,
            }}
            onClick={handleRun}
            disabled={isRunning}
          >
            {isRunning ? 'Running...' : 'Run'}
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div style={styles.main}>
        {/* File Explorer */}
        <div style={styles.sidebar}>
          <div style={styles.sidebarHeader}>Explorer</div>
          {Object.keys(files).map(filename => (
            <div
              key={filename}
              style={{
                ...styles.fileItem,
                backgroundColor: filename === currentFile ? '#37373d' : 'transparent',
                color: filename === errorFile ? '#f48771' : '#d4d4d4',
              }}
              onClick={() => handleFileSwitch(filename)}
            >
              {filename}
              {filename === errorFile && <span style={{ marginLeft: '5px' }}>⚠</span>}
            </div>
          ))}
        </div>

        {/* Editor */}
        <div style={styles.editorContainer}>
          <div style={styles.editorTab}>
            <span>{currentFile}</span>
            {activeTrigger?.file === currentFile && activeTrigger?.line && (
              <span style={{ color: '#ffcc00', fontSize: '11px' }}>
                Trigger at line {activeTrigger.line}
              </span>
            )}
          </div>
          <Editor
            height="calc(100% - 35px)"
            language={currentFile.endsWith('.json') ? 'json' : 'python'}
            theme="vs-dark"
            value={files[currentFile]}
            onChange={handleEditorChange}
            onMount={(editor) => {
              // Add click handler for manual line selection
              editor.onMouseDown((e:any) => {
                if (e.target.position && e.event.ctrlKey) {
                  handleEditorLineSelect(e.target.position.lineNumber);
                }
              });
            }}
            options={{
              minimap: { enabled: false },
              fontSize: 14,
              lineNumbers: 'on',
              scrollBeyondLastLine: false,
              automaticLayout: true,
              glyphMargin: true,
            }}
          />
        </div>

        {/* Event Log Panel */}
        <div style={styles.logPanel}>
          <div style={styles.sidebarHeader}>Event Log</div>
          {sessionLogs.slice(-25).reverse().map((log, idx) => (
            <div key={idx} style={styles.logEntry}>
              <div style={{ color: '#888', marginBottom: '3px' }}>
                {new Date(log.timestamp).toLocaleTimeString()}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexWrap: 'wrap' }}>
                <span style={{
                  ...styles.statusBadge,
                  backgroundColor:
                    log.event_type === 'RUN_SUBMIT' ? '#0e639c' :
                    log.event_type === 'FILE_EDIT' ? '#4ec9b0' :
                    log.event_type === 'TRIGGER_SET' ? '#ffcc00' :
                    log.event_type === 'TRIGGER_CLEAR' ? '#666' : '#888',
                  color: log.event_type === 'TRIGGER_SET' ? '#000' : '#fff',
                }}>
                  {log.event_type}
                </span>
                {log.file_name && <span>{log.file_name}</span>}
              </div>
              {log.trigger && (
                <div style={{ marginTop: '3px', color: '#ffcc00', fontSize: '10px' }}>
                  {log.trigger.file}:{log.trigger.line}
                </div>
              )}
              {log.execution_result && (
                <div style={{
                  marginTop: '3px',
                  color: log.execution_result.outcome === 'SUCCESS' ? '#4ec9b0' :
                         log.execution_result.outcome === 'PARTIAL' ? '#ffcc00' : '#f48771',
                }}>
                  {log.execution_result.outcome}
                  {log.execution_result.failure_category && ` (${log.execution_result.failure_category})`}
                  <span style={{ color: '#888', marginLeft: '5px' }}>
                    {(log.execution_result.intent_confidence * 100).toFixed(0)}%
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Terminal */}
      <div style={styles.terminal}>
        <div style={styles.terminalHeader}>
          <span>Terminal</span>
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            {lastResult && (
              <>
                <span style={{
                  ...styles.statusBadge,
                  backgroundColor:
                    lastResult.outcome === 'SUCCESS' ? '#4ec9b0' :
                    lastResult.outcome === 'PARTIAL' ? '#ffcc00' : '#f48771',
                  color: '#000',
                }}>
                  {lastResult.outcome}
                </span>
                {lastResult.failure_category && (
                  <span style={{ fontSize: '11px', color: '#888' }}>
                    {lastResult.failure_category}
                  </span>
                )}
              </>
            )}
          </div>
        </div>

        {/* Clickable Error Line */}
        {parsedStackTrace && (
          <div
            style={styles.errorLine}
            onClick={() => handleErrorLineClick(parsedStackTrace)}
            title="Click to set as trigger"
          >
            <span>
              {parsedStackTrace.error_type}: {parsedStackTrace.error_message}
            </span>
            <span style={{ color: '#888', fontSize: '11px' }}>
              {parsedStackTrace.file_name}:{parsedStackTrace.line_number} (click to trigger)
            </span>
          </div>
        )}

        <div style={styles.terminalOutput}>
          {terminalOutput || 'Click "Run" to execute the code. Ctrl+Click on a line to set manual trigger.'}
        </div>

        {/* Diagnosis Panel */}
        {lastResult && lastResult.diagnosis && (
          <div style={styles.diagnosisPanel}>
            <strong>Diagnosis:</strong> {lastResult.diagnosis}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
