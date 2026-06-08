import os
import time
from typing import Any, Dict, List, Optional, Tuple

# Load variables from a local .env file (ignored by Git) when running locally.
# On a hosted platform set these as real environment variables instead.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; env vars may already be set in the shell

import cv2
import numpy as np
import requests
import streamlit as st
from PIL import Image, ImageDraw
from streamlit_webrtc import RTCConfiguration, VideoTransformerBase, webrtc_streamer

from auth import login_page, logout, register_page


st.set_page_config(page_title="Vehicle Overload Detection", layout="wide")

# ── API credentials ─────────────────────────────────────────────────────────
# Values are read exclusively from environment variables (or a local .env file).
# Never hard-code secrets here. Copy .env.example → .env and fill in your keys.
ROBOFLOW_API_URL = os.getenv("ROBOFLOW_API_URL", "")  # e.g. https://detect.roboflow.com/my-model/1
ROBOFLOW_API_KEY = os.getenv("ROBOFLOW_API_KEY", "")  # Roboflow workspace API key
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")  # Telegram bot token from @BotFather
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")  # Target Telegram chat / group ID


def init_session_state():
    defaults = {
        "logged_in": False,
        "username": "",
        "upload_detections": [],
        "video_detections": [],
        "last_error": "",
        "last_annotated_image": None,
        "lat_input": "",
        "lon_input": "",
        "location_status_input": "Requesting browser location...",
        # Do NOT expose secrets in UI defaults
        "roboflow_api_key": None,
        "roboflow_api_url": None,
        "telegram_bot_token": None,
        "telegram_chat_id": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def get_current_page() -> str:
    page_value = st.query_params.get("page", "login")
    if isinstance(page_value, list):
        return page_value[0]
    return page_value or "login"


def load_app_styles():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(245, 158, 11, 0.18), transparent 26%),
                linear-gradient(180deg, #08111f 0%, #0f172a 100%);
        }
        [data-testid="stAppViewContainer"] > .main {
            background: transparent;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        [data-testid="stSidebar"] {
            background: rgba(7, 13, 24, 0.96);
            border-right: 1px solid rgba(255, 255, 255, 0.08);
        }
        .hero-panel {
            padding: 1.7rem 1.8rem;
            border-radius: 26px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background:
                linear-gradient(135deg, rgba(251, 191, 36, 0.12), rgba(15, 23, 42, 0.76)),
                rgba(8, 15, 30, 0.82);
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.24);
        }
        .hero-eyebrow {
            display: inline-block;
            padding: 0.3rem 0.8rem;
            border-radius: 999px;
            border: 1px solid rgba(255, 184, 0, 0.35);
            background: rgba(255, 184, 0, 0.12);
            color: #ffd56a;
            font-size: 0.78rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .hero-title {
            margin: 1rem 0 0.55rem;
            font-size: clamp(2rem, 3vw, 3.6rem);
            font-weight: 800;
            line-height: 1.06;
            color: #f8fafc;
        }
        .hero-copy {
            max-width: 46rem;
            color: rgba(226, 232, 240, 0.84);
            font-size: 1rem;
            line-height: 1.75;
        }
        .status-strip {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.9rem;
            margin-top: 1.25rem;
        }
        .status-card {
            padding: 1rem;
            border-radius: 18px;
            background: rgba(15, 23, 42, 0.68);
            border: 1px solid rgba(255, 255, 255, 0.08);
        }
        .status-label {
            color: rgba(148, 163, 184, 0.92);
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        .status-value {
            margin-top: 0.35rem;
            color: #f8fafc;
            font-size: 1.05rem;
            font-weight: 700;
            line-height: 1.35;
        }
        .section-shell {
            padding: 1.2rem;
            border-radius: 22px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background: rgba(8, 15, 30, 0.74);
        }
        .section-title {
            margin: 0;
            color: #f8fafc;
            font-size: 1.15rem;
            font-weight: 700;
        }
        .section-copy {
            margin: 0.35rem 0 0;
            color: rgba(226, 232, 240, 0.74);
            line-height: 1.7;
        }
        .metric-shell {
            padding: 1rem;
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.06);
        }
        .metric-label {
            color: rgba(148, 163, 184, 0.92);
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        .metric-value {
            color: #f8fafc;
            font-size: 1.75rem;
            font-weight: 800;
            margin-top: 0.3rem;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.6rem;
        }
        .stTabs [data-baseweb="tab"] {
            height: 3rem;
            border-radius: 999px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background: rgba(255, 255, 255, 0.04);
            color: #dbe4f0;
            padding: 0 1.2rem;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #f59e0b, #fbbf24);
            color: #161616 !important;
        }
        div[data-testid="stFileUploader"] {
            background: rgba(15, 23, 42, 0.56);
            border-radius: 18px;
            border: 1px dashed rgba(255, 255, 255, 0.14);
            padding: 0.6rem 0.8rem;
        }
        div[data-testid="stButton"] > button {
            border-radius: 14px;
            min-height: 3rem;
            font-weight: 700;
        }
        .st-key-lat_input,
        .st-key-lon_input,
        .st-key-location_status_input {
            display: none;
        }
        @media (max-width: 900px) {
            .status-strip {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# ------------------------------
# Automatic Location Retrieval using JavaScript
# ------------------------------
def get_location():
    st.components.v1.html(
        """
        <script>
        const doc = window.parent.document;
        const retryDelayMs = 1800;

        const setInputValue = (label, value) => {
            const input = doc.querySelector(`input[aria-label="${label}"]`);
            if (!input) {
                return false;
            }

            const prototype = Object.getPrototypeOf(input);
            const valueSetter = Object.getOwnPropertyDescriptor(prototype, "value").set;
            valueSetter.call(input, value);
            input.dispatchEvent(new Event("input", { bubbles: true }));
            input.dispatchEvent(new Event("change", { bubbles: true }));
            return true;
        };

        const pushLocation = (status, latitude, longitude) => {
            const okStatus = setInputValue("Location status", status);
            const okLat = setInputValue("Latitude", latitude);
            const okLon = setInputValue("Longitude", longitude);
            if (!(okStatus && okLat && okLon)) {
                window.setTimeout(() => pushLocation(status, latitude, longitude), 400);
            }
        };

        const mapError = (error) => {
            if (!error) {
                return "Requesting browser location...";
            }
            if (error.code === 1) {
                return "Location access is blocked. Please enable location permission in your browser settings and refresh the page.";
            }
            if (error.code === 2) {
                return "Location is unavailable. Please turn on device location services and try again.";
            }
            if (error.code === 3) {
                return "Location request timed out. Retrying automatically...";
            }
            return "Unable to detect browser location automatically. Please enable location access and try again.";
        };

        const detectLocation = () => {
            if (!navigator.geolocation) {
                pushLocation("This browser does not support location detection.", "", "");
                return;
            }

            navigator.geolocation.getCurrentPosition(
                (position) => {
                    pushLocation(
                        "Location detected automatically.",
                        position.coords.latitude.toFixed(6),
                        position.coords.longitude.toFixed(6)
                    );
                },
                (error) => {
                    pushLocation(mapError(error), "", "");
                    if (error && error.code === 3) {
                        window.setTimeout(detectLocation, retryDelayMs);
                    }
                },
                {
                    enableHighAccuracy: true,
                    timeout: 12000,
                    maximumAge: 60000
                }
            );
        };

        const initializeLocation = async () => {
            pushLocation("Requesting browser location...", "", "");

            if (!navigator.permissions || !navigator.permissions.query) {
                detectLocation();
                return;
            }

            try {
                const permissionStatus = await navigator.permissions.query({ name: "geolocation" });

                const syncPermissionMessage = () => {
                    if (permissionStatus.state === "denied") {
                        pushLocation(
                            "Location access is blocked. Please enable location permission in your browser settings and refresh the page.",
                            "",
                            ""
                        );
                    } else if (permissionStatus.state === "prompt") {
                        pushLocation(
                            "Please allow location access in your browser so the dashboard can attach GPS coordinates to alerts.",
                            "",
                            ""
                        );
                    }
                };

                permissionStatus.onchange = () => {
                    if (permissionStatus.state === "granted") {
                        detectLocation();
                    } else {
                        syncPermissionMessage();
                    }
                };

                syncPermissionMessage();
                if (permissionStatus.state !== "denied") {
                    detectLocation();
                }
            } catch (error) {
                detectLocation();
            }
        };

        window.setTimeout(initializeLocation, 250);
        </script>
        """,
        height=0,
    )
    lat = st.text_input("Latitude", key="lat_input", label_visibility="collapsed")
    lon = st.text_input("Longitude", key="lon_input", label_visibility="collapsed")
    status = st.text_input("Location status", key="location_status_input", label_visibility="collapsed")
    try:
        latitude = float(lat) if lat else None
        longitude = float(lon) if lon else None
    except ValueError:
        latitude, longitude = None, None
    return latitude, longitude, status or "Requesting browser location..."


def render_location_notice(lat, lon, location_status):
    if lat is not None and lon is not None:
        st.caption(f"Location detected automatically: {lat:.6f}, {lon:.6f}")
        return

    normalized_status = (location_status or "").lower()
    if "requesting" in normalized_status or "retrying" in normalized_status:
        st.info(location_status)
    else:
        st.warning(location_status)


def summarize_detection_counts(detections):
    if not detections:
        return "None"

    counts = {}
    for detection in detections:
        label = detection.get("class", "object")
        counts[label] = counts.get(label, 0) + 1
    return ", ".join(f"{label}: {count}" for label, count in counts.items())


def get_peak_confidence(detections):
    if not detections:
        return "0%"
    top_confidence = max(detection.get("confidence", 0.0) for detection in detections)
    return f"{top_confidence * 100:.1f}%"


def is_overloaded_detection(detection):
    label = str(detection.get("class", "")).strip().lower().replace("-", " ").replace("_", " ")
    if not label:
        return False
    if label in {"ot", "overload", "overloaded", "overloaded vehicle"}:
        return True
    if "not overloaded" in label or "non overload" in label or label in {"nt", "normal", "safe"}:
        return False
    return "overload" in label and "not" not in label


def get_overloaded_detections(detections):
    return [detection for detection in detections if is_overloaded_detection(detection)]


def render_hero(location_status, lat, lon):
    location_value = f"{lat:.6f}, {lon:.6f}" if lat is not None and lon is not None else location_status
    st.markdown(
        f"""
        <div class="hero-panel">
            <span class="hero-eyebrow">Operator Dashboard</span>
            <div class="hero-title">Vehicle overload monitoring with faster operator decisions.</div>
            <div class="hero-copy">
                Review uploaded images, monitor a live camera feed, and trigger alerts only when the system finds actionable detections.
                Browser location is requested automatically so the alert can include GPS coordinates when permission is allowed.
            </div>
            <div class="status-strip">
                <div class="status-card">
                    <div class="status-label">Operator</div>
                    <div class="status-value">{st.session_state.username}</div>
                </div>
                <div class="status-card">
                    <div class="status-label">Location</div>
                    <div class="status-value">{location_value}</div>
                </div>
                <div class="status-card">
                    <div class="status-label">Detection Service</div>
                    <div class="status-value">Roboflow API</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title, copy):
    st.markdown(
        f"""
        <div class="section-shell">
            <p class="section-title">{title}</p>
            <p class="section-copy">{copy}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label, value):
    st.markdown(
        f"""
        <div class="metric-shell">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_detection_summary(detections):
    metrics = st.columns(3)
    with metrics[0]:
        render_metric_card("Detections", str(len(detections)))
    with metrics[1]:
        render_metric_card("Peak confidence", get_peak_confidence(detections))
    with metrics[2]:
        render_metric_card("Classes", summarize_detection_counts(detections))


def render_detection_table(detections):
    table_rows = [
        {
            "Object": detection.get("class", "object"),
            "Confidence (%)": round(detection.get("confidence", 0.0) * 100, 2),
            "Width": round(detection.get("width", 0.0), 2),
            "Height": round(detection.get("height", 0.0), 2),
        }
        for detection in detections
    ]
    st.dataframe(table_rows, use_container_width=True, hide_index=True)


def dispatch_alert(detections, lat, lon):
    overloaded_detections = get_overloaded_detections(detections)
    if not overloaded_detections:
        raise RuntimeError("No overloaded vehicle detected, so Telegram alert was not sent.")
    return send_telegram_notification(overloaded_detections, lat, lon)

def send_alert_button(detections, lat, lon, key):
    overloaded_detections = get_overloaded_detections(detections)
    if st.button("Send Telegram Alert", use_container_width=True, key=key, disabled=not overloaded_detections):
        try:
            message_id = dispatch_alert(detections, lat, lon)
            st.success(f"Telegram alert sent successfully. Message ID: {message_id}")
        except Exception as exc:
            st.error(f"Telegram sending failed: {exc}")
    if detections and not overloaded_detections:
        st.caption("Telegram alerts stay off when the detected vehicle is not overloaded.")

# ------------------------------
# Telegram Notification
# ------------------------------
def send_telegram_notification(detected_objects, lat, lon):
    """Send a Telegram notification with detection details and location information."""
    bot_token = TELEGRAM_BOT_TOKEN
    chat_id = TELEGRAM_CHAT_ID
    if not bot_token or not chat_id:
        raise RuntimeError("Telegram Bot Token or Chat ID is missing. Please contact the administrator.")
        
    location_link = (
        f"https://www.google.com/maps?q={lat},{lon}"
        if lat is not None and lon is not None
        else "Location not available"
    )
    
    message_lines = ["🚨 *Object Detection Alert!* 🚨\n", "*Detected objects:*"]
    for obj in detected_objects:
        message_lines.append(
            f"- {obj.get('class', 'object')} ({obj.get('confidence', 0) * 100:.2f}%)"
        )
    message_lines.append("")
    message_lines.append(f"📍 *Location:* [View on Maps]({location_link})")
    
    message_body = "\n".join(message_lines)
    
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message_body,
        "parse_mode": "Markdown"
    }
    
    response = requests.post(url, json=payload)
    if not response.ok:
        raise RuntimeError(f"Telegram API error: {response.text}")
        
    return response.json().get("result", {}).get("message_id", "Unknown")

# ------------------------------
# SMS Notification via Twilio
# ------------------------------
def send_sms_notification(detected_objects, lat, lon):
    raise RuntimeError("Twilio SMS notifications have been removed from this dashboard.")
    location_link = (
        f"https://www.google.com/maps?q={lat},{lon}"
        if lat is not None and lon is not None
        else "Location not available"
    )
    
    message_body = "🚨 Object Detection Alert!\nDetected objects:\n"
    for obj in detected_objects:
        message_body += f"- {obj['class']} (Confidence: {obj['confidence']*100:.2f}%)\n"
    message_body += f"\n📍 Location: {location_link}"
    
    message_lines = ["Object Detection Alert", "Detected objects:"]
    for obj in detected_objects:
        message_lines.append(
            f"- {obj.get('class', 'object')} ({obj.get('confidence', 0) * 100:.2f}%)"
        )
    message_lines.append("")
    message_lines.append(f"Location: {location_link}")

    message = client.messages.create(
        body="\n".join(message_lines),
        from_=TWILIO_PHONE_NUMBER,
        to=TO_PHONE_NUMBER
    )
    return message.sid

# ------------------------------
# Inference via Roboflow API
# ------------------------------
def infer_image(image):
    """Convert a PIL image to JPEG bytes and send it to the Roboflow API."""
    api_key = ROBOFLOW_API_KEY
    api_url = ROBOFLOW_API_URL
    if not api_key:
        return None, "Roboflow API key is missing. Please contact the administrator."
    if not api_url:
        return None, "Roboflow API URL is missing. Please add your model's detect URL."

    image = image.convert("RGB")
    image_np = np.array(image)
    image_bgr = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
    success, img_encoded = cv2.imencode(".jpg", image_bgr)
    if not success:
        return None, "Could not encode the image for detection."

    try:
        response = requests.post(
            api_url,
            params={"api_key": api_key},
            files={"file": ("upload.jpg", img_encoded.tobytes(), "image/jpeg")},
            timeout=30,
        )
    except requests.RequestException as exc:
        return None, f"Detection request failed: {exc}"

    if response.status_code == 200:
        return response.json(), None

    try:
        error_message = response.json().get("message", response.text)
    except ValueError:
        error_message = response.text.strip() or "Unknown response"

    if response.status_code == 403:
        return None, (
            "Roboflow rejected the request with 403 Forbidden. "
            "Check whether the model endpoint or API key is still valid."
        )

    return None, f"Roboflow request failed with {response.status_code}: {error_message}"

# ------------------------------
# Draw Bounding Boxes for Detections
# ------------------------------
def draw_detections(image, detections):
    draw = ImageDraw.Draw(image)
    for detection in detections:
        x = detection.get("x", 0)
        y = detection.get("y", 0)
        w = detection.get("width", 0)
        h = detection.get("height", 0)
        left = x - w / 2
        top = y - h / 2
        right = x + w / 2
        bottom = y + h / 2
        draw.rectangle([left, top, right, bottom], outline="#f59e0b", width=4)
        label = f"{detection.get('class', 'object')} {detection.get('confidence', 0) * 100:.1f}%"
        draw.rectangle([left, max(top - 26, 0), right, top], fill="#0f172a", outline="#f59e0b", width=2)
        draw.text((left + 8, max(top - 22, 2)), label, fill="#f8fafc")
    return image

# ------------------------------
# Real-Time Video Processing via streamlit-webrtc
# ------------------------------
RTC_CONFIGURATION = RTCConfiguration({"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]})

class VideoDetector(VideoTransformerBase):
    def __init__(self):
        self.last_call_time = 0.0
        self.interval = 2
        self.detections = []
        self.last_auto_alert_time = 0.0

    def transform(self, frame):
        img = frame.to_ndarray(format="bgr24")
        current_time = time.time()
        if current_time - self.last_call_time > self.interval:
            self.last_call_time = current_time
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(img_rgb)
            result, error = infer_image(pil_img)
            st.session_state["last_error"] = error or ""
            if result:
                self.detections = result.get("predictions", [])
                overloaded_detections = get_overloaded_detections(self.detections)
                if overloaded_detections and (current_time - self.last_auto_alert_time > 60):
                    self.last_auto_alert_time = current_time
                    lat_val = st.session_state.get("lat_input")
                    lon_val = st.session_state.get("lon_input")
                    try:
                        lat = float(lat_val) if lat_val else None
                        lon = float(lon_val) if lon_val else None
                    except (ValueError, TypeError):
                        lat, lon = None, None
                    try:
                        dispatch_alert(overloaded_detections, lat, lon)
                    except Exception:
                        pass
            else:
                self.detections = []
            st.session_state["video_detections"] = self.detections
        if self.detections:
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(img_rgb)
            annotated = draw_detections(pil_img, self.detections)
            annotated = cv2.cvtColor(np.array(annotated), cv2.COLOR_RGB2BGR)
            return annotated
        else:
            return img


def render_upload_mode(lat, lon, location_status):
    render_section_header(
        "Upload inspection",
        "Use this workspace when you want one clear image review, annotated boxes, and a manual alert step after you verify the result.",
    )
    left_col, right_col = st.columns([1.05, 0.95], gap="large")
    image = None

    with left_col:
        uploaded_file = st.file_uploader(
            "Upload an image",
            type=["jpg", "jpeg", "png"],
            help="Choose a truck or vehicle image to send to the detection model.",
        )
        if uploaded_file is not None:
            image = Image.open(uploaded_file).convert("RGB")
            st.image(image, caption="Uploaded image", use_container_width=True)

        detect_clicked = st.button(
            "Run Detection",
            type="primary",
            use_container_width=True,
            disabled=image is None,
        )

        if detect_clicked and image is not None:
            with st.spinner("Running Roboflow detection..."):
                result, error = infer_image(image)

            st.session_state["last_error"] = error or ""
            if result:
                detections = result.get("predictions", [])
                st.session_state["upload_detections"] = detections
                st.session_state["last_annotated_image"] = draw_detections(image.copy(), detections) if detections else None
                
                overloaded_detections = get_overloaded_detections(detections)
                if overloaded_detections:
                    try:
                        dispatch_alert(overloaded_detections, lat, lon)
                        st.success("Automated alert sent successfully!")
                    except Exception as e:
                        st.error(f"Automated alert failed: {e}")
                elif detections:
                    st.info("Only non-overloaded vehicles were detected, so no Telegram alert was sent.")
            else:
                st.session_state["upload_detections"] = []
                st.session_state["last_annotated_image"] = None

    with right_col:
        detections = st.session_state.get("upload_detections", [])
        annotated_image = st.session_state.get("last_annotated_image")
        error = st.session_state.get("last_error", "")

        if error:
            st.error(error)
            if "403 Forbidden" in error:
                st.warning(
                    "The current Roboflow key or model endpoint is being rejected. "
                    "Update ROBOFLOW_API_KEY or ROBOFLOW_API_URL to restore detection."
                )
        elif detections:
            render_detection_summary(detections)
            st.image(annotated_image, caption="Detection result", use_container_width=True)
            render_detection_table(detections)
        elif image is not None:
            st.info("Run detection to see predictions, annotated output, and the alert action.")
        else:
            st.info("Upload an image to begin an inspection.")

        if lat is not None and lon is not None:
            st.caption(f"Auto-detected location: {lat:.6f}, {lon:.6f}")
        else:
            st.caption(location_status)

    send_alert_button(detections, lat, lon, "upload_telegram_alert")


def render_video_mode(lat, lon, location_status):
    render_section_header(
        "Live camera monitoring",
        "Use the webcam stream for continuous checks. The app refreshes detections every few seconds and lets you send the latest alert manually.",
    )
    st.info("Allow camera access in the browser to start real-time monitoring.")

    webrtc_streamer(
        key="realtime-video",
        video_transformer_factory=VideoDetector,
        rtc_configuration=RTC_CONFIGURATION,
    )

    error = st.session_state.get("last_error", "")
    detections = st.session_state.get("video_detections", [])

    if error:
        st.error(error)
    if detections:
        render_detection_summary(detections)
        render_detection_table(detections)
    else:
        st.caption("No live detections yet. Start the camera feed and wait for the next inference cycle.")

    if lat is not None and lon is not None:
        st.caption(f"Auto-detected location: {lat:.6f}, {lon:.6f}")
    else:
        st.caption(location_status)

    send_alert_button(detections, lat, lon, "video_telegram_alert")

# ------------------------------
# Main Application
# ------------------------------
def legacy_main():
    st.title("Real-Time Vehicle Overload Detection")
    mode = st.radio("Choose Input Method", ("Upload Image", "Real-Time Video"))
    
    # -----------------------------------------
    # Mode 1: Upload Image
    # -----------------------------------------
    if mode == "Upload Image":
        image = None
        uploaded_file = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png"])
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Input Image", use_column_width=True)
        
        if image is not None:
            # Automatically obtain location (hidden inputs will be set by JS)
            lat, lon, _ = get_location()
            if st.button("Detect Objects"):
                with st.spinner("Processing Image..."):
                    detections = infer_image(image)
                if detections:
                    detected_objects = detections.get("predictions", [])
                    if detected_objects:
                        st.subheader("Detected Objects:")
                        for detection in detected_objects:
                            st.write(f"- {detection['class']} (Confidence: {detection['confidence']*100:.2f}%)")
                        annotated_image = draw_detections(image.copy(), detected_objects)
                        st.image(annotated_image, caption="Detection Results", use_column_width=True)
                        # Send a Telegram alert only when overloaded vehicles are detected
                        try:
                            message_id = dispatch_alert(detected_objects, lat, lon)
                            st.success(f"Notification Sent! Message ID: {message_id}")
                        except Exception as e:
                            st.error(f"Failed to send Telegram alert: {e}")
                    else:
                        st.warning("No objects detected.")
                else:
                    st.error("Detection failed. Please try again.")
    
    # -----------------------------------------
    # Mode 2: Real-Time Video
    # -----------------------------------------
    elif mode == "Real-Time Video":
        st.header("Real-Time Video Detection")
        st.info("Your webcam stream will appear below with live detection overlays. Detection updates occur every few seconds.")
        webrtc_ctx = webrtc_streamer(
            key="realtime-video",
            video_transformer_factory=VideoDetector,
            rtc_configuration=RTC_CONFIGURATION,
        )
        
        st.markdown("---")
        st.subheader("Send Telegram Alert")
        st.markdown("Trigger a Telegram alert using the latest detection results along with your device's location.")
        # Get location automatically
        lat, lon, _ = get_location()
        if st.button("Send Telegram Alert"):
            detections = st.session_state.get("video_detections", [])
            if detections and len(detections) > 0:
                try:
                    message_id = dispatch_alert(detections, lat, lon)
                    st.success(f"Notification Sent! Message ID: {message_id}")
                except Exception as e:
                    st.error(f"Telegram sending failed: {e}")
            else:
                st.warning("No overloaded detections available for Telegram.")


def main():
    init_session_state()
    current_page = get_current_page()

    if not st.session_state.logged_in:
        if current_page == "register":
            register_page()
        else:
            login_page()
        st.stop()

    load_app_styles()

    st.sidebar.markdown("## Monitoring Session")
    st.sidebar.write(f"Logged in as `{st.session_state.username}`")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️Settings")
    # API Key and URL are now only set via environment variables for security
    st.session_state["roboflow_api_key"] = ROBOFLOW_API_KEY
    st.session_state["roboflow_api_url"] = ROBOFLOW_API_URL
    st.sidebar.markdown("---")

    st.sidebar.markdown("### Alert Delivery")
    st.sidebar.caption(
        "Telegram alerts are enabled for this dashboard. Browser location is attached automatically when permission is allowed."
    )
    # Telegram secrets are now only set via environment variables for security
    st.session_state["telegram_bot_token"] = TELEGRAM_BOT_TOKEN
    st.session_state["telegram_chat_id"] = TELEGRAM_CHAT_ID
    
    st.sidebar.markdown("---")

    st.sidebar.write("Run the app with `streamlit run quick.py` using the Python 3.13 environment where Streamlit is installed.")
    st.sidebar.button("Logout", on_click=logout, use_container_width=True)

    lat, lon, location_status = get_location()

    render_hero(location_status, lat, lon)
    render_location_notice(lat, lon, location_status)
    st.write("")

    upload_tab, video_tab = st.tabs(["Upload Image", "Real-Time Video"])

    with upload_tab:
        render_upload_mode(lat, lon, location_status)

    with video_tab:
        render_video_mode(lat, lon, location_status)

if __name__ == "__main__":
    main()
