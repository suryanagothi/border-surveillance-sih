import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DATA_DIR = path.join(__dirname, '../data');
const DB_FILE = path.join(DATA_DIR, 'db.json');

// Ensure data directory exists
if (!fs.existsSync(DATA_DIR)) {
  fs.mkdirSync(DATA_DIR, { recursive: true });
}

// Initial seed data for Border Surveillance
const DEFAULT_CAMERAS = [
  {
    id: 'cam-01',
    name: 'Sector Alpha - Desert Perimeter Fence',
    sector: 'ALPHA-01',
    location: { lat: 31.7825, lng: -106.4215 },
    streamType: 'procedural', // 'procedural', 'webcam', 'file', 'rtsp'
    proceduralPreset: 'desert_fence',
    status: 'ONLINE',
    fps: 30,
    resolution: '1080p',
    fovAngle: 65,
    azimuth: 185,
    elevation: -12,
    threatLevel: 'NORMAL',
    mode: 'NORMAL', // 'NORMAL', 'THERMAL', 'WHITE_HOT', 'NIGHT_VISION'
    tripwires: [
      {
        id: 'tw-01',
        name: 'Primary Perimeter Line',
        p1: { x: 0.05, y: 0.65 },
        p2: { x: 0.95, y: 0.65 },
        direction: 'inbound', // breach when crossing down into restricted zone
        enabled: true,
      }
    ],
    geofences: [
      {
        id: 'geo-01',
        name: 'Buffer Security Strip',
        type: 'RESTRICTED', // 'RESTRICTED', 'WARNING', 'SAFE'
        color: '#ef4444',
        points: [
          { x: 0.05, y: 0.65 },
          { x: 0.95, y: 0.65 },
          { x: 0.95, y: 0.95 },
          { x: 0.05, y: 0.95 }
        ],
        enabled: true,
      }
    ]
  },
  {
    id: 'cam-02',
    name: 'Sector Bravo - Mountain Pass Thermal FLIR',
    sector: 'BRAVO-04',
    location: { lat: 31.7942, lng: -106.4028 },
    streamType: 'procedural',
    proceduralPreset: 'mountain_thermal',
    status: 'ONLINE',
    fps: 30,
    resolution: '1080p',
    fovAngle: 50,
    azimuth: 220,
    elevation: -8,
    threatLevel: 'NORMAL',
    mode: 'THERMAL',
    tripwires: [
      {
        id: 'tw-02',
        name: 'Ridge Pass Tripwire',
        p1: { x: 0.1, y: 0.55 },
        p2: { x: 0.9, y: 0.55 },
        direction: 'inbound',
        enabled: true,
      }
    ],
    geofences: [
      {
        id: 'geo-02',
        name: 'Ridge Defile Zone',
        type: 'RESTRICTED',
        color: '#f97316',
        points: [
          { x: 0.1, y: 0.55 },
          { x: 0.9, y: 0.55 },
          { x: 0.9, y: 0.90 },
          { x: 0.1, y: 0.90 }
        ],
        enabled: true,
      }
    ]
  },
  {
    id: 'cam-03',
    name: 'Sector Charlie - Rio Grande River Crossing',
    sector: 'CHARLIE-02',
    location: { lat: 31.7698, lng: -106.4431 },
    streamType: 'procedural',
    proceduralPreset: 'river_crossing',
    status: 'ONLINE',
    fps: 30,
    resolution: '1080p',
    fovAngle: 75,
    azimuth: 160,
    elevation: -15,
    threatLevel: 'NORMAL',
    mode: 'NORMAL',
    tripwires: [
      {
        id: 'tw-03',
        name: 'River Bank Demarcation',
        p1: { x: 0.0, y: 0.60 },
        p2: { x: 1.0, y: 0.60 },
        direction: 'inbound',
        enabled: true,
      }
    ],
    geofences: [
      {
        id: 'geo-03',
        name: 'Shallow Waters No-Go Area',
        type: 'RESTRICTED',
        color: '#ef4444',
        points: [
          { x: 0.05, y: 0.60 },
          { x: 0.95, y: 0.60 },
          { x: 0.95, y: 0.98 },
          { x: 0.05, y: 0.98 }
        ],
        enabled: true,
      }
    ]
  },
  {
    id: 'cam-04',
    name: 'Sector Delta - Checkpoint Bravo Access Gate',
    sector: 'DELTA-01',
    location: { lat: 31.7612, lng: -106.4589 },
    streamType: 'procedural',
    proceduralPreset: 'checkpoint_gate',
    status: 'ONLINE',
    fps: 30,
    resolution: '1080p',
    fovAngle: 60,
    azimuth: 355,
    elevation: -5,
    threatLevel: 'NORMAL',
    mode: 'NIGHT_VISION',
    tripwires: [
      {
        id: 'tw-04',
        name: 'Vehicle Barrier Line',
        p1: { x: 0.2, y: 0.70 },
        p2: { x: 0.8, y: 0.70 },
        direction: 'inbound',
        enabled: true,
      }
    ],
    geofences: [
      {
        id: 'geo-04',
        name: 'Unauthorized Approach Zone',
        type: 'WARNING',
        color: '#eab308',
        points: [
          { x: 0.15, y: 0.40 },
          { x: 0.85, y: 0.40 },
          { x: 0.85, y: 0.75 },
          { x: 0.15, y: 0.75 }
        ],
        enabled: true,
      }
    ]
  }
];

