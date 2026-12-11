import React, { useState } from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend, CartesianGrid } from 'recharts';
import { Play, Layers, Award, CheckCircle, AlertOctagon, Database, FileText } from 'lucide-react';

export default function ExperimentsPage({ threshold, availableFiles = [], activeFile }) {
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [selectedDataset, setSelectedDataset] = useState('synthetic');
  const [selectedFile, setSelectedFile] = useState(activeFile || 'DDoS-Friday-no-metadata.parquet');
  const [streamLength, setStreamLength] = useState(300);

  const runAblationStudy = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/experiments/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          threshold: threshold || 0.35,
          stream_length: streamLength,
          dataset_type: selectedDataset,
          file_name: selectedDataset === 'cicids2017' ? selectedFile : null
        })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned error ${res.status}: ${res.statusText}`);
      }
      const data = await res.json();
      setResults(data);
    } catch (err) {
      console.error('Failed to run experiment:', err);
      setErrorMsg(err.message || 'Failed to connect to backend server. Make sure FastAPI backend is running on port 8000.');
    } finally {
      setLoading(false);
    }
  };

  // Format chart data if available
  const chartData = results?.modes ? [
    {
      metric: 'Detection Rate',
      'Classical Only': results.modes['Classical Only']?.detection_rate,
      'Quantum Only': results.modes['Quantum Only']?.detection_rate,
      'Hybrid 50/50': results.modes['Hybrid 50/50']?.detection_rate,
    },
    {
      metric: 'Precision',
      'Classical Only': results.modes['Classical Only']?.precision,
      'Quantum Only': results.modes['Quantum Only']?.precision,
      'Hybrid 50/50': results.modes['Hybrid 50/50']?.precision,
    },
    {
      metric: 'F1 Score',
      'Classical Only': results.modes['Classical Only']?.f1_score,
      'Quantum Only': results.modes['Quantum Only']?.f1_score,
      'Hybrid 50/50': results.modes['Hybrid 50/50']?.f1_score,
    },
    {
      metric: 'Model Accuracy',
      'Classical Only': results.modes['Classical Only']?.model_accuracy,
      'Quantum Only': results.modes['Quantum Only']?.model_accuracy,
      'Hybrid 50/50': results.modes['Hybrid 50/50']?.model_accuracy,
    }
  ] : [];

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header & Experiment Configuration */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>Experimental Benchmark & Ablation Study</h2>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
              Empirical comparative evaluation on real stream runs: Classical Only vs. Quantum Only vs. Hybrid (50/50)
            </p>
          </div>

          <button
            onClick={runAblationStudy}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px 20px',
              borderRadius: '10px',
              border: 'none',
              background: 'linear-gradient(135deg, #0284c7, #7c3aed)',
              color: '#fff',
              fontWeight: 600,
              fontSize: '0.9rem',
              cursor: loading ? 'not-allowed' : 'pointer',
              boxShadow: '0 4px 14px rgba(2,132,199,0.4)',
              opacity: loading ? 0.7 : 1
            }}
          >
            <Play size={16} />
            {loading ? 'Executing Real Stream Experiments...' : 'Run Ablation Study Benchmark'}
          </button>
        </div>

        {/* Error Alert Banner */}
        {errorMsg && (
          <div style={{
            padding: '12px 18px',
            borderRadius: '8px',
            background: 'rgba(244,63,94,0.15)',
            border: '1px solid rgba(244,63,94,0.4)',
            color: '#f87171',
            fontSize: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: '10px'
          }}>
            <AlertOctagon size={18} color="#f43f5e" />
            <div>
              <strong>Experiment Execution Error: </strong>{errorMsg}
            </div>
          </div>
        )}

        {/* Experiment Configuration Bar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '20px',
          flexWrap: 'wrap',
          padding: '12px 16px',
          borderRadius: '10px',
          background: 'rgba(15,23,42,0.6)',
          border: '1px solid rgba(255,255,255,0.05)'
        }}>
          {/* Dataset Selector */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Database size={16} color="#38bdf8" />
            <label style={{ fontSize: '0.825rem', color: 'var(--text-muted)' }}>Benchmark Dataset:</label>
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              style={{
                padding: '6px 12px',
                borderRadius: '8px',
                background: 'rgba(15,23,42,0.9)',
                color: '#fff',
                border: '1px solid var(--border-glass)',
                fontSize: '0.85rem'
              }}
            >
              <option value="synthetic">5-Phase Synthetic Stream</option>
              <option value="cicids2017">CICIDS2017 (Real-Time Dataset Replay)</option>
            </select>
          </div>

          {/* Parquet File Selector if CICIDS2017 selected */}
          {selectedDataset === 'cicids2017' && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FileText size={16} color="#a855f7" />
              <label style={{ fontSize: '0.825rem', color: '#c084fc' }}>Parquet Target:</label>
              <select
                value={selectedFile}
                onChange={(e) => setSelectedFile(e.target.value)}
                style={{
                  padding: '6px 12px',
                  borderRadius: '8px',
                  background: 'rgba(24,16,42,0.9)',
                  color: '#e9d5ff',
                  border: '1px solid rgba(168,85,247,0.4)',
                  fontSize: '0.85rem'
                }}
              >
                {availableFiles.length > 0 ? (
                  availableFiles.map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))
                ) : (
                  <option value="DDoS-Friday-no-metadata.parquet">DDoS-Friday-no-metadata.parquet</option>
                )}
              </select>
            </div>
          )}

          {/* Stream Length */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <label style={{ fontSize: '0.825rem', color: 'var(--text-muted)' }}>Stream Length:</label>
            <select
              value={streamLength}
              onChange={(e) => setStreamLength(parseInt(e.target.value))}
              style={{
                padding: '6px 12px',
                borderRadius: '8px',
                background: 'rgba(15,23,42,0.9)',
                color: '#fff',
                border: '1px solid var(--border-glass)',
                fontSize: '0.85rem'
              }}
            >
              <option value={150}>150 Samples (Fast)</option>
              <option value={300}>300 Samples (Standard)</option>
              <option value={500}>500 Samples (Exhaustive)</option>
            </select>
          </div>

          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginLeft: 'auto' }}>
            Threshold: <strong style={{ color: '#a855f7' }}>{threshold || 0.35}</strong>
          </div>
        </div>
      </div>

      {/* Results Section */}
      {results ? (
        <>
          {/* Active Run Banner */}
          <div style={{
            padding: '10px 16px',
            borderRadius: '8px',
            background: 'rgba(56,189,248,0.1)',
            border: '1px solid rgba(56,189,248,0.3)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            fontSize: '0.825rem',
            color: '#38bdf8'
          }}>
            <span>
              <strong>Evaluated Dataset:</strong> {results.dataset_label}
              {results.file_name ? ` (${results.file_name})` : ''} • Stream Length: {results.stream_length} samples
            </span>
            <span style={{ color: 'var(--text-muted)' }}>
              100% Dynamically Calculated from Stream Execution
            </span>
          </div>

          {/* Comparative Metrics Table */}
          <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Actual Experimental Results Table</h3>
            
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid var(--border-glass)', color: 'var(--text-muted)', textAlign: 'left' }}>
                    <th style={{ padding: '12px' }}>Detector Strategy</th>
                    <th style={{ padding: '12px' }}>Detection Rate (Recall)</th>
                    <th style={{ padding: '12px' }}>False Alarm Rate (FAR)</th>
                    <th style={{ padding: '12px' }}>Precision</th>
                    <th style={{ padding: '12px' }}>F1 Score</th>
                    <th style={{ padding: '12px' }}>Detection Delay</th>
                    <th style={{ padding: '12px' }}>Model Accuracy</th>
                    <th style={{ padding: '12px' }}>Avg Latency</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(results.modes).map(([modeName, m]) => (
                    <tr key={modeName} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                      <td style={{ padding: '12px', fontWeight: 700, color: modeName.includes('Hybrid') ? '#10b981' : (modeName.includes('Quantum') ? '#a855f7' : '#38bdf8') }}>
                        {modeName}
                      </td>
                      <td style={{ padding: '12px' }}>{(m.detection_rate * 100).toFixed(1)}%</td>
                      <td style={{ padding: '12px', color: m.false_alarm_rate > 0.1 ? '#f43f5e' : '#34d399' }}>{(m.false_alarm_rate * 100).toFixed(1)}%</td>
                      <td style={{ padding: '12px' }}>{(m.precision * 100).toFixed(1)}%</td>
                      <td style={{ padding: '12px', fontWeight: 700, color: '#fff' }}>{m.f1_score.toFixed(4)}</td>
                      <td style={{ padding: '12px' }}>{m.detection_delay_samples} samples</td>
                      <td style={{ padding: '12px', color: '#10b981' }}>{(m.model_accuracy * 100).toFixed(1)}%</td>
                      <td style={{ padding: '12px', color: 'var(--text-muted)' }}>{m.avg_latency_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Recharts Bar Chart */}
          <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Ablation Performance Metric Comparison</h3>
            <div style={{ width: '100%', height: '350px' }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="metric" stroke="#64748b" />
                  <YAxis domain={[0, 1]} stroke="#64748b" />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: '#fff' }} />
                  <Legend />
                  <Bar dataKey="Classical Only" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Quantum Only" fill="#a855f7" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Hybrid 50/50" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      ) : (
        <div className="glass-panel" style={{ padding: '48px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
          <Layers size={40} color="#38bdf8" />
          <h3 style={{ color: '#fff', margin: 0 }}>No Ablation Experiment Data Yet</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', maxWidth: '540px', textAlign: 'center' }}>
            Select either the <strong>5-Phase Synthetic Stream</strong> or the real <strong>CICIDS2017 Parquet Dataset Replay</strong>, then click <em>Run Ablation Study Benchmark</em> to execute real stream simulations and evaluate Classical, Quantum, and Hybrid detectors.
          </p>
        </div>
      )}

    </div>
  );
}
