import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, Legend, ReferenceLine, CartesianGrid } from 'recharts';
import { Activity, ShieldAlert, Cpu, Zap, Sliders, AlertTriangle, FileText, CheckCircle2, XCircle } from 'lucide-react';
import KpiCard from '../components/KpiCard';

export default function DashboardPage({
  status,
  metrics,
  driftEvents,
  datasetType,
  activeFile,
  speedMs,
  threshold,
  onConfigChange
}) {
  const history = metrics?.metric_history || [];
  const latest = history[history.length - 1] || {};
  const isCicids = datasetType === 'cicids2017';
  const availableFiles = status?.available_files || [];

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* Controls & Dataset Toolbar */}
      <div className="glass-panel" style={{ padding: '16px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sliders size={18} color="#38bdf8" />
            <span style={{ fontSize: '0.875rem', fontWeight: 600 }}>Stream Settings:</span>
          </div>

          {/* Dataset Source Picker */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Source:</label>
            <select
              value={datasetType}
              onChange={(e) => onConfigChange({ dataset_type: e.target.value })}
              style={{
                padding: '6px 12px',
                borderRadius: '8px',
                background: 'rgba(15,23,42,0.85)',
                color: '#fff',
                border: '1px solid var(--border-glass)',
                fontSize: '0.85rem',
                cursor: 'pointer'
              }}
            >
              <option value="synthetic">5-Phase Synthetic Stream</option>
              <option value="cicids2017">CICIDS2017 (Real-Time Dataset Replay)</option>
            </select>
          </div>

          {/* Parquet File Picker (if CICIDS2017 active) */}
          {isCicids && availableFiles.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <label style={{ fontSize: '0.8rem', color: '#a855f7', fontWeight: 600 }}>Parquet File:</label>
              <select
                value={activeFile || ''}
                onChange={(e) => onConfigChange({ dataset_type: 'cicids2017', file_name: e.target.value })}
                style={{
                  padding: '6px 12px',
                  borderRadius: '8px',
                  background: 'rgba(24,16,42,0.85)',
                  color: '#e9d5ff',
                  border: '1px solid rgba(168,85,247,0.4)',
                  fontSize: '0.85rem',
                  cursor: 'pointer'
                }}
              >
                {availableFiles.map((file) => (
                  <option key={file} value={file}>
                    {file}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* Speed and Threshold Sliders */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '24px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Speed ({speedMs}ms):</label>
            <input
              type="range"
              min="50"
              max="500"
              step="50"
              value={speedMs}
              onChange={(e) => onConfigChange({ speed_ms: parseInt(e.target.value) })}
              style={{ accentColor: '#38bdf8', cursor: 'pointer' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Drift Threshold ({threshold}):</label>
            <input
              type="range"
              min="0.10"
              max="0.80"
              step="0.05"
              value={threshold}
              onChange={(e) => onConfigChange({ drift_threshold: parseFloat(e.target.value) })}
              style={{ accentColor: '#a855f7', cursor: 'pointer' }}
            />
          </div>
        </div>
      </div>

      {/* Real-Time Dataset Replay Mode Banner */}
      {isCicids && (
        <div style={{
          padding: '10px 18px',
          borderRadius: '10px',
          background: 'rgba(168,85,247,0.1)',
          border: '1px solid rgba(168,85,247,0.3)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
          fontSize: '0.825rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#c084fc' }}>
            <FileText size={16} />
            <strong style={{ color: '#fff' }}>Mode: Real-Time Dataset Replay</strong>
            <span>(Offline Recorded Network Traffic • Chunked streaming from Parquet)</span>
          </div>
          <div style={{ color: 'var(--text-muted)' }}>
            Active File: <span style={{ color: '#38bdf8', fontWeight: 600 }}>{activeFile || 'Default'}</span>
            {' • '}Ground-truth attack labels are isolated from drift detection features.
          </div>
        </div>
      )}

      {/* KPI Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '16px' }}>
        <KpiCard
          title="Stream Phase / Dataset"
          value={isCicids ? (latest.attack_name ? `Traffic: ${latest.attack_name}` : 'Benign Baseline') : (latest.phase || 'Phase 1. Stable Baseline')}
          subtitle={isCicids ? `Row #${latest.global_row !== undefined ? latest.global_row : 0} (Step #${latest.step || 0})` : `Step #${latest.step || 0}`}
          icon={Activity}
          accentColor="#38bdf8"
        />

        <KpiCard
          title="Ground-Truth vs ML Prediction"
          value={`GT: ${latest.attack_name || (latest.label === 1 ? 'Attack' : 'Benign')}`}
          subtitle={`River ML: ${latest.prediction !== undefined ? (latest.prediction === 1 ? 'Attack (1)' : 'Benign (0)') : 'Waiting'} ${latest.is_correct !== undefined ? (latest.is_correct ? '✅ Match' : '❌ Miss') : ''}`}
          icon={latest.is_correct ? CheckCircle2 : XCircle}
          accentColor={latest.label === 1 ? '#f43f5e' : '#10b981'}
        />

        <KpiCard
          title="Hybrid Drift Score (S_hybrid)"
          value={latest.hybrid_score !== undefined ? latest.hybrid_score.toFixed(4) : '0.0000'}
          subtitle={latest.is_drift ? '🚨 CONCEPT DRIFT DETECTED' : '✅ Distribution Stable'}
          icon={ShieldAlert}
          accentColor={latest.is_drift ? '#f43f5e' : '#10b981'}
        />

        <KpiCard
          title="Classical vs Quantum"
          value={`C: ${(latest.classical_score || 0).toFixed(2)} | Q: ${(latest.quantum_score || 0).toFixed(2)}`}
          subtitle="S_classical (50%) & D_quantum (50%)"
          icon={Cpu}
          accentColor="#a855f7"
        />

        <KpiCard
          title="River ML Accuracy"
          value={latest.rolling_accuracy !== undefined ? `${(latest.rolling_accuracy * 100).toFixed(1)}%` : '100%'}
          subtitle={`Cumulative: ${latest.cumulative_accuracy !== undefined ? (latest.cumulative_accuracy * 100).toFixed(1) : '100'}%`}
          icon={Zap}
          accentColor="#10b981"
        />

        <KpiCard
          title="Drift Events & Latency"
          value={metrics?.total_drift_events || 0}
          subtitle={`Latency: ${(latest.latency_ms || 0).toFixed(1)}ms`}
          icon={AlertTriangle}
          accentColor="#f59e0b"
        />
      </div>

      {/* Real-Time Concept/Distribution Drift Scores Chart */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
              Real-Time Concept/Distribution Drift Monitoring
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
              Comparing Statistical Classical Score, Quantum Density Matrix Score, and Hybrid Score against threshold ({threshold})
            </p>
          </div>
          <span style={{ fontSize: '0.75rem', padding: '4px 10px', borderRadius: '12px', background: isCicids ? 'rgba(168,85,247,0.2)' : 'rgba(56,189,248,0.2)', color: isCicids ? '#c084fc' : '#38bdf8', fontWeight: 600 }}>
            {isCicids ? 'CICIDS2017 Real-Time Dataset Replay' : '5-Phase Synthetic Stream'}
          </span>
        </div>

        <div style={{ width: '100%', height: '320px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={history}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="step" stroke="#64748b" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 1]} stroke="#64748b" tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#fff' }}
              />
              <Legend />
              <ReferenceLine y={threshold} label={{ value: `Threshold (${threshold})`, fill: '#f43f5e', fontSize: 11 }} stroke="#f43f5e" strokeDasharray="4 4" strokeWidth={2} />
              <Line type="monotone" dataKey="classical_score" name="Classical Score (S_classical)" stroke="#38bdf8" strokeWidth={2} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="quantum_score" name="Quantum Score (D_quantum)" stroke="#a855f7" strokeWidth={2} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="hybrid_score" name="Hybrid Score (S_hybrid)" stroke="#10b981" strokeWidth={3} dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Live Drift Event Log */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Drift Event Log</h3>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Logged events trigger River ML model adaptation and reference window update
          </span>
        </div>
        
        {driftEvents?.drift_events && driftEvents.drift_events.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem', color: 'var(--text-main)' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-glass)', color: 'var(--text-muted)', textAlign: 'left' }}>
                  <th style={{ padding: '10px' }}>Event #</th>
                  <th style={{ padding: '10px' }}>Time</th>
                  <th style={{ padding: '10px' }}>Step / Row</th>
                  <th style={{ padding: '10px' }}>Traffic / Phase</th>
                  <th style={{ padding: '10px' }}>Dataset Source</th>
                  <th style={{ padding: '10px' }}>Hybrid Score</th>
                  <th style={{ padding: '10px' }}>Classical / Quantum</th>
                  <th style={{ padding: '10px' }}>Action Triggered</th>
                </tr>
              </thead>
              <tbody>
                {driftEvents.drift_events.map((evt) => (
                  <tr key={evt.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                    <td style={{ padding: '10px', color: '#f43f5e', fontWeight: 600 }}>#{evt.id}</td>
                    <td style={{ padding: '10px', color: 'var(--text-muted)' }}>{evt.timestamp}</td>
                    <td style={{ padding: '10px' }}>Step {evt.step} {evt.global_row !== undefined ? `(Row ${evt.global_row})` : ''}</td>
                    <td style={{ padding: '10px', color: evt.attack_name && evt.attack_name !== 'Benign' ? '#f43f5e' : '#38bdf8', fontWeight: 600 }}>
                      {evt.attack_name || evt.phase}
                    </td>
                    <td style={{ padding: '10px', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                      {evt.file_name || 'Synthetic'}
                    </td>
                    <td style={{ padding: '10px', color: '#10b981', fontWeight: 700 }}>{evt.hybrid_score.toFixed(4)}</td>
                    <td style={{ padding: '10px', color: 'var(--text-muted)' }}>{evt.classical_score.toFixed(2)} / {evt.quantum_score.toFixed(2)}</td>
                    <td style={{ padding: '10px', color: '#a855f7' }}>{evt.action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>
            No concept/distribution drift events recorded yet. Start stream to observe drift triggers during traffic transitions.
          </p>
        )}
      </div>

    </div>
  );
}
