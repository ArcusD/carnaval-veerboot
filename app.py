from flask import Flask, render_template, jsonify, request
import json
import os
import subprocess
import socket

app = Flask(__name__)
# Templates opnieuw inlezen als ze veranderen (na een 'Code opfrisse' zonder herstart)
app.config['TEMPLATES_AUTO_RELOAD'] = True

MAP = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(MAP, 'config.json')

VARIANTEN = {
    'a': 'Klassiek',
    'b': 'Vlamtongen',
    'c': 'Kolen en vonken',
    'd': 'Wapperend goud',
    'e': 'Carnaval (confetti)',
    'f': 'Rosa (rozenblaadjes)',
    'uit': 'Zwart (uit)',
}

DEFAULT_CONFIG = {
    "links": "a",          # variant scherm links
    "rechts": "a",         # variant scherm rechts
    "indeling": "auto",    # auto | een | twee
    "helderheid": 100,     # 10..100 %
    "max_fps": 30,         # 10..60
    "fps_meter": False,
    "gedraaid": True,      # beeld 180 graden gedraaid (schermen hangen op de kop)
    "herlaad": 0,          # ophogen = schermen herladen
}

# Bier-alarm leeft alleen in het geheugen: na een herstart staat het uit.
systeem_status = {
    "bier_modus": False,
    "bier_haalder": ""
}


def load_config():
    cfg = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}
    for k, v in DEFAULT_CONFIG.items():
        cfg.setdefault(k, v)
    return cfg


def save_config(cfg):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def binnen(waarde, laag, hoog, standaard):
    try:
        w = int(waarde)
    except Exception:
        return standaard
    return max(laag, min(hoog, w))


# --- SCHERMEN ---

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/admin')
def admin():
    return render_template('admin.html', varianten=VARIANTEN)


@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    cfg = load_config()
    if request.method == 'POST':
        data = request.json or {}
        for kant in ('links', 'rechts'):
            if data.get(kant) in VARIANTEN:
                cfg[kant] = data[kant]
        if data.get('indeling') in ('auto', 'een', 'twee'):
            cfg['indeling'] = data['indeling']
        if 'helderheid' in data:
            cfg['helderheid'] = binnen(data['helderheid'], 10, 100, cfg['helderheid'])
        if 'max_fps' in data:
            cfg['max_fps'] = binnen(data['max_fps'], 10, 60, cfg['max_fps'])
        if 'fps_meter' in data:
            cfg['fps_meter'] = bool(data['fps_meter'])
        if 'gedraaid' in data:
            cfg['gedraaid'] = bool(data['gedraaid'])
        if data.get('herlaad'):
            cfg['herlaad'] = int(cfg.get('herlaad', 0)) + 1
        save_config(cfg)
    return jsonify(cfg)


# --- BIER ALARM ---

@app.route('/api/bier_status', methods=['GET'])
def get_bier_status():
    return jsonify(systeem_status)


@app.route('/api/set_bier', methods=['POST'])
def set_bier():
    data = request.json or {}
    systeem_status["bier_modus"] = bool(data.get("actief", False))
    systeem_status["bier_haalder"] = str(data.get("naam", ""))[:60]
    return jsonify({"status": "success", "huidige_status": systeem_status})


# --- SYSTEEM (update/reboot/shutdown/ip) ---

def git(*args):
    return subprocess.check_output(['git', *args], cwd=MAP, text=True,
                                   stderr=subprocess.STDOUT).strip()


@app.route('/api/update', methods=['POST'])
def git_pull():
    try:
        result = git('pull')
        # Schermen laten herladen zodat nieuwe pagina's meteen zichtbaar zijn
        cfg = load_config()
        cfg['herlaad'] = int(cfg.get('herlaad', 0)) + 1
        save_config(cfg)
        return jsonify({"status": "success", "message": result, "versie": git('log', '-1', '--format=%h %s')})
    except subprocess.CalledProcessError as e:
        return jsonify({"status": "error", "message": e.output}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/versie')
def api_versie():
    try:
        return jsonify({"versie": git('log', '-1', '--format=%h %s (%cd)', '--date=short')})
    except Exception as e:
        return jsonify({"versie": "onbekend: " + str(e)})


@app.route('/api/reboot', methods=['POST'])
def reboot():
    subprocess.Popen(['sudo', 'reboot'])
    return jsonify({"status": "success"})


@app.route('/api/shutdown', methods=['POST'])
def shutdown():
    subprocess.Popen(['sudo', 'poweroff'])
    return jsonify({"status": "success"})


def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip


@app.route('/api/ip')
def api_ip():
    return jsonify({"ip": get_ip(), "naam": socket.gethostname()})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
