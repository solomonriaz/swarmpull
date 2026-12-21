"""Writes results.json. Takes half a minute on a laptop."""

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from statistics import mean

from swarmpull import Swarm, simulate

SEEDS = 5
BASE = Swarm()
CASES = {
    "origin only": replace(BASE, p2p=False),
    "peers, in order": replace(BASE, policy="in-order"),
    "peers, random chunk": replace(BASE, policy="random"),
    "peers, rarest chunk": BASE,
    "in order, thrifty origin": replace(BASE, policy="in-order", thrifty=True),
    "random, thrifty origin": replace(BASE, policy="random", thrifty=True),
    "rarest, thrifty origin": replace(BASE, thrifty=True),
    "origin only, 1% crash": replace(BASE, p2p=False, crash=0.01),
    "rarest, 1% crash": replace(BASE, crash=0.01),
    "rarest, thrifty, 1% crash": replace(BASE, thrifty=True, crash=0.01),
    "rarest, leave when done": replace(BASE, leave=True),
    "rarest, thrifty, leave when done": replace(BASE, thrifty=True, leave=True),
}
for n in (25, 50, 100, 400):
    CASES[f"origin only, {n} machines"] = replace(BASE, p2p=False, peers=n)
    CASES[f"rarest, {n} machines"] = replace(BASE, peers=n)


def run(name):
    runs = [simulate(CASES[name], seed) for seed in range(SEEDS)]
    return name, {
        "finished": sum(r.finished for r in runs),
        "ticks": mean(r.ticks for r in runs),
        "median": mean(r.median for r in runs),
        "origin_copies": round(mean(r.origin_copies for r in runs), 2),
        "bound": round(runs[0].bound, 1),
    }


if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        results = dict(pool.map(run, CASES))
    with open("results.json", "w") as file:
        json.dump({"seeds": SEEDS, "cases": results}, file, indent=2)
    for name, row in results.items():
        print(f"{name:34}", row)
