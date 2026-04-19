import { useState, useEffect, useRef } from 'react'
import { apiFetch } from '../api'
import Navbar from '../components/Navbar'
import MapView from '../components/MapView'
import SidePanel from '../components/SidePanel'
import DetailCard from '../components/DetailCard'
import DeviceDetail from '../components/DeviceDetail'
import SpeciesDetail from '../components/SpeciesDetail'
import TopologyLegend from '../components/TopologyLegend'

const POLL_MS = 5000

export default function Dashboard() {
  const [apiOnline, setApiOnline]       = useState(false)
  const [devices, setDevices]           = useState([])
  const [detections, setDetections]     = useState([])
  const [species, setSpecies]           = useState([])
  const [metrics, setMetrics]           = useState({})
  const [activityData, setActivityData] = useState(null)
  const [simTime, setSimTime]           = useState(null)

  const [selectedDevice, setSelectedDevice]   = useState(null)
  const [selectedSpecies, setSelectedSpecies] = useState(null)

  // ── Network topology toggle ──────────────────────────────────────────────
  const [showTopology, setShowTopology] = useState(true)

  useEffect(() => {
    let mounted = true
    const fetchData = async () => {
      try {
        const [devs, dets, sps, actCurve, div, today] = await Promise.all([
          apiFetch('/api/devices'),
          apiFetch('/api/detections?limit=200'),
          apiFetch('/api/species'),
          apiFetch('/api/analytics/activity-curve'),
          apiFetch('/api/analytics/diversity'),
          apiFetch('/api/detections/today'),
        ])

        if (!mounted) return
        setApiOnline(true)

        // Auto-register any device IDs seen in detections but not yet in the registry
        const knownIds = new Set(devs.map(d => d.id))
        const newIds   = [...new Set(dets.map(d => d.device_id).filter(id => !knownIds.has(id)))]
        let updatedDevs = devs
        if (newIds.length) {
          await Promise.all(newIds.map(id => fetch(`${window.location.origin}/api/devices`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id, site_name: id, lat: 30.0 + Math.random() * 0.5, lng: 78.5 + Math.random() * 1.0, battery_pct: 100 }),
          })))
          updatedDevs = await apiFetch('/api/devices')
        }

        const detCount = {}
        dets.forEach(dt => detCount[dt.device_id] = (detCount[dt.device_id] || 0) + 1)
        const normDevices = updatedDevs.map(d => ({ ...d, count: detCount[d.id] || 0 }))

        setDevices(normDevices)
        setDetections(dets)
        setSpecies(sps)
        setActivityData(actCurve?.mean_detections)

        // Keep selected entities updated with fresh data
        setSelectedDevice(prev => prev ? normDevices.find(d => d.id === prev.id) || prev : null)
        setSelectedSpecies(prev => prev ? sps.find(s => s.name === prev.name || s.name === prev.species) || prev : null)

        if (dets && dets.length > 0) {
          setSimTime(new Date(dets[0].timestamp).getTime())
        }

        const online = normDevices.filter(d => d.status === 'online').length
        setMetrics({
          shannon:    div?.shannon_index != null ? Number(div.shannon_index).toFixed(2) : '—',
          richness:   div?.species_richness ?? '—',
          detections: today?.count ?? '—',
          nodes:      `${online}/${normDevices.length}`,
        })
      } catch (err) {
        if (mounted) setApiOnline(false)
      }
    }

    fetchData()
    const timer = setInterval(fetchData, POLL_MS)
    return () => { mounted = false; clearInterval(timer) }
  }, [])

  return (
    <>
      <MapView
        devices={devices}
        detections={detections}
        onDeviceClick={(d) => { setSelectedDevice(d); setSelectedSpecies(null) }}
        showTopology={showTopology}
      />

      <div id="ui-layer">
        <Navbar
          metrics={metrics}
          apiOnline={apiOnline}
          simulationTime={simTime}
        />

        {/* ── LoRa topology toggle button (floating, bottom-left) ──────── */}
        <button
          id="topology-toggle"
          onClick={() => setShowTopology(v => !v)}
          title="Toggle LoRa Network Topology"
          style={{
            position: 'fixed',
            bottom: 28,
            left: 28,
            zIndex: 900,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '10px 18px',
            borderRadius: 9999,
            border: '1.5px solid',
            borderColor: showTopology ? '#7c3aed' : 'rgba(0,0,0,0.12)',
            background: showTopology
              ? 'linear-gradient(135deg,#7c3aed,#6d28d9)'
              : 'rgba(255,255,255,0.92)',
            color: showTopology ? '#fff' : '#475569',
            fontFamily: "'Inter',sans-serif",
            fontWeight: 700,
            fontSize: '0.78rem',
            letterSpacing: '0.02em',
            cursor: 'pointer',
            backdropFilter: 'blur(12px)',
            WebkitBackdropFilter: 'blur(12px)',
            boxShadow: showTopology
              ? '0 4px 20px rgba(124,58,237,0.35)'
              : '0 2px 12px rgba(0,0,0,0.08)',
            transition: 'all 0.2s ease',
          }}
          onMouseEnter={e => {
            if (!showTopology) {
              e.currentTarget.style.background = '#f5f3ff'
              e.currentTarget.style.borderColor = '#7c3aed'
              e.currentTarget.style.color = '#7c3aed'
            }
          }}
          onMouseLeave={e => {
            if (!showTopology) {
              e.currentTarget.style.background = 'rgba(255,255,255,0.92)'
              e.currentTarget.style.borderColor = 'rgba(0,0,0,0.12)'
              e.currentTarget.style.color = '#475569'
            }
          }}
        >
          {/* LoRa tower icon */}
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M5 12.55a11 11 0 0 1 14.08 0"/>
            <path d="M1.42 9a16 16 0 0 1 21.16 0"/>
            <path d="M8.53 16.11a6 6 0 0 1 6.95 0"/>
            <line x1="12" y1="20" x2="12" y2="20.01"/>
          </svg>
          {showTopology ? 'Hide LoRa Topology' : 'Show LoRa Topology'}
        </button>

        {/* ── Legend panel (only when topology is visible) ─────────────── */}
        {showTopology && <TopologyLegend />}

        <SidePanel
          devices={devices}
          species={species}
          activityData={activityData}
          onDeviceClick={(d)  => { setSelectedDevice(d);  setSelectedSpecies(null) }}
          onSpeciesClick={(s) => { setSelectedSpecies(s); setSelectedDevice(null)  }}
        />
      </div>

      <DetailCard
        open={!!(selectedDevice || selectedSpecies)}
        onClose={() => { setSelectedDevice(null); setSelectedSpecies(null) }}
      >
        {selectedDevice  && <DeviceDetail  device={selectedDevice}  onSpeciesClick={(s) => { setSelectedSpecies(s); setSelectedDevice(null) }} />}
        {selectedSpecies && <SpeciesDetail species={selectedSpecies} />}
      </DetailCard>
    </>
  )
}
