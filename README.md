# twilio-claude

Two ways to have a voice conversation with Claude.

---

## voice_agent.py — Microphone Mode

Talk to Claude directly through your Mac's microphone. Claude responds via your speakers.

### Requirements

```bash
pip3 install anthropic SpeechRecognition sounddevice soundfile numpy
```

### Run

```bash
python3 voice_agent.py
```

Speak after the prompt. Press `Ctrl+C` to end the session.

### How it works

1. Records from your mic, stops automatically after 1.5s of silence
2. Transcribes speech via Google Speech Recognition (requires internet)
3. Sends transcript to Claude via the `claude` CLI (uses your Claude Pro subscription)
4. Speaks Claude's response aloud via macOS `say`

---

## phone_agent.py — Phone Mode

Call a real phone number and talk to Claude over the phone. Powered by Twilio.

### Requirements

```bash
pip3 install flask twilio
```

You also need:
- A [Twilio account](https://twilio.com) (free trial includes a phone number and ~$15 credit)
- [ngrok](https://ngrok.com) to expose your local server to the internet

### Setup (one-time)

**1. Install ngrok**
```bash
brew install ngrok
```

**2. Authenticate ngrok** — sign up at ngrok.com, copy your auth token, then:
```bash
ngrok config add-authtoken YOUR_TOKEN
```

**3. Get a Twilio phone number**
- Sign up at twilio.com
- Go to **Phone Numbers → Manage → Buy a Number**

### Run

**Terminal 1 — start the server:**
```bash
python3 phone_agent.py
```

**Terminal 2 — expose it publicly:**
```bash
ngrok http 8080
```
Copy the `https://` URL ngrok gives you (e.g. `https://abc123.ngrok-free.app`).

**Twilio Console — wire it up:**
- Go to **Phone Numbers → Manage → your number → Configure**
- Set **"A call comes in"** webhook to:
  ```
  https://abc123.ngrok-free.app/voice
  ```
  Method: **HTTP POST** → Save

**Call your Twilio number** and start talking.

### How it works

1. You call your Twilio number
2. Twilio transcribes your speech and POSTs it to your local server
3. Your server sends the transcript to Claude via the `claude` CLI
4. Claude's response is spoken back to you over the phone via Twilio TTS
5. Say "goodbye" and Claude will end the call

### Notes

- Both agents use the `claude` CLI and work with a Claude Pro subscription — no API key needed
- The agent knows the current local time on your machine
- Full conversation history is maintained for the duration of each session
- Phone calls each get their own isolated conversation history
