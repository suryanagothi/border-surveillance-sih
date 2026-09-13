import express from 'express';
import cors from 'cors';
import http from 'http';
import path from 'path';
import { fileURLToPath } from 'url';
import { WebSocketServer, WebSocket } from 'ws';
import { db } from './db.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(express.json({ limit: '15mb' })); // Allows incident snapshot images
app.use('/alerts_snapshots', express.static(path.resolve(__dirname, '../../alerts_snapshots')));

// REST Endpoints
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ONLINE',
    system: 'AI Border Surveillance C2 Engine',
    uptime: process.uptime(),
    timestamp: new Date().toISOString()
  });
});

// Camera Management
app.get('/api/cameras', (req, res) => {
  res.json(db.getCameras());
});

app.get('/api/cameras/:id', (req, res) => {
  const cam = db.getCamera(req.params.id);
  if (!cam) return res.status(404).json({ error: 'Camera not found' });
  res.json(cam);
});

app.put('/api/cameras/:id', (req, res) => {
  const updated = db.updateCamera(req.params.id, req.body);
  if (!updated) return res.status(404).json({ error: 'Camera not found' });
  broadcast({ type: 'CAMERA_UPDATED', data: updated });
  res.json(updated);
});

// Incidents & Alerts
app.get('/api/incidents', (req, res) => {
  res.json(db.getIncidents());
});

app.post('/api/incidents', (req, res) => {
  const incident = db.addIncident(req.body);
  // Update camera threat status if incident is CRITICAL
  if (incident.severity === 'CRITICAL' && incident.cameraId) {
    db.updateCamera(incident.cameraId, { threatLevel: 'BREACH_ALERT' });
  }
  broadcast({ type: 'NEW_INCIDENT', data: incident });
  res.status(201).json(incident);
});

app.patch('/api/incidents/:id', (req, res) => {
  const updated = db.updateIncident(req.params.id, req.body);
  if (!updated) return res.status(404).json({ error: 'Incident not found' });
  broadcast({ type: 'INCIDENT_UPDATED', data: updated });
  res.json(updated);
});

app.post('/api/incidents/:id/dispatch', (req, res) => {
  const { unitId } = req.body;
  const result = db.dispatchPatrol(req.params.id, unitId);
  if (!result) return res.status(400).json({ error: 'Failed to dispatch patrol unit' });
  broadcast({ type: 'PATROL_DISPATCHED', data: result });
  res.json(result);
});

// Patrol Units
app.get('/api/patrol-units', (req, res) => {
  res.json(db.getPatrolUnits());
});

// Settings
app.get('/api/settings', (req, res) => {
  res.json(db.getSettings());
});

app.put('/api/settings', (req, res) => {
  const updated = db.updateSettings(req.body);
  broadcast({ type: 'SETTINGS_UPDATED', data: updated });
  res.json(updated);
});

// HTTP & WebSocket Server Setup
const server = http.createServer(app);
const wss = new WebSocketServer({ server, path: '/ws' });

function broadcast(message) {
  const payload = JSON.stringify(message);
  wss.clients.forEach(client => {
    if (client.readyState === WebSocket.OPEN) {
      client.send(payload);
    }
  });
}

wss.on('connection', (ws) => {
  console.log('[WS] Operator Terminal Connected');
  
  // Send initial sync
  ws.send(JSON.stringify({
    type: 'INIT_STATE',
    data: {
      cameras: db.getCameras(),
      recentIncidents: db.getIncidents().slice(0, 20),
      patrolUnits: db.getPatrolUnits(),
      settings: db.getSettings()
    }
  }));

  ws.on('message', (message) => {
    try {
      const parsed = JSON.parse(message);
      if (parsed.type === 'ALERT_TRIGGER') {
        const incident = db.addIncident(parsed.data);
        broadcast({ type: 'NEW_INCIDENT', data: incident });
      }
    } catch (err) {
      console.error('[WS] Error processing message:', err);
    }
  });

  ws.on('close', () => {
    console.log('[WS] Operator Terminal Disconnected');
  });
});

server.listen(PORT, () => {
  console.log(`[C2 Server] AI Border Surveillance Backend running on port ${PORT}`);
  console.log(`[C2 Server] WebSocket active on ws://localhost:${PORT}/ws`);
});
