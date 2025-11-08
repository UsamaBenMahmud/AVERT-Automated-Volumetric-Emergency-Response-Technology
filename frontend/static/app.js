/**
 * AVERT Central Response Platform - Frontend Application
 * Real-time dashboard with Leaflet.js mapping and WebSocket integration
 */

// Application state
let map;
let alertMarkers = new Map(); // Map of alert ID to marker
let waterSourceMarkers = new Map(); // Map of alert ID to water source markers
let activeAlertId = null;
let ws = null;

// Add a simple control to reset to Bangladesh
function addResetControl() {
    const control = L.control({ position: 'topleft' });
    control.onAdd = function() {
        const div = L.DomUtil.create('div', 'leaflet-bar');
        const a = L.DomUtil.create('a', '', div);
        a.href = '#';
        a.title = 'Reset to Bangladesh (Jashore)';
        a.innerHTML = 'BD';
        L.DomEvent.on(a, 'click', L.DomEvent.stop).on(a, 'click', function() {
            map.setView([23.1667, 89.2167], 14);
            map.invalidateSize();
        });
        return div;
    };
    control.addTo(map);
}

// Initialize map
function initMap() {
    // Default center - Jashore, Bangladesh (23.1667°N, 89.2167°E)
    map = L.map('map', {
        center: [23.1667, 89.2167], // Jashore, Bangladesh
        zoom: 14, // Closer zoom for city view
        zoomControl: true
    });
    
    // Basemap layers
    const streets = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19
    });

    const satellite = L.tileLayer(
        'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        {
            attribution: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
            maxZoom: 19
        }
    );

    // Start with satellite
    satellite.addTo(map);

    // Optional label overlay (commented out; uncomment if you need labels)
    // const labels = L.tileLayer('https://{s}.basemaps.cartocdn.com/light_only_labels/{z}/{x}/{y}.png', {
    //     attribution: '© OpenStreetMap contributors © CARTO',
    //     pane: 'overlayPane'
    // }).addTo(map);

    // Layer control
    L.control.layers(
        { 'Satellite': satellite, 'Streets': streets },
        {},
        { position: 'topright', collapsed: true }
    ).addTo(map);

    // Reset control
    addResetControl();

    // Ensure map is centered on Jashore after tiles and layout settle
    map.whenReady(() => {
        map.setView([23.1667, 89.2167], 14);
        map.invalidateSize();
        setTimeout(() => {
            map.setView([23.1667, 89.2167], 14);
            map.invalidateSize();
        }, 300);
    });
}

// Create fire alert marker
function createFireMarker(alert) {
    // Determine marker color based on severity
    const colors = {
        'low': '#4caf50',
        'medium': '#ff9800',
        'high': '#ff5722',
        'critical': '#f44336'
    };

    const icon = L.divIcon({
        className: 'fire-marker',
        html: `<div style="
            width: 30px;
            height: 30px;
            background: ${colors[alert.severity]};
            border: 3px solid white;
            border-radius: 50%;
            box-shadow: 0 0 20px ${colors[alert.severity]};
            animation: pulse-marker 2s infinite;
        "></div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15]
    });

    const marker = L.marker([alert.latitude, alert.longitude], { icon: icon })
        .addTo(map)
        .bindPopup(createAlertPopup(alert));

    // Add pulsing animation
    marker.on('add', function() {
        this._icon.style.animation = 'pulse-marker 2s infinite';
    });

    marker.on('click', () => {
        selectAlert(alert.id);
    });

    return marker;
}

// Create alert popup content
function createAlertPopup(alert) {
    const time = new Date(alert.timestamp).toLocaleString();
    const waterSourcesList = alert.water_sources
        .map(ws => `
            <div class="water-source-item">
                <strong>${ws.name}</strong> (${ws.type}) - 
                ${ws.distance_km ? ws.distance_km.toFixed(2) + ' km' : 'N/A'}
                ${ws.capacity_liters ? ' - ' + (ws.capacity_liters / 1000).toFixed(1) + 'kL' : ''}
            </div>
        `).join('');

    const tempRow = alert.temperature_c != null ? `<p><strong>Temperature:</strong> ${alert.temperature_c.toFixed(1)} °C</p>` : '';
    const snapRow = alert.snapshot_url ? `<div style="margin-top: 0.5rem;"><img src="${alert.snapshot_url}" alt="snapshot" style="max-width: 280px; border-radius: 6px; border: 1px solid #333;"></div>` : '';
    const notesRow = alert.notes ? `<p><strong>Notes:</strong> ${alert.notes}</p>` : '';

    return `
        <div style="min-width: 260px;">
            <h3 style="margin: 0 0 0.5rem 0; color: #ff4444;">🔥 Fire Alert #${alert.id}</h3>
            <p><strong>Severity:</strong> <span class="alert-severity ${alert.severity}">${alert.severity}</span></p>
            <p><strong>Time:</strong> ${time}</p>
            <p><strong>Location:</strong> ${alert.latitude.toFixed(6)}, ${alert.longitude.toFixed(6)}</p>
            ${tempRow}
            ${notesRow}
            ${snapRow}
            <div class="water-source-info">
                <strong style="color: #4fc3f7;">Water Sources (${alert.water_sources.length}):</strong>
                ${waterSourcesList || '<p>No water sources found nearby</p>'}
            </div>
        </div>
    `;
}

// Create water source markers
function createWaterSourceMarkers(alert) {
    const markers = [];
    
    alert.water_sources.forEach(ws => {
        const colors = {
            'hydrant': '#2196F3',
            'building_reservoir': '#4CAF50',
            'lake': '#00BCD4',
            'pond': '#009688',
            'private_tanker': '#FF9800'
        };

        const icon = L.divIcon({
            className: 'water-source-marker',
            html: `<div style="
                width: 20px;
                height: 20px;
                background: ${colors[ws.type] || '#999'};
                border: 2px solid white;
                border-radius: 50%;
            "></div>`,
            iconSize: [20, 20],
            iconAnchor: [10, 10]
        });

        const marker = L.marker([ws.latitude, ws.longitude], { icon: icon })
            .addTo(map)
            .bindPopup(`
                <div>
                    <strong>${ws.name}</strong><br>
                    Type: ${ws.type.replace('_', ' ')}<br>
                    ${ws.distance_km ? 'Distance: ' + ws.distance_km.toFixed(2) + ' km<br>' : ''}
                    ${ws.capacity_liters ? 'Capacity: ' + (ws.capacity_liters / 1000).toFixed(1) + 'kL' : ''}
                </div>
            `);

        markers.push(marker);
    });

    return markers;
}

