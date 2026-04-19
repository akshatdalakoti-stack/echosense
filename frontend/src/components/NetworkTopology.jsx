/**
 * NetworkTopology.jsx
 * Leaflet-based overlay: 30 edge nodes → 6 cluster gateways → 1 LoRa server
 * Focused on Uttarakhand.
 */
import { useEffect, useRef } from 'react'
import L from 'leaflet'

// ── Static topology definition ──────────────────────────────────────────────
export const CLUSTERS = [
  {
    id: 'C1', name: 'Jim Corbett NP', color: '#16a34a',
    gateway: { lat: 29.535, lng: 78.995 },
    nodes: [
      { id: 'C1-N1', lat: 29.542, lng: 78.985 },
      { id: 'C1-N2', lat: 29.531, lng: 79.003 },
      { id: 'C1-N3', lat: 29.522, lng: 78.993 },
      { id: 'C1-N4', lat: 29.545, lng: 79.012 },
      { id: 'C1-N5', lat: 29.536, lng: 78.975 },
    ],
  },
  {
    id: 'C2', name: 'Nainital / Kumaon', color: '#7c3aed',
    gateway: { lat: 29.382, lng: 79.444 },
    nodes: [
      { id: 'C2-N1', lat: 29.392, lng: 79.454 },
      { id: 'C2-N2', lat: 29.435, lng: 79.395 },
      { id: 'C2-N3', lat: 29.373, lng: 79.423 },
      { id: 'C2-N4', lat: 29.366, lng: 79.482 },
      { id: 'C2-N5', lat: 29.348, lng: 79.468 },
    ],
  },
  {
    id: 'C3', name: 'Binsar Sanctuary', color: '#0891b2',
    gateway: { lat: 29.725, lng: 79.741 },
    nodes: [
      { id: 'C3-N1', lat: 29.726, lng: 79.735 },
      { id: 'C3-N2', lat: 29.717, lng: 79.748 },
      { id: 'C3-N3', lat: 29.733, lng: 79.722 },
      { id: 'C3-N4', lat: 29.741, lng: 79.739 },
      { id: 'C3-N5', lat: 29.709, lng: 79.762 },
    ],
  },
  {
    id: 'C4', name: 'Kedarnath WLS', color: '#ea580c',
    gateway: { lat: 30.730, lng: 79.074 },
    nodes: [
      { id: 'C4-N1', lat: 30.735, lng: 79.068 },
      { id: 'C4-N2', lat: 30.728, lng: 79.082 },
      { id: 'C4-N3', lat: 30.719, lng: 79.055 },
      { id: 'C4-N4', lat: 30.744, lng: 79.073 },
      { id: 'C4-N5', lat: 30.726, lng: 79.091 },
    ],
  },
  {
    id: 'C5', name: 'Valley of Flowers', color: '#db2777',
    gateway: { lat: 30.724, lng: 79.607 },
    nodes: [
      { id: 'C5-N1', lat: 30.726, lng: 79.601 },
      { id: 'C5-N2', lat: 30.717, lng: 79.614 },
      { id: 'C5-N3', lat: 30.738, lng: 79.592 },
      { id: 'C5-N4', lat: 30.729, lng: 79.622 },
      { id: 'C5-N5', lat: 30.712, lng: 79.605 },
    ],
  },
  {
    id: 'C6', name: 'Rajaji NP', color: '#b45309',
    gateway: { lat: 29.934, lng: 78.155 },
    nodes: [
      { id: 'C6-N1', lat: 29.936, lng: 78.155 },
      { id: 'C6-N2', lat: 29.925, lng: 78.168 },
      { id: 'C6-N3', lat: 29.948, lng: 78.143 },
      { id: 'C6-N4', lat: 29.918, lng: 78.177 },
      { id: 'C6-N5', lat: 29.942, lng: 78.131 },
    ],
  },
]

export const SERVER = { lat: 30.316, lng: 78.032, name: 'EchoSense Server – Dehradun' }

// ── SVG icon factories ───────────────────────────────────────────────────────

function makeNodeIcon(color) {
  const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">
  <circle cx="9" cy="9" r="7" fill="${color}" fill-opacity="0.18" stroke="${color}" stroke-width="2"/>
  <circle cx="9" cy="9" r="3.5" fill="${color}"/>
</svg>`
  return L.divIcon({
    html: svg,
    className: '',
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  })
}

function makeGatewayIcon(color) {
  const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 30 30">
  <circle cx="15" cy="15" r="13" fill="${color}" fill-opacity="0.15" stroke="${color}" stroke-width="2.5"/>
  <circle cx="15" cy="15" r="6" fill="${color}" fill-opacity="0.9"/>
  <path d="M15 2 L15 6 M15 24 L15 28 M2 15 L6 15 M24 15 L28 15"
        stroke="${color}" stroke-width="2" stroke-linecap="round"/>
</svg>`
  return L.divIcon({
    html: svg,
    className: '',
    iconSize: [30, 30],
    iconAnchor: [15, 15],
  })
}

