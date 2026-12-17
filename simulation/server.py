"""Single local operator, one physics clock, no hardware access."""

import base64
import json
import re
import sys
import threading
import webbrowser
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from time import time_ns, monotonic
from collections import deque
import cv2 as cv
import numpy as np
from analysis_lab import analyze
from surface_scan import scan, overlay
from panel import confirm, suitable
from evaluation import match, Track
from physics import Machine
from optics import render, geometry, placement
from meta import metadata, ROOT, RUNS

cv.setNumThreads(4)


def session(name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", name):
        raise ValueError("Geçersiz kayıt")
    return RUNS / name


def panel_capture(p, marks, state):
    """Render an independent exposure at the same simulated pose."""
    if not p.get("verifyPanel") or p.get("freeze") or p.get("backlight"):
        return None

    def capture():
        return render(
            dict(p, backlight=0.85),
            marks,
            state["x"],
            state["lateral"],
            state["v"],
            state["t"],
            p["seed"],
            sensor_seed=p["seed"] + 1000003,
        )[0]

    return capture


class Lab:
    def __init__(self):
        self.machine = Machine()
        self.frame = None
        self.last = None
        self.count = 0
        self.scenes = deque(maxlen=2048)
        self.gemstone = False
        self.panel_frame = None
        self.analysis_frame = None
        self.analysis_data = None
        self.track = Track()
        self.profile = None

    def tick(self, q):
        if q.get("reset"):
            self.__init__()
        p = q["p"]
        profile = tuple(
            p.get(k)
            for k in (
                "algorithm",
                "verifyPanel",
                "backlight",
                "holeThreshold",
                "paintThreshold",
                "roiX",
                "roiY",
                "roiW",
                "roiH",
            )
        )
        if profile != self.profile:
            self.profile = profile
            self.track = Track()
            self.last = None
        if p.get("res", 640) not in [320, 640, 960, 1280, 1920]:
            raise ValueError("Çözünürlük")
        self.machine.drag(*q.get("drag", [0, 0]))
        if q.get("resume"):
            self.machine.resume()
        if self.gemstone != bool(p.get("gemstone")):
            self.gemstone = bool(p.get("gemstone"))
            self.last = None
            self.pair_profile = None
            self.scenes.clear()
        if self.gemstone:
            self.scenes.append((self.machine.t, p.copy(), q["defects"].copy()))
        state = self.machine.advance(min(q["dt"], 5), p)
        data = dict(state=state, p=p, defects=q["defects"])
        if p.get("offline"):
            self.last = self.frame = None
            return dict(data, status="Kamera bağlı değil")
        self.count += 1
        if p.get("dropEvery") and self.count % p["dropEvery"] == 0:
            return dict(data, status="Kare kaybı")
        if not p.get("freeze") or self.frame is None:
            self.frame, self.truth = render(
                p,
                q["defects"],
                state["x"],
                state["lateral"],
                state["v"],
                state["t"],
                p["seed"],
            )
            self.capture = state["t"]
        data.update(truth=self.truth, capture=self.capture, scale=geometry(p)[2])
        self.track.observe(q["defects"], self.capture, self.truth)
        if p.get("halt"):
            self.last = None
        elif not p.get("gemstone"):
            self.last = self.process(
                self.frame, data, p, panel_capture(p, q["defects"], state)
            )
        elif state["event"] and (
            not self.last or self.last["time"] != state["event"]["t"]
        ):
            e = state["event"]
            _, old, marks = next(
                (v for v in reversed(self.scenes) if v[0] < e["t"]), self.scenes[0]
            )
            im, truth = render(
                old, marks, e["x"], e["lateral"], e["v"], e["t"], old["seed"]
            )
            self.last = self.process(
                self.frame if p.get("freeze") else im,
                dict(
                    data,
                    truth=self.truth if p.get("freeze") else truth,
                    scale=geometry(old)[2],
                    capture=e["t"],
                ),
                old,
                panel_capture(old, marks, e),
            )
        if (
            self.last
            and self.last["stop"]
            and p.get("mode") == "motor"
            and p.get("autoStop")
        ):
            self.machine.stop()
        data.update(
            result=self.last,
            tracking=self.track.snapshot(),
            status="Donuk kare" if p.get("freeze") else "Canlı",
        )
        if q.get("record"):
            path = session(q["record"])
            path.mkdir(exist_ok=True)
            if not (path / "meta.json").exists():
                (path / "meta.json").write_text(json.dumps(metadata()))
            name = path / str(time_ns())
            if self.last and self.analysis_frame is not self.frame:
                data["analysis"] = self.analysis_data
                separate = path / "analysis"
                separate.mkdir(exist_ok=True)
                source = separate / (str(self.last["time"]) + ".png")
                if not source.exists():
                    source.write_bytes(
                        cv.imencode(".png", self.analysis_frame)[1].tobytes()
                    )
                data["analysisSource"] = source.name
            if self.last and self.panel_frame is not None:
                directory = path / "panel"
                directory.mkdir(exist_ok=True)
                directory.joinpath(name.name + ".png").write_bytes(
                    cv.imencode(".png", self.panel_frame)[1].tobytes()
                )
            name.with_suffix(".png").write_bytes(
                cv.imencode(".png", self.frame)[1].tobytes()
            )
            name.with_suffix(".json").write_text(json.dumps(data))
        return dict(data, image=encode(self.frame))

    def process(self, im, data, p, second=None):
        self.panel_frame = None
        self.analysis_frame = im
        self.analysis_data = {k: data[k] for k in ("capture", "truth", "scale")}
        r = analyze(im, p)
        full = p.get("algorithm") == "Tam yüzey"
        surface = None
        if full:
            surface, mask = scan(im, data["scale"])
            if p.get("verifyPanel") and any(suitable(d) for d in surface["items"]):
                if second is None:
                    surface["panel"] = "İkinci kare yok · tek ışık"
                else:
                    self.panel_frame = second()
                    confirm(im, self.panel_frame, surface, mask)
            preview = overlay(im, surface, mask)
        else:
            preview = im.copy()
        from production import predict

        model = predict(im, p, stream=self, captured=data["capture"])
        self.track.evaluate(data["capture"], data["truth"], model, data["scale"])
        experimental = p.get("algorithm") == "Experimental"
        if full:
            return dict(
                r,
                time=data["capture"],
                preview=encode(preview),
                model=model,
                surface=surface,
                stop=bool(surface["boxes"]) or not surface["fraction"],
                metrics=match(data["truth"], surface["boxes"], data["scale"]),
            )
        active = r if experimental else model
        for box in active["boxes"]:
            cv.rectangle(preview, box, (0, 70, 255), 2)
        for box in model["spots"]:
            cv.rectangle(preview, box, (0, 210, 255), 2)
        cv.rectangle(preview, active["roi"], (100, 210, 100), 1)
        return dict(
            r,
            time=data["capture"],
            preview=encode(preview),
            model=model,
            stop=bool(r["count"]) if experimental else model["stop"],
            metrics=match(data["truth"], active["boxes"], data["scale"]),
        )


def encode(im):
    return (
        "data:image/jpeg;base64,"
        + base64.b64encode(cv.imencode(".jpg", im, [1, 94])[1]).decode()
    )


def replay(q):
    path = session(q["id"])
    frames = sorted(path.glob("*.png"))
    frame = frames[q["index"]]
    data = json.loads(frame.with_suffix(".json").read_text())
    im = cv.imdecode(np.frombuffer(frame.read_bytes(), np.uint8), 1)
    if q.get("p"):
        raw = im
        if "analysisSource" in data:
            raw = cv.imdecode(
                np.frombuffer(
                    (path / "analysis" / data["analysisSource"]).read_bytes(), np.uint8
                ),
                1,
            )
        source = path / "panel" / frame.name

        def recorded_panel():
            return cv.imdecode(np.frombuffer(source.read_bytes(), np.uint8), 1)

        data["result"] = Lab().process(
            raw,
            data.get("analysis", data),
            q["p"],
            recorded_panel if source.is_file() else None,
        )
    return dict(data, image=encode(im), total=len(frames))


lab = Lab()
lock = threading.Lock()
busy = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args):
        super().__init__(*args, directory=str(ROOT / "dist"))

    def log_message(self, *args):
        pass

    def do_GET(self):
        m = re.fullmatch(
            r"/reports/([a-zA-Z0-9_-]+)/(report\.(?:csv|json|pdf|html)|(?:raw-)?[0-9]+\.png)",
            self.path,
        )
        if m:
            self.directory = str(session(m[1]))
            self.path = "/" + m[2]
        super().do_GET()

    def do_POST(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        if (
            self.headers.get("Host") != host
            or self.headers.get("Origin", "http://" + host) != "http://" + host
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if n > 12000000:
                return self.send_error(413)
            q = json.loads(self.rfile.read(n))
            self.server.active_at = monotonic()
            if self.path == "/heartbeat":
                out = {}
            elif self.path == "/place":
                out = {"position": placement(**q)}
            elif self.path == "/tick":
                with lock:
                    out = lab.tick(q)
            elif self.path == "/reports":
                out = [d.name for d in RUNS.iterdir() if (d / "report.json").exists()]
            elif self.path == "/meta":
                out = dict(
                    metadata(),
                    sessions=[
                        d.name
                        for d in RUNS.iterdir()
                        if d.is_dir() and (d / "meta.json").exists()
                    ],
                )
            elif self.path == "/replay":
                out = replay(q)
            elif self.path == "/media":
                im = cv.imdecode(
                    np.frombuffer(base64.b64decode(q["image"].split(",")[1]), np.uint8),
                    1,
                )
                from production import predict

                out = dict(analyze(im, q["p"]), model=predict(im, q["p"]))
                if q["p"].get("algorithm") == "Tam yüzey":
                    scale = geometry(dict(q["p"], res=im.shape[1]))[2]
                    surface, mask = scan(im, scale)
                    out.update(
                        surface=surface, preview=encode(overlay(im, surface, mask))
                    )
            elif self.path == "/bench":
                from bench import run

                with busy:
                    out = run(
                        min(10000, max(1, int(q["n"]))), int(q["seed"]), q["target"]
                    )
            elif self.path == "/stop":
                out = {}
                threading.Thread(target=self.server.shutdown).start()
            else:
                return self.send_error(404)
            self.reply(out)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass
        except Exception as exc:
            traceback.print_exc()
            self.reply(dict(error=str(exc)))

    def reply(self, out):
        body = json.dumps(out, allow_nan=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class LocalServer(ThreadingHTTPServer):
    active_at = None

    def service_actions(self):
        if self.active_at and monotonic() - self.active_at > 150 and not busy.locked():
            self.active_at = None
            threading.Thread(target=self.shutdown).start()


if __name__ == "__main__":
    port = ROOT / "port.txt"
    with LocalServer(("127.0.0.1", 0), Handler) as server:
        url = "http://127.0.0.1:" + str(server.server_port)
        port.write_text(str(server.server_port))
        print(url, flush=True)
        if "--silent" not in sys.argv:
            webbrowser.open(url + ("#" + sys.argv[1] if len(sys.argv) > 1 else ""))
        try:
            server.serve_forever()
        finally:
            if port.read_text() == str(server.server_port):
                port.unlink()
