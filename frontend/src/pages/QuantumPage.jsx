import React, { useState } from 'react';
import { Cpu, CheckCircle2, Play, Info, Sparkles } from 'lucide-react';
import DensityMatrixGrid from '../components/DensityMatrixGrid';

export default function QuantumPage({ metrics }) {
  const [validating, setValidating] = useState(false);
  const [valReport, setValReport] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const history = metrics?.metric_history || [];
  const latest = history[history.length - 1] || {};
  const dm = latest.density_matrices || {
    fidelity: 1.0,
    trace_distance: 0.0,
    rho_ref: [[0.5, 0.0], [0.0, 0.5]],
    rho_curr: [[0.5, 0.0], [0.0, 0.5]]
  };

  const runQiskitValidation = async () => {
    setValidating(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/quantum/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sample_shift: 2.0 })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned error ${res.status}: ${res.statusText}`);
      }
      const data = await res.json();
      setValReport(data);
    } catch (err) {
      console.error('Validation error:', err);
      setErrorMsg(err.message || 'Failed to connect to backend server. Make sure FastAPI backend is running on port 8000.');
    } finally {
      setValidating(false);
    }
  };

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>Quantum Density Matrix & Information Insights</h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
            Real-time state vector encoding, window ensemble density matrices, quantum fidelity, and trace distance
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '6px 12px', borderRadius: '12px', background: 'rgba(168,85,247,0.15)', border: '1px solid rgba(168,85,247,0.3)', color: '#a855f7', fontSize: '0.8rem', fontWeight: 600 }}>
          <Sparkles size={16} />
          NumPy Real-Time Engine + Qiskit Aer Validator
        </div>
      </div>

      {/* Density Matrices 2x2 Grid Visualizers */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '20px' }}>
        <DensityMatrixGrid
          title="Reference Density Matrix (ρ_ref)"
          subtitle="Ensemble average over Reference Window W_ref"
          matrix={dm.rho_ref}
          accentColor="#38bdf8"
        />

        <DensityMatrixGrid
          title="Current Density Matrix (ρ_curr)"
          subtitle="Ensemble average over Current Window W_curr"
          matrix={dm.rho_curr}
          accentColor="#a855f7"
        />

        {/* Quantum Metrics Summary Card */}
        <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px', justifyContent: 'center' }}>
          <h4 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#fff', margin: 0 }}>Quantum State Metrics</h4>
          
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Quantum Fidelity (F):</span>
            <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>
              {dm.fidelity.toFixed(4)}
            </span>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Trace Distance (D_trace):</span>
            <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#a855f7', fontFamily: 'var(--font-mono)' }}>
              {dm.trace_distance.toFixed(4)}
            </span>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', borderRadius: '8px', background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.2)' }}>
            <span style={{ fontSize: '0.85rem', color: '#34d399', fontWeight: 600 }}>Quantum Drift Score (D_quantum):</span>
            <span style={{ fontSize: '1.25rem', fontWeight: 700, color: '#10b981', fontFamily: 'var(--font-mono)' }}>
              {((latest.quantum_score || (0.6 * (1 - dm.fidelity) + 0.4 * dm.trace_distance))).toFixed(4)}
            </span>
          </div>
        </div>
      </div>

      {/* Educational Mathematical Formulation */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Mathematical & Physical Formulations</h3>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', fontSize: '0.85rem' }}>
          <div style={{ padding: '16px', borderRadius: '12px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <span style={{ fontWeight: 600, color: '#38bdf8' }}>1. Sigmoid Angle Encoding</span>
            <code style={{ color: '#fff', background: 'rgba(0,0,0,0.3)', padding: '6px', borderRadius: '6px', fontFamily: 'var(--font-mono)' }}>
              θ = π / (1 + exp(-mean(x)))
            </code>
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>
              Maps sample feature vectors x into quantum state rotation angles θ ∈ [0, π].
            </p>
          </div>

          <div style={{ padding: '16px', borderRadius: '12px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <span style={{ fontWeight: 600, color: '#a855f7' }}>2. Single-Qubit Density Matrix</span>
            <code style={{ color: '#fff', background: 'rgba(0,0,0,0.3)', padding: '6px', borderRadius: '6px', fontFamily: 'var(--font-mono)' }}>
              |ψ(θ)⟩ = cos(θ/2)|0⟩ + sin(θ/2)|1⟩
            </code>
            <code style={{ color: '#fff', background: 'rgba(0,0,0,0.3)', padding: '6px', borderRadius: '6px', fontFamily: 'var(--font-mono)' }}>
              ρ = |ψ⟩⟨ψ| (Tr(ρ) = 1)
            </code>
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>
              Constructs quantum state density matrices for individual data samples and window ensembles.
            </p>
          </div>

          <div style={{ padding: '16px', borderRadius: '12px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <span style={{ fontWeight: 600, color: '#10b981' }}>3. Hybrid Quantum Score Formula</span>
            <code style={{ color: '#fff', background: 'rgba(0,0,0,0.3)', padding: '6px', borderRadius: '6px', fontFamily: 'var(--font-mono)' }}>
              D_quantum = 0.6(1 - Fidelity) + 0.4(Trace_Distance)
            </code>
            <code style={{ color: '#fff', background: 'rgba(0,0,0,0.3)', padding: '6px', borderRadius: '6px', fontFamily: 'var(--font-mono)' }}>
              S_hybrid = 0.5(S_classical) + 0.5(D_quantum)
            </code>
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>
              Combines statistical classical metrics (KL, PSI, Mean Shift, Variance) with quantum metrics into S_hybrid.
            </p>
          </div>
        </div>
      </div>

      {/* Qiskit Aer Cross-Validation Suite */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Qiskit Aer Quantum Circuit Cross-Validation</h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
              Validates NumPy analytical state density matrices against Qiskit Aer simulator statevector calculations
            </p>
          </div>

          <button
            onClick={runQiskitValidation}
            disabled={validating}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px 18px',
              borderRadius: '8px',
              border: 'none',
              background: 'linear-gradient(135deg, #a855f7, #6366f1)',
              color: '#fff',
              fontWeight: 600,
              cursor: validating ? 'not-allowed' : 'pointer'
            }}
          >
            <Play size={16} />
            {validating ? 'Running Qiskit Aer Validation...' : 'Run Qiskit Aer Cross-Validation'}
          </button>
        </div>

        {errorMsg && (
          <div style={{
            padding: '12px 18px',
            borderRadius: '8px',
            background: 'rgba(244,63,94,0.15)',
            border: '1px solid rgba(244,63,94,0.4)',
            color: '#f87171',
            fontSize: '0.85rem'
          }}>
            <strong>Validation Error: </strong>{errorMsg}
          </div>
        )}

        {valReport && (
          <div style={{ padding: '16px', borderRadius: '12px', background: 'rgba(15,23,42,0.8)', border: '1px solid var(--border-glass)', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', fontWeight: 600 }}>
              <CheckCircle2 size={18} />
              {valReport.status}
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '12px', fontSize: '0.85rem' }}>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Fidelity (NumPy vs Qiskit):</span>
                <div style={{ color: '#fff', fontWeight: 600, fontFamily: 'var(--font-mono)' }}>
                  {valReport.numpy_fidelity?.toFixed(6)} vs {valReport.qiskit_fidelity?.toFixed(6)}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#38bdf8' }}>Diff: {valReport.fidelity_diff?.toExponential(3)}</div>
              </div>

              <div>
                <span style={{ color: 'var(--text-muted)' }}>Trace Distance (NumPy vs Qiskit):</span>
                <div style={{ color: '#fff', fontWeight: 600, fontFamily: 'var(--font-mono)' }}>
                  {valReport.numpy_trace_distance?.toFixed(6)} vs {valReport.qiskit_trace_distance?.toFixed(6)}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#a855f7' }}>Diff: {valReport.trace_distance_diff?.toExponential(3)}</div>
              </div>
            </div>
          </div>
        )}
      </div>

    </div>
  );
}
