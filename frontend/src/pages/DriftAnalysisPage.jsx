import React, { useState, useEffect } from 'react';
import { Cpu, Activity, Sliders, CheckCircle2, AlertOctagon, Sparkles, Scale, Gauge } from 'lucide-react';
import DensityMatrixGrid from '../components/DensityMatrixGrid';

export default function DriftAnalysisPage({ threshold, onConfigChange }) {
  const [driftData, setDriftData] = useState(null);
  const [alpha, setAlpha] = useState(0.5);
  const [beta, setBeta] = useState(0.5);

  const fetchDrift = async () => {
    try {
      const res = await fetch('/api/drift');
      if (res.ok) {
        const data = await res.json();
        setDriftData(data);
        if (data.alpha_classical_weight !== undefined) setAlpha(data.alpha_classical_weight);
        if (data.beta_quantum_weight !== undefined) setBeta(data.beta_quantum_weight);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchDrift();
    const interval = setInterval(fetchDrift, 800);
    return () => clearInterval(interval);
  }, []);

  const handleWeightChange = (newAlpha) => {
    const a = parseFloat(newAlpha);
    const b = parseFloat((1.0 - a).toFixed(2));
    setAlpha(a);
    setBeta(b);
    onConfigChange({ alpha_weight: a, beta_weight: b });
  };

  const classical = driftData?.classical_module || {};
  const quantum = driftData?.quantum_module || {};
  const hermiticity = quantum.hermiticity_validation || { is_hermitian: true, is_unit_trace: true, trace: 1.0 };
  const s_hybrid = driftData?.hybrid_score || 0.0;
  const isDrift = driftData?.is_drift_detected || false;

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>
            Hybrid Quantum-Classical Drift Detection Engine (Block 5)
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
            Comprehensive mathematical metrics across Classical Divergence, Quantum Density Matrices, and Hybrid Score Fusion
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{
            padding: '6px 14px', borderRadius: '20px', fontSize: '0.85rem', fontWeight: 700,
            background: isDrift ? 'rgba(244,63,94,0.2)' : 'rgba(16,185,129,0.2)',
            color: isDrift ? '#f87171' : '#34d399',
            border: `1px solid ${isDrift ? '#f43f5e' : '#10b981'}`
          }}>
            {isDrift ? '🚨 CONCEPT DRIFT DETECTED' : '✅ DISTRIBUTION STABLE'}
          </span>
        </div>
      </div>

      {/* Hybrid Fusion Control Card */}
      <div className="glass-panel" style={{ padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: '16px', border: '1px solid rgba(16,185,129,0.3)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Scale size={20} color="#10b981" />
            <strong style={{ color: '#fff', fontSize: '1rem' }}>Hybrid Score Fusion Formula:</strong>
            <code style={{ background: 'rgba(15,23,42,0.8)', padding: '4px 10px', borderRadius: '6px', color: '#38bdf8', fontSize: '0.9rem' }}>
              S_hybrid = {alpha.toFixed(2)} · S_classical + {beta.toFixed(2)} · D_quantum
            </code>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Computed S_hybrid:</span>
            <span style={{ fontSize: '1.4rem', fontWeight: 800, color: isDrift ? '#f43f5e' : '#10b981', fontFamily: 'var(--font-mono)' }}>
              {s_hybrid.toFixed(4)}
            </span>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              (Threshold: {threshold || 0.35})
            </span>
          </div>
        </div>

        {/* Weight Sliders */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', flexWrap: 'wrap', background: 'rgba(15,23,42,0.6)', padding: '12px 16px', borderRadius: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '240px' }}>
            <label style={{ fontSize: '0.85rem', color: '#38bdf8', fontWeight: 600 }}>Classical Weight (α = {alpha.toFixed(2)}):</label>
            <input
              type="range"
              min="0.0"
              max="1.0"
              step="0.05"
              value={alpha}
              onChange={(e) => handleWeightChange(e.target.value)}
              style={{ flex: 1, accentColor: '#38bdf8', cursor: 'pointer' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '240px' }}>
            <label style={{ fontSize: '0.85rem', color: '#a855f7', fontWeight: 600 }}>Quantum Weight (β = {beta.toFixed(2)}):</label>
            <input
              type="range"
              min="0.0"
              max="1.0"
              step="0.05"
              value={beta}
              disabled
              style={{ flex: 1, accentColor: '#a855f7', opacity: 0.8 }}
            />
          </div>
        </div>
      </div>

      {/* Dual Modules: Classical vs Quantum Side-by-Side */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px' }}>
        
        {/* Classical Module Panel */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-glass)', paddingBottom: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Activity size={20} color="#38bdf8" />
              <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Classical Statistical Module</h3>
            </div>
            <span style={{ fontSize: '1.2rem', fontWeight: 700, color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>
              S_classical: {(classical.classical_score || 0).toFixed(4)}
            </span>
          </div>

          {/* Individual Classical Metrics */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Jensen-Shannon Divergence (JSD)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>Symmetric divergence bounded in [0, 1]</p>
              </div>
              <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>
                {(classical.jensen_shannon_divergence || 0).toFixed(4)}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Wasserstein Distance (W₁)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>Earth Mover's Distance between empirical CDFs</p>
              </div>
              <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>
                {(classical.wasserstein_distance || 0).toFixed(4)}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Z-Score Thresholds (Z_max / Z_mean)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>Normalized standard deviation shifts</p>
              </div>
              <span style={{ fontSize: '1.1rem', fontWeight: 700, color: (classical.z_score_max || 0) > 2.5 ? '#f43f5e' : '#34d399', fontFamily: 'var(--font-mono)' }}>
                Z_max: {(classical.z_score_max || 0).toFixed(2)}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Kullback-Leibler (KL) & PSI</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>Relative entropy and population stability</p>
              </div>
              <span style={{ fontSize: '0.95rem', fontWeight: 600, color: '#94a3b8', fontFamily: 'var(--font-mono)' }}>
                KL: {(classical.kl_divergence || 0).toFixed(3)} | PSI: {(classical.psi || 0).toFixed(3)}
              </span>
            </div>
          </div>
        </div>

        {/* Quantum-Inspired Module Panel */}
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-glass)', paddingBottom: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Cpu size={20} color="#a855f7" />
              <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>Quantum-Inspired Module</h3>
            </div>
            <span style={{ fontSize: '1.2rem', fontWeight: 700, color: '#a855f7', fontFamily: 'var(--font-mono)' }}>
              D_quantum: {(quantum.quantum_score || 0).toFixed(4)}
            </span>
          </div>

          {/* Individual Quantum Metrics */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Quantum State Fidelity F(ρ, σ)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>State overlap: Tr(ρσ) + 2√(det(ρ)det(σ))</p>
              </div>
              <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>
                {(quantum.quantum_state_fidelity || 1.0).toFixed(4)}
              </span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Trace Distance D(ρ, σ)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>0.5 * Tr|ρ - σ| on Bloch sphere</p>
              </div>
              <span style={{ fontSize: '1.1rem', fontWeight: 700, color: '#a855f7', fontFamily: 'var(--font-mono)' }}>
                {(quantum.trace_distance || 0).toFixed(4)}
              </span>
            </div>

            {/* Hermiticity Validation Badge (as in Slide 8!) */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '12px 14px',
              borderRadius: '8px',
              background: 'rgba(168,85,247,0.1)',
              border: '1px solid rgba(168,85,247,0.3)'
            }}>
              <div>
                <strong style={{ color: '#e9d5ff', fontSize: '0.85rem' }}>Validate Hermiticity (Tr(ρ) = 1)</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: '#c084fc' }}>
                  Hermitian: {hermiticity.is_hermitian ? '✅ Yes' : '❌ No'} • Unit Trace: {hermiticity.is_unit_trace ? '✅ Yes (Tr = 1.0)' : '❌ No'}
                </p>
              </div>
              <CheckCircle2 size={20} color="#34d399" />
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div>
                <strong style={{ color: '#fff', fontSize: '0.85rem' }}>Formula Breakdown</strong>
                <p style={{ margin: 0, fontSize: '0.72rem', color: 'var(--text-muted)' }}>D_quantum = 0.6*(1 - F) + 0.4*D_trace</p>
              </div>
              <span style={{ fontSize: '0.9rem', color: '#a855f7', fontWeight: 600 }}>
                0.6*{(1 - (quantum.quantum_state_fidelity || 1)).toFixed(3)} + 0.4*{(quantum.trace_distance || 0).toFixed(3)}
              </span>
            </div>
          </div>
        </div>

      </div>

      {/* Density Matrices 2x2 Grid Visualizers */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        <DensityMatrixGrid
          title="Reference Density Matrix (ρ_ref)"
          subtitle="Ensemble average over Reference Baseline Window W_ref"
          matrix={quantum.rho_ref}
          accentColor="#38bdf8"
        />

        <DensityMatrixGrid
          title="Current Density Matrix (ρ_curr / σ)"
          subtitle="Ensemble average over Current Sliding Window W_curr"
          matrix={quantum.rho_curr}
          accentColor="#a855f7"
        />
      </div>

    </div>
  );
}
