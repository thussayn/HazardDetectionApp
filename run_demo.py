import cv2
from ultralytics import YOLO
import os
from datetime import datetime
import winsound
import json
import time
from twilio.rest import Client

# =========================
# CONFIGURATION
# =========================

VIDEO_PATH = 0  # Laptop camera
OUTPUT_DIR = "output"
EVENTS_FILE = "events.json"
SETTINGS_FILE = "settings.json"

UNATTENDED_TIME = 5  # seconds

# ====== TWILIO CONFIG ======
# ⚠️ استخدم القيم اللي عندك محليًا
TWILIO_SID = "ACf3f9c07502d13999d5911f5f541e7369"
TWILIO_TOKEN = "a513b49fb3adb92bdfe97e99f89bf416"
TWILIO_FROM = "whatsapp:+14155238886"  # Twilio Sandbox number

# Rate limit for WhatsApp alerts
LAST_WHATSAPP_TIME = 0
WHATSAPP_COOLDOWN = 30  # seconds

# =========================
# GLOBAL STATE
# =========================

zone_start = None
zone_end = None
drawing = False
zone_defined = False

beep_active = False
unattended_objects = {}

# =========================
# MOUSE CALLBACK
# =========================

def draw_zone(event, x, y, flags, param):
    global zone_start, zone_end, drawing, zone_defined

    if event == cv2.EVENT_LBUTTONDOWN:
        zone_start = (x, y)
        zone_end = (x, y)
        drawing = True
        zone_defined = False

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        zone_end = (x, y)

    elif event == cv2.EVENT_LBUTTONUP:
        zone_end = (x, y)
        drawing = False
        zone_defined = True

# =========================
# UTILITIES
# =========================

def log_event(event_type, image_name):
    event = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "type": event_type,
        "image": image_name
    }

    if not os.path.exists(EVENTS_FILE):
        with open(EVENTS_FILE, "w") as f:
            json.dump([], f)

    with open(EVENTS_FILE, "r+") as f:
        data = json.load(f)
        data.append(event)
        f.seek(0)
        json.dump(data, f, indent=2)

def send_whatsapp_alert(message):
    global LAST_WHATSAPP_TIME

    now = time.time()
    if now - LAST_WHATSAPP_TIME < WHATSAPP_COOLDOWN:
        return

    if not os.path.exists(SETTINGS_FILE):
        return

    with open(SETTINGS_FILE) as f:
        number = json.load(f).get("whatsapp_number")

    if not number:
        return

    try:
        client = Client(TWILIO_SID, TWILIO_TOKEN)
        client.messages.create(
            body=message,
            from_=TWILIO_FROM,
            to=f"whatsapp:{number}"
        )
        LAST_WHATSAPP_TIME = now
    except Exception as e:
        print("WhatsApp send error:", e)

# =========================
# SETUP
# =========================

os.makedirs(OUTPUT_DIR, exist_ok=True)
model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture(VIDEO_PATH)
cv2.namedWindow("Hazard Detection POC - LIVE")
cv2.setMouseCallback("Hazard Detection POC - LIVE", draw_zone)

# =========================
# MAIN LOOP
# =========================

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    zone_alert = False
    current_time = time.time()

    results = model(frame)

    for r in results:
        for box in r.boxes:
            cls = int(box.cls[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])

            # -------- PERSON --------
            if cls == 0:
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)

                if zone_defined:
                    zx1 = min(zone_start[0], zone_end[0])
                    zy1 = min(zone_start[1], zone_end[1])
                    zx2 = max(zone_start[0], zone_end[0])
                    zy2 = max(zone_start[1], zone_end[1])

                    if not (x2 < zx1 or x1 > zx2 or y2 < zy1 or y1 > zy2):
                        zone_alert = True

                        if not beep_active:
                            winsound.Beep(1000, 500)

                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        img = f"PERSON_{ts}.jpg"
                        cv2.imwrite(f"{OUTPUT_DIR}/{img}", frame)

                        log_event(
                            "Person in Restricted Zone / Missing Helmet",
                            img
                        )

                        send_whatsapp_alert(
                            "🚨 Hazard Detected\n"
                            "Type: Person in Restricted Zone / Missing Helmet\n"
                            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        )

            # -------- UNATTENDED OBJECT --------
            else:
                obj_id = f"{cls}_{x1}_{y1}"

                if zone_defined:
                    zx1 = min(zone_start[0], zone_end[0])
                    zy1 = min(zone_start[1], zone_end[1])
                    zx2 = max(zone_start[0], zone_end[0])
                    zy2 = max(zone_start[1], zone_end[1])

                    if not (x2 < zx1 or x1 > zx2 or y2 < zy1 or y1 > zy2):
                        if obj_id not in unattended_objects:
                            unattended_objects[obj_id] = current_time
                        elif current_time - unattended_objects[obj_id] > UNATTENDED_TIME:
                            winsound.Beep(1500, 700)

                            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                            img = f"OBJECT_{ts}.jpg"
                            cv2.imwrite(f"{OUTPUT_DIR}/{img}", frame)

                            log_event(
                                "Unattended Object in Restricted Zone",
                                img
                            )

                            send_whatsapp_alert(
                                "🚨 Hazard Detected\n"
                                "Type: Unattended Object\n"
                                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                            )

                            unattended_objects[obj_id] = current_time + 9999

    if zone_defined:
        color = (0, 0, 255) if zone_alert else (255, 0, 0)
        cv2.rectangle(frame, zone_start, zone_end, color, 2)
        cv2.putText(
            frame,
            "RESTRICTED ZONE",
            (zone_start[0] + 5, zone_start[1] + 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    beep_active = False

    cv2.imshow("Hazard Detection POC - LIVE", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
