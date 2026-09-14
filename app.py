import streamlit as st
import cv2
import time
import os
import threading
import numpy as np
import pandas as pd

# Core Pipeline Modules
from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard
from border_tracker import BorderDetectorTracker
from incident_manager import IncidentManager

# Intelligence Modules
from night_enhancer import NightVisionEnhancer
from forensic_extractors import ForensicAnalyzer
from behavior_analyzer import BehaviorAnalyzer

# Audio siren trigger (non-blocking thread)
def trigger_siren():
    if os.name == 'nt':
        import winsound
        winsound.Beep(2000, 200)

st.set_page_config(
    page_title="SENTINEL C2 - BORDER WATCH",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Cached Heavy Analyzers (prevents WinError 32 model lock conflicts)
@st.cache_resource(show_spinner="Initializing Neural Models & OCR Engines...")
def get_forensic_analyzer():
    return ForensicAnalyzer()

@st.cache_resource
def get_night_enhancer():
    return NightVisionEnhancer()

@st.cache_resource
def get_behavior_analyzer():
    return BehaviorAnalyzer()

# Initialize Session State
if "reader" not in st.session_state:
    st.session_state.reader = FreshFrameReader(0)
if "guard" not in st.session_state:
    st.session_state.guard = PerimeterGuard()
if "tracker" not in st.session_state:
    st.session_state.tracker = BorderDetectorTracker("yolov8n.pt")
if "incident_mgr" not in st.session_state:
    st.session_state.incident_mgr = IncidentManager()
if "night_enhancer" not in st.session_state:
    st.session_state.night_enhancer = get_night_enhancer()
if "forensic_analyzer" not in st.session_state:
    st.session_state.forensic_analyzer = get_forensic_analyzer()
if "behavior_analyzer" not in st.session_state:
    st.session_state.behavior_analyzer = get_behavior_analyzer()
if "captured_tracks" not in st.session_state:
    st.session_state.captured_tracks = set()
if "last_intruder_crop" not in st.session_state:
    st.session_state.last_intruder_crop = None
if "last_intruder_id" not in st.session_state:
    st.session_state.last_intruder_id = "NONE"
if "last_posture" not in st.session_state:
    st.session_state.last_posture = "CLEAR"
if "last_plate" not in st.session_state:
    st.session_state.last_plate = "N/A"
if "current_cam" not in st.session_state:
    st.session_state.current_cam = "0"

# Styling
st.markdown("""
<style>
.stApp { background-color: #081116; color: #c5d8dc; }
.top-nav { display: flex; justify-content: space-between; align-items: center; background: #0d1b22; border: 1px solid #1f3642; padding: 10px 20px; border-radius: 6px; margin-bottom: 12px; }
.brand-title { font-size: 20px; font-weight: 800; letter-spacing: 2px; color: #e3f3f5; }
.card-header { font-size: 11px; font-weight: bold; letter-spacing: 1.5px; color: #8faec0; border-bottom: 1px solid #1c333f; padding-bottom: 5px; margin-bottom: 8px; text-transform: uppercase; }
.profile-box { background: #091319; border: 1px solid #233e4d; padding: 10px; border-radius: 4px; font-size: 11px; line-height: 1.45; }
</style>
""", unsafe_allow_html=True)

# Sidebar Controls
with st.sidebar:
    st.markdown("## 🎥 CAMERA CONFIG")
    camera_input = st.text_input("Camera Source (0, 1, or video.mp4)", value="0")
    camera_id = st.text_input("Camera ID", "cam-01")

    if camera_input != st.session_state.current_cam:
        st.session_state.reader.update_source(camera_input)
        st.session_state.current_cam = camera_input
        st.success(f"Switched to: {camera_input}")

    st.markdown("---")
    st.markdown("## ⚙️ ANALYTICS TOGGLES")
    night_mode = st.toggle("🌙 Night-Vision (CLAHE Boost)", value=True)
    audio_siren_enabled = st.toggle("🔊 Sound Siren on Breach", value=True)
    anpr_enabled = st.toggle("🚗 Run ANPR on Vehicles", value=True)

    st.markdown("---")
    if st.button("CLEAR CAPTURE HISTORY"):
        st.session_state.captured_tracks.clear()
        st.session_state.last_intruder_crop = None
        st.session_state.last_intruder_id = "NONE"
        st.session_state.last_posture = "CLEAR"
        st.session_state.last_plate = "N/A"
        st.success("Capture memory reset.")

# Top Navigation
st.markdown("""
<div class="top-nav">
    <div class="brand-title">🛡️ ASTRA C2 - BORDER WATCH</div>
    <div style="font-size: 12px; color: #6fdce0;">SYSTEM ONLINE &nbsp;|&nbsp; SECTOR: ALPHA-01</div>
</div>
""", unsafe_allow_html=True)

# Main UI Layout
main_left, main_right = st.columns([3.3, 2.2])

with main_left:
    st.markdown('<div class="card-header">▣ CCTV LIVE VIDEO FEED &nbsp;&nbsp;|&nbsp;&nbsp; RESTRICTED GEOFENCE</div>', unsafe_allow_html=True)
    video_feed_placeholder = st.empty()

with main_right:
    top_r1, top_r2 = st.columns([1.0, 1.0])
    with top_r1:
        st.markdown('<div class="card-header">CAPTURED INTRUSION PHOTO</div>', unsafe_allow_html=True)
        photo_placeholder = st.empty()
    with top_r2:
        st.markdown('<div class="card-header">SUSPECT PROFILE CARD</div>', unsafe_allow_html=True)
        profile_card_placeholder = st.empty()

    st.markdown('<div class="card-header" style="margin-top: 10px;">LIVE UPDATING SQLITE INCIDENT LOG</div>', unsafe_allow_html=True)
    incident_table_placeholder = st.empty()

last_table_update = 0
last_siren_time = 0

while True:
    frame = st.session_state.reader.read_latest()

    if frame is None:
        video_feed_placeholder.warning("⚠️ Waiting for video stream input...")
        time.sleep(0.05)
        continue

    # Zero-Lag Optimization: Pre-scale high-res input to 480p
    h_orig, w_orig = frame.shape[:2]
    if w_orig > 854:
        frame = cv2.resize(frame, (854, 480), interpolation=cv2.INTER_AREA)

    # 1. Low-Light / Night Enhancement Module
    if night_mode:
        enhanced = st.session_state.night_enhancer.enhance(frame)
    else:
        enhanced = frame.copy()

    # 2. Multi-Class Tracking & Geofence Verification
    detections = st.session_state.tracker.process_frame(enhanced)
    detections, is_breach = st.session_state.guard.evaluate_breaches(detections, enhanced.shape)
    annotated = st.session_state.guard.draw_zones(enhanced.copy())
    h, w, _ = annotated.shape

    # Siren alert triggering
    if is_breach and audio_siren_enabled:
        if time.time() - last_siren_time > 0.8:
            threading.Thread(target=trigger_siren, daemon=True).start()
            last_siren_time = time.time()

    # 3. Behavioral Analysis, Biometrics & Incident Logging
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        status = det.get("zone_status", "CLEAR")
        track_id = det["track_id"]
        class_name = det.get("class_name", "target").upper()
        is_veh = det.get("is_vehicle", False)
        crop = frame[max(0, y1):min(h, y2), max(0, x1):min(w, x2)]

        # Behavior / Posture Evaluation
        posture = "UPRIGHT"
        if class_name == "PERSON":
            posture = st.session_state.behavior_analyzer.classify_posture(det["bbox"])

        # Bounding box & tag styling
        if status in ["BREACH", "LOITERING"]:
            box_color = (0, 0, 255)
            sub_tag = f" [{posture}]" if class_name == "PERSON" and posture != "UPRIGHT" else ""
            label = f"INTRUDER [{class_name}{sub_tag}] ID:{track_id:03d} [{status}]"
        else:
            box_color = (60, 220, 110)
            label = f"{class_name} [ID:{track_id:03d}]"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 2)
        cv2.putText(annotated, label, (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, box_color, 2)

        # Breach Forensic Handling
        if status in ["BREACH", "LOITERING"]:
            st.session_state.last_intruder_id = f"{track_id:03d}"
            st.session_state.last_posture = posture

            # Face Extraction Module
            display_crop = crop
            if class_name == "PERSON":
                face_crop = st.session_state.forensic_analyzer.extract_face(crop)
                if face_crop is not None and face_crop.size > 0:
                    display_crop = face_crop

            if display_crop is not None and display_crop.size > 0:
                st.session_state.last_intruder_crop = cv2.cvtColor(
                    cv2.resize(display_crop, (150, 150)), cv2.COLOR_BGR2RGB
                )

            # ANPR Engine Module
            detected_plate = "N/A"
            if is_veh and anpr_enabled:
                detected_plate = st.session_state.forensic_analyzer.read_license_plate(crop)
                st.session_state.last_plate = detected_plate

            # Single-event persistence dispatch
            if track_id not in st.session_state.captured_tracks:
                st.session_state.incident_mgr.log_breach(
                    frame=frame,
                    cam_id=camera_id,
                    tid=track_id,
                    cname=class_name,
                    zone="ZONE_A_RESTRICTED",
                    plate=detected_plate if is_veh else None,
                    bbox=[x1, y1, x2, y2]
                )
                st.session_state.incident_mgr.send_c2_alert({
                    "cameraId": camera_id,
                    "type": f"{status}_GEOFENCE",
                    "severity": "CRITICAL",
                    "trackId": track_id,
                    "className": class_name,
                    "posture": posture,
                    "plate": detected_plate,
                    "zone": "Sector Alpha"
                })
                st.session_state.captured_tracks.add(track_id)

    # Render Stream Feed
    frame_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
    try:
        video_feed_placeholder.image(frame_rgb, channels="RGB", width="stretch")
    except TypeError:
        video_feed_placeholder.image(frame_rgb, channels="RGB", use_container_width=True)

    # Render Intruder Evidence Photo
    if st.session_state.last_intruder_crop is not None:
        photo_placeholder.image(st.session_state.last_intruder_crop, caption=f"ID: {st.session_state.last_intruder_id}", width=150)
    else:
        photo_placeholder.markdown('<div class="profile-box" style="height:150px; display:flex; align-items:center; justify-content:center;">NO INTRUSIONS</div>', unsafe_allow_html=True)

    # Render Tactical Profile Card
    profile_card_placeholder.markdown(f"""
    <div class="profile-box">
        <div style="color: #ff5252; font-weight: bold;">TARGET [{st.session_state.last_intruder_id}]</div>
        <b>ZONE:</b> SECTOR ALPHA (TOP-LEFT)<br>
        <b>POSTURE:</b> {st.session_state.last_posture}<br>
        <b>PLATE / ANPR:</b> {st.session_state.last_plate}<br>
        <b>STATUS:</b> {"CRITICAL BREACH" if is_breach else "PERIMETER CLEAR"}<br>
        <b>SIREN:</b> {"ACTIVE" if audio_siren_enabled else "MUTED"}
    </div>
    """, unsafe_allow_html=True)

    # Refresh SQLite Log Table every 1.5s
    if time.time() - last_table_update > 1.5:
        df = st.session_state.incident_mgr.get_recent_logs(limit=8)
        if len(df) > 0:
            display_df = df[["timestamp", "zone_status", "track_id", "camera_id", "class_name"]].copy()
            display_df.columns = ["TIME", "EVENT TYPE", "TARGET ID", "CAMERA", "CLASS"]
            try:
                incident_table_placeholder.dataframe(display_df, width="stretch", hide_index=True)
            except TypeError:
                incident_table_placeholder.dataframe(display_df, use_container_width=True, hide_index=True)
        last_table_update = time.time()

    time.sleep(0.01)