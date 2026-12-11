import React, { useState, useEffect } from 'react';
import { Database, CheckCircle2, AlertCircle, FileSpreadsheet, ShieldCheck, AlertTriangle, RefreshCw } from 'lucide-react';

export default function DatasetPage({ datasetType, activeFile, onSelectDataset }) {
  const [datasetInfo, setDatasetInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);

  const fetchStatus = () => {
    setLoading(true);
    setFetchError(null);
    fetch('/api/dataset/status')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        return res.json();
      })
      .then(data => {
        setDatasetInfo(data);
        setLoading(false);
      })
      .catch(err => {
        console.error('Failed to fetch dataset status:', err);
        setFetchError('Unable to connect to FastAPI backend at /api/dataset/status. Ensure the backend server is running on port 8000.');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchStatus();
  }, [datasetType, activeFile]);

  const cicidsAvailable = datasetInfo?.cicids2017_status?.available;
  const filesList = datasetInfo?.cicids2017_status?.files || [];

  return (
    <div style={{ padding: '0 24px 32px 24px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      
      {/* Header */}
      <div className="glass-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', color: '#fff', margin: 0 }}>Data Streams & Dataset Adapters</h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
            Configurable data sources for Concept/Distribution Drift Detection: Controlled Synthetic Stream or Real CICIDS2017 Network Traffic Replay
          </p>
        </div>

        <button
          onClick={fetchStatus}
          disabled={loading}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '8px 14px',
            borderRadius: '8px',
            border: '1px solid var(--border-glass)',
            background: 'rgba(255,255,255,0.05)',
            color: '#fff',
            fontSize: '0.8rem',
            cursor: 'pointer'
          }}
        >
          <RefreshCw size={14} className={loading ? 'spin' : ''} />
          Refresh Status
        </button>
      </div>

      {/* Backend Connection Error Alert */}
      {fetchError && (
        <div style={{
          padding: '14px 18px',
          borderRadius: '10px',
          background: 'rgba(244,63,94,0.15)',
          border: '1px solid rgba(244,63,94,0.4)',
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          color: '#f87171',
          fontSize: '0.85rem'
        }}>
          <AlertTriangle size={20} color="#f43f5e" />
          <div>
            <strong>Backend Offline: </strong> {fetchError}
            <div style={{ fontSize: '0.78rem', color: '#fca5a5', marginTop: '2px' }}>
              To start the backend, run: <code>python -m uvicorn backend.app.main:app --port 8000</code> in your project root.
            </div>
          </div>
        </div>
      )}

      {/* Dataset Selection Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        
        {/* Synthetic Stream Card */}
        <div className="glass-panel" style={{
          padding: '24px',
          display: 'flex',
          flexDirection: 'column',
          gap: '16px',
          border: datasetType === 'synthetic' ? '2px solid #38bdf8' : '1px solid var(--border-glass)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{ padding: '8px', borderRadius: '10px', background: 'rgba(56,189,248,0.15)', color: '#38bdf8' }}>
                <Database size={20} />
              </div>
              <div>
                <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>5-Phase Synthetic Stream</h3>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Controlled Mathematical Drift</span>
              </div>
            </div>
            {datasetType === 'synthetic' && (
              <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#38bdf8', padding: '4px 10px', borderRadius: '12px', background: 'rgba(56,189,248,0.15)' }}>
                ACTIVE
              </span>
            )}
          </div>

          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0, lineHeight: 1.5 }}>
            Generates 500 controlled samples across 5 statistical distributions to benchmark gradual, sudden, and recovery drift transitions.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8rem' }}>
            {[
              { phase: '1. Stable Baseline', desc: 'Normal distribution (mean=0.0, std=1.0)' },
              { phase: '2. Gradual Drift', desc: 'Linear mean shift (mean=0.0 → 1.5)' },
              { phase: '3. Sudden Drift', desc: 'Abrupt shift (mean=3.0, std=2.0)' },
              { phase: '4. Recovery', desc: 'Transition back (mean=3.0 → 0.5)' },
              { phase: '5. Stable New', desc: 'New steady state (mean=0.5, std=1.2)' }
            ].map((p, idx) => (
              <div key={idx} style={{ padding: '8px 12px', borderRadius: '8px', background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 600, color: '#38bdf8' }}>{p.phase}</span>
                <span style={{ color: 'var(--text-muted)' }}>{p.desc}</span>
              </div>
            ))}
          </div>

          {datasetType !== 'synthetic' && (
            <button
              onClick={() => onSelectDataset('synthetic')}
              style={{
                marginTop: 'auto',
                padding: '10px',
                borderRadius: '8px',
                border: '1px solid rgba(56,189,248,0.4)',
                background: 'rgba(56,189,248,0.15)',
                color: '#38bdf8',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Switch to Synthetic Stream
            </button>
          )}
        </div>

        {/* CICIDS2017 Dataset Card */}
        <div className="glass-panel" style={{
          padding: '24px',
          display: 'flex',
          flexDirection: 'column',
          gap: '16px',
          border: datasetType === 'cicids2017' ? '2px solid #a855f7' : '1px solid var(--border-glass)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{ padding: '8px', borderRadius: '10px', background: 'rgba(168,85,247,0.15)', color: '#a855f7' }}>
                <FileSpreadsheet size={20} />
              </div>
              <div>
                <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>CICIDS2017 Real-Time Dataset Replay</h3>
                <span style={{ fontSize: '0.75rem', color: '#c084fc' }}>Offline Recorded Network Traffic</span>
              </div>
            </div>
            {datasetType === 'cicids2017' && (
              <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#a855f7', padding: '4px 10px', borderRadius: '12px', background: 'rgba(168,85,247,0.15)' }}>
                ACTIVE
              </span>
            )}
          </div>

          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0, lineHeight: 1.5 }}>
            Replays real network flow records from Parquet files in chunked streaming batches. Features (Duration, Packets, Packet Length, Rate) are sanitized and normalized.
          </p>

          <div style={{
            padding: '10px 14px',
            borderRadius: '8px',
            background: 'rgba(16,185,129,0.1)',
            border: '1px solid rgba(16,185,129,0.25)',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            fontSize: '0.8rem',
            color: '#34d399'
          }}>
            <ShieldCheck size={18} />
            <span>
              <strong>Label Isolation Enforced:</strong> Ground-truth attack labels are isolated for online ML learning and evaluation; NEVER fed to drift detection engines.
            </span>
          </div>

          {/* Dataset Status Banner */}
          {!fetchError && (
            <div style={{
              padding: '12px',
              borderRadius: '10px',
              background: cicidsAvailable ? 'rgba(16,185,129,0.15)' : 'rgba(245,158,11,0.15)',
              border: `1px solid ${cicidsAvailable ? 'rgba(16,185,129,0.3)' : 'rgba(245,158,11,0.3)'}`,
              display: 'flex',
              alignItems: 'center',
              gap: '10px'
            }}>
              {cicidsAvailable ? <CheckCircle2 size={20} color="#34d399" /> : <AlertCircle size={20} color="#f59e0b" />}
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: cicidsAvailable ? '#34d399' : '#f59e0b' }}>
                  {cicidsAvailable ? `Discovered ${filesList.length} Parquet Dataset Files` : 'Dataset Files Missing'}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  {datasetInfo?.cicids2017_status?.message}
                </div>
              </div>
            </div>
          )}

          {datasetType !== 'cicids2017' && (
            <button
              onClick={() => onSelectDataset('cicids2017')}
              style={{
                marginTop: 'auto',
                padding: '10px',
                borderRadius: '8px',
                border: '1px solid rgba(168,85,247,0.4)',
                background: 'rgba(168,85,247,0.15)',
                color: '#a855f7',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Switch to CICIDS2017 Real-Time Replay
            </button>
          )}
        </div>

      </div>

      {/* Discovered Parquet Files Table */}
      {filesList.length > 0 && (
        <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
            <div>
              <h3 style={{ fontSize: '1.1rem', color: '#fff', margin: 0 }}>
                Discovered CICIDS2017 Parquet Files
              </h3>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: '4px 0 0 0' }}>
                Each file represents real network traffic captures replayed in low-memory batches of 2,000 rows
              </p>
            </div>
            <span style={{ fontSize: '0.8rem', color: '#a855f7', fontWeight: 600 }}>
              Location: <code>data/cicids2017/</code>
            </span>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem', color: 'var(--text-main)' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-glass)', color: 'var(--text-muted)', textAlign: 'left' }}>
                  <th style={{ padding: '10px' }}>File Name</th>
                  <th style={{ padding: '10px' }}>Format</th>
                  <th style={{ padding: '10px' }}>Total Records</th>
                  <th style={{ padding: '10px' }}>File Size</th>
                  <th style={{ padding: '10px' }}>Status / Action</th>
                </tr>
              </thead>
              <tbody>
                {filesList.map((f) => {
                  const isCurrent = activeFile === f.file_name || (datasetType === 'cicids2017' && !activeFile && f.file_name.includes('DDoS'));
                  return (
                    <tr key={f.file_name} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                      <td style={{ padding: '10px', color: '#fff', fontWeight: 600 }}>
                        {f.file_name}
                      </td>
                      <td style={{ padding: '10px', color: '#38bdf8' }}>
                        {f.format.toUpperCase()}
                      </td>
                      <td style={{ padding: '10px' }}>
                        {f.num_rows.toLocaleString()} rows
                      </td>
                      <td style={{ padding: '10px', color: 'var(--text-muted)' }}>
                        {f.size_mb} MB
                      </td>
                      <td style={{ padding: '10px' }}>
                        {isCurrent && datasetType === 'cicids2017' ? (
                          <span style={{ padding: '4px 8px', borderRadius: '6px', background: 'rgba(16,185,129,0.2)', color: '#34d399', fontSize: '0.75rem', fontWeight: 600 }}>
                            ACTIVE REPLAY
                          </span>
                        ) : (
                          <button
                            onClick={() => onSelectDataset('cicids2017', f.file_name)}
                            style={{
                              padding: '5px 12px',
                              borderRadius: '6px',
                              border: '1px solid rgba(168,85,247,0.4)',
                              background: 'rgba(168,85,247,0.15)',
                              color: '#c084fc',
                              fontSize: '0.75rem',
                              fontWeight: 600,
                              cursor: 'pointer'
                            }}
                          >
                            Replay This File
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  );
}
