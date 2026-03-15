"""
Custom Tornado WebSocket server — replaces Mesa's ModularServer.

Key behaviour
-------------
* Live params  (cleaning_speed, food_service_speed, group_probability)
  → updated instantly via live_config; NO model reset, NO browser refresh.
* Structural params (num_students, num_tables, table_capacity, staff_count)
  → model is silently rebuilt; simulation resumes if it was running.
"""

import json
import os
import tornado.web
import tornado.websocket
import tornado.ioloop

from model import CafeteriaModel, live_config
from agent import StudentAgent, TableAgent, StaffAgent

# ── constants ────────────────────────────────────────────────────
LIVE_PARAMS       = {"cleaning_speed", "food_service_speed", "group_probability"}
STRUCTURAL_PARAMS = {"num_students", "num_tables", "table_capacity", "staff_count"}

DEFAULT_PARAMS = {
    "num_students":       30,
    "num_tables":         10,
    "table_capacity":     4,
    "staff_count":        1,
    "group_probability":  0.3,
    "food_service_speed": 1,
    "cleaning_speed":     0.3,
}

_clients: set = set()


# ── simulation controller ─────────────────────────────────────────
class Simulation:
    def __init__(self):
        self.params  = DEFAULT_PARAMS.copy()
        self.running = False
        self.fps     = 5
        self._cb     = None
        self.model   = self._build_model()

    def _build_model(self):
        return CafeteriaModel(**self.params)

    def _reset(self):
        was_running  = self.running
        self.running = False
        if self._cb:
            self._cb.stop()
            self._cb = None
        self.model = self._build_model()
        if was_running:
            self._start_loop()

    def _start_loop(self):
        if self._cb:
            self._cb.stop()
        interval = max(50, int(1000 / self.fps))
        self._cb = tornado.ioloop.PeriodicCallback(self._tick, interval)
        self._cb.start()

    def _tick(self):
        self.model.step()
        _broadcast(self.state)

    def start(self):
        self.running = True
        self._start_loop()

    def stop(self):
        self.running = False
        if self._cb:
            self._cb.stop()
            self._cb = None

    def step_once(self):
        self.model.step()

    def update_params(self, incoming: dict) -> bool:
        """Apply param changes. Returns True when a structural reset occurred."""
        structural_changed = any(
            p in incoming and incoming[p] != self.params.get(p)
            for p in STRUCTURAL_PARAMS
        )
        self.params.update(incoming)
        # Live params take effect immediately via live_config
        for p in LIVE_PARAMS:
            if p in incoming:
                live_config[p] = incoming[p]
        if structural_changed:
            self._reset()
            return True
        return False

    def set_fps(self, fps: int):
        self.fps = max(1, min(30, fps))
        if self.running:
            self._start_loop()

    def full_reset(self):
        self.stop()
        self.params = DEFAULT_PARAMS.copy()
        for p in LIVE_PARAMS:
            live_config[p] = DEFAULT_PARAMS[p]
        self._reset()

    @property
    def state(self) -> dict:
        agents = []
        for a in self.model.schedule.agents:
            d = {"x": a.pos[0], "y": a.pos[1], "t": type(a).__name__}
            if isinstance(a, StudentAgent):
                d["s"] = a.state
            elif isinstance(a, TableAgent):
                d["s"] = a.status
            elif isinstance(a, StaffAgent):
                d["s"] = "targeted" if a.target_table else "wandering"
            agents.append(d)

        df = self.model.datacollector.get_model_vars_dataframe()
        return {
            "step":    self.model.schedule.steps,
            "running": self.running,
            "params":  self.params,
            "agents":  agents,
            "metrics": {
                "food_queue":      list(df["Food Queue"]),
                "occupied_tables": list(df["Occupied Tables"]),
                "dirty_tables":    list(df["Dirty Tables"]),
            },
        }


sim = Simulation()


# ── helpers ───────────────────────────────────────────────────────
def _broadcast(data: dict, msg_type: str = "state"):
    msg = json.dumps({"type": msg_type, **data})
    dead = set()
    for c in _clients:
        try:
            c.write_message(msg)
        except Exception:
            dead.add(c)
    _clients.difference_update(dead)


# ── WebSocket handler ─────────────────────────────────────────────
class WSHandler(tornado.websocket.WebSocketHandler):
    def check_origin(self, origin):
        return True

    def open(self):
        _clients.add(self)
        self.write_message(json.dumps({"type": "state", **sim.state}))

    def on_close(self):
        _clients.discard(self)

    def on_message(self, raw):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return

        t = data.get("type")

        if t == "start":
            sim.start()
            _broadcast(sim.state)

        elif t == "stop":
            sim.stop()
            _broadcast(sim.state)

        elif t == "step":
            sim.step_once()
            _broadcast(sim.state)

        elif t == "reset":
            sim.full_reset()
            _broadcast(sim.state, "reset_done")

        elif t == "update_params":
            reset = sim.update_params(data.get("params", {}))
            _broadcast(sim.state, "reset_done" if reset else "state")

        elif t == "set_fps":
            sim.set_fps(int(data.get("fps", 5)))


# ── static page ───────────────────────────────────────────────────
class IndexHandler(tornado.web.RequestHandler):
    def get(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
        with open(path, "r", encoding="utf-8") as f:
            self.set_header("Content-Type", "text/html; charset=utf-8")
            self.write(f.read())


# ── app ───────────────────────────────────────────────────────────
app = tornado.web.Application([
    (r"/",   IndexHandler),
    (r"/ws", WSHandler),
])