/**
 * TopologyLegend.jsx
 * Floating legend panel for the LoRa network topology overlay.
 */
import { CLUSTERS, SERVER } from './NetworkTopology'

const LINK_TYPES = [
  {
    label: 'Node → Cluster Gateway',
    desc: 'Short-range LoRa (< 5 km)',
    dash: '6 5',
    color: '#64748b',
    weight: 1.5,
  },
  {
    label: 'Gateway → Server',
    desc: 'Long-range LoRa backhaul (50–200 km)',
    dash: '10 7',
    color: '#64748b',
    weight: 2.5,
  },
]

export default function TopologyLegend() {
  return (
    <div
      id="topology-legend"
      style={{
        position: 'fixed',
        bottom: 80,
        left: 28,
        zIndex: 900,
        width: 270,
        borderRadius: 18,
        background: 'rgba(255,255,255,0.95)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        boxShadow: '0 8px 32px rgba(0,0,0,0.10), 0 1px 0 rgba(255,255,255,0.8) inset',
        border: '1px solid rgba(124,58,237,0.15)',
        padding: '16px 18px',
        fontFamily: "'Inter', sans-serif",
      }}
    >
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
        <div style={{
          width: 28, height: 28, borderRadius: 9,
          background: 'linear-gradient(135deg,#7c3aed,#6d28d9)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fff"
               strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M5 12.55a11 11 0 0 1 14.08 0"/>
            <path d="M1.42 9a16 16 0 0 1 21.16 0"/>
            <path d="M8.53 16.11a6 6 0 0 1 6.95 0"/>
            <line x1="12" y1="20" x2="12.01" y2="20"/>
          </svg>
        </div>
        <div>
          <div style={{ fontWeight: 800, fontSize: '0.82rem', color: '#1e293b', lineHeight: 1 }}>
            LoRa Network
          </div>
          <div style={{ fontWeight: 600, fontSize: '0.65rem', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.08em', marginTop: 3 }}>
            Uttarakhand Deployment
          </div>
        </div>
      </div>

      {/* Stats row */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)',
        gap: 6, marginBottom: 14,
      }}>
        {[
          { val: '30', label: 'Edge Nodes' },
          { val: '6',  label: 'Gateways'  },
          { val: '1',  label: 'Server'    },
        ].map(s => (
          <div key={s.label} style={{
            textAlign: 'center', padding: '7px 4px',
            borderRadius: 10, background: '#f8fafc',
            border: '1px solid #e2e8f0',
          }}>
            <div style={{ fontWeight: 900, fontSize: '1.1rem', color: '#7c3aed', lineHeight: 1 }}>{s.val}</div>
            <div style={{ fontWeight: 600, fontSize: '0.6rem', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.06em', marginTop: 3 }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Cluster colour legend */}
      <div style={{ marginBottom: 12 }}>
        <div style={{ fontSize: '0.62rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.1em', color: '#94a3b8', marginBottom: 8 }}>
          Clusters
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
          {CLUSTERS.map(c => (
            <div key={c.id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              {/* colour swatch with gateway dot */}
              <svg width="26" height="12" viewBox="0 0 26 12">
                {/* node dots */}
                <circle cx="2"  cy="6" r="2.5" fill={c.color} fillOpacity="0.3" stroke={c.color} strokeWidth="1.2"/>
                <circle cx="10" cy="6" r="2.5" fill={c.color} fillOpacity="0.3" stroke={c.color} strokeWidth="1.2"/>
                {/* link */}
                <line x1="4.5" y1="6" x2="15" y2="6" stroke={c.color} strokeWidth="1.2" strokeDasharray="3 3" opacity="0.6"/>
                {/* gateway symbol */}
                <circle cx="19" cy="6" r="4.5" fill={c.color} fillOpacity="0.15" stroke={c.color} strokeWidth="1.6"/>
                <circle cx="19" cy="6" r="2" fill={c.color} fillOpacity="0.85"/>
              </svg>
              <span style={{ fontWeight: 600, fontSize: '0.74rem', color: '#334155' }}>
                {c.name}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Divider */}
      <div style={{ height: 1, background: 'linear-gradient(to right, transparent, #e2e8f0, transparent)', margin: '8px 0 10px' }} />

      {/* Link types */}
      <div style={{ marginBottom: 10 }}>
        <div style={{ fontSize: '0.62rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.1em', color: '#94a3b8', marginBottom: 8 }}>
          Link Types
        </div>
        {LINK_TYPES.map(lt => (
          <div key={lt.label} style={{ display: 'flex', alignItems: 'flex-start', gap: 8, marginBottom: 6 }}>
            <svg width="32" height="14" viewBox="0 0 32 14" style={{ marginTop: 2, flexShrink: 0 }}>
              <line x1="1" y1="7" x2="31" y2="7"
                stroke="#7c3aed" strokeWidth={lt.weight} strokeDasharray={lt.dash} opacity="0.7"/>
            </svg>
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.72rem', color: '#334155', lineHeight: 1.2 }}>{lt.label}</div>
              <div style={{ fontWeight: 500, fontSize: '0.64rem', color: '#94a3b8', marginTop: 2 }}>{lt.desc}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Divider */}
      <div style={{ height: 1, background: 'linear-gradient(to right, transparent, #e2e8f0, transparent)', margin: '8px 0 10px' }} />

      {/* Server row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <svg width="20" height="20" viewBox="0 0 40 40">
          <rect x="8" y="10" width="24" height="8" rx="2" fill="#1e293b" fillOpacity="0.8"/>
          <rect x="8" y="21" width="24" height="8" rx="2" fill="#334155" fillOpacity="0.8"/>
          <circle cx="29" cy="14" r="2" fill="#4ade80"/>
          <circle cx="29" cy="25" r="2" fill="#facc15"/>
        </svg>
        <div>
          <div style={{ fontWeight: 700, fontSize: '0.74rem', color: '#1e293b' }}>EchoSense Server</div>
          <div style={{ fontWeight: 500, fontSize: '0.64rem', color: '#94a3b8' }}>{SERVER.name.split('–')[1]?.trim()} · LoRa Backhaul Hub</div>
        </div>
      </div>
    </div>
  )
}
