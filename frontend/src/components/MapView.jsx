import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { statusColorHex } from '../api'
import NetworkTopology from './NetworkTopology'

// Lazy-load leaflet.heat from CDN
function ensureHeatScript() {
  if (window.L && window.L.heatLayer) return Promise.resolve()
  if (window.__heatScriptLoading) return window.__heatScriptLoading
  window.__heatScriptLoading = new Promise((res) => {
    const s = document.createElement('script')
    s.src = 'https://unpkg.com/leaflet.heat/dist/leaflet-heat.js'
    s.onload = () => res()
    document.head.appendChild(s)
  })
  return window.__heatScriptLoading
}

export default function MapView({ devices, detections, onDeviceClick, showTopology }) {
  const mapRef = useRef(null)
  const [mapInstance, setMapInstance] = useState(null)
  const heatRef = useRef(null)
  const markersRef = useRef([])
  const onDeviceClickRef = useRef(onDeviceClick)
  useEffect(() => { onDeviceClickRef.current = onDeviceClick }, [onDeviceClick])

  // Init map once — centred on Uttarakhand
  useEffect(() => {
    if (mapInstance) return
    const map = L.map(mapRef.current, { zoomControl: false, attributionControl: false })
      .setView([30.0, 79.0], 8)   // Uttarakhand overview
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', { maxZoom: 19 }).addTo(map)
    setMapInstance(map)
  }, [])

  // Rebuild markers + heat layer whenever devices/detections change
  useEffect(() => {
    const map = mapInstance
    if (!map || !devices.length) return

    ensureHeatScript().then(() => {
      // ── Clear previous layers ──────────────────────
      markersRef.current.forEach(m => m.remove())
      markersRef.current = []
      if (heatRef.current) { heatRef.current.remove(); heatRef.current = null }

      // ── Coord lookup from device list ──────────────
      const coordMap = {}
      devices.forEach(d => {
        const lat = d.lat ?? d.latitude
        const lng = d.lng ?? d.longitude
        if (lat != null) coordMap[d.id] = [lat, lng]
      })

      // ── Heat layer ─────────────────────────────────
      const heatPts = detections
        .filter(dt => coordMap[dt.device_id])
        .map(dt => [...coordMap[dt.device_id], dt.confidence || 0.6])
      if (!heatPts.length) {
        devices.forEach(d => {
          const lat = d.lat ?? d.latitude, lng = d.lng ?? d.longitude
          if (lat != null) heatPts.push([lat, lng, 0.5])
        })
      }
      heatRef.current = window.L.heatLayer(heatPts, {
        radius: 35, blur: 25,
        gradient: { 0.4: '#e6efe9', 0.65: '#8ebf9d', 1.0: '#4a8b71' },
      }).addTo(map)

      // ── Circle markers (backend-registered devices only) ────────────
      devices.forEach(d => {
        const lat = d.lat ?? d.latitude, lng = d.lng ?? d.longitude
        if (lat == null) return
        const m = L.circleMarker([lat, lng], {
          radius: 7, fillColor: statusColorHex(d.status),
          color: '#fff', weight: 2, fillOpacity: 1, opacity: 1,
        })
          .bindTooltip(
            `<div style="font-family:'Inter',sans-serif;font-weight:600;font-size:12px;color:#2d3748;padding:2px 4px;">
               ${d.site_name || d.id}
               <br/><span style="font-weight:400;color:#718096;font-size:11px;">${d.count ?? 0} detections</span>
             </div>`,
            { direction: 'top', offset: [0, -10], opacity: 1 }
          )
          .on('click', () => onDeviceClickRef.current(d))
          .addTo(map)
        markersRef.current.push(m)
      })
    })
  }, [devices, detections, mapInstance])

  return (
    <div id="map-container">
      <div ref={mapRef} id="map" />
      {/* LoRa network topology overlay — rendered into the live Leaflet map */}
      <NetworkTopology
        map={mapInstance}
        visible={showTopology}
        devices={devices}
      />
    </div>
  )
}