/**
 * Add AI UI helpers
 */
function ensureAIBanner() {
    let el = document.getElementById('aiBanner');
    if (!el) {
        el = document.createElement('div');
        el.id = 'aiBanner';
        el.className = 'ai-banner';
        el.innerHTML = `
            <div class="title">AI Incident Insights</div>
            <div class="value" id="aiText">Waiting for alerts...</div>
        `;
        document.body.appendChild(el);
    }
    return el;
}

function formatAIBadge(ai) {
    if (!ai) return '';
    return `<span class="badge ${ai.risk_level}">Risk: ${ai.risk_level.toUpperCase()} (${ai.risk_score})</span>
            <span class="badge ${ai.recommended_severity}">Recommend: ${ai.recommended_severity.toUpperCase()}</span>`;
}

// Modify addAlert to include AI info
const _orig_addAlert = addAlert;
addAlert = function(alert) {
    _orig_addAlert(alert);
    // Update AI banner
    const banner = ensureAIBanner();
    if (alert.ai) {
        const txt = `Risk ${alert.ai.risk_level.toUpperCase()} (${alert.ai.risk_score}) · Recommend ${String(alert.ai.recommended_severity).toUpperCase()} · ${alert.ai.rationale}`;
        document.getElementById('aiText').textContent = txt;
    } else {
        document.getElementById('aiText').textContent = 'No AI data for this alert';
    }

    // Enrich sidebar item with AI badges
    const item = document.getElementById(`alert-${alert.id}`);
    if (item) {
        const aiRow = document.createElement('div');
        aiRow.className = 'ai-row';
        aiRow.innerHTML = formatAIBadge(alert.ai);
        item.appendChild(aiRow);
    }
};

// Add alert to map and sidebar
function addAlert(alert) {
    // Create fire marker
    const fireMarker = createFireMarker(alert);
    alertMarkers.set(alert.id, fireMarker);

    // Create water source markers
    const waterMarkers = createWaterSourceMarkers(alert);
    waterSourceMarkers.set(alert.id, waterMarkers);

    // Add to sidebar
    addAlertToSidebar(alert);

    // Auto-fit map to show all markers
    if (alertMarkers.size === 1) {
        map.setView([alert.latitude, alert.longitude], 14);
    } else {
        const group = new L.featureGroup([
            fireMarker,
            ...waterMarkers
        ]);
        map.fitBounds(group.getBounds().pad(0.1));
    }
}

// Add alert to sidebar list
function addAlertToSidebar(alert) {
    const alertsList = document.getElementById('alertsList');
    const time = new Date(alert.timestamp).toLocaleString();
    
    const alertItem = document.createElement('div');
    alertItem.className = 'alert-item';
    alertItem.id = `alert-${alert.id}`;
    alertItem.onclick = () => selectAlert(alert.id);
    
    const tempBadge = alert.temperature_c != null ? `<span class="badge ${alert.ai ? alert.ai.risk_level : 'medium'}">${alert.temperature_c.toFixed(1)} °C</span>` : '';
    const camIcon = alert.snapshot_url ? '📷 ' : '';

    alertItem.innerHTML = `
        <div class="alert-header">
            <span class="alert-severity ${alert.severity}">${alert.severity}</span>
            <span class="alert-time">${time}</span>
        </div>
        <div class="alert-location">
            ${camIcon}📍 ${alert.latitude.toFixed(4)}, ${alert.longitude.toFixed(4)} ${tempBadge}
        </div>
        <div class="alert-water-sources">
            <div class="water-source-count">
                💧 ${alert.water_sources.length} water source(s) nearby
            </div>
        </div>
    `;
    
    alertsList.insertBefore(alertItem, alertsList.firstChild);
}

