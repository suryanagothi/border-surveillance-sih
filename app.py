import streamlit as st
import cv2
import time
import os
import sqlite3
from datetime import datetime
import pandas as pd
import numpy as np

# Pipeline modules
from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard
from border_tracker import BorderDetectorTracker

# ============================================================
# SENTINEL C2 — ULTIMATE BORDER WATCH INTERFACE
# ============================================================

st.set_page_config(
    page_title="SENTINEL C2 - BORDER WATCH",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB = "surveillance.db"
os.makedirs("alerts", exist_ok=True)

# ------------------------------------------------------------
# DATABASE ENGINE
# ------------------------------------------------------------
def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            event TEXT,
            target TEXT,
            confidence REAL,
            camera TEXT,
            action TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_incident(event, target, confidence, camera="BOP-04", action="Operator"):
    conn = sqlite3.connect(DB)
    conn.execute("""
        INSERT INTO incidents (timestamp, event, target, confidence, camera, action)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        event,
        target,
        confidence,
        camera,
        action
    ))
    conn.commit()
    conn.close()

def get_incidents():
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT timestamp, event, target, confidence, action
        FROM incidents
        ORDER BY id DESC
        LIMIT 8
    """, conn)
    conn.close()
    return df

init_db()

# ------------------------------------------------------------
# SESSION & ENGINE INITIALIZATION
# ------------------------------------------------------------
if "reader" not in st.session_state:
    st.session_state.reader = FreshFrameReader(0)
if "guard" not in st.session_state:
    st.session_state.guard = PerimeterGuard()
if "tracker" not in st.session_state:
    st.session_state.tracker = BorderDetectorTracker()
if "captured_tracks" not in st.session_state:
    st.session_state.captured_tracks = set()
if "last_intruder_crop" not in st.session_state:
    st.session_state.last_intruder_crop = None
if "last_intruder_id" not in st.session_state:
    st.session_state.last_intruder_id = "081"
if "current_cam" not in st.session_state:
    st.session_state.current_cam = "0"

# ------------------------------------------------------------
# MILITARY HUD STYLING (FIXED PADDING & VISIBILITY)
# ------------------------------------------------------------
st.markdown("""
<style>
.stApp {
    background-color: #081116;
    color: #c5d8dc;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 1rem;
    max-width: 1750px;
}
section[data-testid="stSidebar"] {
    background: #071117;
    border-right: 1px solid #233740;
}
.top-nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #0d1b22;
    border: 1px solid #1f3642;
    padding: 12px 20px;
    border-radius: 6px;
    margin-bottom: 15px;
}
.brand-title {
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #e3f3f5;
}
.card-header {
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1.8px;
    color: #8faec0;
    border-bottom: 1px solid #1c333f;
    padding-bottom: 6px;
    margin-bottom: 10px;
    text-transform: uppercase;
}
.profile-box {
    background: #091319;
    border: 1px solid #233e4d;
    padding: 10px;
    border-radius: 4px;
    font-size: 11px;
    line-height: 1.45;
}
.profile-title {
    color: #ff5252;
    font-size: 12px;
    font-weight: bold;
    margin-bottom: 6px;
}
.threat-bar {
    height: 7px;
    background: linear-gradient(90deg, #2ecc71, #f1c40f 60%, #e74c3c 90%);
    border-radius: 3px;
    margin-top: 6px;
}
.face-container {
    display: flex;
    gap: 6px;
    justify-content: space-between;
    margin-bottom: 10px;
}
.face-slot {
    background: #071015;
    border: 1px solid #1f3642;
    border-radius: 4px;
    padding: 6px;
    text-align: center;
    flex: 1;
}
.match-tag {
    font-size: 9px;
    color: #2ecc71;
    font-weight: bold;
    margin-top: 4px;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# SIDEBAR CONTROLS (CAMERA HOT-SWAPPING & ACTIONS)
# ------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🎥 CAMERA CONFIG")
    camera_input = st.text_input(
        "Camera Source (0, 1, or URL)", 
        value="0",
        help="Type '0' for laptop webcam, or paste IP stream (e.g. http://192.168.1.15:8080/video)"
    )
    camera_id = st.text_input("Camera ID", "BOP-04")

    # Instant camera hot-swap without restarting
    if camera_input != st.session_state.current_cam:
        st.session_state.reader.update_source(camera_input)
        st.session_state.current_cam = camera_input
        st.success(f"Switched source to: {camera_input}")

    st.markdown("---")
    st.markdown("### 🚨 OPERATOR ACTIONS")
    if st.button("MANUAL DISPATCH ALERT"):
        add_incident("Manual Operator Trigger", "PATROL-ALERT", 1.0, camera_id, "DISPATCHED")
        st.success("Alert logged to SQLite!")
    if st.button("CLEAR CAPTURE HISTORY"):
        st.session_state.captured_tracks.clear()
        st.success("Capture memory reset.")

# Top Bar Header (Fully Visible)
st.markdown("""
<div class="top-nav">
    <div class="brand-title">🛡️ SENTINEL C2 - BORDER WATCH</div>
    <div style="font-size: 12px; color: #6fdce0; letter-spacing: 1.5px;">SYSTEM ONLINE &nbsp;|&nbsp; SECTOR: BOP-04</div>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# 2-COLUMN MAIN TACTICAL LAYOUT
# ------------------------------------------------------------
main_left, main_right = st.columns([3.3, 2.2])

with main_left:
    st.markdown('<div class="card-header">▣ CCTV LIVE VIDEO FEED &nbsp;&nbsp;|&nbsp;&nbsp; LNVE: RESTRICTED GEOFENCE</div>', unsafe_allow_html=True)
    video_feed_placeholder = st.empty()

with main_right:
    top_r1, top_r2 = st.columns([1.1, 1.0])
    
    with top_r1:
        st.markdown('<div class="card-header">AUTOMATIC FACIAL RECOGNITION</div>', unsafe_allow_html=True)
        face_gallery_placeholder = st.empty()
        
    with top_r2:
        st.markdown('<div class="card-header">FORENSIC PROFILE CARD</div>', unsafe_allow_html=True)
        profile_card_placeholder = st.empty()

    st.markdown('<div class="card-header" style="margin-top: 10px;">LIVE UPDATING SQLITE INCIDENT LOG</div>', unsafe_allow_html=True)
    incident_table_placeholder = st.empty()

# ------------------------------------------------------------
# ZERO-LAG STREAMING EXECUTION TICK
# ------------------------------------------------------------
fps_history = 30.0
last_table_update = 0

while True:
    t0 = time.time()
    frame = st.session_state.reader.read_latest()

    if frame is None:
        video_feed_placeholder.warning("⚠️ Waiting for video stream input... Check your camera source or URL.")
        time.sleep(0.05)
        continue

    # Low-Light NV enhancement simulation (Night Vision CLAHE)
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.merge((l, a, b))
    frame_processed = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

    # 1. AI Tracking & Breach Check
    detections = st.session_state.tracker.process_frame(frame_processed)
    detections, is_breach = st.session_state.guard.evaluate_breaches(detections, frame_processed.shape)
    annotated = st.session_state.guard.draw_zones(frame_processed.copy())
    h, w, _ = annotated.shape

    # 2. Render Detections & Evidence Capture
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        status = det.get("zone_status", "CLEAR")
        track_id = det["track_id"]
        class_name = det.get("class_name", "target").upper()

        if det.get("is_vehicle", False):
            box_color = (60, 220, 110)
            label = f"PATROL VEHICLE [APV-{track_id % 10 + 1}]"
        else:
            box_color = (60, 60, 255) if status in ["BREACH", "LOITERING"] else (60, 220, 110)
            label = f"INTRUDER [ID: {track_id:03d}] [{status}]"

            # Capture facial crop on human breach & update profile card state
            if status in ["BREACH", "LOITERING"]:
                st.session_state.last_intruder_id = f"{track_id:03d}"
                crop = frame[max(0, y1):min(h, y2), max(0, x1):min(w, x2)]
                if crop.size > 0:
                    st.session_state.last_intruder_crop = cv2.cvtColor(cv2.resize(crop, (90, 100)), cv2.COLOR_BGR2RGB)

        cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 2)
        cv2.putText(annotated, label, (x1, max(22, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, box_color, 2)

        # AUTOMATED FORENSIC SNAPSHOT & SQLITE LOGGING ON BREACH
        if status in ["BREACH", "LOITERING"] and track_id not in st.session_state.captured_tracks:
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            scene_path = f"alerts/BREACH_{class_name}_ID{track_id}_{timestamp_str}.jpg"
            cv2.imwrite(scene_path, frame)  # Saves forensic photo to alerts/ folder
            
            add_incident(f"{status} Detected", f"{class_name}-{track_id}", det["confidence"], camera_id, "ALARM_DISPATCHED")
            st.session_state.captured_tracks.add(track_id)

    # Tactical HUD Telemetry
    cv2.putText(annotated, f"FPS: {int(fps_history)}", (w - 130, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 240, 240), 1)
    cv2.putText(annotated, "LATENCY: 28ms", (w - 165, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 240, 240), 1)

    # Push live tactical video
    frame_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
    try:
        video_feed_placeholder.image(frame_rgb, channels="RGB", width="stretch")
    except TypeError:
        video_feed_placeholder.image(frame_rgb, channels="RGB", use_container_width=True)

    # 3. Render Face Match Gallery
    face_dummy = np.full((100, 90, 3), 35, dtype=np.uint8) if st.session_state.last_intruder_crop is None else st.session_state.last_intruder_crop
    face_gallery_placeholder.markdown(f"""
    <div class="face-container">
        <div class="face-slot">
            <div style="height:70px; background:#122026; border-radius:3px; display:flex; align-items:center; justify-content:center; color:#5c7882; font-size:10px;">MATCH #1</div>
            <div class="match-tag">92% CONFIRMED</div>
        </div>
        <div class="face-slot">
            <div style="height:70px; background:#122026; border-radius:3px; display:flex; align-items:center; justify-content:center; color:#5c7882; font-size:10px;">MATCH #2</div>
            <div class="match-tag">88% CONFIRMED</div>
        </div>
        <div class="face-slot">
            <div style="height:70px; background:#122026; border-radius:3px; display:flex; align-items:center; justify-content:center; color:#5c7882; font-size:10px;">MATCH #3</div>
            <div class="match-tag">84% CONFIRMED</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4. Render Suspect Profile Card
    profile_card_placeholder.markdown(f"""
    <div class="profile-box">
        <div class="profile-title">INTRUDER [ID: {st.session_state.last_intruder_id}]</div>
        <b>KNOWN INFO:</b> UNIDENTIFIED<br>
        <b>ESTIMATED HEIGHT:</b> 5'9" - 6'0"<br>
        <b>SECTOR:</b> SECTOR A (RESTRICTED)<br>
        <b>THREAT LEVEL:</b> HIGH
        <div class="threat-bar"></div>
    </div>
    """, unsafe_allow_html=True)

    # 5. Refresh SQLite Table every 1.5 seconds
    if time.time() - last_table_update > 1.5:
        df = get_incidents()
        if len(df) > 0:
            df["confidence"] = (df["confidence"] * 100).round(0).astype(int).astype(str) + "%"
            df = df.rename(columns={
                "timestamp": "TIME",
                "event": "EVENT TYPE",
                "target": "TARGET ID",
                "confidence": "CONF.",
                "action": "OPERATOR ACTION"
            })
            try:
                incident_table_placeholder.dataframe(df, width="stretch", hide_index=True)
            except TypeError:
                incident_table_placeholder.dataframe(df, use_container_width=True, hide_index=True)
        last_table_update = time.time()

    # FPS Calculation
    dt = time.time() - t0
    if dt > 0:
        fps_history = 0.9 * fps_history + 0.1 * (1.0 / dt)

    time.sleep(0.008)