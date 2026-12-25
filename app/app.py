import os
import sys
from pathlib import Path
from threading import Lock
from flask import Flask, jsonify, render_template, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from redis.exceptions import RedisError
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.pred import predict, get_model_info
app = Flask(__name__, template_folder=str(ROOT/"templates"), static_folder=str(ROOT/"static"))
app.config.update(DEBUG=False, MAX_CONTENT_LENGTH=32768)
redis_url = os.getenv("REDIS_URL", "").strip()
if redis_url and not redis_url.startswith(("redis://","rediss://")):
    raise RuntimeError("Expected a Redis connection URL")
if (os.getenv("RENDER") or os.getenv("SPAMSHIELD_PRODUCTION") == "1") and not redis_url:
    raise RuntimeError("Set REDIS_URL for production")
hops = int(os.getenv("TRUSTED_PROXY_HOPS","0"))
if hops < 0:
    raise RuntimeError("Invalid proxy count")
if hops:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=0)
limiter = Limiter(get_remote_address, app=app, storage_uri=redis_url or "memory://",
                  storage_options={"socket_connect_timeout":2,"socket_timeout":2} if redis_url else {},
                  key_prefix="spamshield", headers_enabled=True, default_limits=[])
prediction_lock = Lock()
@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'; style-src 'self' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response
@app.get("/")
def index():
    return render_template("index.html")
@app.get("/health")
def health():
    return jsonify(status="ok")
@app.post("/predict")
@limiter.limit("20 per minute;100 per hour")
def run_predict():
    if request.mimetype != "application/json":
        return jsonify(error="Send a JSON message."),415
    data = request.get_json(silent=True)
    msg = data.get("message") if isinstance(data,dict) else None
    if not isinstance(msg,str) or not msg.strip() or any(0xd800 <= ord(c) <= 0xdfff for c in msg):
        return jsonify(error="Enter a valid message."),400
    if len(msg)>2000:
        return jsonify(error="Use 2,000 characters or fewer."),413
    with prediction_lock:
        return jsonify(predict(msg.strip()))
@app.get("/api/model-info")
def model_info():
    return jsonify(get_model_info())
@app.errorhandler(RedisError)
def unavailable(exc):
    return jsonify(error="Message analysis is temporarily unavailable. Try again later."),503
@app.errorhandler(HTTPException)
def handle_error(exc):
    response = exc.get_response()
    message = {400:"Check your request and try again.",404:"We couldn’t find that page.",405:"This request method is unavailable.",413:"The message is too large.",429:"Too many predictions. Try again later.",500:"Something went wrong. Please try again later."}.get(exc.code,"We couldn’t complete this request.")
    if request.path.startswith("/api/") or request.path in ("/predict","/history") or request.method not in ("GET","HEAD"):
        response.data = app.json.dumps({"error":message})
        response.content_type = "application/json"
    else:
        response.data = render_template("error.html",code=exc.code,message=message)
        response.content_type = "text/html; charset=utf-8"
    return response
if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000,debug=False,use_reloader=False)
