import React, { useState, useCallback, useRef, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { v4 as uuidv4 } from 'uuid';

// ============ Types ============

interface SessionLog {
  timestamp: string;
  event_type: 'FILE_EDIT' | 'FILE_SWITCH' | 'RUN_SUBMIT';
  file_name: string | null;
  diff: string | null;
  execution_result: {
    pass: boolean | null;
    error_type: string | null;
  } | null;
}

interface ExecutionResult {
  stdout: string;
  stderr: string;
  exit_code: number;
  passed: boolean | null;
  stack_trace: {
    error_type: string;
    error_message: string;
    file_name: string | null;
    line_number: number | null;
  } | null;
  execution_time_ms: number;
}

interface FilesState {
  [filename: string]: string;
}

// ============ Initial Scenario ============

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

// ============ Styles ============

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
  },
  terminal: {
    height: '200px',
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
    width: '250px',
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
};

// ============ App Component ============

function App() {
  const [files, setFiles] = useState<FilesState>(INITIAL_FILES);
  const [currentFile, setCurrentFile] = useState<string>('main.py');
  const [sessionLogs, setSessionLogs] = useState<SessionLog[]>([]);
  const [terminalOutput, setTerminalOutput] = useState<string>('');
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [lastResult, setLastResult] = useState<ExecutionResult | null>(null);

  const sessionId = useRef<string>(uuidv4());
  const previousContent = useRef<string>(files[currentFile]);

  const API_URL = 'http://localhost:8000';

  // Log event helper
  const logEvent = useCallback((
    eventType: SessionLog['event_type'],
    fileName: string | null = null,
    diff: string | null = null,
    executionResult: SessionLog['execution_result'] = null
  ) => {
    const entry: SessionLog = {
      timestamp: new Date().toISOString(),
      event_type: eventType,
      file_name: fileName,
      diff: diff,
      execution_result: executionResult,
    };
    setSessionLogs(prev => [...prev, entry]);
  }, []);

  // File switch handler
  const handleFileSwitch = useCallback((filename: string) => {
    if (filename !== currentFile) {
      logEvent('FILE_SWITCH', filename);
      setCurrentFile(filename);
      previousContent.current = files[filename];
    }
  }, [currentFile, files, logEvent]);

  // Editor change handler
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
          const diff = `Changed ${currentFile}`;
          logEvent('FILE_EDIT', currentFile, diff);
          previousContent.current = currentContent;
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentFile, files, logEvent]);

  // Run code handler
  const handleRun = useCallback(async () => {
    setIsRunning(true);
    setTerminalOutput('Running...\n');

    try {
      const response = await fetch(`${API_URL}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          files: files,
          run_command: 'python main.py',
          action_metadata: {
            session_id: sessionId.current,
            event_type: 'RUN_SUBMIT',
            trigger_file: currentFile,
          },
          success_conditions: {
            must_contain: ['LOGIN SUCCESS'],
            must_not_contain: ['LOGIN FAILED', 'ERROR'],
          },
        }),
      });

      const result: ExecutionResult = await response.json();
      setLastResult(result);

      // Format terminal output
      let output = '';
      if (result.stdout) output += result.stdout;
      if (result.stderr) output += '\n[stderr]\n' + result.stderr;
      output += `\n\n--- Exit code: ${result.exit_code} | Time: ${result.execution_time_ms}ms ---`;
      if (result.passed !== null) {
        output += `\nResult: ${result.passed ? 'PASS' : 'FAIL'}`;
      }

      setTerminalOutput(output);

      // Log the run event
      logEvent('RUN_SUBMIT', currentFile, null, {
        pass: result.passed,
        error_type: result.stack_trace?.error_type || null,
      });

    } catch (error) {
      setTerminalOutput(`Error: ${error}`);
    } finally {
      setIsRunning(false);
    }
  }, [files, currentFile, logEvent]);

  // Get error line for highlighting
  const errorLine = lastResult?.stack_trace?.line_number || null;
  const errorFile = lastResult?.stack_trace?.file_name || null;

  return (
    <div style={styles.container}>
      {/* Header */}
      <div style={styles.header}>
        <span style={styles.title}>Debug Gym Sandbox</span>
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
            </div>
          ))}
        </div>

        {/* Editor */}
        <div style={styles.editorContainer}>
          <div style={styles.editorTab}>{currentFile}</div>
          <Editor
            height="calc(100% - 35px)"
            language={currentFile.endsWith('.json') ? 'json' : 'python'}
            theme="vs-dark"
            value={files[currentFile]}
            onChange={handleEditorChange}
            options={{
              minimap: { enabled: false },
              fontSize: 14,
              lineNumbers: 'on',
              scrollBeyondLastLine: false,
              automaticLayout: true,
            }}
          />
        </div>

        {/* Event Log Panel */}
        <div style={styles.logPanel}>
          <div style={styles.sidebarHeader}>Event Log</div>
          {sessionLogs.slice(-20).reverse().map((log, idx) => (
            <div key={idx} style={styles.logEntry}>
              <div style={{ color: '#888', marginBottom: '3px' }}>
                {new Date(log.timestamp).toLocaleTimeString()}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <span style={{
                  ...styles.statusBadge,
                  backgroundColor:
                    log.event_type === 'RUN_SUBMIT' ? '#0e639c' :
                    log.event_type === 'FILE_EDIT' ? '#4ec9b0' : '#888',
                }}>
                  {log.event_type}
                </span>
                {log.file_name && <span>{log.file_name}</span>}
              </div>
              {log.execution_result && (
                <div style={{
                  marginTop: '3px',
                  color: log.execution_result.pass ? '#4ec9b0' : '#f48771',
                }}>
                  {log.execution_result.pass ? 'PASS' : 'FAIL'}
                  {log.execution_result.error_type && ` (${log.execution_result.error_type})`}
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
          {lastResult && (
            <span style={{
              ...styles.statusBadge,
              backgroundColor: lastResult.passed ? '#4ec9b0' : '#f48771',
              color: '#000',
            }}>
              {lastResult.passed ? 'PASS' : 'FAIL'}
            </span>
          )}
        </div>
        <div style={styles.terminalOutput}>
          {terminalOutput || 'Click "Run" to execute the code.'}
        </div>
      </div>
    </div>
  );
}

export default App;