function makeServerIcon() {
  const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">
  <circle cx="20" cy="20" r="18" fill="#1e293b" fill-opacity="0.12" stroke="#1e293b" stroke-width="2.5"/>
  <rect x="10" y="12" width="20" height="6" rx="2" fill="#1e293b" fill-opacity="0.85"/>
  <rect x="10" y="21" width="20" height="6" rx="2" fill="#334155" fill-opacity="0.85"/>
  <circle cx="27" cy="15" r="1.5" fill="#4ade80"/>
  <circle cx="27" cy="24" r="1.5" fill="#facc15"/>
</svg>`
  return L.divIcon({
    html: svg,
    className: '',
    iconSize: [40, 40],
    iconAnchor: [20, 20],
  })
}

// ── Component ────────────────────────────────────────────────────────────────

export default function NetworkTopology({ map, visible, devices }) {
  const layerGroupRef = useRef(null)

  useEffect(() => {
    if (!map) return
    if (!visible) {
      if (layerGroupRef.current) {
        layerGroupRef.current.clearLayers()
      }
      return
    }

    // Build a fast lookup: device id → live status/battery from API
    const liveMap = {}
    if (devices) devices.forEach(d => { liveMap[d.id] = d })

    if (!layerGroupRef.current) {
      layerGroupRef.current = L.layerGroup().addTo(map)
    } else {
      layerGroupRef.current.clearLayers()
    }

    const lg = layerGroupRef.current

    CLUSTERS.forEach(cluster => {
      const gw = cluster.gateway
      const col = cluster.color

      // ── Node markers + node→gateway lines ──────────────────────────
      cluster.nodes.forEach(node => {
        // Short LoRa link: node → gateway (thin, dashed)
        L.polyline([[node.lat, node.lng], [gw.lat, gw.lng]], {
          color: col,
          weight: 1.5,
          opacity: 0.55,
          dashArray: '5,6',
        }).addTo(lg)

        // Node marker
        const live = liveMap[node.id]
        const bat  = live?.battery_pct ?? '?'
        const status = live?.status ?? 'offline'
        const statusCol = status === 'online' ? '#22c55e' : status === 'stale' ? '#eab308' : '#ef4444'

        L.marker([node.lat, node.lng], { icon: makeNodeIcon(col), zIndexOffset: 100 })
          .bindTooltip(
            `<div style="font-family:'Inter',sans-serif;font-size:11px;font-weight:600;color:#1e293b;padding:2px 4px;">
               <b>${node.id}</b><br/>
               <span style="color:${statusCol}">● ${status}</span>
               &nbsp;·&nbsp;🔋 ${bat}%<br/>
               <span style="color:#64748b;font-size:10px;">LoRa → ${cluster.id} Gateway</span>
             </div>`,
            { direction: 'top', offset: [0, -10], opacity: 1 }
          )
          .addTo(lg)
      })

      // ── Gateway marker ──────────────────────────────────────────────
      L.marker([gw.lat, gw.lng], { icon: makeGatewayIcon(col), zIndexOffset: 500 })
        .bindTooltip(
          `<div style="font-family:'Inter',sans-serif;font-size:12px;font-weight:700;color:#1e293b;padding:4px 6px;">
             📡 ${cluster.name}<br/>
             <span style="font-weight:500;color:#475569;font-size:11px;">LoRa Cluster Gateway</span>
           </div>`,
          { direction: 'top', offset: [0, -16], opacity: 1 }
        )
        .addTo(lg)

      // ── Long-range LoRa link: gateway → server (thick, animated-looking) ──
      L.polyline([[gw.lat, gw.lng], [SERVER.lat, SERVER.lng]], {
        color: col,
        weight: 2.5,
        opacity: 0.45,
        dashArray: '10,8',
      }).addTo(lg)
    })

    // ── Server marker ───────────────────────────────────────────────────────
    L.marker([SERVER.lat, SERVER.lng], { icon: makeServerIcon(), zIndexOffset: 1000 })
      .bindTooltip(
        `<div style="font-family:'Inter',sans-serif;font-size:12px;font-weight:700;color:#1e293b;padding:4px 6px;">
           🖥 ${SERVER.name}<br/>
           <span style="font-weight:500;color:#475569;font-size:11px;">LoRa Backhaul · 6 cluster links</span>
         </div>`,
        { direction: 'top', offset: [0, -22], opacity: 1 }
      )
      .addTo(lg)

    // Fit map to Uttarakhand when first showing topology
    const bounds = [
      [28.9, 77.5],
      [31.2, 80.1],
    ]
    map.fitBounds(bounds, { padding: [40, 40] })

  }, [map, visible, devices])

  return null
}
