from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from pathlib import Path
import csv
import json
import uuid

from algorithm import naive_search
from sentiment import analyze_review

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
RESULT_DIR = BASE_DIR / "results"
UPLOAD_DIR.mkdir(exist_ok=True)
RESULT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
ALLOWED_EXTENSIONS = {"csv"}

POSITIVE_WORDS = ["good", "great", "excellent", "amazing", "love", "comfortable", "perfect", "best", "wonderful", "easy"]
NEGATIVE_WORDS = ["bad", "poor", "terrible", "awful", "broken", "disappointing", "worst", "waste", "cheap", "uncomfortable"]

reviews = []
latest_result_file = None

TEXT_COLUMN_CANDIDATES = [
    "text", "review", "review_text", "content", "body", "review_body",
    "description", "summary", "features", "title"
]

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def find_text_column(headers):
    normalized = {h.strip().lower(): h for h in headers}
    for candidate in TEXT_COLUMN_CANDIDATES:
        if candidate in normalized:
            return normalized[candidate]
    return None

def load_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample)
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError("CSV tidak memiliki header kolom.")
        text_column = find_text_column(reader.fieldnames)
        if not text_column:
            raise ValueError("Kolom teks tidak ditemukan. Gunakan nama seperti text, review, review_text, description, summary, features, atau title.")
        rows = []
        for row in reader:
            text = (row.get(text_column) or "").strip()
            if text:
                rows.append({
                    "review_id": row.get("id") or row.get("review_id") or str(len(rows) + 1),
                    "title": row.get("title") or row.get("review_title") or "",
                    "text": text,
                    "rating": row.get("rating") or row.get("stars") or ""
                })
        return rows, text_column, reader.fieldnames

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify({"loaded": len(reviews) > 0, "total_reviews": len(reviews)})

@app.post("/api/upload")
def upload_dataset():
    global reviews
    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "Pilih file CSV terlebih dahulu."}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Format file harus CSV."}), 400

    safe_name = secure_filename(file.filename)
    saved_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{safe_name}"
    file.save(saved_path)

    try:
        loaded, text_column, headers = load_csv(saved_path)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        return jsonify({"error": str(exc)}), 400

    if not loaded:
        return jsonify({"error": "Tidak ada ulasan yang dapat dibaca dari file."}), 400

    reviews = loaded
    return jsonify({
        "message": "Dataset berhasil dimuat.",
        "total": len(reviews),
        "text_column": text_column,
        "columns": headers,
        "preview": reviews[:8]
    })

@app.get("/api/reviews")
def get_reviews():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 10)), 1), 50)
    start = (page - 1) * per_page
    return jsonify({
        "items": reviews[start:start + per_page],
        "total": len(reviews),
        "page": page,
        "per_page": per_page
    })

@app.post("/api/analyze")
def analyze():
    global latest_result_file
    if not reviews:
        return jsonify({"error": "Upload dataset CSV terlebih dahulu."}), 400

    payload = request.get_json(silent=True) or {}
    positive_words = payload.get("positive_words", POSITIVE_WORDS)
    negative_words = payload.get("negative_words", NEGATIVE_WORDS)
    limit = min(max(int(payload.get("limit", len(reviews))), 1), len(reviews))

    if not isinstance(positive_words, list) or not isinstance(negative_words, list):
        return jsonify({"error": "Daftar kata sentimen harus berupa array."}), 400

    positive_words = [str(w).strip().lower() for w in positive_words if str(w).strip()]
    negative_words = [str(w).strip().lower() for w in negative_words if str(w).strip()]

    results = []
    totals = {"positive": 0, "negative": 0, "neutral": 0}
    total_comparisons = 0
    total_matches = 0

    import time
    started = time.perf_counter()

    for review in reviews[:limit]:
        outcome = analyze_review(review["text"], positive_words, negative_words)
        totals[outcome["sentiment"]] += 1
        total_comparisons += outcome["comparisons"]
        total_matches += outcome["positive_count"] + outcome["negative_count"]
        results.append({
            **review,
            **outcome
        })

    elapsed_ms = (time.perf_counter() - started) * 1000
    denominator = max(len(results), 1)
    summary = {
        "total": len(results),
        "positive": totals["positive"],
        "negative": totals["negative"],
        "neutral": totals["neutral"],
        "positive_percent": round(totals["positive"] / denominator * 100, 2),
        "negative_percent": round(totals["negative"] / denominator * 100, 2),
        "neutral_percent": round(totals["neutral"] / denominator * 100, 2),
        "comparisons": total_comparisons,
        "matches": total_matches,
        "execution_ms": round(elapsed_ms, 3),
        "complexity": "O(n × m) per pattern"
    }

    result_id = uuid.uuid4().hex
    latest_result_file = RESULT_DIR / f"analysis_{result_id}.csv"
    with open(latest_result_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "review_id", "title", "text", "rating", "sentiment",
            "positive_count", "negative_count", "positive_matches",
            "negative_matches", "comparisons"
        ])
        writer.writeheader()
        for item in results:
            writer.writerow({
                "review_id": item["review_id"],
                "title": item["title"],
                "text": item["text"],
                "rating": item["rating"],
                "sentiment": item["sentiment"],
                "positive_count": item["positive_count"],
                "negative_count": item["negative_count"],
                "positive_matches": ", ".join(item["positive_matches"]),
                "negative_matches": ", ".join(item["negative_matches"]),
                "comparisons": item["comparisons"]
            })

    return jsonify({"summary": summary, "results": results[:100]})

@app.get("/api/download")
def download_result():
    if not latest_result_file or not latest_result_file.exists():
        return jsonify({"error": "Belum ada hasil analisis untuk diunduh."}), 404
    return send_file(latest_result_file, as_attachment=True, download_name="hasil_analisis_sentimen.csv")

if __name__ == "__main__":
    app.run(debug=True)