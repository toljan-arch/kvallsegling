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
# Weather uses Open-Meteo (free, no API key). Optional external AI keys:
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY')
GROQ_API_KEY = os.getenv('GROQ_API_KEY')

# === AI Config ===
# Priority: DeepSeek key -> Groq key -> local LLM (Strata on :8080, no key needed)
AI_PROVIDER = os.getenv('AI_PROVIDER', 'deepseek')  # or 'groq'
LOCAL_LLM_BASE = os.getenv('LOCAL_LLM_BASE')
LOCAL_LLM_MODEL = os.getenv('LOCAL_LLM_MODEL')
if AI_PROVIDER == 'deepseek' and DEEPSEEK_API_KEY:
    openai.api_key = DEEPSEEK_API_KEY
    openai.api_base = "https://api.deepseek.com/v1"
    MODEL_NAME = "deepseek-chat"
elif AI_PROVIDER == 'groq' and GROQ_API_KEY:
    openai.api_key = GROQ_API_KEY
    openai.api_base = "https://api.groq.com/openai/v1"
    MODEL_NAME = "mixtral-8x7b-32768"
elif LOCAL_LLM_BASE and LOCAL_LLM_MODEL:
    openai.api_key = "local"
    openai.api_base = LOCAL_LLM_BASE
    MODEL_NAME = LOCAL_LLM_MODEL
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

# === Weather: Open-Meteo (no API key, aggregates yr.no + SMHI) ===
STOCKHOLM_LAT, STOCKHOLM_LON = 59.3293, 18.0686
WMO_EMOJI = {0:'☀️',1:'🌤️',2:'⛅',3:'☁️',45:'🌫️',48:'🌫️',51:'🌦️',53:'🌧️',55:'🌧️',
             61:'🌧️',63:'🌧️',65:'🌧️',66:'🌧️',67:'🌧️',71:'❄️',73:'❄️',75:'❄️',77:'❄️',
             80:'🌦️',81:'🌧️',82:'⛈️',85:'❄️',86:'❄️',95:'⛈️',96:'⛈️',99:'⛈️'}
WMO_SV = {0:'Clart',1:'Nästan clart',2:'Växlat molnigt',3:'Molnigt',45:'Dimma',48:'Rimfrost',
          51:'Lätt duggregn',53:'Duggregn',55:'Kraftigt duggregn',61:'Lätt regn',63:'Regn',
          65:'Kraftigt regn',66:'Underkylt regn',67:'Kraftigt underkylt regn',71:'Lätt snö',
          73:'Snö',75:'Kraftig snö',77:'Snökorn',80:'Regnskurar',81:'Kraftiga regnskurar',
          82:'Kraftiga skyfall',85:'Snöbyar',86:'Kraftiga snöbyar',95:'Åska',96:'Åska med hagl',
          99:'Kraftig åska med hagl'}
WMO_ICON = {0:'01d',1:'01d',2:'02d',3:'03d',45:'50d',48:'50d',51:'09d',53:'09d',55:'09d',
            61:'10d',63:'10d',65:'10d',66:'13d',67:'13d',71:'13d',73:'13d',75:'13d',77:'13d',
            80:'09d',81:'09d',82:'09d',85:'13d',86:'13d',95:'11d',96:'11d',99:'11d'}

@app.route('/api/weather', methods=['GET'])
def weather():
    days = int(request.args.get('days', 7))
    days = min(max(days, 1), 10)
    try:
        url = 'https://api.open-meteo.com/v1/forecast'
        params = {
            'latitude': STOCKHOLM_LAT,
            'longitude': STOCKHOLM_LON,
            'daily': 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max',
            'timezone': 'Europe/Stockholm',
            'forecast_days': days,
        }
        resp = requests.get(url, params=params, timeout=15)
        data = resp.json()
        d = data.get('daily')
        if not d or not d.get('time'):
            return jsonify({'success': False, 'error': 'Weather API error'}), 500
        forecast = []
        for i, date in enumerate(d['time']):
            code = d['weather_code'][i]
            forecast.append({
                'date': date,
                'temp_min': d['temperature_2m_min'][i],
                'temp_max': d['temperature_2m_max'][i],
                'weather': WMO_SV.get(code, 'Skiftande'),
                'weather_code': code,
                'emoji': WMO_EMOJI.get(code, '🌤️'),
                'icon': WMO_ICON.get(code, '02d'),
                'wind_speed': d['wind_speed_10m_max'][i],
                'precipitation_sum': d['precipitation_sum'][i],
            })
        return jsonify({'success': True, 'forecast': forecast, 'city': 'Stockholm'})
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
    logger.info("Weather: Open-Meteo (no key)")
    logger.info(f"AI: {'✅ ' + MODEL_NAME if MODEL_NAME else '❌'}")
    serve(app, host='0.0.0.0', port=5000)