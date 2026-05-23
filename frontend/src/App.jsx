import React, { useState, useEffect, useRef } from 'react'
import { 
  Play, 
  Cpu, 
  Smartphone, 
  UploadCloud, 
  CheckCircle2, 
  XCircle, 
  AlertTriangle, 
  FileText, 
  Terminal, 
  Layout, 
  Activity,
  Layers,
  Database,
  ArrowRight
} from 'lucide-react'

const API_BASE = 'http://localhost:8000'

function App() {
  // Device lists & selection
  const [devices, setDevices] = useState([])
  const [selectedDevice, setSelectedDevice] = useState(null)
  
  // APK File state
  const [apkFile, setApkFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  
  // Execution states
  const [running, setRunning] = useState(false)
  const [activeRunId, setActiveRunId] = useState(null)
  const [logs, setLogs] = useState([])
  const [simulatedMode, setSimulatedMode] = useState(true)

  // Reports state
  const [reports, setReports] = useState([])
  const [selectedReportId, setSelectedReportId] = useState(null)
  const [selectedReport, setSelectedReport] = useState(null)
  const [activeTab, setActiveTab] = useState('visual') // 'visual' | 'crashes' | 'logcat'

  const terminalEndRef = useRef(null)

  // Fetch devices and reports on mount
  useEffect(() => {
    fetchDevices()
    fetchReports()
    
    // Poll devices every 10 seconds
    const interval = setInterval(fetchDevices, 10000)
    return () => clearInterval(interval)
  }, [])

  // Auto-scroll terminal logs
  useEffect(() => {
    if (terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [logs])

  // Poll status of active run
  useEffect(() => {
    let statusInterval
    if (running && activeRunId) {
      statusInterval = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/api/status/${activeRunId}`)
          if (!res.ok) return
          const data = await res.json()
          
          if (data.log_preview) {
            setLogs(data.log_preview)
          }
          
          if (data.status === 'completed' || data.status === 'failed') {
            setRunning(false)
            fetchReports()
            fetchDevices()
            // Select completed report
            setSelectedReportId(activeRunId)
            fetchReportDetails(activeRunId)
          }
        } catch (err) {
          console.error("Error polling run status:", err)
        }
      }, 1500)
    }
    return () => {
      if (statusInterval) clearInterval(statusInterval)
    }
  }, [running, activeRunId])

  const fetchDevices = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/devices`)
      if (!res.ok) return
      const data = await res.json()
      setDevices(data.devices || [])
      if (data.devices && data.devices.length > 0 && !selectedDevice) {
        setSelectedDevice(data.devices[0].id)
      }
    } catch (err) {
      console.error("Error fetching devices:", err)
    }
  }

  const fetchReports = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/reports`)
      if (!res.ok) return
      const data = await res.json()
      setReports(data.reports || [])
    } catch (err) {
      console.error("Error fetching reports:", err)
    }
  }

  const fetchReportDetails = async (id) => {
    try {
      const res = await fetch(`${API_BASE}/api/reports/${id}`)
      if (!res.ok) return
      const data = await res.json()
      setSelectedReport(data)
    } catch (err) {
      console.error("Error fetching report details:", err)
    }
  }

  // Handle report selection from sidebar
  const handleSelectReport = (id) => {
    setSelectedReportId(id)
    fetchReportDetails(id)
  }

  // File drag & drop handlers
  const handleDragOver = (e) => {
    e.preventDefault()
    setDragOver(true)
  }

  const handleDragLeave = () => {
    setDragOver(false)
  }

  const handleDrop = async (e) => {
    e.preventDefault()
    setDragOver(false)
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      uploadFile(e.dataTransfer.files[0])
    }
  }

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      uploadFile(e.target.files[0])
    }
  }

  const uploadFile = async (file) => {
    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)
    
    try {
      const res = await fetch(`${API_BASE}/api/upload-apk`, {
        method: 'POST',
        body: formData
      })
      if (!res.ok) throw new Error("Upload failed")
      const data = await res.json()
      setApkFile(data)
      setLogs(prev => [...prev, `[INFO] APK uploaded successfully: ${data.filename} (${(data.size / (1024 * 1024)).toFixed(2)} MB)`])
    } catch (err) {
      setLogs(prev => [...prev, `[ERROR] Failed uploading file: ${err.message}`])
    } finally {
      setUploading(false)
    }
  }

  // Start test run
  const handleRunTest = async () => {
    if (!apkFile || !selectedDevice) return
    
    setRunning(true)
    setLogs([`[INFO] Queueing test run on device: ${selectedDevice}...`])
    
    try {
      const res = await fetch(`${API_BASE}/api/run-test`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          apk_path: apkFile.filepath,
          device_id: selectedDevice,
          simulated: simulatedMode
        })
      })
      
      if (!res.ok) throw new Error("Could not start test run")
      const data = await res.json()
      setActiveRunId(data.run_id)
      setLogs(prev => [...prev, `[INFO] Test Run started successfully. Run ID: ${data.run_id}`])
    } catch (err) {
      setLogs(prev => [...prev, `[ERROR] Failed to start test: ${err.message}`])
      setRunning(false)
    }
  }

  // Statistics calculation for overview banner
  const totalCrashes = reports.reduce((acc, curr) => acc + (curr.crashes || 0), 0)
  const totalAds = reports.reduce((acc, curr) => acc + (curr.ads_detected || 0), 0)
  const avgPassRate = reports.length > 0 
    ? (reports.reduce((acc, curr) => acc + (curr.pass_rate || 0), 0) / reports.length).toFixed(1)
    : '0.0'

  return (
    <div className="dashboard-layout">
      {/* Header */}
      <header className="app-header">
        <div className="logo-section">
          <h1>🤖 QA-Pilot AI</h1>
          <p>Autonomous Android QA Testing & Screen Analysis Hub</p>
        </div>
        <div className="header-status">
          <span className="badge-status passed" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div className="pulse-indicator" /> System Online
          </span>
          <span className="device-type-badge">FastAPI Endpoint: {API_BASE}</span>
        </div>
      </header>

      {/* Metrics Row */}
      <section className="metrics-grid">
        <div className="metric-card">
          <div className="metric-info">
            <h3>Avg Pass Rate</h3>
            <div className="value">{avgPassRate}%</div>
          </div>
          <div className="metric-icon icon-green">
            <CheckCircle2 size={24} />
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-info">
            <h3>Total Test Runs</h3>
            <div className="value">{reports.length} Runs</div>
          </div>
          <div className="metric-icon icon-purple">
            <Activity size={24} />
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-info">
            <h3>Crashes Captured</h3>
            <div className="value" style={{ color: totalCrashes > 0 ? '#ef4444' : '#f8fafc' }}>
              {totalCrashes}
            </div>
          </div>
          <div className="metric-icon icon-red">
            <XCircle size={24} />
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-info">
            <h3>Advertisements Flagged</h3>
            <div className="value" style={{ color: totalAds > 0 ? '#f59e0b' : '#f8fafc' }}>
              {totalAds}
            </div>
          </div>
          <div className="metric-icon icon-yellow">
            <AlertTriangle size={24} />
          </div>
        </div>
      </section>

      {/* Control Grid */}
      <section className="control-grid">
        {/* Left panel: Upload and devices config */}
        <div className="glass-panel">
          <h2 className="panel-title">
            <Layers size={18} /> Test Launchpad
          </h2>
          
          {/* APK Upload Zone */}
          <div 
            className="file-upload-zone"
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => document.getElementById('apk-input').click()}
            style={{ 
              borderColor: dragOver ? 'var(--primary)' : 'rgba(99, 102, 241, 0.3)',
              backgroundColor: dragOver ? 'rgba(99, 102, 241, 0.05)' : 'rgba(99, 102, 241, 0.02)'
            }}
          >
            <UploadCloud size={32} color="var(--primary)" />
            <p>Drag & Drop Android APK/ZIP file here or <strong>Browse files</strong></p>
            <input 
              type="file" 
              id="apk-input" 
              accept=".apk,.zip" 
              onChange={handleFileChange} 
              style={{ display: 'none' }} 
            />
            {uploading && <span className="device-type-badge">Uploading package...</span>}
          </div>

          {/* Upload Success Banner */}
          {apkFile && (
            <div className="upload-success-badge">
              <CheckCircle2 size={16} />
              <div>
                <strong>Package Loaded:</strong> {apkFile.filename} <br/>
                <span style={{ fontSize: '11px', opacity: 0.8 }}>Path: {apkFile.filepath.substring(0, 40)}...</span>
              </div>
            </div>
          )}

          {/* Devices selector */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>Select Active Test Device</span>
            <div className="devices-list">
              {devices.length === 0 ? (
                <div style={{ padding: '10px', fontSize: '13px', color: 'var(--text-muted)' }}>Searching for devices...</div>
              ) : (
                devices.map(device => (
                  <div 
                    key={device.id} 
                    className={`device-item ${selectedDevice === device.id ? 'selected' : ''}`}
                    onClick={() => setSelectedDevice(device.id)}
                  >
                    <div className="device-info-row">
                      <Smartphone size={18} color={selectedDevice === device.id ? 'var(--primary)' : 'var(--text-secondary)'} />
                      <div>
                        <div className="device-name">{device.model}</div>
                        <div className="device-serial">{device.id}</div>
                      </div>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="device-type-badge">{device.type}</span>
                      <div className={`device-status-dot ${device.status === 'device' ? 'online' : 'offline'}`} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Engine Parameters */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(255,255,255,0.02)', padding: '12px 18px', borderRadius: '10px', border: '1px solid var(--border-glass)' }}>
            <div>
              <div style={{ fontSize: '13px', fontWeight: '600' }}>Simulation Fallback Mode</div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Fakes graphics and Android logs if SDK is missing</div>
            </div>
            <input 
              type="checkbox" 
              checked={simulatedMode} 
              onChange={(e) => setSimulatedMode(e.target.checked)} 
              style={{ width: '18px', height: '18px', cursor: 'pointer', accentColor: 'var(--primary)' }}
            />
          </div>

          {/* Run Action Button */}
          <button 
            className="btn-primary" 
            onClick={handleRunTest} 
            disabled={!apkFile || !selectedDevice || running}
          >
            {running ? (
              <>
                <Activity size={18} className="spin" /> Automation Running...
              </>
            ) : (
              <>
                <Play size={18} fill="currentColor" /> Start Automation Suite
              </>
            )}
          </button>
        </div>

        {/* Right panel: Terminal logger console */}
        <div className="glass-panel" style={{ height: '100%' }}>
          <h2 className="panel-title">
            <Terminal size={18} /> Live Execution Terminal
          </h2>
          
          <div className="terminal-console">
            {logs.length === 0 ? (
              <div style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>Terminal idle. Select APK and click "Start Automation Suite" to stream records.</div>
            ) : (
              logs.map((line, idx) => {
                let cls = ''
                if (line.includes('[ERROR]') || line.includes('FATAL EXCEPTION') || line.includes('E AndroidRuntime')) {
                  cls = 'error'
                } else if (line.includes('[WARNING]') || line.includes('W ') || line.includes('AD DETECTED')) {
                  cls = 'warning'
                } else if (line.includes('[SUCCESS]') || line.includes('passed') || line.includes('completed')) {
                  cls = 'success'
                } else if (line.includes('[INFO]') || line.includes('I ')) {
                  cls = 'info'
                }
                return (
                  <div key={idx} className={`terminal-line ${cls}`}>
                    {line}
                  </div>
                )
              })
            )}
            <div ref={terminalEndRef} />
          </div>
          
          <div style={{ fontSize: '11px', color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between' }}>
            <span>Stdout captured automatically</span>
            {running && <span style={{ color: 'var(--accent)', animation: 'pulse-pink 1.5s infinite' }}>● Polling Active...</span>}
          </div>
        </div>
      </section>

      {/* Reports Explorer */}
      <section className="glass-panel">
        <h2 className="panel-title">
          <Database size={18} /> Historic Reports Browser
        </h2>
        
        {reports.length === 0 ? (
          <div className="empty-placeholder">
            <FileText size={48} color="var(--text-muted)" style={{ margin: '0 auto' }} />
            <p>No historical QA reports are stored in backend database folder yet.</p>
          </div>
        ) : (
          <div className="reports-layout">
            {/* Sidebar list */}
            <div className="reports-sidebar">
              {reports.map(report => (
                <div 
                  key={report.id}
                  className={`report-item-card ${selectedReportId === report.id ? 'active' : ''}`}
                  onClick={() => handleSelectReport(report.id)}
                >
                  <div className="report-item-header">
                    <span className="report-item-title">{report.apk_name}</span>
                    <span className={`report-badge ${report.status === 'passed' ? 'pass' : 'fail'}`}>
                      {report.status.toUpperCase()}
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="report-item-time">{new Date(report.timestamp).toLocaleString()}</span>
                    <span className="device-type-badge" style={{ fontSize: '9px' }}>{report.device}</span>
                  </div>
                  <div className="report-item-stats">
                    <span>Pass: <strong>{report.pass_rate}%</strong></span>
                    <span>Crashes: <strong style={{ color: report.crashes > 0 ? 'var(--danger)' : '' }}>{report.crashes}</strong></span>
                    <span>Ads: <strong style={{ color: report.ads_detected > 0 ? 'var(--warning)' : '' }}>{report.ads_detected}</strong></span>
                  </div>
                </div>
              ))}
            </div>

            {/* Main detail browser */}
            <div className="report-details-container">
              {selectedReport ? (
                <>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-glass)', paddingBottom: '15px' }}>
                    <div>
                      <h3 style={{ fontSize: '20px', fontWeight: 700 }}>Run: {selectedReport.id}</h3>
                      <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                        Tested APK: <strong>{selectedReport.apk_name}</strong> on Device: <strong>{selectedReport.device}</strong>
                      </div>
                    </div>
                    <a 
                      href={`${API_BASE}/reports/report_${selectedReport.id}.html`} 
                      target="_blank" 
                      rel="noreferrer"
                      className="btn-primary" 
                      style={{ padding: '8px 16px', fontSize: '13px' }}
                    >
                      Open Full HTML <ArrowRight size={14} />
                    </a>
                  </div>

                  {/* Tabs */}
                  <div className="tabs-row">
                    <button 
                      className={`tab-btn ${activeTab === 'visual' ? 'active' : ''}`}
                      onClick={() => setActiveTab('visual')}
                    >
                      Visual QA Steps ({selectedReport.steps?.length || 0})
                    </button>
                    <button 
                      className={`tab-btn ${activeTab === 'crashes' ? 'active' : ''}`}
                      onClick={() => setActiveTab('crashes')}
                    >
                      Exceptions & Crashes ({selectedReport.crashes?.length || 0})
                    </button>
                    <button 
                      className={`tab-btn ${activeTab === 'logcat' ? 'active' : ''}`}
                      onClick={() => setActiveTab('logcat')}
                    >
                      ADB Logcat Output
                    </button>
                  </div>

                  {/* Tab Contents: Visual Steps */}
                  {activeTab === 'visual' && (
                    <div className="step-details-stack">
                      {selectedReport.steps?.map((step) => (
                        <div key={step.step_number} className="step-card-panel">
                          <div className="step-card-header">
                            <span className="step-card-title">Step {step.step_number}: {step.step_name}</span>
                            <span className={`badge-status ${step.status}`}>
                              {step.status.toUpperCase()}
                            </span>
                          </div>
                          
                          <div className="step-card-desc">{step.description}</div>
                          
                          <div className="step-card-stats">
                            <span>Visual Similarity: <strong>{(step.similarity_score * 100).toFixed(1)}%</strong></span>
                            <span>UI Anomalies: <strong>{step.layout_anomalies?.length || 0}</strong></span>
                            <span>Ads Flagged: <strong>{step.ads_detected?.length || 0}</strong></span>
                          </div>

                          {/* Anomalies alert */}
                          {step.layout_anomalies && step.layout_anomalies.length > 0 && (
                            <div className="anomaly-alert">
                              <strong>Visual Layout Anomalies Detected by OpenCV comparison:</strong>
                              <ul>
                                {step.layout_anomalies.map((anom) => (
                                  <li key={anom.anomaly_id}>
                                    Severity: {anom.severity.toUpperCase()} | Coordinate Area: {anom.x},{anom.y} (size {anom.width}x{anom.height})
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}

                          {/* Ads alert */}
                          {step.ads_detected && step.ads_detected.length > 0 && (
                            <div className="ad-alert">
                              <strong>Commercial Ad Frames Identified:</strong>
                              <ul>
                                {step.ads_detected.map((ad, idx) => (
                                  <li key={idx}>
                                    Type: {ad.type.toUpperCase()} | Content: "{ad.text_content}" (Confidence: {(ad.confidence * 100).toFixed(0)}%)
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}

                          {/* Screenshots */}
                          <div className="step-card-screenshots">
                            <div className="screenshot-container">
                              <div className="screenshot-label">Expected Layout (Baseline)</div>
                              <img src={`${API_BASE}${step.baseline_image}`} alt="Expected" />
                            </div>
                            <div className="screenshot-container">
                              <div className="screenshot-label">Actual Captured Layout</div>
                              <img src={`${API_BASE}${step.actual_image}`} alt="Actual" />
                            </div>
                            {step.diff_image && (
                              <div className="screenshot-container" style={{ borderColor: 'rgba(239, 68, 68, 0.3)' }}>
                                <div className="screenshot-label" style={{ color: 'var(--danger)' }}>OpenCV Annotated Diff</div>
                                <img src={`${API_BASE}${step.diff_image}`} alt="Visual Diff" />
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Tab Contents: Crashes */}
                  {activeTab === 'crashes' && (
                    <div className="crashes-list">
                      {selectedReport.crashes && selectedReport.crashes.length > 0 ? (
                        selectedReport.crashes.map((crash, idx) => (
                          <div key={idx} className="crash-card-item">
                            <div className="crash-card-header">
                              <AlertTriangle size={18} /> {crash.error_type}
                            </div>
                            <div className="crash-card-meta">
                              <span>Thread: <strong>{crash.thread}</strong></span>
                              <span>Process ID (PID): <strong>{crash.pid}</strong></span>
                              <span>Logged at: <strong>{crash.timestamp}</strong></span>
                            </div>
                            <div className="crash-card-message">
                              {crash.error_msg}
                            </div>
                            {crash.stack_trace && crash.stack_trace.length > 0 && (
                              <div className="crash-card-trace">
                                {crash.stack_trace.map((traceLine, traceIdx) => (
                                  <div key={traceIdx}>{traceLine}</div>
                                ))}
                              </div>
                            )}
                          </div>
                        ))
                      ) : (
                        <div className="empty-placeholder">
                          <CheckCircle2 size={48} color="var(--success)" style={{ margin: '0 auto' }} />
                          <p>No crash stack traces were detected during this run.</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Tab Contents: Raw Logcat */}
                  {activeTab === 'logcat' && (
                    <div className="glass-panel" style={{ padding: '0', background: 'transparent' }}>
                      {selectedReport.logcat_path ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                          <div style={{ fontSize: '13px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span>Complete raw Logcat stream stored at server:</span>
                            <a 
                              href={`${API_BASE}${selectedReport.logcat_path}`} 
                              target="_blank" 
                              rel="noreferrer"
                              style={{ color: 'var(--primary)', textDecoration: 'underline' }}
                            >
                              Download Logcat File
                            </a>
                          </div>
                          
                          {/* We display a link and a quick preview */}
                          <iframe 
                            src={`${API_BASE}${selectedReport.logcat_path}`}
                            style={{ 
                              width: '100%', 
                              height: '450px', 
                              border: '1px solid var(--border-glass)', 
                              borderRadius: '8px', 
                              background: '#040711',
                              color: '#c9d1d9',
                              fontFamily: 'var(--font-mono)' 
                            }}
                            title="Logcat Viewer"
                          />
                        </div>
                      ) : (
                        <div className="empty-placeholder">Logcat file not available.</div>
                      )}
                    </div>
                  )}
                </>
              ) : (
                <div className="empty-placeholder" style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
                  <Layout size={48} color="var(--text-muted)" style={{ margin: '0 auto' }} />
                  <p>Select a report from the sidebar list to investigate automation findings.</p>
                </div>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  )
}

export default App
