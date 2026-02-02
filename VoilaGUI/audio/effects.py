"""
Audio Effects
FFT-based and time-domain audio effects for vocal processing.
"""

import numpy as np
from scipy import signal
from typing import Dict, Any, List
from abc import ABC, abstractmethod


class Effect(ABC):
    """Base class for audio effects."""

    def __init__(self, name: str, enabled: bool = True):
        self.name = name
        self.enabled = enabled
        self.params: Dict[str, Any] = {}

    @abstractmethod
    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        """Process audio through the effect."""
        pass

    def set_param(self, name: str, value: Any):
        """Set an effect parameter."""
        self.params[name] = value

    def get_param(self, name: str) -> Any:
        """Get an effect parameter."""
        return self.params.get(name)

    def to_dict(self) -> Dict:
        """Convert effect to dictionary for JSON serialization."""
        return {
            'name': self.name,
            'type': self.__class__.__name__,
            'enabled': self.enabled,
            'params': self.params
        }


class Volume(Effect):
    """Simple volume/gain control."""

    def __init__(self):
        super().__init__('Volume')
        self.params = {'gain': 1.0}  # 0.0 to 2.0

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio
        return audio * self.params['gain']


class PitchShift(Effect):
    """FFT-based pitch shifting."""

    def __init__(self):
        super().__init__('Pitch Shift')
        self.params = {
            'semitones': 0,  # -24 to +24
            'fine': 0  # -100 to +100 cents
        }
        self.phase_buffer = None

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        semitones = self.params['semitones'] + self.params['fine'] / 100.0
        if semitones == 0:
            return audio

        # Calculate pitch shift ratio
        ratio = 2 ** (semitones / 12.0)

        # Simple FFT-based pitch shift
        n = len(audio)
        if n == 0:
            return audio

        # Apply FFT
        spectrum = np.fft.rfft(audio)
        freqs = np.fft.rfftfreq(n, 1.0 / sample_rate)

        # Shift frequencies
        new_n = int(n / ratio)
        if new_n <= 0:
            return audio

        new_spectrum = np.zeros(len(spectrum), dtype=complex)

        for i, (freq, amp) in enumerate(zip(freqs, spectrum)):
            new_idx = int(i * ratio)
            if 0 <= new_idx < len(new_spectrum):
                new_spectrum[new_idx] += amp

        # Apply inverse FFT
        result = np.fft.irfft(new_spectrum, n)

        return result.astype(np.float32)


class Harmonizer(Effect):
    """Create harmony voices at musical intervals."""

    def __init__(self):
        super().__init__('Harmonizer')
        self.params = {
            'voices': 1,  # 1-4
            'intervals': [7],  # Semitones: 3=minor 3rd, 4=major 3rd, 5=4th, 7=5th, 12=octave
            'mix': 0.5  # 0.0 to 1.0
        }
        self.pitch_shifter = PitchShift()

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        mix = self.params['mix']
        intervals = self.params['intervals'][:self.params['voices']]

        if not intervals:
            return audio

        # Start with dry signal
        result = audio * (1.0 - mix)

        # Add harmony voices
        voice_level = mix / len(intervals)
        for interval in intervals:
            self.pitch_shifter.params['semitones'] = interval
            self.pitch_shifter.params['fine'] = 0
            self.pitch_shifter.enabled = True
            harmony = self.pitch_shifter.process(audio.copy(), sample_rate)
            result += harmony * voice_level

        return result.astype(np.float32)


