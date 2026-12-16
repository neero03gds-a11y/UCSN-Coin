"""One suspicion-driven Q17 exchange over the existing Mesh SYSTEM routes."""
from base64 import b64decode, b64encode
from pathlib import Path
import sys

from q17_neighbor_probe import DEADLINE, POOL_ID, REQUEST, check_reply, verify_sample, wrap

LAB = Path(__file__).resolve().parents[2] / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
from network import SYSTEM, old
from model import require


class SystemProbe:
    """One outstanding request. Roles map to the three registered lab endpoints."""

    def __init__(self, mesh, request, epoch_at, trial_id, *, expected_pool=POOL_ID):
        self.mesh = mesh
        version, pool, _, self.minimum = REQUEST.unpack(request)
        self.expected_pool = expected_pool
        require(version == 1 and pool == expected_pool and self.minimum > epoch_at(mesh.t),
                "invalid Q17 request")
        self.request = request
        self.epoch_at = epoch_at
        self.trial_id = trial_id
        self.start = mesh.t
        self.deadline = self.start + DEADLINE
        self.events = {}
        self.verdict = None
        self.observer, self.neighbor, self.pool = old.MEMBERS

    def send(self, name, source, destination, raw, receive):
        def delivered(message):
            require(message["q17"] == name, "Q17 message type")
            self.events[name] = self.mesh.t
            receive(b64decode(message["wire"], validate=True))

        body = {"q17": name, "wire": b64encode(raw).decode("ascii")}
        self.mesh.message(SYSTEM, source, destination, body, delivered)

    def launch(self):
        def forward(raw):
            require(raw == self.request, "changed forwarded request")
            self.send("pool_request", self.neighbor, self.pool, raw, at_pool)

        def at_pool(raw):
            require(raw == self.request, "changed pool request")

        self.send("neighbor_request", self.observer, self.neighbor, self.request, forward)

    def offer(self, sample):
        if ("pool_request" not in self.events or "share_ready" in self.events or
                self.mesh.t > self.deadline):
            return
        if not self.minimum <= verify_sample(sample, self.trial_id, self.expected_pool) <= self.epoch_at(self.mesh.t):
            return
        self.events["share_ready"] = self.mesh.t

        def forward(response):
            self.send("observer_reply", self.neighbor, self.observer, response, check)

        def check(response):
            require(check_reply(self.request, response, self.epoch_at(self.mesh.t), self.trial_id, self.expected_pool),
                    "invalid Q17 reply")
            self.verdict = "on_time" if self.mesh.t <= self.deadline else "late"

        self.send("neighbor_reply", self.pool, self.neighbor, wrap(self.request, sample), forward)
