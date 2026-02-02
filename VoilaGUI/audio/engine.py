"""
Audio Engine
Core audio processing engine for real-time and batch processing.
"""

import numpy as np
import threading
import os
import uuid
import subprocess
from typing import List, Dict, Optional, Callable
from pydub import AudioSegment

from .device import AudioDevice
from .effects import Effect, create_effect, EFFECT_TYPES


class AudioEngine:
    """Main audio processing engine."""

    def __init__(self):
        self.device = AudioDevice()
        self.effects: List[Effect] = []
        self.is_running = False
        self.input_level = 0.0
        self.output_level = 0.0
        self._lock = threading.Lock()
        self._level_callback: Optional[Callable] = None

        # External tools paths
        self.vocoder_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            'vocoder', 'vocoder.exe'
        )

    def get_devices(self) -> Dict:
        """Get available audio devices."""
        return self.device.get_devices()

    def set_input_device(self, device_index: int):
        """Set input device."""
        self.device.set_input_device(device_index)

    def set_output_device(self, device_index: int):
        """Set output device."""
        self.device.set_output_device(device_index)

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

    def _process_audio(self, audio: np.ndarray) -> np.ndarray:
        """Apply all effects to audio."""
        with self._lock:
            # Calculate input level
            self.input_level = float(np.sqrt(np.mean(audio ** 2)))

            # Apply effects chain
            result = audio.copy()
            for effect in self.effects:
                if effect.enabled:
                    result = effect.process(result, AudioDevice.SAMPLE_RATE)

            # Calculate output level
            self.output_level = float(np.sqrt(np.mean(result ** 2)))

            # Notify level callback
            if self._level_callback:
                self._level_callback(self.input_level, self.output_level)

            return result

    def set_level_callback(self, callback: Callable):
        """Set callback for audio level updates."""
        self._level_callback = callback

    def start(self):
        """Start real-time audio processing."""
        if self.is_running:
            return

        self.device.set_callback(self._process_audio)
        try:
            self.device.start()
            self.is_running = True
        except Exception as e:
            self.is_running = False
            # Re-raise with more context
            raise RuntimeError(f"Failed to start audio: {str(e)}")

    def stop(self):
        """Stop real-time audio processing."""
        if not self.is_running:
            return

        self.device.stop()
        self.is_running = False
        self.input_level = 0.0
        self.output_level = 0.0

    def process_file(self, input_path: str, output_path: str) -> bool:
        """Process an audio file through the effect chain."""
        try:
            # Load audio file
            audio_seg = AudioSegment.from_file(input_path)

            # Convert to mono numpy array
            samples = np.array(audio_seg.get_array_of_samples(), dtype=np.float32)
            samples = samples / 32768.0  # Normalize to -1.0 to 1.0

            if audio_seg.channels == 2:
                # Convert stereo to mono
                samples = samples.reshape((-1, 2)).mean(axis=1)

            # Process in chunks
            chunk_size = 4096
            result = np.zeros_like(samples)

            for i in range(0, len(samples), chunk_size):
                chunk = samples[i:i + chunk_size]
                processed = self._process_audio(chunk)
                result[i:i + len(processed)] = processed

            # Convert back to audio segment
            result = (result * 32768.0).astype(np.int16)
            result_seg = AudioSegment(
                result.tobytes(),
                frame_rate=audio_seg.frame_rate,
                sample_width=2,
                channels=1
            )

            # Export
            result_seg.export(output_path, format='wav')
            return True

        except Exception as e:
            print(f"Error processing file: {e}")
            return False

    def process_with_vocoder(self, carrier_path: str, modulator_path: str, output_path: str) -> bool:
        """Process audio using the external vocoder."""
        if not os.path.exists(self.vocoder_path):
            print(f"Vocoder not found at {self.vocoder_path}")
            return False

        try:
            result = subprocess.run(
                [self.vocoder_path, carrier_path, modulator_path, output_path],
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.returncode == 0
        except Exception as e:
            print(f"Error running vocoder: {e}")
            return False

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
        """Get available effect types with their default parameters."""
        result = []
        for type_name, effect_class in EFFECT_TYPES.items():
            effect = effect_class()
            result.append({
                'type': type_name,
                'name': effect.name,
                'params': effect.params
            })
        return result

    def close(self):
        """Clean up resources."""
        self.stop()
        self.device.close()
