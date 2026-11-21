import queue
import time

import numpy as np
import sounddevice as sd
import speech_recognition as sr


class VoiceRecognition:
    """Captura áudio com sounddevice e transcreve usando Google Speech Recognition."""

    def __init__(self, language="pt-BR", sample_rate=16000, recording_seconds=4):
        self.language = language
        self.sample_rate = sample_rate
        self.recording_seconds = recording_seconds
        self.recognizer = sr.Recognizer()

    def _record_until_silence(
        self,
        silence_seconds=1.3,
        max_recording_seconds=55,
        calibration_seconds=0.6,
    ):
        """Grava até detectar silêncio após a fala, sem duração fixa curta."""
        audio_queue = queue.Queue()
        chunks = []
        speech_started = False
        silence_elapsed = 0.0
        elapsed = 0.0
        noise_samples = []
        threshold = 350.0
        block_duration = 0.1
        block_size = int(self.sample_rate * block_duration)

        def callback(indata, frames, time_info, status):
            if status:
                print(f"Aviso na captura de áudio: {status}")
            audio_queue.put(indata.copy())

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=block_size,
            callback=callback,
        ):
            print("Gravando... fale normalmente. A captura termina após uma pausa.")
            while elapsed < max_recording_seconds:
                try:
                    chunk = audio_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                samples = chunk.reshape(-1).astype(np.float32)
                rms = float(np.sqrt(np.mean(samples * samples))) if samples.size else 0.0
                duration = len(samples) / self.sample_rate
                elapsed += duration

                if not speech_started:
                    if elapsed <= calibration_seconds:
                        noise_samples.append(rms)
                        if noise_samples:
                            noise_level = float(np.median(noise_samples))
                            threshold = max(350.0, noise_level * 2.8)
                    if rms >= threshold:
                        speech_started = True
                        chunks.append(chunk)
                        silence_elapsed = 0.0
                        print("Fala detectada...")
                    continue

                chunks.append(chunk)
                if rms >= threshold:
                    silence_elapsed = 0.0
                else:
                    silence_elapsed += duration
                    if silence_elapsed >= silence_seconds:
                        # Remove o trecho final de silêncio da gravação.
                        break

        if not chunks:
            return None

        audio_data = np.concatenate(chunks, axis=0).astype(np.int16, copy=False)
        return sr.AudioData(audio_data.tobytes(), self.sample_rate, 2)

    def listen(self, prompt=None, recording_seconds=None, until_silence=False):
        """Captura e transcreve áudio. until_silence encerra após pausa na fala."""
        try:
            print("\nAguardando comando de voz...")
            if prompt:
                print(prompt)

            if until_silence:
                audio = self._record_until_silence()
                if audio is None:
                    print("Nenhuma fala foi detectada.")
                    return None
            else:
                duration = recording_seconds or self.recording_seconds
                audio_data = sd.rec(
                    int(duration * self.sample_rate),
                    samplerate=self.sample_rate,
                    channels=1,
                    dtype="int16",
                )
                sd.wait()
                audio = sr.AudioData(audio_data.tobytes(), self.sample_rate, 2)

            text = self.recognizer.recognize_google(
                audio,
                language=self.language,
            ).strip()
            print(f"Texto reconhecido: {text}")
            return text

        except sr.UnknownValueError:
            print("Não consegui compreender o áudio.")
            return None
        except sr.RequestError as error:
            print(f"Falha no serviço de reconhecimento de voz: {error}")
            return None
        except Exception as error:
            print(f"Erro ao capturar áudio: {error}")
            return None
