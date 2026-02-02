"""
VOILA Audio Module
Real-time audio processing engine with voice effects.
"""

from .engine import AudioEngine
from .effects import (
    Effect, Volume, PitchShift, AutoTune, Harmonizer,
    FormantShift, RobotVoice, Whisper, Telephone,
    Chorus, Echo, Distortion, Reverb, EFFECT_TYPES
)

__all__ = [
    'AudioEngine',
    'Effect', 'Volume', 'PitchShift', 'AutoTune', 'Harmonizer',
    'FormantShift', 'RobotVoice', 'Whisper', 'Telephone',
    'Chorus', 'Echo', 'Distortion', 'Reverb', 'EFFECT_TYPES'
]
