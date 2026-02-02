"""
VOILA Audio Effects
FFT-based and time-domain audio effects for vocal processing.
"""

import numpy as np
from scipy import signal
from typing import Dict, Any, List
from abc import ABC, abstractmethod


class Effect(ABC):
    """Base class for audio effects."""

    def __init__(self, name: str, description: str = "", enabled: bool = True):
        self.name = name
        self.description = description
        self.enabled = enabled
        self.params: Dict[str, Any] = {}

    @abstractmethod
    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        """Process audio through the effect."""
        pass

    def set_param(self, name: str, value: Any):
        """Set an effect parameter."""
        if name in self.params:
            self.params[name] = value

    def get_param(self, name: str) -> Any:
        """Get an effect parameter."""
        return self.params.get(name)

    def get_param_info(self) -> Dict[str, Dict]:
        """Get parameter metadata for UI generation."""
        return {}

    def to_dict(self) -> Dict:
        """Convert effect to dictionary for serialization."""
        return {
            'name': self.name,
            'type': self.__class__.__name__,
            'enabled': self.enabled,
            'params': self.params.copy()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Effect':
        """Create effect from dictionary."""
        effect = cls()
        effect.enabled = data.get('enabled', True)
        for key, value in data.get('params', {}).items():
            effect.set_param(key, value)
        return effect


class Volume(Effect):
    """Simple volume/gain control."""

    def __init__(self):
        super().__init__('Volume', 'Adjust audio level')
        self.params = {'gain': 1.0}

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'gain': {'min': 0.0, 'max': 2.0, 'default': 1.0, 'label': 'Gain', 'unit': 'x'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio
        return (audio * self.params['gain']).astype(np.float32)


class PitchShift(Effect):
    """FFT-based pitch shifting."""

    def __init__(self):
        super().__init__('Pitch Shift', 'Shift pitch up or down')
        self.params = {
            'semitones': 0,
            'fine': 0
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'semitones': {'min': -24, 'max': 24, 'default': 0, 'label': 'Semitones', 'unit': 'st'},
            'fine': {'min': -100, 'max': 100, 'default': 0, 'label': 'Fine Tune', 'unit': 'cents'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        semitones = self.params['semitones'] + self.params['fine'] / 100.0
        if semitones == 0:
            return audio

        ratio = 2 ** (semitones / 12.0)
        n = len(audio)
        if n == 0:
            return audio

        spectrum = np.fft.rfft(audio)
        new_spectrum = np.zeros(len(spectrum), dtype=complex)

        for i in range(len(spectrum)):
            new_idx = int(i * ratio)
            if 0 <= new_idx < len(new_spectrum):
                new_spectrum[new_idx] += spectrum[i]

        result = np.fft.irfft(new_spectrum, n)
        return result.astype(np.float32)


class AutoTune(Effect):
    """Pitch correction to nearest musical note."""

    NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    SCALES = {
        'chromatic': list(range(12)),
        'major': [0, 2, 4, 5, 7, 9, 11],
        'minor': [0, 2, 3, 5, 7, 8, 10],
        'pentatonic': [0, 2, 4, 7, 9],
        'blues': [0, 3, 5, 6, 7, 10]
    }

    def __init__(self):
        super().__init__('Auto-Tune', 'Pitch correction to musical notes')
        self.params = {
            'speed': 0.5,
            'scale': 'chromatic',
            'key': 0,
            'mix': 1.0
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'speed': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Correction Speed'},
            'scale': {'options': list(self.SCALES.keys()), 'default': 'chromatic', 'label': 'Scale'},
            'key': {'options': self.NOTE_NAMES, 'default': 0, 'label': 'Key'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 1.0, 'label': 'Mix'}
        }

    def _detect_pitch(self, audio: np.ndarray, sample_rate: int) -> float:
        if len(audio) < 256:
            return 0.0

        audio = audio - np.mean(audio)
        if np.max(np.abs(audio)) < 0.01:
            return 0.0

        corr = np.correlate(audio, audio, mode='full')
        corr = corr[len(corr) // 2:]

        d = np.diff(corr)
        start = 0
        for i in range(len(d)):
            if d[i] > 0:
                start = i
                break

        peak = start
        for i in range(start, min(len(corr) - 1, int(sample_rate / 50))):
            if corr[i] > corr[peak]:
                peak = i

        if peak == start or corr[peak] < 0.1 * corr[0]:
            return 0.0

        return sample_rate / peak

    def _freq_to_midi(self, freq: float) -> float:
        if freq <= 0:
            return 0
        return 12 * np.log2(freq / 440.0) + 69

    def _midi_to_freq(self, midi: float) -> float:
        return 440.0 * (2 ** ((midi - 69) / 12))

    def _snap_to_scale(self, midi_note: float) -> float:
        scale_name = self.params['scale']
        key = self.params['key']
        intervals = self.SCALES.get(scale_name, self.SCALES['chromatic'])

        note_in_octave = (midi_note - key) % 12
        octave = int((midi_note - key) / 12)
        nearest = min(intervals, key=lambda x: abs(x - note_in_octave))
        return octave * 12 + key + nearest

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        speed = self.params['speed']
        mix = self.params['mix']

        n = len(audio)
        if n < 512:
            return audio

        current_freq = self._detect_pitch(audio, sample_rate)
        if current_freq < 50 or current_freq > 2000:
            return audio

        current_midi = self._freq_to_midi(current_freq)
        target_midi = self._snap_to_scale(current_midi)
        semitones_diff = (target_midi - current_midi) * speed

        if abs(semitones_diff) < 0.05:
            return audio

        ratio = 2 ** (semitones_diff / 12.0)
        spectrum = np.fft.rfft(audio)
        new_spectrum = np.zeros(len(spectrum), dtype=complex)

        for i in range(len(spectrum)):
            new_idx = int(i * ratio)
            if 0 <= new_idx < len(new_spectrum):
                new_spectrum[new_idx] += spectrum[i]

        corrected = np.fft.irfft(new_spectrum, n)
        result = audio * (1.0 - mix) + corrected * mix
        return result.astype(np.float32)


class Harmonizer(Effect):
    """Create harmony voices at musical intervals."""

    def __init__(self):
        super().__init__('Harmonizer', 'Add harmony voices')
        self.params = {
            'voices': 1,
            'intervals': [7],
            'mix': 0.5
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'voices': {'min': 1, 'max': 4, 'default': 1, 'label': 'Voices'},
            'intervals': {'type': 'intervals', 'default': [7], 'label': 'Intervals'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        mix = self.params['mix']
        intervals = self.params['intervals'][:self.params['voices']]

        if not intervals:
            return audio

        result = audio * (1.0 - mix)
        voice_level = mix / len(intervals)

        n = len(audio)
        spectrum = np.fft.rfft(audio)

        for interval in intervals:
            ratio = 2 ** (interval / 12.0)
            new_spectrum = np.zeros(len(spectrum), dtype=complex)

            for i in range(len(spectrum)):
                new_idx = int(i * ratio)
                if 0 <= new_idx < len(new_spectrum):
                    new_spectrum[new_idx] += spectrum[i]

            harmony = np.fft.irfft(new_spectrum, n)
            result += harmony * voice_level

        return result.astype(np.float32)


class FormantShift(Effect):
    """Formant shifting for voice character change."""

    def __init__(self):
        super().__init__('Formant Shift', 'Change voice character (gender)')
        self.params = {
            'shift': 0,
            'mix': 1.0
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'shift': {'min': -12, 'max': 12, 'default': 0, 'label': 'Shift', 'unit': 'st'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 1.0, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled or self.params['shift'] == 0:
            return audio

        shift = self.params['shift']
        mix = self.params['mix']

        n = len(audio)
        if n < 256:
            return audio

        spectrum = np.fft.rfft(audio)
        magnitudes = np.abs(spectrum)
        phases = np.angle(spectrum)

        ratio = 2 ** (shift / 12.0)
        new_magnitudes = np.zeros_like(magnitudes)

        for i in range(len(magnitudes)):
            src_idx = int(i / ratio)
            if 0 <= src_idx < len(magnitudes):
                new_magnitudes[i] = magnitudes[src_idx]

        new_spectrum = new_magnitudes * np.exp(1j * phases)
        shifted = np.fft.irfft(new_spectrum, n)

        result = audio * (1.0 - mix) + shifted * mix
        return result.astype(np.float32)


class RobotVoice(Effect):
    """Robotic voice effect using ring modulation."""

    def __init__(self):
        super().__init__('Robot Voice', 'Robotic/synthetic voice')
        self.params = {
            'frequency': 150,
            'mix': 0.7
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'frequency': {'min': 50, 'max': 500, 'default': 150, 'label': 'Robot Pitch', 'unit': 'Hz'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.7, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        freq = self.params['frequency']
        mix = self.params['mix']

        n = len(audio)
        if n == 0:
            return audio

        t = np.arange(n) / sample_rate
        carrier = np.sin(2 * np.pi * freq * t)

        analytic = signal.hilbert(audio)
        envelope = np.abs(analytic)

        window_size = int(sample_rate * 0.01)
        if window_size > 1:
            envelope = np.convolve(envelope, np.ones(window_size) / window_size, mode='same')

        robot = carrier * envelope
        result = audio * (1.0 - mix) + robot * mix
        return result.astype(np.float32)


class Whisper(Effect):
    """Whisper/breathy voice effect."""

    def __init__(self):
        super().__init__('Whisper', 'Breathy whisper effect')
        self.params = {
            'breathiness': 0.7,
            'noise': 0.3,
            'mix': 1.0
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'breathiness': {'min': 0.0, 'max': 1.0, 'default': 0.7, 'label': 'Breathiness'},
            'noise': {'min': 0.0, 'max': 1.0, 'default': 0.3, 'label': 'Noise Amount'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 1.0, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        breathiness = self.params['breathiness']
        noise_amount = self.params['noise']
        mix = self.params['mix']

        n = len(audio)
        if n == 0:
            return audio

        analytic = signal.hilbert(audio)
        envelope = np.abs(analytic)

        window_size = int(sample_rate * 0.01)
        if window_size > 1:
            envelope = np.convolve(envelope, np.ones(window_size) / window_size, mode='same')

        noise = np.random.randn(n).astype(np.float32)
        nyquist = sample_rate / 2
        low = 200 / nyquist
        high = min(4000 / nyquist, 0.99)
        b, a = signal.butter(2, [low, high], btype='band')
        filtered_noise = signal.lfilter(b, a, noise)

        whisper = filtered_noise * envelope * breathiness

        hp_cutoff = min(1000 / nyquist, 0.99)
        b_hp, a_hp = signal.butter(2, hp_cutoff, btype='high')
        filtered_original = signal.lfilter(b_hp, a_hp, audio)

        result = filtered_original * (1.0 - breathiness) + whisper + noise * envelope * noise_amount * 0.1
        final = audio * (1.0 - mix) + result * mix

        max_val = np.max(np.abs(final))
        if max_val > 1.0:
            final = final / max_val

        return final.astype(np.float32)


class Telephone(Effect):
    """Telephone/radio voice effect."""

    def __init__(self):
        super().__init__('Telephone', 'Lo-fi telephone/radio effect')
        self.params = {
            'lowcut': 300,
            'highcut': 3400,
            'distortion': 0.2,
            'mix': 1.0
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'lowcut': {'min': 100, 'max': 1000, 'default': 300, 'label': 'Low Cut', 'unit': 'Hz'},
            'highcut': {'min': 2000, 'max': 8000, 'default': 3400, 'label': 'High Cut', 'unit': 'Hz'},
            'distortion': {'min': 0.0, 'max': 1.0, 'default': 0.2, 'label': 'Distortion'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 1.0, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        lowcut = self.params['lowcut']
        highcut = self.params['highcut']
        distortion = self.params['distortion']
        mix = self.params['mix']

        n = len(audio)
        if n == 0:
            return audio

        nyquist = sample_rate / 2
        low = max(lowcut / nyquist, 0.01)
        high = min(highcut / nyquist, 0.99)

        b, a = signal.butter(4, [low, high], btype='band')
        filtered = signal.lfilter(b, a, audio)

        if distortion > 0:
            gain = 1.0 + distortion * 5
            filtered = np.tanh(filtered * gain) / gain

        result = audio * (1.0 - mix) + filtered * mix
        return result.astype(np.float32)


class Chorus(Effect):
    """Chorus effect with multiple detuned voices."""

    def __init__(self):
        super().__init__('Chorus', 'Thick chorus effect')
        self.params = {
            'rate': 1.5,
            'depth': 0.3,
            'voices': 3,
            'mix': 0.5
        }
        self.phase = 0.0

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'rate': {'min': 0.1, 'max': 10.0, 'default': 1.5, 'label': 'Rate', 'unit': 'Hz'},
            'depth': {'min': 0.0, 'max': 1.0, 'default': 0.3, 'label': 'Depth'},
            'voices': {'min': 2, 'max': 8, 'default': 3, 'label': 'Voices'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        rate = self.params['rate']
        depth = self.params['depth']
        voices = self.params['voices']
        mix = self.params['mix']

        n = len(audio)
        result = audio * (1.0 - mix)
        max_delay = int(0.02 * sample_rate)
        voice_level = mix / voices

        for v in range(voices):
            voice_phase = self.phase + (2 * np.pi * v / voices)
            t = np.arange(n) / sample_rate
            delay_mod = (1 + np.sin(2 * np.pi * rate * t + voice_phase)) * 0.5
            delay_samples = (delay_mod * depth * max_delay).astype(int)

            delayed = np.zeros(n, dtype=np.float32)
            for i in range(n):
                src_idx = i - delay_samples[i]
                if 0 <= src_idx < n:
                    delayed[i] = audio[src_idx]

            result += delayed * voice_level

        self.phase += 2 * np.pi * rate * n / sample_rate
        self.phase %= 2 * np.pi

        return result.astype(np.float32)


class Echo(Effect):
    """Delay/echo effect with feedback."""

    def __init__(self):
        super().__init__('Echo', 'Delay with feedback')
        self.params = {
            'delay': 300,
            'feedback': 0.4,
            'mix': 0.3
        }
        self.buffer = np.zeros(88200, dtype=np.float32)
        self.buffer_pos = 0

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'delay': {'min': 10, 'max': 2000, 'default': 300, 'label': 'Delay', 'unit': 'ms'},
            'feedback': {'min': 0.0, 'max': 0.9, 'default': 0.4, 'label': 'Feedback'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.3, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        delay_ms = self.params['delay']
        feedback = min(self.params['feedback'], 0.9)
        mix = self.params['mix']

        delay_samples = int(delay_ms * sample_rate / 1000)
        n = len(audio)
        result = audio.copy()

        for i in range(n):
            delay_idx = (self.buffer_pos - delay_samples) % len(self.buffer)
            delayed = self.buffer[delay_idx]
            result[i] = audio[i] * (1.0 - mix) + delayed * mix
            self.buffer[self.buffer_pos] = audio[i] + delayed * feedback
            self.buffer_pos = (self.buffer_pos + 1) % len(self.buffer)

        return result.astype(np.float32)


class Distortion(Effect):
    """Distortion/saturation effect."""

    def __init__(self):
        super().__init__('Distortion', 'Saturation and distortion')
        self.params = {
            'drive': 0.5,
            'tone': 0.5,
            'mix': 0.5
        }

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'drive': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Drive'},
            'tone': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Tone'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        drive = self.params['drive']
        mix = self.params['mix']

        gain = 1.0 + drive * 10
        distorted = np.tanh(audio * gain)
        result = audio * (1.0 - mix) + distorted * mix
        return result.astype(np.float32)


class Reverb(Effect):
    """Simple reverb effect."""

    def __init__(self):
        super().__init__('Reverb', 'Room reverb effect')
        self.params = {
            'room_size': 0.5,
            'damping': 0.5,
            'mix': 0.3
        }
        # Simple comb filter delays
        self.buffers = [np.zeros(int(44100 * d), dtype=np.float32)
                       for d in [0.0297, 0.0371, 0.0411, 0.0437]]
        self.positions = [0, 0, 0, 0]

    def get_param_info(self) -> Dict[str, Dict]:
        return {
            'room_size': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Room Size'},
            'damping': {'min': 0.0, 'max': 1.0, 'default': 0.5, 'label': 'Damping'},
            'mix': {'min': 0.0, 'max': 1.0, 'default': 0.3, 'label': 'Mix'}
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        room_size = self.params['room_size']
        damping = self.params['damping']
        mix = self.params['mix']

        feedback = 0.5 + room_size * 0.4
        damp = damping * 0.4

        n = len(audio)
        wet = np.zeros(n, dtype=np.float32)

        for buf_idx, buf in enumerate(self.buffers):
            pos = self.positions[buf_idx]
            for i in range(n):
                delayed = buf[pos]
                wet[i] += delayed * 0.25
                buf[pos] = audio[i] + delayed * feedback * (1.0 - damp)
                pos = (pos + 1) % len(buf)
            self.positions[buf_idx] = pos

        result = audio * (1.0 - mix) + wet * mix
        return result.astype(np.float32)


# Effect factory
EFFECT_TYPES = {
    'volume': Volume,
    'pitch': PitchShift,
    'autotune': AutoTune,
    'harmonizer': Harmonizer,
    'formant': FormantShift,
    'robot': RobotVoice,
    'whisper': Whisper,
    'telephone': Telephone,
    'chorus': Chorus,
    'echo': Echo,
    'reverb': Reverb,
    'distortion': Distortion
}


def create_effect(effect_type: str) -> Effect:
    """Create an effect by type name."""
    effect_type = effect_type.lower()
    if effect_type not in EFFECT_TYPES:
        raise ValueError(f"Unknown effect type: {effect_type}")
    return EFFECT_TYPES[effect_type]()