class RobotVoice(Effect):
    """Phase vocoder-based robotization effect."""

    def __init__(self):
        super().__init__('Robot Voice')
        self.params = {
            'frequency': 150,  # 50-500 Hz - robot pitch
            'mix': 0.7  # 0.0 to 1.0
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        freq = self.params['frequency']
        mix = self.params['mix']

        n = len(audio)
        if n == 0:
            return audio

        # Create carrier wave at robot frequency
        t = np.arange(n) / sample_rate
        carrier = np.sin(2 * np.pi * freq * t)

        # Get envelope of original audio
        analytic = signal.hilbert(audio)
        envelope = np.abs(analytic)

        # Smooth envelope
        window_size = int(sample_rate * 0.01)  # 10ms window
        if window_size > 1:
            envelope = np.convolve(envelope, np.ones(window_size) / window_size, mode='same')

        # Modulate carrier with envelope
        robot = carrier * envelope

        # Mix with original
        result = audio * (1.0 - mix) + robot * mix

        return result.astype(np.float32)


class Chorus(Effect):
    """Chorus effect with multiple detuned voices."""

    def __init__(self):
        super().__init__('Chorus')
        self.params = {
            'rate': 1.5,  # 0.1-10 Hz
            'depth': 0.3,  # 0-1.0
            'voices': 3,  # 2-8
            'mix': 0.5  # 0-1.0
        }
        self.phase = 0.0
        self.buffer = np.zeros(44100)  # 1 second buffer
        self.buffer_pos = 0

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        rate = self.params['rate']
        depth = self.params['depth']
        voices = self.params['voices']
        mix = self.params['mix']

        n = len(audio)
        result = audio * (1.0 - mix)

        # Maximum delay in samples (20ms)
        max_delay = int(0.02 * sample_rate)

        # Add chorus voices
        voice_level = mix / voices
        for v in range(voices):
            voice_phase = self.phase + (2 * np.pi * v / voices)

            # Create modulated delay
            t = np.arange(n) / sample_rate
            delay_mod = (1 + np.sin(2 * np.pi * rate * t + voice_phase)) * 0.5
            delay_samples = (delay_mod * depth * max_delay).astype(int)

            # Apply variable delay (simplified)
            delayed = np.zeros(n, dtype=np.float32)
            for i in range(n):
                src_idx = i - delay_samples[i]
                if 0 <= src_idx < n:
                    delayed[i] = audio[src_idx]

            result += delayed * voice_level

        # Update phase
        self.phase += 2 * np.pi * rate * n / sample_rate
        self.phase %= 2 * np.pi

        return result.astype(np.float32)


class Echo(Effect):
    """Delay/echo effect with feedback."""

    def __init__(self):
        super().__init__('Echo')
        self.params = {
            'delay': 300,  # 10-2000 ms
            'feedback': 0.4,  # 0-0.9
            'mix': 0.3  # 0-1.0
        }
        self.buffer = np.zeros(88200, dtype=np.float32)  # 2 second buffer
        self.buffer_pos = 0

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        delay_ms = self.params['delay']
        feedback = min(self.params['feedback'], 0.9)  # Prevent runaway feedback
        mix = self.params['mix']

        delay_samples = int(delay_ms * sample_rate / 1000)
        n = len(audio)

        result = audio.copy()

        for i in range(n):
            # Get delayed sample
            delay_idx = (self.buffer_pos - delay_samples) % len(self.buffer)
            delayed = self.buffer[delay_idx]

            # Mix delayed signal
            result[i] = audio[i] * (1.0 - mix) + delayed * mix

            # Write to buffer with feedback
            self.buffer[self.buffer_pos] = audio[i] + delayed * feedback
            self.buffer_pos = (self.buffer_pos + 1) % len(self.buffer)

        return result.astype(np.float32)


class Distortion(Effect):
    """Distortion/saturation effect."""

    def __init__(self):
        super().__init__('Distortion')
        self.params = {
            'drive': 0.5,  # 0-1.0
            'tone': 0.5,  # 0-1.0 (low to high)
            'mix': 0.5  # 0-1.0
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        drive = self.params['drive']
        mix = self.params['mix']

        # Apply soft clipping with drive
        gain = 1.0 + drive * 10
        distorted = np.tanh(audio * gain)

        # Mix
        result = audio * (1.0 - mix) + distorted * mix

        return result.astype(np.float32)


class AutoTune(Effect):
    """Pitch correction to nearest musical note."""

    # Note frequencies for pitch detection (A4 = 440Hz)
    NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

    def __init__(self):
        super().__init__('Auto-Tune')
        self.params = {
            'speed': 0.5,  # 0-1.0 (0=natural, 1=instant/T-Pain)
            'scale': 'chromatic',  # chromatic, major, minor
            'key': 0,  # 0=C, 1=C#, etc.
            'mix': 1.0  # 0-1.0
        }
        self.phase_buffer = None

    def _detect_pitch(self, audio: np.ndarray, sample_rate: int) -> float:
        """Detect pitch using autocorrelation."""
        if len(audio) < 256:
            return 0.0

        # Normalize
        audio = audio - np.mean(audio)
        if np.max(np.abs(audio)) < 0.01:
            return 0.0

        # Autocorrelation
        corr = np.correlate(audio, audio, mode='full')
        corr = corr[len(corr) // 2:]

        # Find first peak after zero crossing
        d = np.diff(corr)
        start = 0
        for i in range(len(d)):
            if d[i] > 0:
                start = i
                break

        # Find peak
        peak = start
        for i in range(start, min(len(corr) - 1, int(sample_rate / 50))):  # Min 50Hz
            if corr[i] > corr[peak]:
                peak = i

        if peak == start or corr[peak] < 0.1 * corr[0]:
            return 0.0

        # Convert to frequency
        return sample_rate / peak

    def _freq_to_midi(self, freq: float) -> float:
        """Convert frequency to MIDI note number."""
        if freq <= 0:
            return 0
        return 12 * np.log2(freq / 440.0) + 69

    def _midi_to_freq(self, midi: float) -> float:
        """Convert MIDI note number to frequency."""
        return 440.0 * (2 ** ((midi - 69) / 12))

    def _snap_to_scale(self, midi_note: float) -> float:
        """Snap MIDI note to nearest note in scale."""
        scale = self.params['scale']
        key = self.params['key']

        if scale == 'chromatic':
            return round(midi_note)

        # Scale intervals (semitones from root)
        scales = {
            'major': [0, 2, 4, 5, 7, 9, 11],
            'minor': [0, 2, 3, 5, 7, 8, 10],
            'pentatonic': [0, 2, 4, 7, 9]
        }

        intervals = scales.get(scale, scales['major'])

        # Find nearest note in scale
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

        # Detect current pitch
        current_freq = self._detect_pitch(audio, sample_rate)
        if current_freq < 50 or current_freq > 2000:
            return audio

        # Get target pitch
        current_midi = self._freq_to_midi(current_freq)
        target_midi = self._snap_to_scale(current_midi)

        # Calculate pitch shift needed
        semitones_diff = target_midi - current_midi

        # Apply correction speed (smoothing)
        semitones_diff *= speed

        if abs(semitones_diff) < 0.05:
            return audio

        # Apply pitch shift
        ratio = 2 ** (semitones_diff / 12.0)

        # Simple FFT-based pitch shift
        spectrum = np.fft.rfft(audio)
        new_spectrum = np.zeros(len(spectrum), dtype=complex)

        for i in range(len(spectrum)):
            new_idx = int(i * ratio)
            if 0 <= new_idx < len(new_spectrum):
                new_spectrum[new_idx] += spectrum[i]

        corrected = np.fft.irfft(new_spectrum, n)

        # Mix
        result = audio * (1.0 - mix) + corrected * mix

        return result.astype(np.float32)


class FormantShift(Effect):
    """Formant shifting for voice character change (gender swap)."""

    def __init__(self):
        super().__init__('Formant Shift')
        self.params = {
            'shift': 0,  # -12 to +12 semitones (negative=deeper/male, positive=higher/female)
            'preserve_pitch': True,  # Keep original pitch while shifting formants
            'mix': 1.0
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        shift = self.params['shift']
        mix = self.params['mix']

        if shift == 0:
            return audio

        n = len(audio)
        if n < 256:
            return audio

        # Formant shift via spectral envelope manipulation
        # This is a simplified approach using LPC-like processing

        # FFT
        spectrum = np.fft.rfft(audio)
        magnitudes = np.abs(spectrum)
        phases = np.angle(spectrum)

        # Shift the spectral envelope
        ratio = 2 ** (shift / 12.0)

        new_magnitudes = np.zeros_like(magnitudes)
        for i in range(len(magnitudes)):
            src_idx = int(i / ratio)
            if 0 <= src_idx < len(magnitudes):
                new_magnitudes[i] = magnitudes[src_idx]

        # Reconstruct with original phases (preserves pitch better)
        new_spectrum = new_magnitudes * np.exp(1j * phases)
        shifted = np.fft.irfft(new_spectrum, n)

        # Mix
        result = audio * (1.0 - mix) + shifted * mix

        return result.astype(np.float32)


class Whisper(Effect):
    """Whisper/breathy voice effect."""

    def __init__(self):
        super().__init__('Whisper')
        self.params = {
            'breathiness': 0.7,  # 0-1.0
            'noise_amount': 0.3,  # 0-1.0
            'mix': 1.0
        }

    def process(self, audio: np.ndarray, sample_rate: int = 44100) -> np.ndarray:
        if not self.enabled:
            return audio

        breathiness = self.params['breathiness']
        noise_amount = self.params['noise_amount']
        mix = self.params['mix']

        n = len(audio)
        if n == 0:
            return audio

        # Get envelope of original
        analytic = signal.hilbert(audio)
        envelope = np.abs(analytic)

        # Smooth envelope
        window_size = int(sample_rate * 0.01)
        if window_size > 1:
            envelope = np.convolve(envelope, np.ones(window_size) / window_size, mode='same')

        # Generate noise (white noise filtered to sound breathy)
        noise = np.random.randn(n).astype(np.float32)

        # Filter noise to make it more breath-like (bandpass 200-4000 Hz)
        nyquist = sample_rate / 2
        low = 200 / nyquist
        high = min(4000 / nyquist, 0.99)
        b, a = signal.butter(2, [low, high], btype='band')
        filtered_noise = signal.lfilter(b, a, noise)

        # Apply envelope to noise
        whisper = filtered_noise * envelope * breathiness

        # Mix with heavily filtered original (remove pitch but keep some character)
        # High-pass filter original to remove fundamental
        hp_cutoff = min(1000 / nyquist, 0.99)
        b_hp, a_hp = signal.butter(2, hp_cutoff, btype='high')
        filtered_original = signal.lfilter(b_hp, a_hp, audio)

        # Combine
        result = filtered_original * (1.0 - breathiness) + whisper + noise * envelope * noise_amount * 0.1

        # Mix with original
        final = audio * (1.0 - mix) + result * mix

        # Normalize to prevent clipping
        max_val = np.max(np.abs(final))
        if max_val > 1.0:
            final = final / max_val

        return final.astype(np.float32)


class Telephone(Effect):
    """Telephone/radio voice effect."""

    def __init__(self):
        super().__init__('Telephone')
        self.params = {
            'lowcut': 300,  # Hz
            'highcut': 3400,  # Hz
            'distortion': 0.2,  # 0-1.0
            'mix': 1.0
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

        # Bandpass filter (telephone frequency range)
        nyquist = sample_rate / 2
        low = max(lowcut / nyquist, 0.01)
        high = min(highcut / nyquist, 0.99)

        b, a = signal.butter(4, [low, high], btype='band')
        filtered = signal.lfilter(b, a, audio)

        # Add some distortion/compression
        if distortion > 0:
            gain = 1.0 + distortion * 5
            filtered = np.tanh(filtered * gain) / gain

        # Mix
        result = audio * (1.0 - mix) + filtered * mix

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
    'distortion': Distortion
}


def create_effect(effect_type: str) -> Effect:
    """Create an effect by type name."""
    if effect_type not in EFFECT_TYPES:
        raise ValueError(f"Unknown effect type: {effect_type}")
    return EFFECT_TYPES[effect_type]()
