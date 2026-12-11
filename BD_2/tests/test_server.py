#!/usr/bin/env python3
"""test_server.py — BD2: tools/server.py-ийн regression тест (сервер асааж бодит HTTP хүсэлт илгээнэ).
Ашиглах: python3 tests/test_server.py   (make-ийн дараа). Гаралт: PASS/FAIL мөр бүр, exit 0 = бүгд PASS."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def post(port, body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/run", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)
    except (TimeoutError, OSError) as e:      # сервер 30 сек-д хариулаагүй
        return 0, {"ok": None, "error": f"хариу ирсэнгүй: {e}"}


def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, "tools/server.py", "--port", str(port)], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails = 0
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1); break
            except OSError:
                time.sleep(0.1)
        cases = [
            # (нэр, body, хүлээгдэх HTTP, хүлээгдэх ok, нэмэлт шалгалт)
            ("srv_default_ok", {"workers": 3, "queue": 5, "tasks": 6, "dmin": 20, "dmax": 40, "amin": 0, "amax": 5},
             200, True, lambda j: j["trace"]["verify"]["ok"]),
            ("srv_retry_overflow_ok", {"workers": 1, "queue": 1, "tasks": 5, "dmin": 300, "dmax": 300,
                                       "amin": 0, "amax": 0, "policy": "retry", "retry_ms": 1},
             200, True, lambda j: j["trace"]["summary"].get("trace_dropped", -1) == 0 and j["exit_code"] == 0),
            ("srv_far_arrival_rejected", {"workers": 1, "queue": 5, "tasks": 5, "dmin": 10, "dmax": 10,
                                          "amin": 20000, "amax": 20000},
             400, False, lambda j: "60" in j["error"]),
            ("srv_far_arrival_list_rejected", {"workers": 1, "task_text": "0 100\n90000 100"},
             400, False, lambda j: "ирэх зай" in j["error"]),
            ("srv_negative_duration", {"workers": 1, "queue": 5, "tasks": 3, "dmin": -10, "dmax": 200},
             400, False, lambda j: True),
        ]
        for name, body, code, ok, extra in cases:
            t = time.time()
            got_code, j = post(port, body)
            try:
                good = got_code == code and j.get("ok") == ok and bool(extra(j))
            except (KeyError, TypeError):
                good = False
            fails += not good
            print(f"  {'PASS' if good else 'FAIL'} {name} → HTTP {got_code}, ok={j.get('ok')}, "
                  f"{time.time()-t:.2f} s" + ("" if good else f" | {str(j)[:200]}"))
    finally:
        srv.terminate(); srv.wait()
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
