from flask import jsonify

def ok(data, status=200):
    return jsonify({"status": "success", "data": data}), status

def err(msg, status=400):
    return jsonify({"status": "error", "message": msg}), status