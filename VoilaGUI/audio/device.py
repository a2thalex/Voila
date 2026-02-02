"""
Audio Device Management
PyAudio wrapper for input/output device handling.
"""

import pyaudio
import numpy as np
import threading
import queue
from typing import List, Dict, Optional, Callable


class AudioDevice:
    """Wrapper for PyAudio stream with device info."""

    SAMPLE_RATE = 44100
    CHANNELS = 1
    FORMAT = pyaudio.paFloat32
    CHUNK_SIZE = 2048  # Smaller for lower latency

    def __init__(self):
        self.pa = pyaudio.PyAudio()
        self.input_stream: Optional[pyaudio.Stream] = None
        self.output_stream: Optional[pyaudio.Stream] = None
        self.input_device_index: Optional[int] = None
        self.output_device_index: Optional[int] = None
        self.is_running = False
        self.callback: Optional[Callable] = None
        self._valid_input_devices: List[int] = []
        self._valid_output_devices: List[int] = []
        self._audio_queue: queue.Queue = queue.Queue(maxsize=10)
        self._processing_thread: Optional[threading.Thread] = None
        self._sample_rate = self.SAMPLE_RATE
        self._scan_devices()

    def _scan_devices(self):
        """Scan and validate available devices."""
        self._valid_input_devices = []
        self._valid_output_devices = []

        for i in range(self.pa.get_device_count()):
            try:
                info = self.pa.get_device_info_by_index(i)
                if info['maxInputChannels'] > 0:
                    self._valid_input_devices.append(i)
                if info['maxOutputChannels'] > 0:
                    self._valid_output_devices.append(i)
            except Exception:
                continue

    def _is_device_valid(self, device_index: int, is_input: bool) -> bool:
        """Check if a device index is valid."""
        try:
            info = self.pa.get_device_info_by_index(device_index)
            if is_input:
                return info['maxInputChannels'] > 0
            else:
                return info['maxOutputChannels'] > 0
        except Exception:
            return False

    def _get_default_input(self) -> Optional[int]:
        """Get default input device."""
        try:
            info = self.pa.get_default_input_device_info()
            return info['index']
        except Exception:
            if self._valid_input_devices:
                return self._valid_input_devices[0]
            return None

    def _get_default_output(self) -> Optional[int]:
        """Get default output device."""
        try:
            info = self.pa.get_default_output_device_info()
            return info['index']
        except Exception:
            if self._valid_output_devices:
                return self._valid_output_devices[0]
            return None

    def _get_device_names(self, is_input: bool) -> str:
        """Get list of available device names for error messages."""
        devices = self._valid_input_devices if is_input else self._valid_output_devices
        names = []
        for i in devices:
            try:
                info = self.pa.get_device_info_by_index(i)
                names.append(f"{i}: {info['name']}")
            except Exception:
                continue
        return ', '.join(names) if names else 'none'

    def get_devices(self) -> Dict[str, List[Dict]]:
        """Get available input and output devices."""
        input_devices = []
        output_devices = []

        for i in range(self.pa.get_device_count()):
            try:
                info = self.pa.get_device_info_by_index(i)

                if info['maxInputChannels'] > 0:
                    input_devices.append({
                        'index': i,
                        'name': info['name'],
                        'channels': info['maxInputChannels'],
                        'sample_rate': int(info['defaultSampleRate']),
                        'is_default': i == self._get_default_input()
                    })

                if info['maxOutputChannels'] > 0:
                    output_devices.append({
                        'index': i,
                        'name': info['name'],
                        'channels': info['maxOutputChannels'],
                        'sample_rate': int(info['defaultSampleRate']),
                        'is_default': i == self._get_default_output()
                    })
            except Exception:
                continue

        return {
            'input': input_devices,
            'output': output_devices
        }

    def set_input_device(self, device_index: int):
        """Set the input device."""
        if self._is_device_valid(device_index, is_input=True):
            self.input_device_index = device_index
        else:
            # Fall back to default
            self.input_device_index = self._get_default_input()

    def set_output_device(self, device_index: int):
        """Set the output device."""
        if self._is_device_valid(device_index, is_input=False):
            self.output_device_index = device_index
        else:
            # Fall back to default
            self.output_device_index = self._get_default_output()

    def set_callback(self, callback: Callable):
        """Set the audio processing callback."""
        self.callback = callback

    def _input_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for input stream."""
        try:
            if status:
                print(f"Input status: {status}")

            # Convert bytes to numpy array
            audio_data = np.frombuffer(in_data, dtype=np.float32).copy()

            # Apply processing callback if set
            if self.callback:
                audio_data = self.callback(audio_data)

            # Put processed data in queue for output
            try:
                self._audio_queue.put_nowait(audio_data)
            except queue.Full:
                # Drop oldest frame if queue is full
                try:
                    self._audio_queue.get_nowait()
                    self._audio_queue.put_nowait(audio_data)
                except queue.Empty:
                    pass

            return (None, pyaudio.paContinue)
        except Exception as e:
            print(f"Input callback error: {e}")
            return (None, pyaudio.paContinue)

    def _output_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for output stream."""
        try:
            if status:
                print(f"Output status: {status}")

            # Get processed audio from queue
            try:
                audio_data = self._audio_queue.get_nowait()
                out_data = audio_data.astype(np.float32).tobytes()
            except queue.Empty:
                # Output silence if no data available
                out_data = np.zeros(frame_count, dtype=np.float32).tobytes()

            return (out_data, pyaudio.paContinue)
        except Exception as e:
            print(f"Output callback error: {e}")
            return (np.zeros(frame_count, dtype=np.float32).tobytes(), pyaudio.paContinue)

    def _combined_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for combined input/output stream (fallback)."""
        try:
            # Convert bytes to numpy array
            audio_data = np.frombuffer(in_data, dtype=np.float32).copy()

            # Apply processing callback if set
            if self.callback:
                audio_data = self.callback(audio_data)

            # Convert back to bytes
            out_data = audio_data.astype(np.float32).tobytes()

            return (out_data, pyaudio.paContinue)
        except Exception as e:
            print(f"Audio callback error: {e}")
            return (in_data, pyaudio.paContinue)

    def start(self):
        """Start real-time audio streaming."""
        if self.is_running:
            return

        # Clear the audio queue
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        # Rescan devices in case they changed
        self._scan_devices()

        # Use defaults if not set
        if self.input_device_index is None:
            self.input_device_index = self._get_default_input()
        if self.output_device_index is None:
            self.output_device_index = self._get_default_output()

        if self.input_device_index is None:
            available = self._get_device_names(is_input=True)
            raise ValueError(f"No valid input device found. Available: {available}")
        if self.output_device_index is None:
            available = self._get_device_names(is_input=False)
            raise ValueError(f"No valid output device found. Available: {available}")

        # Validate selected devices are still valid
        if not self._is_device_valid(self.input_device_index, is_input=True):
            old_idx = self.input_device_index
            self.input_device_index = self._get_default_input()
            print(f"Input device {old_idx} invalid, switching to default {self.input_device_index}")

        if not self._is_device_valid(self.output_device_index, is_input=False):
            old_idx = self.output_device_index
            self.output_device_index = self._get_default_output()
            print(f"Output device {old_idx} invalid, switching to default {self.output_device_index}")

        if self.input_device_index is None:
            raise ValueError("No valid input device available. Please connect a microphone.")
        if self.output_device_index is None:
            raise ValueError("No valid output device available. Please connect speakers or headphones.")

        # Get device names for logging
        try:
            input_info = self.pa.get_device_info_by_index(self.input_device_index)
            output_info = self.pa.get_device_info_by_index(self.output_device_index)
            input_name = input_info['name']
            output_name = output_info['name']
            self._sample_rate = int(input_info['defaultSampleRate'])
        except Exception:
            input_name = f"device {self.input_device_index}"
            output_name = f"device {self.output_device_index}"
            self._sample_rate = self.SAMPLE_RATE

        print(f"Starting audio: input={input_name}, output={output_name}, rate={self._sample_rate}")

        # Try combined stream first (same device or compatible devices)
        combined_success = False
        if self.input_device_index == self.output_device_index:
            try:
                self.input_stream = self.pa.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self._sample_rate,
                    input=True,
                    output=True,
                    input_device_index=self.input_device_index,
                    output_device_index=self.output_device_index,
                    frames_per_buffer=self.CHUNK_SIZE,
                    stream_callback=self._combined_callback
                )
                self.input_stream.start_stream()
                combined_success = True
                print("Using combined input/output stream")
            except Exception as e:
                print(f"Combined stream failed: {e}")

        # If combined failed or different devices, use separate streams
        if not combined_success:
            try:
                # Open input stream
                self.input_stream = self.pa.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self._sample_rate,
                    input=True,
                    output=False,
                    input_device_index=self.input_device_index,
                    frames_per_buffer=self.CHUNK_SIZE,
                    stream_callback=self._input_callback
                )

                # Open output stream
                self.output_stream = self.pa.open(
                    format=self.FORMAT,
                    channels=self.CHANNELS,
                    rate=self._sample_rate,
                    input=False,
                    output=True,
                    output_device_index=self.output_device_index,
                    frames_per_buffer=self.CHUNK_SIZE,
                    stream_callback=self._output_callback
                )

                self.input_stream.start_stream()
                self.output_stream.start_stream()
                print("Using separate input/output streams")
            except Exception as e:
                # Clean up on failure
                self._close_streams()
                raise ValueError(
                    f"Could not open audio streams. "
                    f"Input: {input_name}, Output: {output_name}. "
                    f"Error: {e}. "
                    f"Check that devices are connected and not in use by another app."
                )

        self.is_running = True
        print("Audio streaming started successfully")

    def _close_streams(self):
        """Close any open streams."""
        for stream in [self.input_stream, self.output_stream]:
            if stream:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
        self.input_stream = None
        self.output_stream = None

    def stop(self):
        """Stop real-time audio streaming."""
        if not self.is_running:
            return

        print("Stopping audio streaming...")
        self._close_streams()
        self.is_running = False
        print("Audio streaming stopped")

    def get_input_level(self) -> float:
        """Get current input audio level (RMS)."""
        return 0.0

    def close(self):
        """Clean up PyAudio resources."""
        self.stop()
        try:
            self.pa.terminate()
        except Exception:
            pass
