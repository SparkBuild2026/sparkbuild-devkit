# speech

- Live dictation from a user tap: const r = await Pocket.speech.transcribe({ language: "zh-CN", maxDuration: 60 }). The host shows a listening sheet with the live transcript and a Done button; returns { text, language, duration, onDevice }. language defaults to the device language; maxDuration is 5–300 seconds (default 60). Cancelling rejects with cancelled.
- Saved recording: await Pocket.speech.transcribe({ media: recording.id }) where recording came from Pocket.audio or Pocket.media. No microphone access is needed for this form.
- Put the result into an editable field so the user can correct it; do not submit automatically.
- Errors: denied (speech or microphone not allowed), unavailable (language unsupported, offline without on-device support, or nothing recognized).
- Do not use the Web Speech API, getUserMedia or MediaRecorder.
