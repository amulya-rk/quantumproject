import React from 'react';

export default function KpiCard({ title, value, subtitle, icon: Icon, accentColor = '#38bdf8' }) {
  return (
    <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '8px', position: 'relative', overflow: 'hidden' }}>
      {/* Accent glow corner */}
      <div style={{
        position: 'absolute',
        top: '-15px',
        right: '-15px',
        width: '60px',
        height: '60px',
        borderRadius: '50%',
        background: accentColor,
        opacity: 0.15,
        filter: 'blur(16px)'
      }}></div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontWeight: 500 }}>{title}</span>
        {Icon && (
          <div style={{ padding: '8px', borderRadius: '10px', background: 'rgba(255,255,255,0.05)', color: accentColor }}>
            <Icon size={18} />
          </div>
        )}
      </div>

      <div style={{ fontSize: '1.75rem', fontWeight: 700, fontFamily: 'var(--font-heading)', color: '#fff' }}>
        {value}
      </div>

      {subtitle && (
        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {subtitle}
        </div>
      )}
    </div>
  );
}
