import os  
from flask import Flask
from flask_cors import CORS

from routes.supplier import supplier_bp
from routes.kriteria import kriteria_bp
from routes.rekomendasi import rekomendasi_bp
from routes.nilai import nilai_bp

app = Flask(__name__)
CORS(app) 

app.register_blueprint(supplier_bp, url_prefix="/api")
app.register_blueprint(kriteria_bp, url_prefix="/api")
app.register_blueprint(rekomendasi_bp, url_prefix="/api")
app.register_blueprint(nilai_bp, url_prefix="/api")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    
    print("=" * 50)
    print(f"  SPK Supplier SAW - Backend running on port {port}")
    print("=" * 50)

    app.run(host='0.0.0.0', port=port, debug=True)