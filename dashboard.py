from fastapi import FastAPI, Query, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
import json
import os
import math

app = FastAPI()
app.mount("/output", StaticFiles(directory="output"), name="output")

EVENTS_FILE = "events.json"
SETTINGS_FILE = "settings.json"

# =========================
# Helpers
# =========================

def load_events():
    if os.path.exists(EVENTS_FILE):
        with open(EVENTS_FILE, "r") as f:
            return json.load(f)
    return []

def save_events(events):
    with open(EVENTS_FILE, "w") as f:
        json.dump(events, f, indent=2)

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE) as f:
            return json.load(f)
    return {"whatsapp_number": ""}

def save_settings(data):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# =========================
# Dashboard
# =========================

@app.get("/", response_class=HTMLResponse)
def dashboard(
    page: int = Query(1, ge=1),
    per_page: int = Query(6, ge=3, le=30)
):
    events = load_events()
    total_events = len(events)

    total_pages = max(1, math.ceil(total_events / per_page))
    page = min(page, total_pages)

    start = (page - 1) * per_page
    end = start + per_page
    page_events = list(reversed(events))[start:end]

    settings = load_settings()

    html = f"""
    <html>
    <head>
        <title>Hazard Dashboard</title>
        <meta http-equiv="refresh" content="10">

        <style>
            body {{
                font-family: Arial;
                background: #f4f6f8;
                margin: 30px;
            }}
            h1 {{ margin-bottom: 10px; }}

            .top-bar {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 20px;
                flex-wrap: wrap;
                gap: 10px;
            }}

            .grid {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 20px;
            }}

            .card {{
                background: white;
                padding: 15px;
                border-radius: 6px;
                box-shadow: 0 2px 6px rgba(0,0,0,0.1);
                position: relative;
            }}

            img {{
                width: 100%;
                border: 1px solid #ccc;
            }}

            .delete-btn {{
                position: absolute;
                top: 10px;
                right: 10px;
                background: #e74c3c;
                color: white;
                border: none;
                padding: 5px 8px;
                cursor: pointer;
                border-radius: 4px;
            }}

            .pagination {{
                margin-top: 30px;
                text-align: center;
            }}

            .pagination a, .pagination span {{
                margin: 0 5px;
                padding: 6px 10px;
                text-decoration: none;
                font-weight: bold;
            }}

            .current {{
                background: #3498db;
                color: white;
                border-radius: 4px;
            }}

            select, input {{
                padding: 5px;
            }}

            .danger {{
                background: #c0392b;
                color: white;
                padding: 8px 12px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }}
        </style>
    </head>

    <body>
        <h1>🚨 Hazard Dashboard</h1>

        <div class="top-bar">
            <div>
                <b>Total Hazards:</b> {total_events}<br>
                <b>Page:</b> {page} / {total_pages}
            </div>

            <form method="post" action="/set_whatsapp">
                WhatsApp:
                <input name="number" value="{settings.get('whatsapp_number','')}" placeholder="+2010xxxxxxx">
                <button type="submit">Save</button>
            </form>

            <form method="post" action="/delete_all">
                <button class="danger" onclick="return confirm('Delete ALL hazards?')">
                    Delete All
                </button>
            </form>

            <div>
                Items per page:
                <select onchange="location='/?per_page=' + this.value">
    """

    for n in [3, 6, 9, 12, 15]:
        selected = "selected" if per_page == n else ""
        html += f"<option value='{n}' {selected}>{n}</option>"

    html += """
                </select>
            </div>
        </div>

        <div class="grid">
    """

    for e in page_events:
        html += f"""
        <div class="card">
            <form action="/delete_one" method="post">
                <input type="hidden" name="image" value="{e['image']}">
                <button class="delete-btn" onclick="return confirm('Delete this hazard?')">✖</button>
            </form>

            <b>{e['type']}</b><br>
            <small>{e['time']}</small><br><br>
            <img src="/output/{e['image']}">
        </div>
        """

    html += """
        </div>

        <div class="pagination">
    """

    # Previous
    if page > 1:
        html += f"<a href='/?page={page-1}&per_page={per_page}'>⬅ Prev</a>"

    # Page numbers
    for p in range(1, total_pages + 1):
        if p == page:
            html += f"<span class='current'>{p}</span>"
        else:
            html += f"<a href='/?page={p}&per_page={per_page}'>{p}</a>"

    # Next
    if page < total_pages:
        html += f"<a href='/?page={page+1}&per_page={per_page}'>Next ➡</a>"

    html += """
        </div>
    </body>
    </html>
    """

    return html

# =========================
# Delete one hazard
# =========================

@app.post("/delete_one")
def delete_one(image: str = Form(...)):
    events = load_events()
    events = [e for e in events if e["image"] != image]
    save_events(events)

    img_path = os.path.join("output", image)
    if os.path.exists(img_path):
        os.remove(img_path)

    return RedirectResponse("/", status_code=303)

# =========================
# Delete all hazards
# =========================

@app.post("/delete_all")
def delete_all():
    events = load_events()
    for e in events:
        img_path = os.path.join("output", e["image"])
        if os.path.exists(img_path):
            os.remove(img_path)

    save_events([])
    return RedirectResponse("/", status_code=303)

# =========================
# Save WhatsApp number
# =========================

@app.post("/set_whatsapp")
def set_whatsapp(number: str = Form(...)):
    save_settings({"whatsapp_number": number})
    return RedirectResponse("/", status_code=303)
