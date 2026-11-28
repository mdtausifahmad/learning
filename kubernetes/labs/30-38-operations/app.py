"""Public teaching HTTP server: readiness, bounded requests, metrics, and draining.
This is an instrumented learning fixture, not a production server template.
"""
import json
import os
import signal
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

REVISION = os.getenv('REVISION', 'revision-a')
POD = os.getenv('POD_NAME', 'unknown')
FAIL_READY = os.getenv('FAIL_READY', 'false').lower() == 'true'
DRAINING = threading.Event()
LOCK = threading.Lock()
COUNTS = Counter({('root', 200): 0, ('fail', 500): 0, ('slow', 200): 0})
ACTIVE = 0
DURATION_SUM = 0.0
DURATION_COUNT = 0
LAST_SUCCESS = 0.0


def log(event, **values):
    print(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(), event=event,
                          pod=POD, revision=REVISION, **values)), flush=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, code, body, content_type='text/plain'):
        raw = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
        self.wfile.flush()

    def do_GET(self):
        global ACTIVE, DURATION_SUM, DURATION_COUNT, LAST_SUCCESS
        url = urlsplit(self.path)
        if url.path == '/live':
            return self.reply(200, 'alive\n')
        if url.path == '/ready':
            return self.reply(503 if FAIL_READY or DRAINING.is_set() else 200,
                              'not ready\n' if FAIL_READY or DRAINING.is_set() else 'ready\n')
        if url.path == '/drain':
            DRAINING.set()
            log('drain_requested')
            return self.reply(200, 'draining\n')
        if url.path == '/metrics':
            with LOCK:
                lines = ['# TYPE course_http_requests_total counter']
                lines += [f'course_http_requests_total{{route="{route}",code="{code}"}} {value}'
                          for (route, code), value in sorted(COUNTS.items())]
                lines += ['# TYPE course_request_duration_seconds summary',
                          f'course_request_duration_seconds_sum {DURATION_SUM}',
                          f'course_request_duration_seconds_count {DURATION_COUNT}',
                          '# TYPE course_inflight_requests gauge',
                          f'course_inflight_requests {ACTIVE}',
                          '# TYPE course_last_success_timestamp_seconds gauge',
                          f'course_last_success_timestamp_seconds {LAST_SUCCESS}']
            return self.reply(200, '\n'.join(lines)+'\n', 'text/plain; version=0.0.4')
        route = {'/': 'root', '/slow': 'slow', '/fail': 'fail'}.get(url.path, 'other')
        started = time.monotonic()
        with LOCK:
            ACTIVE += 1
        code = 200
        try:
            # During the short preStop propagation window, keep serving bounded
            # requests even after readiness falls. SIGTERM stops the accept loop.
            if route == 'other':
                code = 404
            elif route == 'fail':
                code = 500
            elif route == 'slow':
                seconds = min(max(float(parse_qs(url.query).get('seconds', ['4'])[0]), 0), 8)
                log('slow_started', seconds=seconds)
                time.sleep(seconds)
            self.reply(code, f'{REVISION} from {POD}; status={code}\n')
            log('request_completed', route=route, code=code)
        finally:
            with LOCK:
                ACTIVE -= 1
                COUNTS[(route, code)] += 1
                DURATION_COUNT += 1
                DURATION_SUM += time.monotonic()-started
                if code == 200:
                    LAST_SUCCESS = time.time()


def stop(signum, _frame):
    DRAINING.set()
    log('stop_signal_received', signal=signum)
    deadline = time.monotonic()+10
    while time.monotonic() < deadline:
        with LOCK:
            active = ACTIVE
        if active == 0:
            log('shutdown_complete', active=0)
            raise SystemExit(0)
        time.sleep(0.05)
    log('shutdown_wait_expired', active=active)
    raise SystemExit(1)


signal.signal(signal.SIGTERM, stop)
log('started')
with ThreadingHTTPServer(('0.0.0.0', 8080), Handler) as server:
    server.serve_forever(poll_interval=0.1)
