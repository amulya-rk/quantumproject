import React, { useState, useEffect } from 'react';
import { Sliders, Database, HardDrive, Server, Globe, Play, RotateCcw, CheckCircle2, Flame, AlertTriangle } from 'lucide-react';

export default function BaselineControlPage({ onConfigChange }) {
  const [baselineInfo, setBaselineInfo] = useState(null);
  const [dbStatus, setDbStatus] = useState({});
  const [windowSize, setWindowSize] = useState(10);
  const [loading, setLoading] = useState(false);
  const [attackMsg, setAttackMsg] = useState(null);

  const fetchStatus = async () => {
    try {
      const [baseRes, statusRes] = await Promise.all([
        fetch('/api/baseline'),
        fetch('/api/status')
      ]);

      if (baseRes.ok) {
        const data = await baseRes.json();
        setBaselineInfo(data);
        if (data.window_size_seconds) setWindowSize(data.window_size_seconds);
      }

      if (statusRes.ok) {
        const sData = await statusRes.json();
        if (sData.database_status) setDbStatus(sData.database_status);
        if (sData.window_size_s) setWindowSize(sData.window_size_s);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 1500);
    return () => clearInterval(interval);
  }, []);

  const handleWindowSizeChange = async (sz) => {
    setWindowSize(sz);
    onConfigChange({ window_size_s: sz });
    try {
      await fetch('/api/baseline/control', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'start_capture', window_size_s: sz })
      });
      fetchStatus();
    } catch (e) {
      console.error(e);
    }
  };

  const handleBaselineAction = async (action) => {
    setLoading(true);
    try {
      await fetch('/api/baseline/control', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, window_size_s: windowSize })
      });
      fetchStatus();
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulate = async (mode) => {
    setAttackMsg(`Injecting ${mode} traffic burst...`);
    try {
      const res = await fetch('/api/traffic/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode, count: 40 })
      });
      const data = await res.json();
      setAttackMsg(data.message);
      setTimeout(() => setAttackMsg(null), 3000);
      fetchStatus();
    } catch (e) {
      setAttackMsg('Simulation trigger failed');
    }
  };

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>
            Baseline Learning Control & System Architecture Status (Blocks 4, 6 & 9)
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
            Configure sliding time windows (5s/10s/30s/60s), inspect SQLite storage, and live-test traffic drift patterns
          </p>
        </div>
      </div>

      {/* Sliding Window Sizes & Baseline Learning */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Sliders size={20} color="#38bdf8" />
          <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
            Sliding Time Window Layer (Block 4 Specification)
          </h3>
        </div>

        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>
          Select the active time-window duration to aggregate telemetry requests and extract the 16 features:
        </p>

        {/* 4 Window Size Buttons */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '12px' }}>
          {[5, 10, 30, 60].map((sz) => {
            const isSelected = windowSize === sz;
            return (
              <button
                key={sz}
                onClick={() => handleWindowSizeChange(sz)}
                style={{
                  padding: '16px',
                  borderRadius: '10px',
                  border: isSelected ? '2px solid #38bdf8' : '1px solid var(--border-glass)',
                  background: isSelected ? 'rgba(56,189,248,0.2)' : 'rgba(15,23,42,0.6)',
                  color: isSelected ? '#38bdf8' : 'var(--text-muted)',
                  cursor: 'pointer',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '6px',
                  transition: 'all 0.2s'
                }}
              >
                <span style={{ fontSize: '1.3rem', fontWeight: 800, color: isSelected ? '#fff' : '#94a3b8' }}>
                  {sz}s Window
                </span>
                <span style={{ fontSize: '0.75rem' }}>
                  {sz === 5 ? 'Ultra-fast detection' : (sz === 10 ? 'Recommended standard' : (sz === 30 ? 'High stability' : 'Macro trend analysis'))}
                </span>
              </button>
            );
          })}
        </div>

        {/* Baseline Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap', paddingTop: '10px', borderTop: '1px solid var(--border-glass)' }}>
          <button
            onClick={() => handleBaselineAction('start_capture')}
            disabled={loading}
            style={{
              display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 16px', borderRadius: '8px',
              border: 'none', background: '#0284c7', color: '#fff', fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            <Play size={14} /> Start Baseline Capture
          </button>

          <button
            onClick={() => handleBaselineAction('stop_capture')}
            disabled={loading}
            style={{
              display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 16px', borderRadius: '8px',
              border: '1px solid var(--border-glass)', background: 'rgba(255,255,255,0.05)', color: '#fff', fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            <CheckCircle2 size={14} color="#34d399" /> Freeze Current Baseline
          </button>

          <button
            onClick={() => handleBaselineAction('reset')}
            disabled={loading}
            style={{
              display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 16px', borderRadius: '8px',
              border: '1px solid rgba(244,63,94,0.4)', background: 'rgba(244,63,94,0.15)', color: '#f87171', fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            <RotateCcw size={14} /> Reset Baseline & In-Memory Buffers
          </button>

          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginLeft: 'auto' }}>
            Baseline Status: <strong style={{ color: baselineInfo?.baseline_captured ? '#34d399' : '#fbbf24' }}>
              {baselineInfo?.baseline_captured ? 'Locked & Active' : 'Collecting initial samples...'}
            </strong>
          </span>
        </div>
      </div>

      {/* Live Attack / Traffic Generator (Demonstration & Analysis - Block 9) */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px', border: '1px solid rgba(244,63,94,0.3)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Flame size={20} color="#f43f5e" />
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
              Live Traffic & Attack Injection Suite (Project Demonstration - Block 9)
            </h3>
          </div>
          {attackMsg && (
            <span style={{ fontSize: '0.8rem', color: '#fbbf24', fontWeight: 600 }}>{attackMsg}</span>
          )}
        </div>

        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>
          Click any attack pattern below to inject real HTTP requests into the Target Web App (localhost:8001) and observe instant drift detection on the Dashboard:
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px' }}>
          <button
            onClick={() => handleSimulate('normal')}
            style={{
              padding: '14px', borderRadius: '10px', border: '1px solid #10b981', background: 'rgba(16,185,129,0.1)',
              color: '#34d399', textAlign: 'left', cursor: 'pointer'
            }}
          >
            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>✓ Normal User Browsing</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              Standard requests across home, items, and search endpoints (200 OK).
            </div>
          </button>

          <button
            onClick={() => handleSimulate('bruteforce')}
            style={{
              padding: '14px', borderRadius: '10px', border: '1px solid #f43f5e', background: 'rgba(244,63,94,0.1)',
              color: '#f87171', textAlign: 'left', cursor: 'pointer'
            }}
          >
            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>🚨 Brute-Force Login Attack</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              Credential stuffing: rapid 401s on /login, spiking failed login rate & entropy.
            </div>
          </button>

          <button
            onClick={() => handleSimulate('dos')}
            style={{
              padding: '14px', borderRadius: '10px', border: '1px solid #f59e0b', background: 'rgba(245,158,11,0.1)',
              color: '#fbbf24', textAlign: 'left', cursor: 'pointer'
            }}
          >
            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>⚡ Volumetric DoS Flood</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              Massive spike in request rate, large payload sizes, and 503 service latency.
            </div>
          </button>

          <button
            onClick={() => handleSimulate('errors')}
            style={{
              padding: '14px', borderRadius: '10px', border: '1px solid #c084fc', background: 'rgba(192,132,252,0.1)',
              color: '#e9d5ff', textAlign: 'left', cursor: 'pointer'
            }}
          >
            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>⚠ Error Storm (4xx / 5xx)</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              Scanner reconnaissance and server error bursts across unknown endpoints.
            </div>
          </button>
        </div>
      </div>

      {/* Storage Layer: 5 SQLite Databases (Block 6) */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Database size={20} color="#38bdf8" />
          <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
            Storage Layer: 5 SQLite Databases (Block 6 Specification)
          </h3>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '14px' }}>
          {[
            { name: 'telemetry.db', purpose: 'Raw HTTP Requests', key: 'telemetry.db', icon: HardDrive },
            { name: 'baseline.db', purpose: 'Baseline Distributions', key: 'baseline.db', icon: Server },
            { name: 'drift.db', purpose: 'Drift Measurements', key: 'drift.db', icon: HardDrive },
            { name: 'events.db', purpose: 'Security Alerts & Events', key: 'events.db', icon: AlertTriangle },
            { name: 'results.db', purpose: 'Evaluation & Benchmarks', key: 'results.db', icon: HardDrive }
          ].map((db, i) => {
            const stat = dbStatus[db.key] || { record_count: 0, size_kb: 0 };
            const Icon = db.icon;
            return (
              <div key={i} style={{ padding: '16px', borderRadius: '10px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <strong style={{ color: '#38bdf8', fontSize: '0.9rem', fontFamily: 'var(--font-mono)' }}>{db.name}</strong>
                  <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }}></span>
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{db.purpose}</div>
                <div style={{ marginTop: 'auto', display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#fff', paddingTop: '8px', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
                  <span>{stat.record_count} rows</span>
                  <span style={{ color: 'var(--text-muted)' }}>{stat.size_kb} KB</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

    </div>
  );
}
