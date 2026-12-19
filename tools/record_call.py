"""Record a voice call as two synchronised tracks: the pilot's microphone and the PC's output.

    uv run python tools/record_call.py start [--duration SECONDS]
    uv run python tools/record_call.py stop | toggle | status

See "Call recorder" in docs/development.md.
"""

import os
import sys

from call_recorder.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ, script=os.path.abspath(__file__)))
