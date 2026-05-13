#!/usr/bin/env python3
"""
Voice AI agent — speak into mic, get Claude's voice response.
Uses the 'claude' CLI (no API key needed, works with Pro subscription).
Press Ctrl+C to stop early. Runs for ~60 seconds by default.
"""

import os
import sys
import time
import queue
import threading
import subprocess
import tempfile
from datetime import datetime
import numpy as np
import sounddevice as sd
import soundfile as sf
import speech_recognition as sr

SAMPLE_RATE = 16000
CHANNELS = 1
SILENCE_THRESHOLD = 0.01   # RMS below this = silence
SILENCE_DURATION = 1.5     # seconds of silence before stopping recording
MAX_RECORD_SECONDS = 15    # cap each utterance at 15s

SYSTEM_PROMPT = (
    "You are a friendly voice assistant having a real-time spoken conversation. "
    "Keep every response to 1-3 short sentences. No lists, no markdown, no asterisks. "
    "Sound natural and conversational."
)

history = []  # list of {"role": "user"|"assistant", "content": str}


def speak(text):
    print(f"\nClaude: {text}\n")
    subprocess.run(["say", "-r", "210", text], check=False)


def record_until_silence():
    """Record from mic, stop after SILENCE_DURATION of silence. Returns float32 array or None."""
    q = queue.Queue()
    recorded = []
    silent_since = [0.0]
    started_speaking = [False]
    done = threading.Event()

    def callback(indata, frames, time_info, status):
        q.put(indata.copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS,
                        dtype="float32", callback=callback):
        start = time.time()
        while not done.is_set():
            try:
                chunk = q.get(timeout=0.1)
            except queue.Empty:
                continue

            rms = float(np.sqrt(np.mean(chunk ** 2)))
            recorded.append(chunk)

            if rms > SILENCE_THRESHOLD:
                started_speaking[0] = True
                silent_since[0] = time.time()
            elif started_speaking[0]:
                if time.time() - silent_since[0] > SILENCE_DURATION:
                    done.set()

            if time.time() - start > MAX_RECORD_SECONDS:
                done.set()

    if not started_speaking[0] or not recorded:
        return None
    return np.concatenate(recorded, axis=0)


def transcribe(audio):
    """Save audio to temp WAV and transcribe via Google Speech Recognition."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp_path = f.name
    try:
        sf.write(tmp_path, audio, SAMPLE_RATE)
        r = sr.Recognizer()
        with sr.AudioFile(tmp_path) as source:
            audio_data = r.record(source)
        return r.recognize_google(audio_data)
    except (sr.UnknownValueError, sr.RequestError):
        return None
    finally:
        os.unlink(tmp_path)


def build_prompt(user_text):
    """Build a prompt with full conversation history for the claude CLI."""
    local_time = datetime.now().strftime("%A, %B %d %Y, %I:%M:%S %p")
    lines = [f"System: {SYSTEM_PROMPT} The current local time is {local_time}.", ""]
    for turn in history:
        role = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{role}: {turn['content']}")
    lines.append(f"User: {user_text}")
    lines.append("Assistant:")
    return "\n".join(lines)


def chat(user_text):
    prompt = build_prompt(user_text)
    result = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True, text=True
    )
    reply = result.stdout.strip()
    if not reply:
        reply = "Sorry, I didn't catch that. Could you say that again?"
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})
    return reply


def main():
    print("=" * 50)
    print("  Voice AI Agent")
    print("  Speak after the prompt. Ctrl+C to quit.")
    print("=" * 50)

    speak("Hey! I'm your AI assistant. What would you like to talk about?")

    try:
        while True:
            print(f"\nListening... (speak now)")

            audio = record_until_silence()
            if audio is None:
                print("(no speech detected, still listening)")
                continue

            print("Transcribing...")
            text = transcribe(audio)
            if not text:
                print("(couldn't understand that, try again)")
                continue

            print(f"You: {text}")
            print("Thinking...")
            reply = chat(text)
            speak(reply)

    except KeyboardInterrupt:
        pass

    speak("It was great talking with you. Goodbye!")
    print("\nSession ended.")


if __name__ == "__main__":
    main()
