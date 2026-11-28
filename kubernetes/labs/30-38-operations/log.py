"""Restart once, retaining a Pod-scoped marker; emit only public example logs."""
import json
import os
import sys
import time
from pathlib import Path

marker = Path('/state/started-before')
if not marker.exists():
    marker.write_text('public fixture marker')
    print(json.dumps({'event': 'first_attempt_stdout'}), flush=True)
    print(json.dumps({'event': 'first_attempt_stderr'}), file=sys.stderr, flush=True)
    time.sleep(1)
    raise SystemExit(1)
print(json.dumps({'event': 'second_attempt_stdout'}), flush=True)
print(json.dumps({'event': 'second_attempt_stderr'}), file=sys.stderr, flush=True)
while True:
    print(json.dumps({'event': 'heartbeat'}), flush=True)
    time.sleep(5)
