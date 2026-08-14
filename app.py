from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import os
from database.db import init_db, get_db
from utils.anpr import detect_and_recognize_plate
from services.plate_services import PlateTextProcessor, VehicleMatcher
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.secret_key = "anpr_secret"

app.config["UPLOAD_FOLDER"] = "static/uploads"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp"}
plate_processor = PlateTextProcessor()
vehicle_matcher = VehicleMatcher(plate_processor)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.before_request
def setup():
    init_db()


# ───────── HOME ─────────
@app.route("/")
def index():
    db = get_db()

    stats = {
        "total_scans": db.execute("SELECT COUNT(*) FROM scan_logs").fetchone()[0],
        "allowed": db.execute("SELECT COUNT(*) FROM scan_logs WHERE status='ALLOWED'").fetchone()[0],
        "denied": db.execute("SELECT COUNT(*) FROM scan_logs WHERE status='DENIED'").fetchone()[0],
        "registered": db.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0],
    }

    recent = db.execute(
        "SELECT * FROM scan_logs ORDER BY scanned_at DESC LIMIT 8"
    ).fetchall()

    db.close()

    return render_template("index.html", stats=stats, recent=recent)


# ───────── SCAN ─────────
@app.route("/scan", methods=["GET", "POST"])
def scan():

    if request.method == "POST":

        if "image" not in request.files:
            flash("No file uploaded", "error")
            return redirect(request.url)

        file = request.files["image"]

        if file.filename == "":
            flash("No file selected", "error")
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash("Invalid file type", "error")
            return redirect(request.url)

        filename = secure_filename(
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
        )

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

        file.save(filepath)

        print("\n[ANPR] Image saved:", filepath)

        # OCR PROCESS
        result = detect_and_recognize_plate(filepath)

        plate_text = plate_processor.normalize(result.get("plate", ""))
        candidates = [plate_processor.normalize(c) for c in result.get("candidates", [])]
        blob_tokens = plate_processor.plate_tokens_from_ocr_blobs(result.get("ocr_blobs") or [])
        for t in blob_tokens:
            if t not in candidates:
                candidates.append(t)

        confidence = result.get("confidence", 0)
        is_valid = result.get("is_valid", False)

        print("[ANPR] Detected plate:", plate_text)
        print("[ANPR] Candidates:", candidates)

        db = get_db()

        vehicle = None
        status = "UNKNOWN"

        if plate_text or candidates:
            vehicle = vehicle_matcher.find_matching_vehicle(db, plate_text, candidates)
            status = "ALLOWED" if vehicle else "DENIED"
            if vehicle:
                # Show canonical registered plate when fuzzy match succeeds.
                plate_text = plate_processor.normalize(vehicle["plate_number"])
            print("[ANPR] Vehicle found" if vehicle else "[ANPR] Vehicle not found")

        if (
            status == "DENIED"
            and not vehicle
            and plate_processor.looks_like_ui_screenshot(result.get("ocr_blobs") or [])
        ):
            flash(
                "This picture looks like a photo of the ANPR website/result screen. "
                "OCR will read the big text on the page, not your car plate. "
                "Open the car photo fullscreen on your phone (no browser UI), or use Upload with the image file.",
                "error",
            )

        db.execute(
            """
            INSERT INTO scan_logs
            (plate_number, image_path, status, confidence, is_valid_format)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                plate_text,
                filename,
                status,
                confidence,
                int(is_valid)
            )
        )

        db.commit()

        db.close()

        return render_template(
            "scan_result.html",
            plate=plate_text,
            image=filename,
            status=status,
            vehicle=vehicle,
            confidence=confidence,
            is_valid=is_valid,
            candidates=candidates,
        )

    return render_template("scan.html")


# ───────── VEHICLES ─────────
@app.route("/vehicles")
def vehicles():
    db = get_db()

    rows = db.execute(
        "SELECT * FROM vehicles ORDER BY created_at DESC"
    ).fetchall()

    db.close()

    return render_template("vehicles.html", vehicles=rows)


@app.route("/vehicles/add", methods=["GET", "POST"])
def add_vehicle():

    if request.method == "POST":

        plate = request.form["plate_number"]

        # NORMALIZE INPUT
        plate = plate_processor.normalize(plate)

        owner = request.form["owner_name"].strip()
        phone = request.form.get("phone", "").strip()
        vehicle_type = request.form.get("vehicle_type", "Car")
        notes = request.form.get("notes", "").strip()

        db = get_db()

        existing = db.execute(
            "SELECT id FROM vehicles WHERE plate_number=?",
            (plate,)
        ).fetchone()

        if existing:
            flash(f"{plate} already exists!", "error")
            db.close()
            return redirect(url_for("add_vehicle"))

        db.execute(
            "INSERT INTO vehicles (plate_number, owner_name, phone, vehicle_type, notes) VALUES (?,?,?,?,?)",
            (plate, owner, phone, vehicle_type, notes)
        )

        db.commit()
        db.close()

        flash("Vehicle Registered!", "success")
        return redirect(url_for("vehicles"))

    return render_template("add_vehicle.html")


@app.route("/vehicles/edit/<int:vid>", methods=["GET", "POST"])
def edit_vehicle(vid):
    db = get_db()
    vehicle = db.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    db.close()

    if not vehicle:
        flash("Vehicle not found!", "error")
        return redirect(url_for("vehicles"))

    if request.method == "POST":
        plate = request.form["plate_number"]
        plate = plate_processor.normalize(plate)
        owner = request.form["owner_name"].strip()
        phone = request.form.get("phone", "").strip()
        vehicle_type = request.form.get("vehicle_type", "Car")
        notes = request.form.get("notes", "").strip()

        db = get_db()

        # Check if plate exists for another vehicle
        existing = db.execute(
            "SELECT id FROM vehicles WHERE plate_number=? AND id != ?",
            (plate, vid)
        ).fetchone()

        if existing:
            flash(f"{plate} already exists!", "error")
            db.close()
            return redirect(url_for("edit_vehicle", vid=vid))

        db.execute(
            "UPDATE vehicles SET plate_number=?, owner_name=?, phone=?, vehicle_type=?, notes=? WHERE id=?",
            (plate, owner, phone, vehicle_type, notes, vid)
        )

        db.commit()
        db.close()

        flash("Vehicle Updated!", "success")
        return redirect(url_for("vehicles"))

    return render_template("add_vehicle.html", vehicle=vehicle, editing=True)


@app.route("/vehicles/delete/<int:vid>", methods=["POST"])
def delete_vehicle(vid):
    db = get_db()
    db.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
    db.commit()
    db.close()
    flash("Vehicle deleted!", "success")
    return redirect(url_for("vehicles"))


# ───────── LOGS ─────────
@app.route("/logs")
def logs():
    db = get_db()

    status_filter = request.args.get('status', 'ALL')

    if status_filter == 'ALL':
        rows = db.execute(
            "SELECT * FROM scan_logs ORDER BY scanned_at DESC"
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM scan_logs WHERE status = ? ORDER BY scanned_at DESC",
            (status_filter,)
        ).fetchall()

    db.close()

    return render_template("logs.html", logs=rows, filter_status=status_filter)


@app.route("/logs/delete/<int:lid>", methods=["POST"])
def delete_log(lid):
    db = get_db()
    db.execute("DELETE FROM scan_logs WHERE id = ?", (lid,))
    db.commit()
    db.close()
    flash("Log deleted!", "success")
    return redirect(url_for("logs"))


@app.route("/logs/delete_all", methods=["POST"])
def delete_all_logs():
    db = get_db()
    db.execute("DELETE FROM scan_logs")
    db.commit()
    db.close()
    flash("All logs deleted!", "success")
    return redirect(url_for("logs"))


# ───────── RUN SERVER ─────────
if __name__ == "__main__":

    print("🚀 Starting ANPR Server...")

    os.makedirs("static/uploads", exist_ok=True)

    app.run(debug=True, host="127.0.0.1", port=5000)