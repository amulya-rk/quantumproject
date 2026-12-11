import React, { useState, useEffect } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, Legend, ReferenceLine, CartesianGrid } from 'recharts';
import { Activity, ShieldAlert, Cpu, Zap, Sliders, AlertTriangle, Flame, ChevronDown, ChevronUp } from 'lucide-react';
import KpiCard from '../components/KpiCard';

export default function OverviewPage({
  status,
  metrics,
  datasetType,
  activeFile,
  speedMs,
  threshold,
  onConfigChange
}) {
  const [telemetryData, setTelemetryData] = useState(null);
  const [driftEvents, setDriftEvents] = useState([]);
  const [simulating, setSimulating] = useState(false);
  const [simMsg, setSimMsg] = useState(null);
  const [showAll16, setShowAll16] = useState(false);

  const history = metrics?.metric_history || [];
  const latest = history[history.length - 1] || {};
  const isWebTelemetry = datasetType === 'flask_telemetry';
  const isCicids = datasetType === 'cicids2017';

  const fetchState = async () => {
    try {
      const [telRes, evtRes] = await Promise.all([
        fetch('/api/telemetry'),
        fetch('/api/drift-events')
      ]);

      if (telRes.ok) {
        const tData = await telRes.json();
        setTelemetryData(tData);
      }
      if (evtRes.ok) {
        const eData = await evtRes.json();
        setDriftEvents(eData.drift_events || []);
      }
    } catch (e) {
      // ignore
    }
  };

  useEffect(() => {
    fetchState();
    const interval = setInterval(fetchState, 1000);
    return () => clearInterval(interval);
  }, [datasetType]);

  const triggerAttack = async (mode) => {
    setSimulating(true);
    setSimMsg(`Injecting ${mode} traffic...`);
    try {
      const res = await fetch('/api/traffic/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode, count: 40 })
      });
      const data = await res.json();
      setSimMsg(data.message);
      await fetchState();
    } catch (e) {
      setSimMsg('Traffic injection error');
    } finally {
      setTimeout(() => {
        setSimulating(false);
        setSimMsg(null);
      }, 2500);
    }
  };

  const feats = telemetryData?.features_16 || {};

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* Top Toolbar: Clear 3 Dataset Sources */}
      <div className="glass-panel" style={{ padding: '16px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sliders size={18} color="#38bdf8" />
            <span style={{ fontSize: '0.875rem', fontWeight: 600 }}>Data Source:</span>
          </div>

          <select
            value={datasetType}
            onChange={(e) => onConfigChange({ dataset_type: e.target.value })}
            style={{
              padding: '8px 14px',
              borderRadius: '8px',
              background: 'rgba(15,23,42,0.95)',
              color: '#fff',
              border: '1px solid var(--border-glass)',
              fontSize: '0.875rem',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            <option value="flask_telemetry">1. Web Application Telemetry (localhost:8001)</option>
            <option value="cicids2017">2. Network Dataset Replay (CICIDS2017)</option>
            <option value="synthetic">3. 5-Phase Synthetic Stream</option>
          </select>

          {isCicids && status?.available_files?.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <label style={{ fontSize: '0.8rem', color: '#a855f7', fontWeight: 600 }}>Attack Dataset:</label>
              <select
                value={activeFile || ''}
                onChange={(e) => onConfigChange({ dataset_type: 'cicids2017', file_name: e.target.value })}
                style={{
                  padding: '6px 12px',
                  borderRadius: '8px',
                  background: 'rgba(24,16,42,0.85)',
                  color: '#e9d5ff',
                  border: '1px solid rgba(168,85,247,0.4)',
                  fontSize: '0.85rem'
                }}
              >
                {status.available_files.map((file) => (
                  <option key={file} value={file}>{file}</option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* Speed & Threshold */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Threshold ({threshold}):</label>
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

      {/* Target App Quick Attack Generator (Visible for Web App Telemetry) */}
      {isWebTelemetry && (
        <div className="glass-panel" style={{
          padding: '14px 20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
          border: '1px solid rgba(56,189,248,0.3)',
          background: 'rgba(15,23,42,0.85)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Flame size={18} color="#f43f5e" />
            <strong style={{ fontSize: '0.85rem', color: '#fff' }}>Demonstration Attack Generator:</strong>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              (Click an attack to trigger real-time concept drift)
            </span>
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
            <button
              onClick={() => triggerAttack('normal')}
              disabled={simulating}
              style={{
                padding: '6px 12px', borderRadius: '8px', border: '1px solid #10b981',
                background: 'rgba(16,185,129,0.15)', color: '#34d399', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              ✓ Normal Traffic
            </button>
            <button
              onClick={() => triggerAttack('bruteforce')}
              disabled={simulating}
              style={{
                padding: '6px 12px', borderRadius: '8px', border: '1px solid #f43f5e',
                background: 'rgba(244,63,94,0.15)', color: '#f87171', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              🚨 Inject Brute-Force
            </button>
            <button
              onClick={() => triggerAttack('dos')}
              disabled={simulating}
              style={{
                padding: '6px 12px', borderRadius: '8px', border: '1px solid #f59e0b',
                background: 'rgba(245,158,11,0.15)', color: '#fbbf24', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              ⚡ Inject DoS Flood
            </button>
            <button
              onClick={() => triggerAttack('errors')}
              disabled={simulating}
              style={{
                padding: '6px 12px', borderRadius: '8px', border: '1px solid #c084fc',
                background: 'rgba(192,132,252,0.15)', color: '#e9d5ff', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              ⚠ Inject Error Storm (5xx)
            </button>
            {simMsg && (
              <span style={{ fontSize: '0.75rem', color: '#38bdf8', fontWeight: 600, marginLeft: '6px' }}>{simMsg}</span>
            )}
          </div>
        </div>
      )}

      {/* KPI Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '16px' }}>
        <KpiCard
          title="Current Traffic Mode"
          value={latest.attack_name || 'Normal Web Traffic'}
          subtitle={latest.phase || 'Monitoring'}
          icon={Activity}
          accentColor="#38bdf8"
        />

        <KpiCard
          title="Hybrid Drift Score (S_hybrid)"
          value={latest.hybrid_score !== undefined ? latest.hybrid_score.toFixed(4) : '0.0000'}
          subtitle={latest.is_drift ? '🚨 DRIFT DETECTED' : '✅ DISTRIBUTION STABLE'}
          icon={ShieldAlert}
          accentColor={latest.is_drift ? '#f43f5e' : '#10b981'}
        />

        <KpiCard
          title="Classical vs Quantum"
          value={`C: ${(latest.classical_score || 0).toFixed(2)} | Q: ${(latest.quantum_score || 0).toFixed(2)}`}
          subtitle={`Weights: α = 0.5 | β = 0.5`}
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
          title="Total Drift Events"
          value={driftEvents.length}
          subtitle={`Latency: ${(latest.latency_ms || 0).toFixed(1)}ms`}
          icon={AlertTriangle}
          accentColor="#f59e0b"
        />
      </div>

      {/* Real-Time Concept Drift Chart */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
              Real-Time Hybrid Concept Drift Monitoring
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
              Comparing Classical Score ($S_{'{classical}'}$), Quantum Density Matrix Score ($D_{'{quantum}'}$), and Hybrid Score ($S_{'{hybrid}'}$) against threshold ({threshold})
            </p>
          </div>
          <span style={{ fontSize: '0.75rem', padding: '4px 10px', borderRadius: '12px', background: 'rgba(56,189,248,0.2)', color: '#38bdf8', fontWeight: 600 }}>
            {status?.dataset_mode_label || 'Streaming'}
          </span>
        </div>

        <div style={{ width: '100%', height: '300px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={history}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="step" stroke="#64748b" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 1]} stroke="#64748b" tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#fff' }} />
              <Legend />
              <ReferenceLine y={threshold} label={{ value: `Threshold (${threshold})`, fill: '#f43f5e', fontSize: 11 }} stroke="#f43f5e" strokeDasharray="4 4" strokeWidth={2} />
              <Line type="monotone" dataKey="classical_score" name="Classical Score (S_classical)" stroke="#38bdf8" strokeWidth={2} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="quantum_score" name="Quantum Score (D_quantum)" stroke="#a855f7" strokeWidth={2} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="hybrid_score" name="Hybrid Score (S_hybrid)" stroke="#10b981" strokeWidth={3} dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Drift Event Log Table (Directly visible!) */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Drift Event Log</h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
              Detected drift events trigger River Hoeffding Tree ML adaptation and reference window resets
            </p>
          </div>
          <span style={{ fontSize: '0.8rem', color: '#10b981', fontWeight: 600 }}>
            {driftEvents.length} Event{driftEvents.length !== 1 ? 's' : ''} Logged
          </span>
        </div>

        {driftEvents.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem', color: 'var(--text-main)' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-glass)', color: 'var(--text-muted)', textAlign: 'left' }}>
                  <th style={{ padding: '10px' }}>Event #</th>
                  <th style={{ padding: '10px' }}>Time</th>
                  <th style={{ padding: '10px' }}>Step</th>
                  <th style={{ padding: '10px' }}>Traffic Signature</th>
                  <th style={{ padding: '10px' }}>Hybrid Score</th>
                  <th style={{ padding: '10px' }}>Classical / Quantum</th>
                  <th style={{ padding: '10px' }}>Automated Defense Action</th>
                </tr>
              </thead>
              <tbody>
                {driftEvents.map((evt) => (
                  <tr key={evt.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                    <td style={{ padding: '10px', color: '#f43f5e', fontWeight: 600 }}>#{evt.id}</td>
                    <td style={{ padding: '10px', color: 'var(--text-muted)' }}>{evt.timestamp}</td>
                    <td style={{ padding: '10px' }}>Step {evt.step}</td>
                    <td style={{ padding: '10px', color: '#f43f5e', fontWeight: 600 }}>
                      {evt.attack_name || evt.phase || 'Concept Drift'}
                    </td>
                    <td style={{ padding: '10px', color: '#10b981', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                      {(evt.hybrid_score || 0).toFixed(4)}
                    </td>
                    <td style={{ padding: '10px', color: 'var(--text-muted)' }}>
                      {(evt.classical_score || 0).toFixed(2)} / {(evt.quantum_score || 0).toFixed(2)}
                    </td>
                    <td style={{ padding: '10px', color: '#34d399', fontSize: '0.8rem' }}>
                      {evt.action || 'River ML Retrained & W_ref Reset'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>
            No drift events recorded yet. Click <strong>Inject Brute-Force</strong> or <strong>Inject DoS Flood</strong> above to test!
          </p>
        )}
      </div>

      {/* 6 Essential Traffic Vital Signs (Clean, Simple, Not Complicated) */}
      {isWebTelemetry && (
        <div className="glass-panel" style={{ padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <h3 style={{ fontSize: '1rem', color: '#fff', margin: 0 }}>
                Traffic Vital Signs (Key Feature Engineering Indicators)
              </h3>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', margin: '2px 0 0 0' }}>
                Primary statistical metrics extracted from the 10-second sliding window to detect attacks
              </p>
            </div>
            <button
              onClick={() => setShowAll16(!showAll16)}
              style={{
                display: 'flex', alignItems: 'center', gap: '4px', background: 'transparent',
                border: 'none', color: '#38bdf8', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              {showAll16 ? 'Collapse to 6 Vital Signs' : 'View Full 16-Feature Vector'}
              {showAll16 ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </button>
          </div>

          {/* 6 Essential Indicators */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px' }}>
            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Traffic Rate</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.request_rate || 0) > 40 ? '#f43f5e' : '#38bdf8' }}>
                {(feats.request_rate || 20.0).toFixed(1)} req/s
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Spikes during DoS attacks</span>
            </div>

            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Server Latency</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.avg_response_time || 0) > 100 ? '#f59e0b' : '#a855f7' }}>
                {(feats.avg_response_time || 22.0).toFixed(1)} ms
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Lag under heavy load</span>
            </div>

            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Failed Logins</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.failed_login_count || 0) > 3 ? '#f43f5e' : '#10b981' }}>
                {feats.failed_login_count || 0} attempts
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Spikes during Brute-Force</span>
            </div>

            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Success Ratio (2xx)</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.status_2xx_ratio !== undefined ? feats.status_2xx_ratio : 1.0) < 0.6 ? '#f43f5e' : '#10b981' }}>
                {((feats.status_2xx_ratio !== undefined ? feats.status_2xx_ratio : 1.0) * 100).toFixed(0)}%
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Successful HTTP 200s</span>
            </div>

            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Combined Error Rate</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.error_rate || 0) > 0.2 ? '#f43f5e' : '#94a3b8' }}>
                {((feats.error_rate || 0) * 100).toFixed(0)}%
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Total 4xx/5xx errors</span>
            </div>

            <div style={{ padding: '12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Endpoint Entropy</span>
              <div style={{ fontSize: '1.25rem', fontWeight: 700, color: (feats.endpoint_entropy !== undefined ? feats.endpoint_entropy : 2.5) < 1.0 ? '#f43f5e' : '#38bdf8' }}>
                {(feats.endpoint_entropy !== undefined ? feats.endpoint_entropy : 2.5).toFixed(2)}
              </div>
              <span style={{ fontSize: '0.68rem', color: '#64748b' }}>Drops on targeted attacks</span>
            </div>
          </div>

          {/* Optional Expanded 16 Features if requested */}
          {showAll16 && (
            <div style={{ marginTop: '10px', paddingTop: '12px', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
              <h4 style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '10px' }}>All 16 Raw Engineered Features:</h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '10px', fontSize: '0.8rem' }}>
                {Object.entries(feats).map(([k, v]) => (
                  <div key={k} style={{ background: 'rgba(15,23,42,0.8)', padding: '8px 10px', borderRadius: '6px' }}>
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>{k}</div>
                    <div style={{ color: '#fff', fontWeight: 600 }}>{typeof v === 'number' ? v.toFixed(3) : v}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

    </div>
  );
}
