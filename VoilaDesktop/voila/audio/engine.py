"""
VOILA Audio Engine
Core audio processing engine with real-time I/O, recording, and file processing.
"""

import numpy as np
import sounddevice as sd
import soundfile as sf
import threading
import queue
import time
from typing import List, Dict, Optional, Callable, Tuple
from pathlib import Path

from .effects import Effect, create_effect, EFFECT_TYPES


class AudioEngine:
    """Main audio processing engine."""

    SAMPLE_RATE = 44100
    BLOCK_SIZE = 1024
    CHANNELS = 1

    def __init__(self):
        self.effects: List[Effect] = []
        self.is_running = False
        self.is_recording = False

        self.input_device: Optional[int] = None
        self.output_device: Optional[int] = None

        self.input_level = 0.0
        self.output_level = 0.0

        self._lock = threading.Lock()
        self._stream: Optional[sd.Stream] = None
        self._level_callback: Optional[Callable] = None
        self._recording_buffer: List[np.ndarray] = []
        self._recording_start_time: float = 0.0

        # Latency compensation buffer
        self._latency_buffer = np.zeros(self.BLOCK_SIZE, dtype=np.float32)

    # =============== Device Management ===============

    def get_devices(self) -> Dict:
        """Get available audio devices."""
        devices = sd.query_devices()
        inputs = []
        outputs = []

        for i, dev in enumerate(devices):
            info = {
                'index': i,
                'name': dev['name'],
                'channels': dev['max_input_channels'] if dev['max_input_channels'] > 0 else dev['max_output_channels'],
                'sample_rate': dev['default_samplerate']
            }
            if dev['max_input_channels'] > 0:
                inputs.append(info)
            if dev['max_output_channels'] > 0:
                outputs.append(info)

        return {'inputs': inputs, 'outputs': outputs}

    def set_input_device(self, device_index: int):
        """Set input device."""
        was_running = self.is_running
        if was_running:
            self.stop()
        self.input_device = device_index
        if was_running:
            self.start()

    def set_output_device(self, device_index: int):
        """Set output device."""
        was_running = self.is_running
        if was_running:
            self.stop()
        self.output_device = device_index
        if was_running:
            self.start()

    # =============== Effects Chain ===============

    def add_effect(self, effect_type: str) -> Effect:
        """Add an effect to the chain."""
        with self._lock:
            effect = create_effect(effect_type)
            self.effects.append(effect)
            return effect

    def remove_effect(self, index: int):
        """Remove an effect by index."""
        with self._lock:
            if 0 <= index < len(self.effects):
                self.effects.pop(index)

    def move_effect(self, from_index: int, to_index: int):
        """Move an effect in the chain."""
        with self._lock:
            if 0 <= from_index < len(self.effects) and 0 <= to_index < len(self.effects):
                effect = self.effects.pop(from_index)
                self.effects.insert(to_index, effect)

    def get_effects(self) -> List[Dict]:
        """Get all effects as dictionaries."""
        with self._lock:
            return [e.to_dict() for e in self.effects]

    def get_effect(self, index: int) -> Optional[Effect]:
        """Get effect by index."""
        with self._lock:
            if 0 <= index < len(self.effects):
                return self.effects[index]
            return None

    def update_effect(self, index: int, params: Dict):
        """Update effect parameters."""
        with self._lock:
            if 0 <= index < len(self.effects):
                for key, value in params.items():
                    if key == 'enabled':
                        self.effects[index].enabled = value
                    else:
                        self.effects[index].set_param(key, value)

    def clear_effects(self):
        """Remove all effects."""
        with self._lock:
            self.effects.clear()

    # =============== Audio Processing ===============

    def _process_audio(self, audio: np.ndarray) -> np.ndarray:
        """Apply all effects to audio."""
        with self._lock:
            # Calculate input level (RMS)
            self.input_level = float(np.sqrt(np.mean(audio ** 2)))

            # Apply effects chain
            result = audio.copy()
            for effect in self.effects:
                if effect.enabled:
                    try:
                        result = effect.process(result, self.SAMPLE_RATE)
                    except Exception as e:
                        print(f"Effect {effect.name} error: {e}")

            # Calculate output level
            self.output_level = float(np.sqrt(np.mean(result ** 2)))

            # Notify level callback
            if self._level_callback:
                self._level_callback(self.input_level, self.output_level)

            return result

    def _audio_callback(self, indata, outdata, frames, time_info, status):
        """Real-time audio callback."""
        if status:
            print(f"Audio callback status: {status}")

        # Get mono input
        audio = indata[:, 0].copy().astype(np.float32)

        # Process
        processed = self._process_audio(audio)

        # Output
        outdata[:, 0] = processed

        # Recording
        if self.is_recording:
            self._recording_buffer.append(audio.copy())

    def set_level_callback(self, callback: Callable):
        """Set callback for audio level updates."""
        self._level_callback = callback

    # =============== Real-time Control ===============

    def start(self):
        """Start real-time audio processing."""
        if self.is_running:
            return

        try:
            self._stream = sd.Stream(
                samplerate=self.SAMPLE_RATE,
                blocksize=self.BLOCK_SIZE,
                channels=self.CHANNELS,
                dtype=np.float32,
                device=(self.input_device, self.output_device),
                callback=self._audio_callback,
                latency='low'
            )
            self._stream.start()
            self.is_running = True
        except Exception as e:
            self.is_running = False
            raise RuntimeError(f"Failed to start audio: {str(e)}")

    def stop(self):
        """Stop real-time audio processing."""
        if not self.is_running:
            return

        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        self.is_running = False
        self.input_level = 0.0
        self.output_level = 0.0

    # =============== Recording ===============

    def start_recording(self):
        """Start recording audio."""
        self._recording_buffer = []
        self._recording_start_time = time.time()
        self.is_recording = True

    def stop_recording(self) -> Tuple[np.ndarray, float]:
        """Stop recording and return audio data."""
        self.is_recording = False
        duration = time.time() - self._recording_start_time

        if not self._recording_buffer:
            return np.array([], dtype=np.float32), 0.0

        audio = np.concatenate(self._recording_buffer)
        self._recording_buffer = []
        return audio, duration

    def save_recording(self, filepath: str):
        """Save the last recording to a file."""
        audio, duration = self.stop_recording()
        if len(audio) > 0:
            sf.write(filepath, audio, self.SAMPLE_RATE)
            return True
        return False

    # =============== File Processing ===============

    def _process_chunk_offline(self, audio: np.ndarray) -> np.ndarray:
        """Process audio chunk without level callbacks (for file processing)."""
        result = audio.copy().astype(np.float32)
        for effect in self.effects:
            if effect.enabled:
                try:
                    result = effect.process(result, self.SAMPLE_RATE)
                except Exception as e:
                    print(f"Effect {effect.name} error: {e}")
        return result

    def process_file(self, input_path: str, output_path: str,
                     progress_callback: Optional[Callable] = None) -> bool:
        """Process an audio file through the effect chain."""
        try:
            # Validate paths
            if not input_path or not output_path:
                print("Invalid file paths")
                return False

            # Load audio file
            audio, sr = sf.read(input_path, dtype='float32')

            # Convert stereo to mono if needed
            if len(audio.shape) > 1:
                audio = audio.mean(axis=1)

            audio = audio.astype(np.float32)

            # Resample if needed
            if sr != self.SAMPLE_RATE:
                from scipy import signal as scipy_signal
                num_samples = int(len(audio) * self.SAMPLE_RATE / sr)
                audio = scipy_signal.resample(audio, num_samples).astype(np.float32)

            # Process in chunks (use larger chunks for efficiency)
            chunk_size = self.BLOCK_SIZE * 4
            result = np.zeros(len(audio), dtype=np.float32)

            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i + chunk_size]

                # Process without GUI callbacks
                processed = self._process_chunk_offline(chunk)

                # Copy result
                end_idx = min(i + len(processed), len(audio))
                result[i:end_idx] = processed[:end_idx - i]

                # Progress callback
                if progress_callback:
                    progress = min((i + chunk_size) / len(audio), 1.0)
                    try:
                        progress_callback(progress)
                    except:
                        pass

            # Save
            sf.write(output_path, result, self.SAMPLE_RATE)
            return True

        except Exception as e:
            import traceback
            print(f"Error processing file: {e}")
            traceback.print_exc()
            return False

    # =============== Presets ===============

    def load_preset(self, preset: Dict):
        """Load a preset configuration."""
        self.clear_effects()

        for effect_config in preset.get('effects', []):
            effect_type = effect_config.get('type', '').lower()
            if effect_type in EFFECT_TYPES:
                effect = self.add_effect(effect_type)
                effect.enabled = effect_config.get('enabled', True)
                for key, value in effect_config.get('params', {}).items():
                    effect.set_param(key, value)

    def save_preset(self, name: str) -> Dict:
        """Save current configuration as a preset."""
        return {
            'name': name,
            'effects': self.get_effects()
        }

    def get_effect_types(self) -> List[Dict]:
        """Get available effect types with metadata."""
        result = []
        for type_name, effect_class in EFFECT_TYPES.items():
            effect = effect_class()
            result.append({
                'type': type_name,
                'name': effect.name,
                'description': effect.description,
                'params': effect.get_param_info()
            })
        return result

    # =============== Cleanup ===============

    def close(self):
        """Clean up resources."""
        self.stop()
        if self.is_recording:
            self.stop_recording()
