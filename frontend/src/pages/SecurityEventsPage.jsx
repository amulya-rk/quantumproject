import React, { useState, useEffect } from 'react';
import { ShieldAlert, AlertTriangle, CheckCircle2, ShieldCheck, RefreshCw, Filter } from 'lucide-react';

export default function SecurityEventsPage() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filterSeverity, setFilterSeverity] = useState('ALL');

  const fetchEvents = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/events');
      if (res.ok) {
        const data = await res.json();
        setEvents(data.events || []);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
    const interval = setInterval(fetchEvents, 2000);
    return () => clearInterval(interval);
  }, []);

  const filtered = filterSeverity === 'ALL'
    ? events
    : events.filter(e => (e.severity || '').toUpperCase() === filterSeverity);

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* Header */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>
            Security Events & Concept Drift Alerts Log (Block 8)
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
            Persisted security events from <code>events.db</code> with automated River Hoeffding Tree ML adaptation records
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Filter size={16} color="var(--text-muted)" />
            <select
              value={filterSeverity}
              onChange={(e) => setFilterSeverity(e.target.value)}
              style={{
                padding: '6px 12px',
                borderRadius: '8px',
                background: 'rgba(15,23,42,0.9)',
                color: '#fff',
                border: '1px solid var(--border-glass)',
                fontSize: '0.85rem'
              }}
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
            </select>
          </div>

          <button
            onClick={fetchEvents}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 14px',
              borderRadius: '8px',
              border: '1px solid var(--border-glass)',
              background: 'rgba(255,255,255,0.05)',
              color: '#fff',
              fontSize: '0.8rem',
              cursor: 'pointer'
            }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Events Table */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {filtered.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem', color: 'var(--text-main)' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-glass)', color: 'var(--text-muted)', textAlign: 'left' }}>
                  <th style={{ padding: '12px' }}>Alert ID</th>
                  <th style={{ padding: '12px' }}>Time</th>
                  <th style={{ padding: '12px' }}>Severity</th>
                  <th style={{ padding: '12px' }}>Event Type</th>
                  <th style={{ padding: '12px' }}>Traffic Signature</th>
                  <th style={{ padding: '12px' }}>Hybrid Score (S_hybrid)</th>
                  <th style={{ padding: '12px' }}>Automated Defense Action</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((evt, idx) => {
                  const sev = (evt.severity || 'MEDIUM').toUpperCase();
                  const sevColor = sev === 'CRITICAL' ? '#f43f5e' : (sev === 'HIGH' ? '#f59e0b' : '#38bdf8');
                  const score = evt.hybrid_score !== undefined ? evt.hybrid_score : (evt.details?.hybrid_score || 0);

                  return (
                    <tr key={evt.id || idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                      <td style={{ padding: '12px', fontWeight: 700, color: '#94a3b8' }}>#{evt.id || (idx + 1)}</td>
                      <td style={{ padding: '12px', color: 'var(--text-muted)' }}>{evt.iso_time || evt.timestamp}</td>
                      <td style={{ padding: '12px' }}>
                        <span style={{
                          padding: '3px 8px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700,
                          background: `${sevColor}20`, color: sevColor, border: `1px solid ${sevColor}50`
                        }}>
                          {sev}
                        </span>
                      </td>
                      <td style={{ padding: '12px', color: '#fff', fontWeight: 600 }}>
                        {evt.event_type || 'CONCEPT_DRIFT_ALERT'}
                      </td>
                      <td style={{ padding: '12px', color: '#38bdf8' }}>
                        {evt.traffic_signature || evt.phase || evt.attack_name || 'Network Traffic Drift'}
                      </td>
                      <td style={{ padding: '12px', fontWeight: 700, color: '#f43f5e', fontFamily: 'var(--font-mono)' }}>
                        {typeof score === 'number' ? score.toFixed(4) : score}
                      </td>
                      <td style={{ padding: '12px', color: '#34d399', fontSize: '0.8rem' }}>
                        {evt.action_taken || evt.action || 'River Hoeffding Tree ML Adaptation & Reference Window Updated'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ textAlign: 'center', padding: '40px 20px', color: 'var(--text-muted)' }}>
            <ShieldCheck size={48} color="#10b981" style={{ marginBottom: '12px' }} />
            <h4 style={{ color: '#fff', margin: 0 }}>No Security Drift Alerts Recorded</h4>
            <p style={{ fontSize: '0.85rem', margin: '4px 0 0 0' }}>
              Traffic distribution is currently stable. Use the attack generator or let traffic run to observe automated alerts.
            </p>
          </div>
        )}
      </div>

    </div>
  );
}
