"""Tiny stdlib HTTP wrapper around the official HL7 FHIR validator (validator_cli.jar).

Lets the API container validate over HTTP under docker-compose (a container can't
`docker run` a sibling). Service mode is opt-in via the compose entrypoint override:
    python3 /validator/server.py

  POST /validate  {"bundle": {...}, "igs": ["de.gematik.isik-basismodul#4.0.3"],
                   "version": "4.0.1", "tx": "n/a"}
      -> 200 OperationOutcome JSON  |  500 {"error": "..."}
  GET  /health -> {"status": "ok"}
"""

import json
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

JAR = "/validator/validator_cli.jar"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, obj: dict) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        if self.path != "/validate":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            req = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError as exc:
            self._send(400, {"error": f"bad json: {exc}"})
            return
        bundle = req.get("bundle")
        if bundle is None:
            self._send(400, {"error": "missing 'bundle'"})
            return

        with tempfile.TemporaryDirectory() as tmp:
            in_path, out_path = Path(tmp) / "bundle.json", Path(tmp) / "oo.json"
            in_path.write_text(json.dumps(bundle), encoding="utf-8")
            cmd = ["java", "-jar", JAR, str(in_path),
                   "-version", req.get("version", "4.0.1"),
                   "-tx", req.get("tx", "n/a"), "-output", str(out_path)]
            for ig in req.get("igs", []):
                cmd += ["-ig", ig]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if not out_path.exists():
                tail = (proc.stderr or proc.stdout or "")[-1000:]
                self._send(500, {"error": f"validator produced no output (exit {proc.returncode})", "tail": tail})
                return
            self._send(200, json.loads(out_path.read_text(encoding="utf-8")))

    def log_message(self, *args) -> None:  # noqa: N802 - silence per-request logging
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
