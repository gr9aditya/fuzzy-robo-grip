"""Production API. Run gunicorn --chdir app api:app."""
from flask import Flask, request, jsonify, abort
from model import calculate, profiles
from recordings import evaluation_directory, load_recordings, score_features

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16000
SITE = "https://adiy.ch"


@app.before_request
def check_origin():
    if request.headers.get("Origin", SITE) != SITE:
        abort(403)


@app.after_request
def cors(response):
    response.vary.add("Origin")
    if request.headers.get("Origin") == SITE:
        response.headers.update({
            "Access-Control-Allow-Origin": SITE,
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        })
    return response


@app.get("/")
def health():
    return {"status": "ok"}


@app.get("/api/profiles")
def presets():
    return jsonify(profiles())


@app.get("/api/recordings")
def replay():
    return jsonify(load_recordings(evaluation_directory() / "results"))


@app.post("/api/calculate")
@app.post("/api/classify-slip")
def compute():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Expected a JSON object."}, 400
    try:
        method = calculate if request.path == "/api/calculate" else score_features
        return jsonify(method(data))
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        return {"error": str(exc)}, 400
