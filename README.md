# AVERT (Automated Volumetric Emergency Response & Technology)

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green?style=for-the-badge&logo=fastapi)
![YOLOv8](https://img.shields.io/badge/YOLOv8-AI%20Detection-purple?style=for-the-badge&logo=ultralytics)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-yellow?style=for-the-badge&logo=javascript)
![Leaflet](https://img.shields.io/badge/Leaflet-Mapping-brightgreen?style=for-the-badge&logo=leaflet)

**From 12 Minutes to 12 Seconds: An AI-Powered Co-Pilot for Emergency Responders.**

---

**[➡️Youtube Video: https://youtu.be/aY7mfhqtBT4 ⬅️]**

---

## 📍 The Problem: 12 Minutes to Disaster

In densely populated urban areas like Dhaka, fire response is currently "reactive," not "proactive." This leads to a critical time gap that turns minor incidents into major disasters.

1.  **The 5-Minute Human Delay:** It takes an average of 5+ minutes for a human to notice a fire, verify it, and make a call to emergency services.
2.  **The 7-Minute Logistics Delay:** Even after arriving on the scene, fire crews often waste 7+ minutes searching for viable water sources (hydrants, ponds, reservoirs) in chaotic environments.

**Result:** This 12+ minute delay causes catastrophic loss of life and devastates our core economic sectors (RMG & SMEs).

## 💡 Our Solution: AVERT

AVERT is an integrated end-to-end system that combines IoT hardware with AI to shrink this 12-minute gap down to mere seconds.

1.  **The AVERT-Box (The "Eyes"):** A low-cost, smart IoT device installed in factories or offices, equipped with multi-spectrum sensors and a camera.
2.  **The AI-Analyst (The "Brain"):** A backend YOLOv8 Machine Learning model that verifies fires and, crucially, **detects if humans are trapped inside.**
3.  **The EOC Dashboard (The "Control Room"):** A real-time web command center for Fire Service officers, providing instant alerts, fastest routes, and water source maps.

## 🔥 Core Features

* **🥇 AI-Powered Triage & Life-Saving:**
    * **Person Detection:** Our AI doesn't just detect fire; it answers the most critical question: "Is anyone inside?" This turns a property-saving mission into a life-saving rescue.
    * **False Alarm Reduction:** visual verification by AI drastically reduces costly false dispatches from cigarette smoke or steam.

* **🚨 Instant Logistics & Smart Routing:**
    * **Automatic Alert:** Alerts are triggered instantly by sensors, bypassing the need for a human phone call.
    * **Water Source Mapping:** The dashboard instantly highlights the 3 nearest viable water sources to the fire location.
    * **Fastest Route:** The system automatically calculates and plots the optimal route from the nearest fire station to the incident.

* **📡 Real-Time Dashboard & Resilient Hardware:**
    * **Live Sensor Feed:** Officers can monitor real-time temperature and smoke density from the dashboard.
    * **Secure Access:** A gated login portal ensures only authorized personnel can access sensitive incident data.
    * **Resilience:** The hardware features dual-redundancy: GSM (SIM) backup if Wi-Fi fails, and a LiPo battery backup if mains power is cut.

## ⚙️ System Architecture

Our system follows a complete edge-to-cloud workflow:

<details>
  <summary><b>Click to see the full project workflow diagram</b></summary>

```mermaid
graph TD
    subgraph Real-World Event
        A[Fire Starts at Monitored Location]
    end

    subgraph AVERT-Box (Edge Device)
        B[Sensors Trigger: Smoke, Heat] --> C{Is it a Fire?}
        C -- YES --> D[ESP32-CAM: Capture Image]
        D --> E[Send Image & Location ID]
        E -- "Via WiFi (Primary)" --> F[Internet / Cloud]
        E -- "Via GSM (Backup)" --> F
    end

    subgraph AVERT Backend (FastAPI Server)
        F --> G[Receive Image/Data]
        G --> H[AI-Analyst: YOLOv8 Model]
        H -- "Verify Fire? Detect People?" --> I{AI Decision}
        I -- "Verified Fire + Person Status" --> J[Compute Nearest Fire Station & Water Sources]
        J --> K[Generate Full Alert Payload]
        K --> L[Broadcast Alert]
        L -- "Via WebSockets" --> M[Internet / Cloud]
    end

    subgraph Emergency Operations Center (EOC) Dashboard
        M --> N[Client Browser: Receive Real-time Alert]
        N --> O[EOC Dashboard: Display Alert]
        O --> P[Map: Show Fire Location, Route, Water Sources]
        O --> Q[Sidebar: Show AI Status, Live Sensor Feed, Dispatch Log]
        O --> R[Highlight: PERSON DETECTED!]
    end
