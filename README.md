# 🚛 Vehicle Overload Detection System

> A real-time AI-powered dashboard for detecting overloaded vehicles, built with **Streamlit**, **Roboflow**, and **Telegram alerting**.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
- [Environment Variables](#-environment-variables)
- [Project Structure](#-project-structure)
- [Usage Guide](#-usage-guide)
- [Security Notes](#-security-notes)
- [Contributing](#-contributing)

---

## 🔍 Overview

This system detects overloaded vehicles using a custom-trained deep learning model hosted on **Roboflow**. When an overloaded vehicle is detected, the system automatically sends a **Telegram alert** with the GPS location of the monitoring operator.

It supports two modes of operation:
1. **Upload Inspection** — upload a single image for analysis
2. **Live Camera Monitoring** — continuous real-time detection via webcam

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎯 AI Detection | Roboflow-hosted model classifies vehicles as *overloaded* or *non-overloaded* |
| 📷 Live Camera | WebRTC-based real-time video stream with bounding box overlay |
| 🗺️ GPS Location | Browser Geolocation API automatically captures operator coordinates |
| 📲 Telegram Alerts | Instant alert with detection details + Google Maps link |
| 🔐 Auth System | Local username/password login for operator access |
| 🌙 Dark UI | Premium dark dashboard with glassmorphism design |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────┐
│           Operator Browser          │
│  ┌───────────┐   ┌───────────────┐  │
│  │ Login UI  │   │ Dashboard UI  │  │
│  │ (auth.py) │   │  (quick.py)   │  │
│  └───────────┘   └──────┬────────┘  │
└────────────────────────|────────────┘
                         │
           ┌─────────────┼─────────────┐
           ▼             ▼             ▼
    ┌─────────────┐ ┌──────────┐ ┌──────────────┐
    │  Roboflow   │ │ Geoloc.  │ │   Telegram   │
    │ Inference   │ │   API    │ │   Bot API    │
    │    API      │ │(Browser) │ │   (Alerts)   │
    └─────────────┘ └──────────┘ └──────────────┘
```

---

## 🛠️ Tech Stack

- **Frontend / App**: [Streamlit](https://streamlit.io/) + [streamlit-webrtc](https://github.com/whitphx/streamlit-webrtc)
- **Computer Vision**: [Roboflow Inference API](https://roboflow.com/)
- **Image Processing**: OpenCV, Pillow, NumPy
- **Alerts**: Telegram Bot API
- **Auth**: Local JSON-based user store
- **Language**: Python 3.10+

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

```bash
# Copy the template
copy .env.example .env      # Windows
cp .env.example .env        # macOS / Linux

# Then open .env in a text editor and fill in your real keys
```

> See [Environment Variables](#-environment-variables) for details on each key.

### 5. Run the app

```bash
streamlit run quick.py
```

Open your browser at `http://localhost:8501`

---

## 🔑 Environment Variables

Create a `.env` file (based on `.env.example`) with the following keys:

| Variable | Description | Where to get it |
|---|---|---|
| `ROBOFLOW_API_KEY` | Your Roboflow workspace API key | [app.roboflow.com](https://app.roboflow.com) → Settings |
| `ROBOFLOW_API_URL` | Full inference URL for your model | Roboflow model → Deploy → API |
| `TELEGRAM_BOT_TOKEN` | Token for your Telegram bot | [@BotFather](https://t.me/BotFather) on Telegram |
| `TELEGRAM_CHAT_ID` | Chat / group ID to receive alerts | [@userinfobot](https://t.me/userinfobot) on Telegram |

> ⚠️ **Never commit your `.env` file.** It is already listed in `.gitignore`.

### Deploying to Streamlit Cloud

Instead of a `.env` file, add the variables under **App Settings → Secrets** in the Streamlit Cloud dashboard using TOML format:

```toml
ROBOFLOW_API_KEY = "your_key"
ROBOFLOW_API_URL = "https://detect.roboflow.com/your-model/1"
TELEGRAM_BOT_TOKEN = "your_token"
TELEGRAM_CHAT_ID = "your_chat_id"
```

---

## 📁 Project Structure

```
FINAL CODE/
├── quick.py               # Main Streamlit application
├── auth.py                # Login / registration pages
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template (safe to commit)
├── .env                   # ⛔ Your real secrets  ← git-ignored
├── .gitignore             # Files excluded from Git
├── users.json             # ⛔ Operator accounts   ← git-ignored
├── notification.mp3       # Alert sound asset
├── system arch.drawio     # System architecture diagram
└── test/
    ├── images/            # Test dataset images
    └── labels/            # Test dataset labels
```

---

## 🖥️ Usage Guide

### Login

1. Open the app at `http://localhost:8501`
2. Sign in with your operator credentials, or click **Create an account**

### Upload Inspection Mode

1. Click the **Upload Inspection** tab
2. Drag and drop a vehicle image (JPG / PNG)
3. Click **Run Detection**
4. Review the annotated result and detection table
5. Click **Send Telegram Alert** if manual confirmation is needed

### Live Camera Mode

1. Click the **Live Camera Monitoring** tab
2. Allow camera access in your browser
3. The system will check for overloads every **2 seconds** automatically
4. Alerts are throttled to once per minute to avoid spam

### GPS Location

The browser will request your location automatically. If granted, it is attached to every Telegram alert as a Google Maps link.

---

## 🔒 Security Notes

- API keys are **never** stored in source code — they are read from environment variables or a local `.env` file.
- `users.json` (operator credentials) is **git-ignored** to keep passwords private.
- For production deployments, consider replacing the JSON user store with a proper database and hashed passwords.
- Rotate your Roboflow API key and Telegram bot token if they were ever committed accidentally.

---

## 📄 License

This project was developed as an undergraduate capstone project. All rights reserved by the authors.

---

## 🙏 Acknowledgements

- [Roboflow](https://roboflow.com/) for model hosting and inference API
- [Streamlit](https://streamlit.io/) for the rapid web app framework
- [streamlit-webrtc](https://github.com/whitphx/streamlit-webrtc) for real-time video streaming
- [Telegram Bot API](https://core.telegram.org/bots/api) for notifications
