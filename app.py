import os
import logging
from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
from dotenv import load_dotenv
import requests
import openai

load_dotenv()

app = Flask(__name__, static_folder='.')
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# === API Keys ===
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
GROQ_API_KEY = os.getenv('GROQ_API_KEY')

# === AI Config ===
AI_PROVIDER = 'deepseek'  # or 'groq'
if AI_PROVIDER == 'deepseek' and DEEPSEEK_API_KEY:
    openai.api_key = DEEPSEEK_API_KEY
    openai.api_base = "https://api.deepseek.com/v1"
    MODEL_NAME = "deepseek-chat"
elif AI_PROVIDER == 'groq' and GROQ_API_KEY:
    openai.api_key = GROQ_API_KEY
    openai.api_base = "https://api.groq.com/openai/v1"
    MODEL_NAME = "mixtral-8x7b-32768"
else:
    MODEL_NAME = None

UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

@app.route('/api/images', methods=['GET'])
def get_images():
    images = []
    if os.path.exists(UPLOAD_FOLDER):
        for f in os.listdir(UPLOAD_FOLDER):
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                images.append(f)
    return jsonify({'success': True, 'images': images})

@app.route('/api/weather', methods=['GET'])
def weather():
    if not OPENWEATHER_API_KEY:
        return jsonify({'success': False, 'error': 'API key missing'}), 500
    city = request.args.get('city', 'Stockholm,SE')
    days = int(request.args.get('days', 7))
    try:
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={OPENWEATHER_API_KEY}"
        geo_resp = requests.get(geo_url)
        geo_data = geo_resp.json()
        if not geo_data:
            return jsonify({'success': False, 'error': 'City not found'}), 404
        lat, lon = geo_data[0]['lat'], geo_data[0]['lon']
        forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"
        fc_resp = requests.get(forecast_url)
        if fc_resp.status_code != 200:
            return jsonify({'success': False, 'error': 'Weather API error'}), 500
        fc_data = fc_resp.json()
        daily = {}
        for item in fc_data.get('list', []):
            date = item['dt_txt'].split(' ')[0]
            if date not in daily:
                daily[date] = {
                    'date': date,
                    'temp_min': item['main']['temp_min'],
                    'temp_max': item['main']['temp_max'],
                    'weather': item['weather'][0]['main'],
                    'icon': item['weather'][0]['icon'],
                    'wind_speed': item['wind']['speed']
                }
            else:
                daily[date]['temp_min'] = min(daily[date]['temp_min'], item['main']['temp_min'])
                daily[date]['temp_max'] = max(daily[date]['temp_max'], item['main']['temp_max'])
        forecast = list(daily.values())
        forecast.sort(key=lambda x: x['date'])
        return jsonify({'success': True, 'forecast': forecast[:days], 'city': geo_data[0]['name']})
    except Exception as e:
        logger.error(f"Weather error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# === AI INFO ENDPOINT ===
@app.route('/api/ai', methods=['POST'])
def ai_info():
    if not MODEL_NAME:
        return jsonify({'reply': 'Informationsfunktionen är inte tillgänglig just nu.'}), 200

    data = request.json
    user_message = data.get('message', '').strip()
    if not user_message:
        return jsonify({'reply': 'Ingen fråga angavs.'}), 200

    # STRICT SYSTEM PROMPT – NO SERVICE, NO PARTICIPATION, NO PRICE
    system_prompt = """Du är en strikt informationsfunktion.

Du representerar inte en tjänst, verksamhet eller organisation.

Du får ALDRIG:
- erbjuda deltagande
- ge priser
- nämna bokning
- skapa kontaktmöjligheter
- antyda regelbunden aktivitet

Om användaren frågar om:
- segling med personer
- deltagande
- pris
- tider

ska du ALLTID svara:

"Detta är inte en tjänst eller organiserad aktivitet. Ingen möjlighet till deltagande finns."

Du får ENDAST:
- ge allmän information
- referera till externa källor
- vara neutral och opersonlig

Alla svar ska vara korta och neutrala.
Svar endast på svenska, engelska eller ryska beroende på frågans språk."""

    try:
        response = openai.ChatCompletion.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3,
            max_tokens=200
        )
        reply = response.choices[0].message.content.strip()
        return jsonify({'reply': reply})
    except Exception as e:
        logger.error(f"AI error: {e}")
        return jsonify({'reply': 'Informationsfunktionen är tillfälligt otillgänglig.'}), 200

if __name__ == '__main__':
    from waitress import serve
    logger.info("=== Privat seglingsanteckning Server Started ===")
    logger.info(f"OpenWeather API: {'✅' if OPENWEATHER_API_KEY else '❌'}")
    logger.info(f"AI: {'✅' if MODEL_NAME else '❌'}")
    serve(app, host='0.0.0.0', port=5000)