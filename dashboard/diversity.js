// ─── Config ──────────────────────────────────────────────────────────
        const API_BASE = window.location.origin;
        const NODES = [
            { id: 'E-NK', label: 'Nainital Lake', color: '#4a8b71' },
            { id: 'E-PG', label: 'Pangot Forest', color: '#7b6fcc' },
            { id: 'E-KB', label: 'Kilbury Reserve', color: '#e07b54' },
        ];

        async function apiFetch(path) {
            const r = await fetch(API_BASE + path);
            if (!r.ok) throw new Error(`API ${r.status}: ${path}`);
            return r.json();
        }
        async function apiFetchSafe(path) {
            try { return await apiFetch(path); } catch { return null; }
        }

        // Footer clock
        const footerClock = document.getElementById('footer-time');
        function tickFooter() { footerClock.textContent = new Date().toLocaleString(); }
        tickFooter(); setInterval(tickFooter, 1000);

        // ─── Chart.js Global Defaults ─────────────────────────────────────
        Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
        Chart.defaults.color = '#718096';

        // ─── 1. Shannon Diversity Timeline ───────────────────────────────
        let shannonChart = null;
        async function buildShannonChart() {
            const datasets = [];

            for (const node of NODES) {
                const data = await apiFetchSafe(`/api/sites/${node.id}/diversity`);
                if (!data || !Array.isArray(data)) continue;

                // Sort by date
                const pts = data
                    .filter(d => d.date && d.shannon_index != null)
                    .sort((a, b) => new Date(a.date) - new Date(b.date))
                    .map(d => ({ x: d.date, y: Number(d.shannon_index).toFixed(3) }));

                // Update KPI
                if (pts.length) {
                    const kpiId = 'kpi-' + node.id.toLowerCase().replace('-', '') + '-h';
                    const kpiEl = document.getElementById(kpiId);
                    if (kpiEl) kpiEl.textContent = pts[pts.length - 1].y;
                }

                datasets.push({
                    label: `${node.id} — ${node.label}`,
                    data: pts,
                    borderColor: node.color,
                    backgroundColor: node.color + '1a',
                    borderWidth: 2.5,
                    pointRadius: 3,
                    pointHoverRadius: 6,
                    tension: 0.35,
                    fill: false,
                });
            }

            const ctx = document.getElementById('shannonChart');
            if (shannonChart) shannonChart.destroy();

            if (!datasets.length) {
                ctx.parentElement.innerHTML = '<div class="loading-text">No diversity data available from nodes.</div>';
                return;
            }

            shannonChart = new Chart(ctx, {
                type: 'line',
                data: { datasets },
                options: {
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: 'rgba(255,255,255,0.95)',
                            titleColor: '#2d3748', bodyColor: '#2d3748',
                            borderColor: '#e2e8f0', borderWidth: 1,
                            mode: 'index', intersect: false,
                        }
                    },
                    scales: {
                        x: {
                            type: 'time',
                            time: { unit: 'day', tooltipFormat: 'MMM d' },
                            grid: { color: '#f1f5f9' },
                            ticks: { color: '#718096', maxTicksLimit: 8 }
                        },
                        y: {
                            title: { display: true, text: "Shannon H'", color: '#718096', font: { size: 11 } },
                            grid: { color: '#f1f5f9' },
                            ticks: { color: '#718096' },
                            beginAtZero: true,
                        }
                    }
                }
            });
        }

        // ─── 2. Species Richness Comparison ──────────────────────────────
        let richnessChart = null;
        async function buildRichnessChart() {
            const labels = [];
            const values = [];
            const colors = [];

            for (const node of NODES) {
                const data = await apiFetchSafe(`/api/analytics/diversity?device_id=${encodeURIComponent(node.id)}`);
                const richness = data?.species_richness ?? 0;
                labels.push(`${node.id}`);
                values.push(richness);
                colors.push(node.color);
            }

            const ctx = document.getElementById('richnessChart');
            if (richnessChart) richnessChart.destroy();

            richnessChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels,
                    datasets: [{
                        label: 'Species Richness (30d)',
                        data: values,
                        backgroundColor: colors.map(c => c + 'cc'),
                        hoverBackgroundColor: colors,
                        borderRadius: 8,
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
                            callbacks: {
                                label: ctx => `${ctx.parsed.y} unique species`
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: { display: false },
                            ticks: { color: '#718096', font: { weight: '600', size: 13 } }
                        },
                        y: {
                            title: { display: true, text: 'Unique Species (30 days)', color: '#718096', font: { size: 11 } },
                            grid: { color: '#f1f5f9' },
                            ticks: { color: '#718096' },
                            beginAtZero: true,
                        }
                    }
                }
            });

            // Update total KPI as sum
            document.getElementById('kpi-total-sp').textContent = values.reduce((a, b) => a + b, 0) || '—';
        }

        // ─── 3. Species Accumulation Curve ───────────────────────────────
        let accumChart = null;
        async function buildAccumChart() {
            // Fetch all species + all detections in parallel
            const [species, detections] = await Promise.all([
                apiFetchSafe('/api/species'),
                apiFetchSafe('/api/detections?limit=5000'),
            ]);

            const ctx = document.getElementById('accumChart');

            if (!species || !detections || !detections.length) {
                ctx.parentElement.innerHTML = '<div class="loading-text">Insufficient detection data for accumulation curve.</div>';
                return;
            }

            // Compute first detection date per species
            const firstSeen = {};  // species_name -> Date
            detections.forEach(det => {
                const sp = det.species;
                if (!sp) return;
                const ts = det.timestamp ? new Date(det.timestamp) : null;
                if (!ts) return;
                if (!firstSeen[sp] || ts < firstSeen[sp]) firstSeen[sp] = ts;
            });

            // Sort by first-detection date
            const sorted = Object.entries(firstSeen)
                .sort((a, b) => a[1] - b[1]);

            // Build cumulative series
            const pts = sorted.map(([, date], i) => ({
                x: date.toISOString().slice(0, 10),
                y: i + 1
            }));

            if (!pts.length) {
                ctx.parentElement.innerHTML = '<div class="loading-text">No species accumulation data found.</div>';
                return;
            }

            if (accumChart) accumChart.destroy();

            const accent = '#4a8b71';
            accumChart = new Chart(ctx, {
                type: 'line',
                data: {
                    datasets: [{
                        label: 'Cumulative Species',
                        data: pts,
                        borderColor: accent,
                        backgroundColor: accent + '1a',
                        borderWidth: 2.5,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                        tension: 0.15,
                        fill: true,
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
                            callbacks: {
                                title: items => `Date: ${items[0].label}`,
                                label: item => `${item.parsed.y} species accumulated`
                            }
                        }
                    },
                    scales: {
                        x: {
                            type: 'time',
                            time: { unit: 'day', tooltipFormat: 'MMM d, yyyy' },
                            grid: { color: '#f1f5f9' },
                            ticks: { color: '#718096', maxTicksLimit: 10 }
                        },
                        y: {
                            title: { display: true, text: 'Cumulative Unique Species', color: '#718096', font: { size: 11 } },
                            grid: { color: '#f1f5f9' },
                            ticks: { color: '#718096' },
                            beginAtZero: true,
                        }
                    }
                }
            });
        }

        // ─── Boot ─────────────────────────────────────────────────────────
        (async () => {
            await Promise.all([
                buildShannonChart(),
                buildRichnessChart(),
                buildAccumChart(),
            ]);
        })();