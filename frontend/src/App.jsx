import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import OverviewPage from './pages/OverviewPage';
import QuantumDriftPage from './pages/QuantumDriftPage';
import ExperimentsPage from './pages/ExperimentsPage';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [status, setStatus] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [isBackendConnected, setIsBackendConnected] = useState(true);

  const [datasetType, setDatasetType] = useState('flask_telemetry');
  const [activeFile, setActiveFile] = useState(null);
  const [speedMs, setSpeedMs] = useState(250);
  const [threshold, setThreshold] = useState(0.35);

  const fetchState = async () => {
    try {
      const [statusRes, metricsRes] = await Promise.all([
        fetch('/api/status'),
        fetch('/api/metrics')
      ]);

      if (statusRes.ok && metricsRes.ok) {
        const statusData = await statusRes.json();
        const metricsData = await metricsRes.json();

        setStatus(statusData);
        setMetrics(metricsData);
        setIsBackendConnected(true);

        if (statusData.dataset_type) setDatasetType(statusData.dataset_type);
        if (statusData.active_file) setActiveFile(statusData.active_file);
        if (statusData.speed_ms) setSpeedMs(statusData.speed_ms);
        if (statusData.drift_threshold) setThreshold(statusData.drift_threshold);
      } else {
        setIsBackendConnected(false);
      }
    } catch (err) {
      setIsBackendConnected(false);
    }
  };

  useEffect(() => {
    fetchState();
    const interval = setInterval(fetchState, 800);
    return () => clearInterval(interval);
  }, []);

  const handleStart = async () => {
    try {
      const res = await fetch('/api/simulation/start', { method: 'POST' });
      if (!res.ok) throw new Error('Start failed');
      await fetchState();
    } catch (err) {
      alert("⚠️ Cannot start stream: FastAPI Backend is not running on port 8000.\n\nPlease start the backend using:\npython -m uvicorn backend.app.main:app --port 8000 --reload\n\nor double-click 'start_servers.bat'.");
    }
  };

  const handleStop = async () => {
    try {
      await fetch('/api/simulation/stop', { method: 'POST' });
      await fetchState();
    } catch (err) {
      console.error(err);
    }
  };

  const handleReset = async () => {
    try {
      await fetch('/api/simulation/reset', { method: 'POST' });
      await fetchState();
    } catch (err) {
      console.error(err);
    }
  };

  const handleConfigChange = async (newConfig) => {
    if (newConfig.dataset_type) setDatasetType(newConfig.dataset_type);
    if (newConfig.file_name) setActiveFile(newConfig.file_name);
    if (newConfig.speed_ms) setSpeedMs(newConfig.speed_ms);
    if (newConfig.drift_threshold) setThreshold(newConfig.drift_threshold);

    try {
      await fetch('/api/simulation/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newConfig)
      });
      fetchState();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {!isBackendConnected && (
        <div style={{
          background: 'linear-gradient(90deg, #dc2626, #991b1b)',
          color: '#ffffff',
          padding: '10px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.85rem',
          fontWeight: 600,
          boxShadow: '0 2px 10px rgba(0,0,0,0.4)',
          zIndex: 9999
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>⚠️</span>
            <span>
              <strong>Backend Offline:</strong> FastAPI is not running on port 8000. Start it via:
              <code style={{ background: 'rgba(0,0,0,0.3)', padding: '2px 8px', borderRadius: '4px', marginLeft: '6px' }}>
                python -m uvicorn backend.app.main:app --port 8000 --reload
              </code>
              &nbsp;or double-click <strong>start_servers.bat</strong>
            </span>
          </div>
          <button
            onClick={fetchState}
            style={{
              background: '#fff',
              color: '#b91c1c',
              border: 'none',
              padding: '4px 12px',
              borderRadius: '6px',
              fontWeight: 700,
              cursor: 'pointer',
              fontSize: '0.8rem'
            }}
          >
            Retry Connection
          </button>
        </div>
      )}

      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        status={status}
        isBackendConnected={isBackendConnected}
        onStart={handleStart}
        onStop={handleStop}
        onReset={handleReset}
      />

      <main style={{ flex: 1 }}>
        {activeTab === 'overview' && (
          <OverviewPage
            status={status}
            metrics={metrics}
            datasetType={datasetType}
            activeFile={activeFile}
            speedMs={speedMs}
            threshold={threshold}
            onConfigChange={handleConfigChange}
          />
        )}

        {activeTab === 'quantum_drift' && (
          <QuantumDriftPage
            threshold={threshold}
            onConfigChange={handleConfigChange}
          />
        )}

        {activeTab === 'experiments' && (
          <ExperimentsPage
            threshold={threshold}
            availableFiles={status?.available_files || []}
            activeFile={activeFile}
          />
        )}
      </main>
    </div>
  );
}
