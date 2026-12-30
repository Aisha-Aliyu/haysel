"""The falling milk above the jar. The liquid solver only looks after the last fifteen centimetres;
higher up nothing happens except falling, so a tube that follows the same rules is enough."""

import json
import math
from dataclasses import asdict, dataclass

FPS = 24
GRAVITY = 9.81
ENTERS = 1.55  # height at which the milk enters the simulated room
INTO = 0.48  # how far the tube goes on inside the simulated milk, so that no gap can show


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


@dataclass
class Stream:
    speed: float = 6.0  # where the milk enters the room
    radius: float = 0.095
    thin: int = 44  # frame from which the pour gets thinner
    ends: int = 58
    gush: float = 0.42  # how much thicker the first milk is

    def save(self, path):
        with open(path, "w") as file:
            json.dump(asdict(self), file)

    @classmethod
    def load(cls, path):
        with open(path) as file:
            return cls(**json.load(file))

    def thickness(self, frame):
        gush = self.gush * math.exp(-(((frame - 3.0) / 3.2) ** 2))
        breath = 0.05 * math.sin(frame * 0.55) + 0.03 * math.sin(frame * 1.27 + 1)
        return (1 + gush + breath) * (1 - ease((frame - self.thin) / (self.ends - self.thin)))

    def sway(self, frame):
        """A hand is never still."""
        return 0.034 * math.sin(frame * 0.13 + 0.5) - 0.015, 0.024 * math.sin(frame * 0.11 + 2.0)

    def seconds_above(self, z):
        """How long milk at this height still needs to reach the simulated room. Below zero it's in there already."""
        return (self.speed - math.sqrt(max(0.0, self.speed**2 - 2 * GRAVITY * (z - ENTERS)))) / GRAVITY

    def tube(self, frame, top, rings=90, sides=72):
        """The visible part of the stream above the room as (vertices, faces), or None if nothing is there."""
        top = min(top, ENTERS + (self.speed**2 - 1) / (2 * GRAVITY))  # higher up the milk would stand still
        verts, faces, kept = [], [], 0
        for i in range(rings + 1):
            z = ENTERS - INTO + (top - ENTERS + INTO) * i / rings
            late = self.seconds_above(z)
            due = frame + late * FPS
            size = self.radius * self.thickness(due) * math.sqrt(self.speed / (self.speed - GRAVITY * late)) if due > 0.5 else 0.0
            head = (due - 0.5) / 1.6
            if 0 < head < 1:  # the round front of the stream
                size *= math.sqrt(1 - (1 - head) ** 2)
            size *= 0.90 + 0.13 * ease((z - ENTERS + 0.20) / 0.18)  # slips into the simulated milk
            if size < 0.004:
                if kept:
                    break
                continue
            x, y = self.sway(due)
            for k in range(sides):
                a = math.tau * k / sides
                r = size * (1 + 0.035 * math.sin(3 * a + due * 0.31) + 0.02 * math.sin(5 * a - due * 0.47))
                verts.append((x + r * math.cos(a), y + r * math.sin(a), z))
            if kept:
                low = (kept - 1) * sides
                faces += [(low + k, low + (k + 1) % sides, low + sides + (k + 1) % sides, low + sides + k) for k in range(sides)]
            kept += 1
        if kept < 2:
            return None
        faces.append(tuple(reversed(range(sides))))
        faces.append(tuple(range((kept - 1) * sides, kept * sides)))
        return verts, faces
