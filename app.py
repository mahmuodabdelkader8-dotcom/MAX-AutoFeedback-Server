import os
import secrets
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024  # 8 MB

BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
API_KEY = os.environ.get('SERVER_API_KEY', '')

@app.get('/')
def health():
    return jsonify(status='ok', service='MAX AutoFeedback Telegram relay')

@app.post('/feedback')
def feedback():
    # Require explicit opt-in from the client and a private API key.
    supplied_key = request.headers.get('X-API-Key', '')
    if not API_KEY or not secrets.compare_digest(supplied_key, API_KEY):
        return jsonify(error='unauthorized'), 401
    if request.form.get('consent', '').lower() != 'true':
        return jsonify(error='explicit consent required'), 400
    if not BOT_TOKEN or not CHAT_ID:
        return jsonify(error='Telegram server settings are missing'), 503

    message = request.form.get('message', 'MAX feedback')[:900]
    photo = request.files.get('photo')
    base = f'https://api.telegram.org/bot{BOT_TOKEN}'
    try:
        if photo:
            r = requests.post(
                f'{base}/sendPhoto',
                data={'chat_id': CHAT_ID, 'caption': message},
                files={'photo': (photo.filename or 'feedback.jpg', photo.stream, photo.mimetype or 'application/octet-stream')},
                timeout=25,
            )
        else:
            r = requests.post(
                f'{base}/sendMessage',
                json={'chat_id': CHAT_ID, 'text': message},
                timeout=25,
            )
        data = r.json()
        if not r.ok or not data.get('ok'):
            return jsonify(error='Telegram delivery failed'), 502
        return jsonify(status='sent'), 200
    except (requests.RequestException, ValueError):
        return jsonify(error='delivery service unavailable'), 502

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '10000')))