const DEFAULT_PATROL_UNITS = [
  { id: 'patrol-1', callsign: 'QRF Team Alpha', status: 'PATROLLING', location: { lat: 31.7810, lng: -106.4250 }, sector: 'ALPHA' },
  { id: 'patrol-2', callsign: 'Interceptor Viper 2', status: 'STANDBY', location: { lat: 31.7915, lng: -106.4090 }, sector: 'BRAVO' },
  { id: 'patrol-3', callsign: 'Riverine Unit 01', status: 'PATROLLING', location: { lat: 31.7680, lng: -106.4400 }, sector: 'CHARLIE' },
  { id: 'patrol-4', callsign: 'Aerial Drone Falcon-9', status: 'AIRBORNE', location: { lat: 31.7750, lng: -106.4300 }, sector: 'TACTICAL_UAV' }
];

function loadDb() {
  if (!fs.existsSync(DB_FILE)) {
    const initialData = {
      cameras: DEFAULT_CAMERAS,
      incidents: [],
      patrolUnits: DEFAULT_PATROL_UNITS,
      settings: {
        audioAlerts: true,
        aiSensitivity: 0.65,
        falseAlarmFilter: true,
        loiteringThresholdSec: 6
      }
    };
    fs.writeFileSync(DB_FILE, JSON.stringify(initialData, null, 2));
    return initialData;
  }
  try {
    const content = fs.readFileSync(DB_FILE, 'utf-8');
    return JSON.parse(content);
  } catch (err) {
    console.error('Error reading db.json, returning default data:', err);
    return {
      cameras: DEFAULT_CAMERAS,
      incidents: [],
      patrolUnits: DEFAULT_PATROL_UNITS,
      settings: { audioAlerts: true, aiSensitivity: 0.65, falseAlarmFilter: true, loiteringThresholdSec: 6 }
    };
  }
}

function saveDb(data) {
  try {
    fs.writeFileSync(DB_FILE, JSON.stringify(data, null, 2));
  } catch (err) {
    console.error('Error saving db.json:', err);
  }
}

export const db = {
  getCameras() {
    const data = loadDb();
    return data.cameras;
  },
  getCamera(id) {
    const data = loadDb();
    return data.cameras.find(c => c.id === id);
  },
  updateCamera(id, updates) {
    const data = loadDb();
    const idx = data.cameras.findIndex(c => c.id === id);
    if (idx !== -1) {
      data.cameras[idx] = { ...data.cameras[idx], ...updates };
      saveDb(data);
      return data.cameras[idx];
    }
    return null;
  },
  getIncidents() {
    const data = loadDb();
    return data.incidents.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
  },
  addIncident(incident) {
    const data = loadDb();
    const cam = data.cameras.find(c => c.id === incident.cameraId) || {};
    const record = {
      id: `inc-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      timestamp: incident.timestamp || new Date().toISOString(),
      status: incident.status || 'OPEN', // 'OPEN', 'ACKNOWLEDGED', 'DISPATCHED', 'RESOLVED'
      dispatchedUnit: incident.dispatchedUnit || null,
      notes: incident.notes || '',
      cameraId: incident.cameraId || 'cam-01',
      cameraName: incident.cameraName || cam.name || 'Sector Alpha - Desert Perimeter Fence',
      sector: incident.sector || cam.sector || 'ALPHA-01',
      type: incident.type || 'ZONE_INTRUSION',
      severity: incident.severity || 'CRITICAL',
      targetClass: incident.targetClass || incident.className || 'person',
      confidence: incident.confidence ?? 95,
      location: incident.location || cam.location || { lat: 31.7825, lng: -106.4215 },
      snapshot: incident.snapshot || (incident.snapshotPath ? (incident.snapshotPath.startsWith('/') ? incident.snapshotPath : `/${incident.snapshotPath}`) : undefined),
      ...incident
    };
    record.targetClass = record.targetClass || record.className || 'person';
    record.cameraName = record.cameraName || cam.name || 'Sector Alpha - Desert Perimeter Fence';
    record.sector = record.sector || cam.sector || 'ALPHA-01';
    record.confidence = record.confidence ?? 95;

    data.incidents.unshift(record);
    // Keep max 200 incidents in persistent storage
    if (data.incidents.length > 200) {
      data.incidents = data.incidents.slice(0, 200);
    }
    saveDb(data);
    return record;
  },
  updateIncident(id, updates) {
    const data = loadDb();
    const idx = data.incidents.findIndex(i => i.id === id);
    if (idx !== -1) {
      data.incidents[idx] = { ...data.incidents[idx], ...updates };
      saveDb(data);
      return data.incidents[idx];
    }
    return null;
  },
  getPatrolUnits() {
    const data = loadDb();
    return data.patrolUnits;
  },
  dispatchPatrol(incidentId, unitId) {
    const data = loadDb();
    const incIdx = data.incidents.findIndex(i => i.id === incidentId);
    const unit = data.patrolUnits.find(u => u.id === unitId);
    if (incIdx !== -1 && unit) {
      data.incidents[incIdx].status = 'DISPATCHED';
      data.incidents[incIdx].dispatchedUnit = unit.callsign;
      data.incidents[incIdx].dispatchedAt = new Date().toISOString();
      unit.status = 'EN_ROUTE';
      saveDb(data);
      return { incident: data.incidents[incIdx], unit };
    }
    return null;
  },
  getSettings() {
    const data = loadDb();
    return data.settings;
  },
  updateSettings(settings) {
    const data = loadDb();
    data.settings = { ...data.settings, ...settings };
    saveDb(data);
    return data.settings;
  }
};