// Select alert (zoom to it)
function selectAlert(alertId) {
    // Remove active class from all alerts
    document.querySelectorAll('.alert-item').forEach(item => {
        item.classList.remove('active');
    });

    // Add active class to selected alert
    const alertItem = document.getElementById(`alert-${alertId}`);
    if (alertItem) {
        alertItem.classList.add('active');
    }

    // Zoom to alert
    const marker = alertMarkers.get(alertId);
    if (marker) {
        map.setView(marker.getLatLng(), 16);
        marker.openPopup();
        activeAlertId = alertId;
    }
}

// Remove alert from map
function removeAlert(alertId) {
    const marker = alertMarkers.get(alertId);
    if (marker) {
        map.removeLayer(marker);
        alertMarkers.delete(alertId);
    }

    const waterMarkers = waterSourceMarkers.get(alertId);
    if (waterMarkers) {
        waterMarkers.forEach(m => map.removeLayer(m));
        waterSourceMarkers.delete(alertId);
    }

    // Remove from sidebar
    const alertItem = document.getElementById(`alert-${alertId}`);
    if (alertItem) {
        alertItem.remove();
    }
}

// Clear all alerts
function clearAllAlerts() {
    alertMarkers.forEach((marker, id) => {
        removeAlert(id);
    });
}

// Handle server-side clear alerts button
async function clearServerAlerts() {
    try {
        const resp = await fetch('/api/admin/clear-alerts', { method: 'POST' });
        if (resp.ok) {
            clearAllAlerts();
            console.log('Server alerts cleared');
        } else {
            console.error('Failed to clear server alerts');
        }
    } catch (e) {
        console.error('Error clearing server alerts:', e);
    }
}

// Extend WebSocket message handling to process clear
const _orig_ws_onmessage = (evt) => {};

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;
    
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('WebSocket connected');
        updateConnectionStatus(true);
    };

    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === 'fire_alert') {
            const alert = message.data;
            if (typeof alert.timestamp === 'string') {
                alert.timestamp = new Date(alert.timestamp);
            }
            addAlert(alert);
        } else if (message.type === 'clear_alerts') {
            clearAllAlerts();
        }
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateConnectionStatus(false);
    };

    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateConnectionStatus(false);
        setTimeout(connectWebSocket, 3000);
    };
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const statusDot = document.getElementById('connectionStatus');
    const statusText = document.getElementById('connectionText');
    
    if (connected) {
        statusDot.className = 'status-dot connected';
        statusText.textContent = 'Connected';
    } else {
        statusDot.className = 'status-dot disconnected';
        statusText.textContent = 'Disconnected';
    }
}

// Simulate test alert
async function simulateAlert() {
    // Random location near Jashore, Bangladesh center
    const center = map.getCenter();
    const lat = center.lat + (Math.random() - 0.5) * 0.005; // Smaller range for Jashore
    const lon = center.lng + (Math.random() - 0.5) * 0.005;
    
    const severities = ['low', 'medium', 'high', 'critical'];
    const severity = severities[Math.floor(Math.random() * severities.length)];

    try {
        const response = await fetch('/api/alerts', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                latitude: lat,
                longitude: lon,
                severity: severity,
                device_id: 'TEST-DEVICE-001'
            })
        });

        if (response.ok) {
            console.log('Test alert created successfully');
        } else {
            console.error('Failed to create test alert');
        }
    } catch (error) {
        console.error('Error creating test alert:', error);
    }
}

// Load existing alerts on page load
async function loadExistingAlerts() {
    try {
        const response = await fetch('/api/alerts');
        const alerts = await response.json();
        
        alerts.forEach(alert => {
            if (typeof alert.timestamp === 'string') {
                alert.timestamp = new Date(alert.timestamp);
            }
            addAlert(alert);
        });
        
        // Ensure map shows Jashore if no alerts
        if (alerts.length === 0) {
            setTimeout(() => {
                map.setView([23.1667, 89.2167], 14);
                map.invalidateSize();
            }, 100);
        }
    } catch (error) {
        console.error('Error loading existing alerts:', error);
        // Still ensure map shows Jashore
        setTimeout(() => {
            map.setView([23.1667, 89.2167], 14);
            map.invalidateSize();
        }, 100);
    }
}

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    initMap();
    connectWebSocket();
    loadExistingAlerts();

    document.getElementById('testAlertBtn').addEventListener('click', simulateAlert);
    document.getElementById('clearAlertsBtn').addEventListener('click', clearAllAlerts);
    const clearServerBtn = document.getElementById('clearServerAlertsBtn');
    if (clearServerBtn) {
        clearServerBtn.addEventListener('click', clearServerAlerts);
    }
});

// Add CSS animation for pulsing markers
const style = document.createElement('style');
style.textContent = `
    @keyframes pulse-marker {
        0%, 100% {
            transform: scale(1);
            opacity: 1;
        }
        50% {
            transform: scale(1.2);
            opacity: 0.8;
        }
    }
`;
document.head.appendChild(style);

