"""
VoilaGUI - Unified Vocal Processing Suite
Flask backend with WebSocket support for real-time audio processing.
"""

import os
import json
import uuid
from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO, emit
from flask_cors import CORS
from werkzeug.utils import secure_filename

from audio import AudioEngine

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'voila-secret-key'
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max upload

CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global audio engine
engine = AudioEngine()

# Preset storage
PRESETS_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'presets')
os.makedirs(PRESETS_FOLDER, exist_ok=True)


def level_callback(input_level: float, output_level: float):
    """Callback for audio level updates."""
    socketio.emit('levels', {
        'input': min(input_level * 100, 100),
        'output': min(output_level * 100, 100)
    })


engine.set_level_callback(level_callback)


# ============== Web Routes ==============

@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


# ============== API Routes ==============

@app.route('/api/devices', methods=['GET'])
def get_devices():
    """Get available audio devices."""
    try:
        devices = engine.get_devices()
        return jsonify({'success': True, 'devices': devices})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effect-types', methods=['GET'])
def get_effect_types():
    """Get available effect types."""
    try:
        types = engine.get_effect_types()
        return jsonify({'success': True, 'types': types})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effects', methods=['GET'])
def get_effects():
    """Get current effects chain."""
    try:
        effects = engine.get_effects()
        return jsonify({'success': True, 'effects': effects})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effects', methods=['POST'])
def add_effect():
    """Add an effect to the chain."""
    try:
        data = request.get_json()
        effect_type = data.get('type')
        if not effect_type:
            return jsonify({'success': False, 'error': 'Effect type required'}), 400

        effect = engine.add_effect(effect_type)
        return jsonify({'success': True, 'effect': effect.to_dict()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effects/<int:index>', methods=['PUT'])
def update_effect(index: int):
    """Update an effect's parameters."""
    try:
        data = request.get_json()
        engine.update_effect(index, data)
        effects = engine.get_effects()
        return jsonify({'success': True, 'effects': effects})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effects/<int:index>', methods=['DELETE'])
def remove_effect(index: int):
    """Remove an effect from the chain."""
    try:
        engine.remove_effect(index)
        effects = engine.get_effects()
        return jsonify({'success': True, 'effects': effects})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/effects/clear', methods=['POST'])
def clear_effects():
    """Clear all effects."""
    try:
        engine.clear_effects()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/realtime/start', methods=['POST'])
def start_realtime():
    """Start real-time processing."""
    try:
        data = request.get_json()
        input_device = data.get('input_device')
        output_device = data.get('output_device')

        if input_device is not None:
            engine.set_input_device(input_device)
        if output_device is not None:
            engine.set_output_device(output_device)

        engine.start()
        return jsonify({'success': True, 'running': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/realtime/stop', methods=['POST'])
def stop_realtime():
    """Stop real-time processing."""
    try:
        engine.stop()
        return jsonify({'success': True, 'running': False})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/realtime/status', methods=['GET'])
def realtime_status():
    """Get real-time processing status."""
    return jsonify({
        'success': True,
        'running': engine.is_running,
        'input_level': engine.input_level,
        'output_level': engine.output_level
    })


@app.route('/api/batch/process', methods=['POST'])
def process_file():
    """Process an uploaded audio file."""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400

        # Save uploaded file
        filename = secure_filename(file.filename)
        file_id = str(uuid.uuid4())
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{file_id}_input_{filename}')
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{file_id}_output.wav')

        file.save(input_path)

        # Process the file
        success = engine.process_file(input_path, output_path)

        if success:
            return jsonify({
                'success': True,
                'file_id': file_id,
                'message': 'File processed successfully'
            })
        else:
            return jsonify({'success': False, 'error': 'Processing failed'}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/batch/download/<file_id>', methods=['GET'])
def download_file(file_id: str):
    """Download a processed file."""
    try:
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{file_id}_output.wav')
        if os.path.exists(output_path):
            return send_file(output_path, as_attachment=True, download_name='processed.wav')
        else:
            return jsonify({'success': False, 'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/presets', methods=['GET'])
def get_presets():
    """Get all available presets."""
    try:
        presets = []
        for filename in os.listdir(PRESETS_FOLDER):
            if filename.endswith('.json'):
                with open(os.path.join(PRESETS_FOLDER, filename), 'r') as f:
                    preset = json.load(f)
                    preset['id'] = filename[:-5]
                    presets.append(preset)
        return jsonify({'success': True, 'presets': presets})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/presets', methods=['POST'])
def save_preset():
    """Save a new preset."""
    try:
        data = request.get_json()
        name = data.get('name', 'Untitled')
        preset = engine.save_preset(name)

        preset_id = str(uuid.uuid4())[:8]
        preset_path = os.path.join(PRESETS_FOLDER, f'{preset_id}.json')

        with open(preset_path, 'w') as f:
            json.dump(preset, f, indent=2)

        return jsonify({'success': True, 'preset_id': preset_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/presets/<preset_id>', methods=['POST'])
def load_preset(preset_id: str):
    """Load a preset."""
    try:
        preset_path = os.path.join(PRESETS_FOLDER, f'{preset_id}.json')
        if not os.path.exists(preset_path):
            return jsonify({'success': False, 'error': 'Preset not found'}), 404

        with open(preset_path, 'r') as f:
            preset = json.load(f)

        engine.load_preset(preset)
        return jsonify({'success': True, 'effects': engine.get_effects()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/presets/<preset_id>', methods=['DELETE'])
def delete_preset(preset_id: str):
    """Delete a preset."""
    try:
        preset_path = os.path.join(PRESETS_FOLDER, f'{preset_id}.json')
        if os.path.exists(preset_path):
            os.remove(preset_path)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============== WebSocket Events ==============

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    emit('status', {'connected': True, 'running': engine.is_running})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    pass


@socketio.on('update_effect')
def handle_update_effect(data):
    """Handle real-time effect parameter updates."""
    index = data.get('index')
    params = data.get('params', {})
    if index is not None:
        engine.update_effect(index, params)
        emit('effects_updated', {'effects': engine.get_effects()})


# ============== Main ==============

if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("  VOILA - Vocal Processing Suite")
    print("  Open http://localhost:5000 in your browser")
    print("=" * 50 + "\n")

    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
