#!/usr/bin/env python3
"""
Phone Voice AI Agent — call a Twilio number, talk to Claude.

Setup:
  1. pip3 install flask twilio
  2. Install ngrok: https://ngrok.com/download
  3. Run this server:  python3 phone_agent.py
  4. In another terminal: ngrok http 5000
  5. Copy the ngrok https URL (e.g. https://abc123.ngrok.io)
  6. In Twilio console → Phone Numbers → your number → Voice webhook:
       https://abc123.ngrok.io/voice   (HTTP POST)
  7. Call your Twilio number and start talking.
"""

import subprocess
from datetime import datetime
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

# Per-call conversation histories keyed by Twilio CallSid
call_histories = {}

SYSTEM_PROMPT = (
    "You are a friendly voice assistant having a real-time spoken conversation over the phone. "
    "Keep every response to 1-3 short sentences. No lists, no markdown, no asterisks. "
    "Sound natural and conversational. "
    "If the user says goodbye, wants to end the call, or you sense the conversation is naturally wrapping up, "
    "append exactly [END_CALL] at the very end of your response — nothing after it."
)

VOICE = "Polly.Joanna"   # AWS Polly voice via Twilio — sounds natural


def build_prompt(history, user_text):
    local_time = datetime.now().strftime("%A, %B %d %Y, %I:%M:%S %p")
    lines = [f"System: {SYSTEM_PROMPT} The current local time is {local_time}.", ""]
    for turn in history:
        role = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{role}: {turn['content']}")
    lines.append(f"User: {user_text}")
    lines.append("Assistant:")
    return "\n".join(lines)


def chat(call_sid, user_text):
    history = call_histories.setdefault(call_sid, [])
    prompt = build_prompt(history, user_text)
    result = subprocess.run(["claude", "-p", prompt], capture_output=True, text=True)
    raw = result.stdout.strip() or "Sorry, I didn't catch that. Could you repeat that?"
    end_call = "[END_CALL]" in raw
    reply = raw.replace("[END_CALL]", "").strip()
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})
    return reply, end_call


def make_gather(action="/respond"):
    """Return a Gather verb configured for speech input."""
    return Gather(
        input="speech",
        action=action,
        timeout=4,
        speech_timeout="auto",
        language="en-US",
    )


@app.route("/voice", methods=["POST"])
def voice():
    """Entry point — fires when someone calls the Twilio number."""
    call_sid = request.form.get("CallSid", "unknown")
    call_histories.pop(call_sid, None)  # fresh history for each call

    resp = VoiceResponse()
    gather = make_gather()
    gather.say("Hey! I'm your AI assistant. What's on your mind?", voice=VOICE)
    resp.append(gather)
    # If caller says nothing, loop back
    resp.redirect("/voice")
    return Response(str(resp), mimetype="text/xml")


@app.route("/respond", methods=["POST"])
def respond():
    """Fires after each caller utterance with SpeechResult."""
    call_sid = request.form.get("CallSid", "unknown")
    user_text = request.form.get("SpeechResult", "").strip()

    resp = VoiceResponse()
    gather = make_gather()

    if user_text:
        print(f"[{call_sid[:8]}] You:    {user_text}")
        reply, end_call = chat(call_sid, user_text)
        print(f"[{call_sid[:8]}] Claude: {reply}{' [hanging up]' if end_call else ''}")
        if end_call:
            resp.say(reply, voice=VOICE)
            resp.hangup()
            return Response(str(resp), mimetype="text/xml")
        gather.say(reply, voice=VOICE)
    else:
        gather.say("I didn't catch that — could you say that again?", voice=VOICE)

    resp.append(gather)
    resp.redirect("/voice")  # fallback if gather times out with no speech
    return Response(str(resp), mimetype="text/xml")


PORT = 8080

if __name__ == "__main__":
    print("=" * 55)
    print(f"  Phone Voice Agent — listening on http://localhost:{PORT}")
    print(f"  Run 'ngrok http {PORT}' to get a public URL for Twilio.")
    print("=" * 55)
    app.run(host="0.0.0.0", port=PORT, debug=False)
