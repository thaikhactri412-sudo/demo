import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = app.root_path
KNOWN_DIR = os.path.join(BASE_DIR, "static", "known")
ATT_DIR = os.path.join(BASE_DIR, "static", "attendance")
STRANGER_DIR = os.path.join(BASE_DIR, "static", "strangers")
DATA_FILE = os.path.join(BASE_DIR, "data", "records.json")

for d in [KNOWN_DIR, ATT_DIR, STRANGER_DIR, os.path.dirname(DATA_FILE)]:
  os.makedirs(d, exist_ok=True)

if not os.path.exists(DATA_FILE):
  with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(
        {"known": [], "attendance": [], "strangers": []},
        f,
        ensure_ascii=False,
        indent=2,
    )


def load_db():
  with open(DATA_FILE, "r", encoding="utf-8") as f:
    return json.load(f)


def save_db(db):
  with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(db, f, ensure_ascii=False, indent=2)


@app.route("/")
def index():
  db = load_db()
  return render_template(
      "index.html",
      known=db["known"],
      attendance=db["attendance"],
      strangers=db["strangers"],
  )


@app.route("/api/register", methods=["POST"])
def register_face():
  ho_ten = request.form.get("ho_ten", "").strip()
  lop = request.form.get("lop", "").strip()
  file = request.files.get("photo")

  if not ho_ten or not lop or not file or not file.filename:
    return jsonify({"ok": False, "error": "Thiếu họ tên, lớp hoặc ảnh"}), 400

  ts = datetime.now().strftime("%Y%m%d_%H%M%S")
  ext = os.path.splitext(secure_filename(file.filename))[1] or ".jpg"
  filename = f"{ts}_{secure_filename(ho_ten)}{ext}"
  filepath = os.path.join(KNOWN_DIR, filename)
  file.save(filepath)

  db = load_db()
  item = {
      "ho_ten": ho_ten,
      "lop": lop,
      "image": f"/static/known/{filename}",
      "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
  }
  db["known"].append(item)
  save_db(db)
  return jsonify({"ok": True, "data": item})


@app.route("/api/known_faces", methods=["GET"])
def get_known_faces():
  db = load_db()
  return jsonify({"ok": True, "known": db["known"]})


@app.route("/api/report", methods=["POST"])
def report_detection():
  status = request.form.get("status", "stranger").strip()
  ho_ten = request.form.get("ho_ten", "Người lạ").strip()
  lop = request.form.get("lop", "Không rõ").strip()
  file = request.files.get("photo")

  if not file or not file.filename:
    return jsonify({"ok": False, "error": "Thiếu ảnh chụp"}), 400

  ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
  target_dir = ATT_DIR if status == "known" else STRANGER_DIR
  filename = f"{ts}.jpg"
  filepath = os.path.join(target_dir, filename)
  file.save(filepath)

  record = {
      "ho_ten": ho_ten if status == "known" else "Người lạ",
      "lop": lop if status == "known" else "Người lạ",
      "status": status,
      "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
      "image": (
          f"/static/attendance/{filename}"
          if status == "known"
          else f"/static/strangers/{filename}"
      ),
  }

  db = load_db()
  if status == "known":
    db["attendance"].insert(0, record)
  else:
    db["strangers"].insert(0, record)
  save_db(db)
  return jsonify({"ok": True, "record": record})
