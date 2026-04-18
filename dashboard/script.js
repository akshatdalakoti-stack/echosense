// ─── Config ───────────────────────────────────────────────────────
    const API_BASE = window.location.origin;
    const POLL_MS = 5000;

    async function apiFetch(path) {
      const resp = await fetch(API_BASE + path);
      if (!resp.ok) throw new Error(`API Error: ${resp.status}`);
      return resp.json();
    }

    // ─── Mock Data (Regional Uttarakhand Species) ────────────────────
    const MOCK_DEVICES = [
      { id: 'E-NK', site_name: 'Nainital Lake Node', lat: 29.3919, lng: 79.4542, status: 'online', battery_pct: 95, temp_c: 18, last_seen: new Date().toISOString(), count: 124 },
      { id: 'E-PG', site_name: 'Pangot Forest Node', lat: 29.4351, lng: 79.3951, status: 'online', battery_pct: 88, temp_c: 16, last_seen: new Date().toISOString(), count: 86 },
      { id: 'E-KB', site_name: 'Kilbury Reserve Node', lat: 29.3726, lng: 79.4231, status: 'online', battery_pct: 92, temp_c: 15, last_seen: new Date().toISOString(), count: 42 }
    ];

    const MOCK_SPECIES = [
      { name: 'Pycnonotus leucogenys', count: 42, last: '5 mins ago', site: 'Nainital-Lake' },
      { name: 'Urocissa erythroryncha', count: 12, last: '1 hour ago', site: 'Pangot-Forest' },
      { name: 'Eumyias thalassinus', count: 28, last: '10 mins ago', site: 'Kilbury-Reserve' },
      { name: 'Lophura leucomelanos', count: 4, last: '3 hours ago', site: 'Pangot-Forest' }
    ];

    // ─── Map Setup ────────────────────────────────────────────────────
    // Re-centering on Nainital / Kumaon region of Uttarakhand
    const map = L.map('map', { zoomControl: false, attributionControl: false }).setView([29.39, 79.43], 12);
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      maxZoom: 19
    }).addTo(map);

    let heatLayer = null;
    let mapMarkers = [];
    let clusterMarkers = [];

    function getColorForStatus(status) {
      if (status === 'online') return 'var(--status-online)';
      if (status === 'stale') return 'var(--status-stale)';
      return 'var(--status-offline)';
    }

    // Helper to extract hex from CSS variable for Leaflet/ChartJS
    const getHex = (varName) => getComputedStyle(document.documentElement).getPropertyValue(varName).trim() || '#4a8b71';

    function buildMarker(d) {
      const lat = d.lat ?? d.latitude;
      const lng = d.lng ?? d.longitude;
      if (lat == null || lng == null) return null;

      const hexColor = statusColorHex(d.status);
      return L.circleMarker([lat, lng], {
        radius: 8,
        fillColor: hexColor,
        color: '#ffffff',
        weight: 2,
        fillOpacity: 1,
        opacity: 1
      })
        .bindTooltip(`<div style="font-family:'Inter',sans-serif;font-weight:600;padding:2px;">${d.site_name || d.name || d.id}</div>`, { direction: 'top', offset: [0, -10] })
        .on('click', () => openDeviceDetail(d));
    }

    function statusColorHex(status) {
      if (status === 'online') return '#48bb78';
      if (status === 'stale') return '#ecc94b';
      return '#e53e3e';
    }

    function rebuildMap(devices, detections) {
      mapMarkers.forEach(m => m.remove());
      mapMarkers = [];
      if (heatLayer) { heatLayer.remove(); heatLayer = null; }

      const coordMap = {};
      devices.forEach(d => {
        const lat = d.lat ?? d.latitude;
        const lng = d.lng ?? d.longitude;
        if (lat != null) coordMap[d.id] = [lat, lng];
      });

      const heat = detections
        .filter(dt => coordMap[dt.device_id])
        .map(dt => [...coordMap[dt.device_id], dt.confidence || 0.6]);

      if (heat.length === 0) {
        devices.forEach(d => {
          const lat = d.lat ?? d.latitude;
          const lng = d.lng ?? d.longitude;
          if (lat != null) heat.push([lat, lng, 0.5]);
        });
      }

      const primaryAccent = getHex('--accent-primary');

      heatLayer = L.heatLayer(heat, {
        radius: 35, blur: 25,
        gradient: { 0.4: '#e6efe9', 0.65: '#8ebf9d', 1.0: '#4a8b71' }
      }).addTo(map);

      devices.forEach(d => {
        const m = buildMarker(d);
        if (m) { m.addTo(map); mapMarkers.push(m); }
      });
    }

    async function loadClusters() {
      try {
        const clusters = await apiFetch('/api/clusters');
        clusterMarkers.forEach(m => m.remove());
        clusterMarkers = [];

        clusters.clusters.forEach(cluster => {
          const lat = cluster.location?.lat;
          const lng = cluster.location?.lng;
          if (lat && lng) {
            const marker = L.circleMarker([lat, lng], {
              radius: 12,
              fillColor: '#4299e1',
              color: '#ffffff',
              weight: 3,
              fillOpacity: 1,
              opacity: 1
            })
              .bindTooltip(`
                <div style="font-family:'Inter',sans-serif;font-weight:600;padding:4px;">
                  <div style="font-size:0.9rem;">${cluster.name}</div>
                  <div style="font-size:0.75rem;color:#666;">Gateway: ${cluster.gateway_id}</div>
                  <div style="font-size:0.75rem;color:#666;">Nodes: ${cluster.nodes?.length || 0}</div>
                </div>
              `, { direction: 'top', offset: [0, -15] })
              .addTo(map);
            clusterMarkers.push(marker);
          }
        });
      } catch (err) {
        console.error('Failed to load clusters:', err);
      }
    }

    // Initialize Map with mock instantly
    (() => {
      rebuildMap(MOCK_DEVICES, []);
      loadClusters();
    })();

    // ─── UI Updaters ──────────────────────────────────────────────────
    const statusEl = document.getElementById('api-status');
    function setApiStatus(online) {
      const text = statusEl.querySelector('span');
      text.textContent = online ? 'System Active' : 'Offline Mode';
      statusEl.style.color = online ? 'var(--status-online)' : 'var(--status-stale)';
      statusEl.style.backgroundColor = online ? 'rgba(72,187,120,0.1)' : 'rgba(236,201,75,0.1)';
    }

    function renderDevices(devices) {
      const list = document.getElementById('device-list');
      const online = devices.filter(d => d.status === 'online').length;
      document.getElementById('stat-nodes').textContent = `${online}/${devices.length}`;

      list.innerHTML = devices.map(d => {
        const name = d.site_name || d.name || d.id;
        const bat = d.battery_pct ?? d.battery ?? '—';
        const count = d.count ?? '—';
        const hex = statusColorHex(d.status);

        return `
        <div class="list-item" onclick='openDeviceDetail(${JSON.stringify(d)})'>
          <div class="item-icon" style="background: ${hex}20; color: ${hex}; border-radius: 8px;">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>
          </div>
          <div class="item-content">
            <div class="item-title">${name}</div>
            <div class="item-sub">Battery: ${bat}%</div>
          </div>
          <div class="item-right">
            <div class="item-val" style="color:var(--text-main);">${count}</div>
            <div class="item-sub">det</div>
          </div>
        </div>`;
      }).join('');
    }

    function renderSpecies(list) {
      const el = document.getElementById('species-timeline');
      el.innerHTML = list.map((s, i) => {
        const name = s.species || s.name;
        const count = s.count;
        const mock = MOCK_SPECIES.find(m => m.name === name) || {};
        const site = mock.site || 'Field Detector';
        const initials = name.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();

        return `
        <div class="list-item" onclick='openSpeciesDetail(${JSON.stringify({ name, count, site })})'>
          <div class="item-icon">${initials}</div>
          <div class="item-content">
            <div class="item-title">${name}</div>
            <div class="item-sub">${site}</div>
          </div>
          <div class="item-val">${count}</div>
        </div>`;
      }).join('');
    }

    function renderHealth(diversity, total) {
      if (diversity) {
        document.getElementById('stat-shannon').textContent = diversity.shannon_index != null ? Number(diversity.shannon_index).toFixed(2) : '—';
        document.getElementById('stat-richness').textContent = diversity.species_richness ?? '—';
      }
      if (total != null) document.getElementById('stat-detections').textContent = total;
    }

    // ─── Charts ───────────────────────────────────────────────────────
    let actChart = null;
    // Species detail overlay chart instances
    let speciesActivityChart = null;
    let speciesNodeChart = null;
    function renderActivityChart(data) {
      const ctx = document.getElementById('activityChart');
      if (actChart) actChart.destroy();

      const accent = getHex('--accent-primary');

      actChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: Array.from({ length: 24 }, (_, i) => i),
          datasets: [{
            data,
            backgroundColor: `${accent}99`,
            hoverBackgroundColor: accent,
            borderRadius: 4,
            borderSkipped: false
          }]
        },
        options: {
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false }, tooltip: {
              backgroundColor: 'rgba(255,255,255,0.9)', titleColor: '#2d3748', bodyColor: '#2d3748', borderColor: '#e2e8f0', borderWidth: 1
            }
          },
          scales: {
            x: { grid: { display: false }, ticks: { color: '#718096', maxTicksLimit: 8 } },
            y: { grid: { color: '#f1f5f9', drawBorder: false }, ticks: { display: false } }
          }
        }
      });
    }

    // Init Defaults
    renderActivityChart([12, 5, 2, 1, 15, 60, 110, 80, 45, 30, 25, 20, 18, 22, 35, 50, 95, 120, 80, 40, 25, 18, 15, 10]);
    renderDevices(MOCK_DEVICES);
    renderSpecies(MOCK_SPECIES.map(s => ({ ...s, species: s.name })));

    // ─── Overlays & Details ───────────────────────────────────────────
    const oCard = document.getElementById('detail-card');
    const oContent = document.getElementById('detail-content');

    function closeOverlay() {
      oCard.classList.remove('active');
    }

    let nodeActivityChart = null;

    async function openDeviceDetail(d) {
      // Destroy previous chart if any
      if (nodeActivityChart) { nodeActivityChart.destroy(); nodeActivityChart = null; }

      const name = d.site_name || d.name || d.id;
      const bat = d.battery_pct ?? d.battery ?? 0;
      const temp = d.temp_c ?? d.temp ?? '--';
      const last = d.last_seen ? new Date(d.last_seen).toLocaleString() : 'Just now';
      const accent = getHex('--accent-primary');

      oContent.innerHTML = `
        <div class="detail-card-body">
        <div class="d-header">
          <div class="d-title">${name}</div>
          <div class="d-subtitle" style="display:flex; align-items:center; gap:8px;">
            <div class="status-dot" style="background:${statusColorHex(d.status)}"></div>
            ID: ${d.id}
          </div>
        </div>

        <div class="d-grid">
          <div class="d-stat"><div class="t-lab">Battery Level</div><div class="t-val">${bat}%</div></div>
          <div class="d-stat"><div class="t-lab">Temperature</div><div class="t-val">${temp}°C</div></div>
          <div class="d-stat" style="grid-column: span 2"><div class="t-lab">Last Communicated</div><div class="t-val" style="font-size:1rem">${last}</div></div>
          <div class="d-stat" style="grid-column: span 2"><div class="t-lab">Total Detections Logged</div><div class="t-val">${d.count || 0}</div></div>
        </div>

        <div class="d-section-title">24h Activity Curve</div>
        <div class="d-chart-box"><canvas id="nodeActivityCanvas"></canvas></div>
        <div id="node-act-loading" style="color:var(--text-muted);font-size:0.8rem;text-align:center;margin-bottom:16px;">Loading activity…</div>

        <div class="d-section-title">Recent Detections</div>
        <div id="node-recent-list" style="display:flex;flex-direction:column;gap:8px;margin-bottom:8px;">
          <div style="color:var(--text-muted);font-size:0.85rem;">Loading…</div>
        </div>
        </div>
      `;
      oCard.classList.add('active');

      // ── Fetch activity curve for this node ────────────────────────────
      const actData = await apiFetchSafe('/api/analytics/activity-curve?device_id=' + encodeURIComponent(d.id));
      const actLoadEl = document.getElementById('node-act-loading');
      const actCanvas = document.getElementById('nodeActivityCanvas');
      if (actCanvas && actData && actData.mean_detections && actData.mean_detections.length) {
        if (actLoadEl) actLoadEl.style.display = 'none';
        nodeActivityChart = new Chart(actCanvas, {
          type: 'bar',
          data: {
            labels: Array.from({ length: 24 }, (_, i) => i),
            datasets: [{
              label: 'Avg Detections',
              data: actData.mean_detections,
              backgroundColor: `${accent}99`,
              hoverBackgroundColor: accent,
              borderRadius: 4,
              borderSkipped: false,
            }]
          },
          options: {
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false },
              tooltip: {
                backgroundColor: 'rgba(255,255,255,0.95)',
                titleColor: '#2d3748', bodyColor: '#2d3748',
                borderColor: '#e2e8f0', borderWidth: 1,
                callbacks: { title: ctx => `Hour ${ctx[0].label}:00` }
              }
            },
            scales: {
              x: { grid: { display: false }, ticks: { color: '#718096', maxTicksLimit: 12 } },
              y: {
                title: { display: true, text: 'avg detections', color: '#718096', font: { size: 10 } },
                grid: { color: '#f1f5f9' },
                ticks: { color: '#718096', maxTicksLimit: 5 }
              }
            }
          }
        });
      } else {
        if (actLoadEl) actLoadEl.textContent = 'No activity data yet.';
      }

      // ── Fetch recent detections for this node ─────────────────────────
      const recent = await apiFetchSafe('/api/detections?device_id=' + encodeURIComponent(d.id) + '&limit=10');
      const listEl = document.getElementById('node-recent-list');
      if (listEl) {
        if (recent && recent.length) {
          listEl.innerHTML = recent.map(det => {
            const sp = det.species || 'Unknown';
            const initials = sp.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();
            const conf = det.confidence != null ? (det.confidence * 100).toFixed(0) + '%' : '—';
            const ts = det.timestamp ? new Date(det.timestamp).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';
            return `
              <div class="list-item" style="cursor:pointer;" onclick='openSpeciesDetail(${JSON.stringify({ name: sp, count: 1, site: name })})'>
                <div class="item-icon" style="font-size:0.7rem;">${initials}</div>
                <div class="item-content">
                  <div class="item-title" style="font-size:0.88rem;">${sp}</div>
                  <div class="item-sub">${ts}</div>
                </div>
                <div class="item-right">
                  <div class="item-val" style="font-size:0.9rem;color:var(--accent-primary);">${conf}</div>
                  <div class="item-sub">conf</div>
                </div>
              </div>`;
          }).join('');
        } else {
          listEl.innerHTML = '<div style="color:var(--text-muted);font-size:0.85rem;">No detections yet for this node.</div>';
        }
      }
    }


    async function apiFetchSafe(path) {
      try { return await apiFetch(path); } catch { return null; }
    }

    // ── Bird image lookup via Wikipedia thumbnail API ──────────────────
    async function fetchBirdImageUrl(scientificName) {
      try {
        const wikiTitle = scientificName.trim().replace(/\s+/g, '_');
        const url = `https://en.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(wikiTitle)}`;
        const resp = await fetch(url);
        if (!resp.ok) return null;
        const data = await resp.json();
        return data?.thumbnail?.source || data?.originalimage?.source || null;
      } catch { return null; }
    }

    async function openSpeciesDetail(s) {
      // Destroy any previous overlay charts
      if (speciesActivityChart) { speciesActivityChart.destroy(); speciesActivityChart = null; }
      if (speciesNodeChart) { speciesNodeChart.destroy(); speciesNodeChart = null; }

      const name = s.name || s.species;
      const accent = getHex('--accent-primary');

      // Build the scientific-name first word for eBird link
      const sciWords = name.trim().split(/\s+/);
      const eBirdCode = sciWords[0].toLowerCase();
      const wikiName = name.trim().replace(/\s+/g, '_');
      const iNatName = encodeURIComponent(name.trim());

      // Show card immediately with full-bleed hero placeholder + all content
      oContent.innerHTML = `
        <!-- Full-bleed bird hero -->
        <div id="bird-hero" class="bird-hero">
          <div style="display:flex;flex-direction:column;align-items:center;gap:10px;color:var(--text-muted);">
            <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#4a8b71" stroke-width="1.5"><path d="M3 9l1-3 5 2 3-4 3 4 5-2 1 3M3 9c0 7 4 11 9 13 5-2 9-6 9-13"/></svg>
            <span style="font-size:0.8rem;">Loading image…</span>
          </div>
          <!-- Name overlaid on hero, populated after image loads -->
          <div class="bird-hero-overlay" id="bird-hero-overlay" style="display:none;">
            <div class="bird-hero-title">${name}</div>
            <div class="bird-hero-subtitle">📍 ${s.site || 'Field Detection'}</div>
          </div>
        </div>

        <div class="detail-card-body">
          <div class="d-header" id="bird-text-header">
            <div class="d-title">${name}</div>
            <div class="d-subtitle">Primary Region: ${s.site || 'Unknown'}</div>
          </div>
          <div class="d-stat" style="margin-bottom:24px;">
            <div class="t-lab">Overall Detections</div>
            <div class="t-val" style="font-size: 2.5rem; color: var(--accent-primary);">${s.count}</div>
          </div>

          <!-- Phenology Section -->
          <div id="pheno-inject">
            <div class="t-lab" style="margin-bottom:12px;">Temporal Analysis</div>
            <div style="color:var(--text-muted); font-size: 0.85rem;">Retrieving ecosystem patterns...</div>
          </div>

          <!-- 24-hour activity chart -->
          <div class="d-section-title">24-Hour Activity</div>
          <div class="d-chart-box"><canvas id="speciesActivityCanvas"></canvas></div>
          <div style="text-align:center; font-size:0.7rem; color:var(--text-muted); margin-bottom:4px;">Hour of Day (0–23)</div>
          <div id="activity-loading" style="color:var(--text-muted);font-size:0.8rem;text-align:center;margin-bottom:8px;">Loading activity data…</div>

          <!-- Detected by nodes chart -->
          <div class="d-section-title">Detected by Nodes</div>
          <div class="d-node-chart-box"><canvas id="speciesNodeCanvas"></canvas></div>
          <div id="node-loading" style="color:var(--text-muted);font-size:0.8rem;text-align:center;margin-bottom:8px;">Loading node data…</div>

          <!-- External links -->
          <div class="d-section-title">External Resources</div>
          <div class="ext-links">
            <a class="ext-link" href="https://ebird.org/species/${eBirdCode}" target="_blank" rel="noopener">
              <div class="ext-link-icon">eB</div>
              <span>eBird — ${name}</span>
              <span class="ext-link-arrow">↗</span>
            </a>
            <a class="ext-link" href="https://www.inaturalist.org/taxa/search?q=${iNatName}" target="_blank" rel="noopener">
              <div class="ext-link-icon">iN</div>
              <span>iNaturalist — ${name}</span>
              <span class="ext-link-arrow">↗</span>
            </a>
            <a class="ext-link" href="https://en.wikipedia.org/wiki/${wikiName}" target="_blank" rel="noopener">
              <div class="ext-link-icon">W</div>
              <span>Wikipedia — ${name}</span>
              <span class="ext-link-arrow">↗</span>
            </a>
          </div>
        </div>
      `;
      oCard.classList.add('active');

      // ── Fetch and inject bird photo in background ──────────────────────
      const imgUrl = await fetchBirdImageUrl(name);
      const hero = document.getElementById('bird-hero');
      const heroOverlay = document.getElementById('bird-hero-overlay');
      const textHeader = document.getElementById('bird-text-header');
      if (hero) {
        if (imgUrl) {
          // Insert the image as first child so overlay sits on top
          const img = document.createElement('img');
          img.src = imgUrl;
          img.alt = name;
          hero.innerHTML = '';
          hero.appendChild(img);
          // Re-add overlay on top of image
          const overlay = document.createElement('div');
          overlay.className = 'bird-hero-overlay';
          overlay.innerHTML = `
            <div class="bird-hero-title">${name}</div>
            <div class="bird-hero-subtitle">📍 ${s.site || 'Field Detection'} &nbsp;·&nbsp; ${s.count} detections</div>
          `;
          const credit = document.createElement('div');
          credit.className = 'bird-hero-credit';
          credit.textContent = 'Photo via Wikipedia';
          hero.appendChild(overlay);
          hero.appendChild(credit);
          // Hide the duplicate text header below image
          if (textHeader) textHeader.style.display = 'none';
        } else {
          hero.innerHTML = `
            <div style="display:flex;flex-direction:column;align-items:center;gap:10px;color:var(--text-muted);">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4a8b71" stroke-width="1.2"><path d="M3 9l1-3 5 2 3-4 3 4 5-2 1 3M3 9c0 7 4 11 9 13 5-2 9-6 9-13"/></svg>
              <span style="font-size:0.8rem;">No image available</span>
            </div>
          `;
        }
      }

      // ── Phenology ─────────────────────────────────────────────────────
      const pheno = await apiFetchSafe('/api/analytics/phenology?species=' + encodeURIComponent(name));
      const inject = document.getElementById('pheno-inject');
      if (!pheno || !pheno.first_seen) {
        inject.innerHTML = `<div class="t-lab">Temporal Analysis</div><div style="color:var(--text-muted); font-size: 0.85rem; margin-top:8px;">Insufficient data for phenology mapping.</div>`;
      } else {
        const fd = new Date(pheno.first_seen).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
        const ld = new Date(pheno.last_seen).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
        const pd = pheno.peak_14_day_start ? new Date(pheno.peak_14_day_start).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }) : '—';
        inject.innerHTML = `
          <div class="t-lab" style="margin-bottom: 12px">Temporal Analysis</div>
          <div class="d-grid" style="margin-bottom:16px;">
            <div class="d-stat"><div class="t-lab">First Seen</div><div class="t-val" style="font-size:1rem">${fd}</div></div>
            <div class="d-stat"><div class="t-lab">Last Seen</div><div class="t-val" style="font-size:1rem">${ld}</div></div>
          </div>
          <div class="d-stat" style="margin-bottom:24px;">
            <div class="t-lab">Peak 14-Day Activity Period</div>
            <div class="t-val" style="font-size:1.1rem; margin-top:4px;">${pd} <span style="font-weight:400; font-size:0.85rem; color:var(--text-muted);">(${pheno.peak_count} det)</span></div>
          </div>
          <div class="t-lab">Annual Intensity Map</div>
          <div class="heatmap-grid">
            ${pheno.monthly_heatmap.map(v => `<div class="heatmap-cell" style="background:rgba(74,139,113,${Math.max(0.05, v)})" title="${Math.round(v * 100)}%"></div>`).join('')}
          </div>
          <div class="heatmap-labels">
            ${["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"].map(m => `<span>${m}</span>`).join('')}
          </div>
        `;
      }

      // ── 24-Hour Activity Chart ─────────────────────────────────────────
      const actData = await apiFetchSafe('/api/analytics/activity-curve?species=' + encodeURIComponent(name));
      const actLoadEl = document.getElementById('activity-loading');
      const actCanvas = document.getElementById('speciesActivityCanvas');
      if (actCanvas) {
        if (actData && actData.mean_detections && actData.mean_detections.length) {
          if (actLoadEl) actLoadEl.style.display = 'none';
          speciesActivityChart = new Chart(actCanvas, {
            type: 'bar',
            data: {
              labels: Array.from({ length: 24 }, (_, i) => i),
              datasets: [{
                label: 'Avg Detections',
                data: actData.mean_detections,
                backgroundColor: `${accent}99`,
                hoverBackgroundColor: accent,
                borderRadius: 3,
                borderSkipped: false
              }]
            },
            options: {
              maintainAspectRatio: false,
              plugins: {
                legend: { display: false },
                tooltip: {
                  backgroundColor: 'rgba(255,255,255,0.95)',
                  titleColor: '#2d3748', bodyColor: '#2d3748',
                  borderColor: '#e2e8f0', borderWidth: 1,
                  callbacks: { title: ctx => `Hour ${ctx[0].label}:00` }
                }
              },
              scales: {
                x: {
                  title: { display: false },
                  grid: { display: false },
                  ticks: { color: '#718096', maxTicksLimit: 12 }
                },
                y: {
                  title: { display: true, text: 'avg detections', color: '#718096', font: { size: 10 } },
                  grid: { color: '#f1f5f9' },
                  ticks: { color: '#718096', maxTicksLimit: 5 }
                }
              }
            }
          });
        } else {
          if (actLoadEl) actLoadEl.textContent = 'No activity data available.';
        }
      }

      // ── Detected by Nodes Chart ────────────────────────────────────────
      const detData = await apiFetchSafe('/api/detections?species=' + encodeURIComponent(name) + '&limit=500');
      const nodeLoadEl = document.getElementById('node-loading');
      const nodeCanvas = document.getElementById('speciesNodeCanvas');
      if (nodeCanvas) {
        if (detData && detData.length) {
          const nodeCounts = {};
          detData.forEach(d => { nodeCounts[d.device_id] = (nodeCounts[d.device_id] || 0) + 1; });
          const sortedNodes = Object.entries(nodeCounts).sort((a, b) => b[1] - a[1]);
          const nodeLabels = sortedNodes.map(([id]) => id);
          const nodeValues = sortedNodes.map(([, v]) => v);
          if (nodeLoadEl) nodeLoadEl.style.display = 'none';
          speciesNodeChart = new Chart(nodeCanvas, {
            type: 'bar',
            data: {
              labels: nodeLabels,
              datasets: [{
                label: 'Detections',
                data: nodeValues,
                backgroundColor: nodeLabels.map((_, i) => [
                  `${accent}cc`, `${accent}88`, `${accent}55`
                ][i % 3]),
                hoverBackgroundColor: accent,
                borderRadius: 4,
                borderSkipped: false
              }]
            },
            options: {
              indexAxis: 'y',
              maintainAspectRatio: false,
              plugins: {
                legend: { display: false },
                tooltip: {
                  backgroundColor: 'rgba(255,255,255,0.95)',
                  titleColor: '#2d3748', bodyColor: '#2d3748',
                  borderColor: '#e2e8f0', borderWidth: 1
                }
              },
              scales: {
                x: {
                  grid: { color: '#f1f5f9' },
                  ticks: { color: '#718096', maxTicksLimit: 5 }
                },
                y: {
                  grid: { display: false },
                  ticks: { color: '#718096' }
                }
              }
            }
          });
        } else {
          if (nodeLoadEl) nodeLoadEl.textContent = 'No node detection data available.';
        }
      }
    }

    // ─── Network & Polling ────────────────────────────────────────────
    async function refresh() {
      try {
        let [devices, detections, species, actCurve, diversity, today] = await Promise.all([
          apiFetch('/api/devices'),
          apiFetch('/api/detections?limit=200'),
          apiFetch('/api/species'),
          apiFetch('/api/analytics/activity-curve'),
          apiFetch('/api/analytics/diversity'),
          apiFetch('/api/detections/today'),
        ]);

        setApiStatus(true);

        // Auto-register mock logic placeholder for real edge
        const knownIds = new Set(devices.map(d => d.id));
        const newIds = [...new Set(detections.map(d => d.device_id).filter(id => !knownIds.has(id)))];
        if (newIds.length) {
          await Promise.all(newIds.map(id => fetch(`${API_BASE}/api/devices`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id, site_name: id, lat: 13.08 + Math.random() * 0.1, lng: 77.58 + Math.random() * 0.1, battery_pct: 100 })
          })));
          devices = await apiFetch('/api/devices');
        }

        const detCount = {};
        detections.forEach(dt => detCount[dt.device_id] = (detCount[dt.device_id] || 0) + 1);
        const normDevices = devices.map(d => ({ ...d, count: detCount[d.id] || 0 }));

        // Update simulation time from latest detection timestamp
        if (detections && detections.length > 0) {
          simulationTime = new Date(detections[0].timestamp).getTime();
        }

        rebuildMap(normDevices, detections);
        renderDevices(normDevices);
        renderSpecies(species.length ? species : MOCK_SPECIES.map(s => ({ species: s.name, count: s.count })));
        renderHealth(diversity, today?.count ?? null);
        renderActivityChart(actCurve.mean_detections);

      } catch (err) {
        setApiStatus(false);
      }
    }

    // Init
    const clockEl = document.getElementById('clock');
    let simulationTime = null;
    
    function tickClock() {
      // Use simulation time from latest detection, fallback to real time
      if (simulationTime) {
        clockEl.textContent = new Date(simulationTime).toLocaleTimeString([], { hour12: false });
      } else {
        clockEl.textContent = new Date().toLocaleTimeString([], { hour12: false });
      }
    }
    tickClock(); // set immediately, no blank flash
    setInterval(tickClock, 1000);

    refresh();
    setInterval(refresh, POLL_MS);