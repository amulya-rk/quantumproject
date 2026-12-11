import React from 'react';

export default function DensityMatrixGrid({ title, matrix, subtitle, accentColor = '#38bdf8' }) {
  // matrix is 2x2 array of numbers
  const defaultMatrix = [[0.5, 0.0], [0.0, 0.5]];
  const data = matrix || defaultMatrix;

  return (
    <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <div>
        <h4 style={{ fontSize: '0.95rem', fontWeight: 600, color: '#fff', margin: 0 }}>{title}</h4>
        {subtitle && <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', margin: '2px 0 0 0' }}>{subtitle}</p>}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', background: 'rgba(15,23,42,0.8)', padding: '12px', borderRadius: '12px', border: '1px solid var(--border-glass)' }}>
        {data.map((row, i) =>
          row.map((val, j) => {
            const magnitude = Math.min(1.0, Math.max(0.0, Math.abs(val)));
            return (
              <div
                key={`${i}-${j}`}
                style={{
                  padding: '16px 12px',
                  borderRadius: '8px',
                  background: `rgba(${accentColor === '#38bdf8' ? '56, 189, 248' : '168, 85, 247'}, ${0.1 + magnitude * 0.4})`,
                  border: `1px solid rgba(${accentColor === '#38bdf8' ? '56, 189, 248' : '168, 85, 247'}, 0.3)`,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '4px'
                }}
              >
                <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  ρ_{i}{j}
                </span>
                <span style={{ fontSize: '1rem', fontWeight: 700, fontFamily: 'var(--font-mono)', color: '#fff' }}>
                  {val.toFixed(4)}
                </span>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
