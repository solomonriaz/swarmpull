"""Simulate many machines downloading one file at once, from an origin and from each other.

Time moves in ticks. In a tick a machine can receive `down` chunks and send `up` chunks, and the
origin can send `origin_up`. A chunk received in one tick can be passed on from the next.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Swarm:
    peers: int = 200
    chunks: int = 256
    up: int = 4
    down: int = 16
    origin_up: int = 40
    policy: str = "rarest"  # which missing chunk to ask for: "rarest", "random" or "in-order"
    thrifty: bool = False  # the origin only sends chunks that no peer has
    p2p: bool = True  # False: everybody downloads from the origin
    leave: bool = False  # a machine goes away as soon as it has the whole file
    crash: float = 0.0  # chance per tick that a machine restarts with an empty disk


@dataclass(frozen=True)
class Result:
    finished: bool
    ticks: int  # until the last machine is done
    median: float  # until half of them are
    origin_copies: float  # chunks sent by the origin, in whole files
    bound: float  # no schedule can finish sooner than this


def lower_bound(s: Swarm) -> float:
    """The fluid limit: the origin must send each chunk once, each machine must receive the whole
    file, and all uploads together must carry every copy."""
    supply = s.origin_up + (s.peers * s.up if s.p2p else 0)
    return max(s.chunks / s.origin_up, s.chunks / s.down, s.peers * s.chunks / supply)


def simulate(s: Swarm, seed: int = 0, max_ticks: int = 5000) -> Result:
    if s.policy not in ("rarest", "random", "in-order"):
        raise ValueError(f"unknown policy {s.policy!r}")
    if min(s.peers, s.chunks, s.up, s.down, s.origin_up) < 1:
        raise ValueError("peers, chunks and speeds must be at least 1")
    rng = np.random.default_rng(seed)
    has = np.zeros((s.peers, s.chunks), dtype=bool)
    done_at = np.full(s.peers, -1)
    online = np.ones(s.peers, dtype=bool)
    from_origin = 0

    for tick in range(1, max_ticks + 1):
        if s.crash:
            down = online & (done_at < 0) & (rng.random(s.peers) < s.crash)
            has[down] = False
        ready = has & online[:, None]  # what can be sent during this tick
        up_left = np.where(online, s.up, 0) if s.p2p else np.zeros(s.peers, dtype=int)
        origin_left = s.origin_up
        copies = has[online].sum(axis=0)  # counts chunks on their way too
        exists = ready.any(axis=0)
        suppliers = (ready & (up_left > 0)[:, None]).sum(axis=0)
        got = has.copy()

        waiting = np.flatnonzero(online & (done_at < 0))
        down_left = np.zeros(s.peers, dtype=int)
        down_left[waiting] = s.down
        # One chunk each per round, in a new random order, so that nobody takes everything first.
        while len(waiting):
            still = []
            for peer in rng.permutation(waiting):
                missing = ~got[peer]
                by_peer = missing & (suppliers > 0)
                if by_peer.any():
                    options = np.flatnonzero(by_peer)
                    chunk = _choose(options, copies, s.policy, rng)
                    senders = np.flatnonzero(ready[:, chunk] & (up_left > 0))
                    # The least busy sender, so upload slots do not run out early.
                    free = up_left[senders]
                    sender = rng.choice(senders[free == free.max()])
                    up_left[sender] -= 1
                    if up_left[sender] == 0:
                        suppliers -= ready[sender]
                elif origin_left:
                    # `copies` includes chunks sent this tick, so a thrifty origin sends each once.
                    allowed = missing & ~exists & (copies == 0) if s.thrifty else missing
                    options = np.flatnonzero(allowed)
                    if not len(options):
                        continue
                    chunk = _choose(options, copies, s.policy, rng)
                    origin_left -= 1
                    from_origin += 1
                else:
                    continue
                got[peer, chunk] = True
                copies[chunk] += 1
                down_left[peer] -= 1
                if down_left[peer] and not got[peer].all():
                    still.append(peer)
            waiting = np.array(still, dtype=int)

        has = got
        complete = has.all(axis=1) & (done_at < 0)
        done_at[complete] = tick
        if s.leave:
            online[complete] = False
        if (done_at > 0).all():
            break

    finished = bool((done_at > 0).all())
    times = np.where(done_at > 0, done_at, max_ticks)
    return Result(
        finished, int(times.max()), float(np.median(times)), from_origin / s.chunks, lower_bound(s)
    )


def _choose(options: np.ndarray, copies: np.ndarray, policy: str, rng: np.random.Generator) -> int:
    if policy == "in-order":
        return int(options[0])
    if policy == "rarest":
        count = copies[options]
        options = options[count == count.min()]
    return int(rng.choice(options))
