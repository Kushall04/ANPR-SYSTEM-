# Indian ANPR System
### Automatic Number Plate Recognition – Flask + SQLite + OpenCV

---

## Project Structure

```
indian_anpr/
├── app.py                  ← Flask app (routes)
├── requirements.txt        ← Python dependencies
├── seed_db.py              ← Add demo vehicles
├── database/
│   ├── __init__.py
│   └── db.py               ← SQLite init & helpers
├── utils/
│   ├── __init__.py
│   └── anpr.py             ← OpenCV + Tesseract ANPR logic
├── templates/
│   ├── base.html           ← Sidebar layout
│   ├── index.html          ← Dashboard
│   ├── scan.html           ← Upload & scan
│   ├── scan_result.html    ← Results page
│   ├── vehicles.html       ← Vehicle list
│   ├── add_vehicle.html    ← Register / edit vehicle
│   └── logs.html           ← Scan history
└── static/
    └── uploads/            ← Scanned images saved here
```

---

## Setup (PyCharm / any Python 3.10+)

### 1. Install Tesseract OCR (system dependency)

**Windows:**
- Download: https://github.com/UB-Mannheim/tesseract/wiki
- Install to: `C:\Program Files\Tesseract-OCR\`
- (path is already set in utils/anpr.py)

**Linux / WSL:**
```bash
sudo apt install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

### 2. Create virtual environment
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Seed demo data
```bash
python seed_db.py
```

### 5. Run the app
```bash
python app.py
```
Open: http://localhost:5000

---

## Features

| Feature | Description |
|---|---|
| 📷 Plate Scan | Upload any car image; OpenCV detects plate, Tesseract reads text |
| ✅ Allow/Deny | Cross-checks detected plate against SQLite vehicle DB |
| ◈ Vehicle DB | Register / edit / delete allowed vehicles with owner info |
| 📋 Scan Logs | Full history of all scans with confidence scores |
| 🌐 REST API | `POST /api/scan` – JSON response for integration |
| 💾 SQLite DB | Zero-config local database (auto-created on first run) |

---

## REST API

**Scan a plate via API:**
```bash
curl -X POST http://localhost:5000/api/scan \
  -F "image=@car.jpg"
```

**Response:**
```json
{
  "plate": "MH12AB1234",
  "status": "ALLOWED",
  "is_valid_format": true,
  "confidence": 85.7,
  "vehicle_info": {
    "owner_name": "Rahul Sharma",
    "vehicle_type": "Car",
    ...
  }
}
```

---

## Database Schema

**vehicles** – registered/allowed vehicles
```sql
id, plate_number, owner_name, phone, vehicle_type, notes, created_at
```

**scan_logs** – every scan event
```sql
id, plate_number, image_path, status, confidence, is_valid_format, scanned_at
```

---

## Tips for Better Accuracy

- Use images with the plate clearly visible and well-lit
- Frontal shots work best; avoid extreme angles
- Higher resolution (720p+) gives better results
- White plates (standard Indian) work better than yellow (commercial)
