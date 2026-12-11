import React from 'react';
import { Activity, Cpu, Layers, Database, Sparkles, Play, Square, RotateCcw, ShieldAlert, Sliders, Scale, Server } from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, status, isBackendConnected = true, onStart, onStop, onReset }) {
  const isRunning = isBackendConnected && status?.status === 'RUNNING';
  const isOffline = !isBackendConnected || !status;

  return (
    <header className="glass-panel" style={{ margin: '16px 24px', padding: '14px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
      {/* Brand Title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{ padding: '8px', borderRadius: '12px', background: 'linear-gradient(135deg, rgba(6,182,212,0.2), rgba(168,85,247,0.2))', border: '1px solid rgba(255,255,255,0.1)' }}>
          <Sparkles size={24} color="#38bdf8" />
        </div>
        <div>
          <h1 style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0 }} className="gradient-text">
            Quantum-Classical Drift Detection
          </h1>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', margin: 0 }}>
            Real-Time Network Stream Concept/Distribution Drift Framework
          </p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'rgba(15,23,42,0.6)', padding: '4px', borderRadius: '12px', border: '1px solid var(--border-glass)', flexWrap: 'wrap' }}>
        {[
          { id: 'overview', label: 'Live Dashboard', icon: Activity },
          { id: 'quantum_drift', label: 'Quantum & Drift Engine', icon: Cpu },
          { id: 'experiments', label: 'Ablation Experiments', icon: Layers },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 16px',
                borderRadius: '8px',
                border: 'none',
                background: isActive ? 'linear-gradient(135deg, #0284c7, #7c3aed)' : 'transparent',
                color: isActive ? '#fff' : 'var(--text-muted)',
                fontWeight: isActive ? 600 : 400,
                fontSize: '0.875rem',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Global Controls & Status Indicator */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '6px 12px',
          borderRadius: '20px',
          fontSize: '0.75rem',
          fontWeight: 600,
          background: isOffline
            ? 'rgba(244,63,94,0.18)'
            : isRunning
              ? 'rgba(16,185,129,0.18)'
              : 'rgba(245,158,11,0.18)',
          border: `1px solid ${
            isOffline
              ? 'rgba(244,63,94,0.4)'
              : isRunning
                ? 'rgba(16,185,129,0.4)'
                : 'rgba(245,158,11,0.4)'
          }`,
          color: isOffline ? '#fb7185' : isRunning ? '#34d399' : '#38bdf8'
        }}>
          <span style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            backgroundColor: isOffline ? '#f43f5e' : isRunning ? '#10b981' : '#38bdf8',
            boxShadow: `0 0 8px ${isOffline ? '#f43f5e' : isRunning ? '#10b981' : '#38bdf8'}`
          }}></span>
          {isOffline ? 'BACKEND OFFLINE (:8000)' : isRunning ? 'STREAM RUNNING' : 'STREAM READY (STOPPED)'}
        </div>

        <button
          onClick={isRunning ? onStop : onStart}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '8px 16px',
            borderRadius: '8px',
            background: isRunning ? 'rgba(239,68,68,0.2)' : 'rgba(16,185,129,0.25)',
            color: isRunning ? '#f87171' : '#34d399',
            border: `1px solid ${isRunning ? 'rgba(239,68,68,0.4)' : 'rgba(16,185,129,0.5)'}`,
            fontWeight: 700,
            cursor: 'pointer',
            fontSize: '0.85rem'
          }}
        >
          {isRunning ? <Square size={14} /> : <Play size={14} />}
          {isRunning ? 'Pause Stream' : 'Start Stream'}
        </button>

        <button
          onClick={onReset}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '8px 14px',
            borderRadius: '8px',
            border: '1px solid var(--border-glass)',
            background: 'rgba(255,255,255,0.08)',
            color: '#e2e8f0',
            fontWeight: 600,
            cursor: 'pointer',
            fontSize: '0.85rem'
          }}
          title="Reset Stream back to initial baseline state"
        >
          <RotateCcw size={14} />
          Reset Stream
        </button>
      </div>
    </header>
  );
}
