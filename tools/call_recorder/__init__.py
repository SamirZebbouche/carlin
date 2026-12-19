"""Record the pilot's voice calls on Windows, as two separate, synchronised tracks.

During a voice call with an assistant on this PC, the recorder captures the pilot's microphone and the PC's
output through WASAPI loopback, and writes each one as a mono 16-bit WAV at 24 kHz, Moshi's rate. A call
recording is a real trace of the pilot: it lives in the life folder, outside any Git working copy (spec F12).

``tools/record_call.py`` is the command line; see "Call recorder" in docs/development.md.
"""
