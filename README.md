# swarmpull

[![tests](https://github.com/solomonriaz/swarmpull/actions/workflows/tests.yml/badge.svg)](https://github.com/solomonriaz/swarmpull/actions/workflows/tests.yml)

Simulates 200 machines downloading the same file at the same moment, from one
server and from each other. When the machines share what they already have,
the last one finishes in 63 ticks instead of 1,280. No schedule could do it in
fewer than 61.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/results-dark.svg">
  <img src="assets/results-light.svg" alt="Sharing chunks gets close to the fastest time possible. server only 1,280; sharing, chunks in order 257; sharing, rarest chunk first 63; lower bound 61">
</picture>

## Inspired by Alibaba Cloud

Alibaba Cloud created [Dragonfly](https://d7y.io/) in 2015 and
[open-sourced it in 2017](https://www.cncf.io/announcements/2026/01/14/cloud-native-computing-foundation-announces-dragonflys-graduation/).
It spreads container images and AI models between the machines that need them,
so the registry does not have to send every copy itself. I wanted to
see where the speed comes from, and which details matter.

This is an independent project with its own code. It is not affiliated with
Alibaba Cloud and it does not measure Dragonfly.

## How it works

The file is cut into 256 chunks. In one tick a machine can receive 16 chunks
and send 4, and the server can send 40. A chunk that arrives in one tick can
be passed on from the next. Each machine picks a missing chunk that another
machine can send, and asks the server only when there is none.

The time is compared with a lower bound that holds for any schedule: the
server has to send every chunk once, every machine has to receive the whole
file, and all uploads together have to carry every copy.

## Results

From `results.json`, written by `python benchmark.py`. Averages of 5 runs.

| 200 machines | Ticks until the last is done | Copies sent by the server |
|---|---:|---:|
| server only | 1,280 | 200 |
| sharing, chunks in order | 257 | 40 |
| sharing, random chunk | **63** | 9.7 |
| sharing, rarest chunk | **63** | 9.7 |
| sharing, rarest chunk, server sends only chunks nobody has | 66 | **1** |
| lower bound | 61 | 1 |

More machines barely slow it down, because each one also brings upload speed:

| Machines | Server only | Sharing | Lower bound with sharing |
|---:|---:|---:|---:|
| 25 | 160 | 47 | 45.7 |
| 50 | 320 | 55 | 53.3 |
| 100 | 640 | 60 | 58.2 |
| 200 | 1,280 | 63 | 61.0 |
| 400 | 2,560 | 65 | 62.4 |

## What decides the speed

**The order of the chunks.** Going through the file in order is four times
slower. Every machine then wants the same chunk at the same time, so the
server sends one chunk 40 times per tick and nobody has anything to trade.
Making the server send only chunks nobody has fixes this too: 69 ticks, even
in order.

**Rarest first did not help here.** It finished at the same tick as picking at
random. Everyone starts together in this simulation, so chunks spread evenly
on their own.

**Restarts.** Give every machine a 1% chance per tick of restarting with an
empty disk. With sharing, everyone still finishes, after 96 ticks. With the
server alone, no run had finished after 5,000 ticks, because a download takes
so long that most machines restart before the end.

## Run it

```bash
pip install -e ".[dev]"
python benchmark.py   # half a minute
pytest -q
```

```python
from swarmpull import Swarm, simulate

simulate(Swarm(peers=500, up=2, policy="random"))
```

## Limitations

- It is a simulation. Every machine knows at once who has which chunk, and
  asking costs nothing. A real system needs a scheduler or gossip for that.
- All machines have the same speed, and the network between them is never the
  bottleneck.
- Chunks are not checked for corruption or bad peers.

## License

MIT, for the code in this repository.
