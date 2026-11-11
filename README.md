# Physical Clock Synchronization Simulator (NTP / Cristian's Algorithm)

## 1. Overview

This project is a **simulator** of physical clock synchronization in a
distributed system. It models a small cluster of nodes, each running its own
independent physical clock, and shows how those clocks disagree, how they can
be brought back into agreement using **Cristian's Algorithm** (implemented with
an **NTP-style four-timestamp exchange**), and why they inevitably drift apart
again afterwards.

The simulator runs entirely in a single process using **virtual time**, so
several simulated hours of clock drift can be observed in a few seconds of
real time. This makes the full behaviour — drift, synchronization, residual
error, and re-drift — visible and demonstrable within a short demo.

---

## 2. Problem Being Modelled

Physical clocks in real distributed systems are not perfect. Each clock has:

- an **initial offset** — it starts at a different time from the reference;
- a **drift rate** — it runs slightly fast or slow compared to a perfect clock.

Because of this, even if two nodes are synchronized once, they will gradually
disagree again. Periodic synchronization is therefore required. This project
simulates exactly that cycle.

---

## 3. System Model

### 3.1 Reference time server
A single, perfect reference clock that represents the authoritative time
source. The server also models a small **processing delay** between receiving
a request and sending the reply (on the order of milliseconds).

### 3.2 Client nodes
Four simulated nodes, each with its own physical clock. A node's clock reading
at any true time is determined by its initial offset and its drift rate. Each
node can be asked for its current reading, and can have a correction applied
to it.

Illustrative parameters (may be tuned):

| Node | Initial offset | Drift rate |
|------|----------------|------------|
| N1   | +4.0 s         | +800 ppm   |
| N2   | −2.5 s         | −800 ppm   |
| N3   | +7.0 s         | +1200 ppm  |
| N4   | −1.0 s         | −600 ppm   |

Drift rates are chosen in the hundreds of ppm so that drift is clearly visible
within a few simulated hours.

### 3.3 Network
The link between a node and the server has a variable, simulated delay in both
directions (forward and reverse). These delays are **independent and not
necessarily equal**, which is what causes the synchronization to leave a small
residual error.

---

## 4. Synchronization Algorithm

Each synchronization is an **NTP-style four-timestamp exchange** between a
client node and the reference server:

- **T1** — client's clock reading when the request is sent
- **T2** — server's clock reading when the request is received
- **T3** — server's clock reading when the reply is sent
- **T4** — client's clock reading when the reply is received

From these, the client computes:

- **Round-trip network delay:** `delay = (T4 − T1) − (T3 − T2)`
- **Offset estimate (correction applied to the client):**
  `offset = ((T2 − T1) + (T3 − T4)) / 2`

The client then applies this offset to its clock. This is the same principle
as Cristian's Algorithm — using the round-trip time and assuming symmetric
delay — expressed in the four-timestamp form used by NTP.

![Four-timestamp exchange](diagrams/exchange.png)

*One synchronization: the client stamps T1, the server stamps T2 on arrival and
T3 on reply, and the client stamps T4 when the answer lands. Those four numbers
are everything the client gets to know.*

The client never sees `d_fwd`, `d_rev` or the server's processing time — only
the four readings. When the two directions differ, the correction leaves
`(d_fwd − d_rev) / 2` behind, and the simulator reports that residual rather
than pretending the clocks are now perfect.

---

## 5. Simulation Behaviour

The simulation advances virtual time from 0 to a configurable total duration,
synchronizing every node at a configurable interval.

During the run it must demonstrate all of the following:

1. **Initial disagreement** — before any synchronization, all four nodes
   show different clock errors against the reference.
2. **Synchronization in action** — at each sync event, the four-timestamp
   exchange is performed for each node, and the correction applied.
3. **Post-sync improvement** — immediately after a sync, all node errors drop
   to near zero.
4. **Residual error** — the small remaining error after each sync is caused
   by asymmetric network delay and is explained, not hidden.
5. **Re-drift** — between sync events, the errors grow again at each node's
   own drift rate, showing that synchronization is not a one-time fix.
6. **Multiple cycles** — at least two full sync cycles are shown so the
   drift → sync → drift pattern is unambiguous.

Configurable parameters include the total simulated duration, the interval
between synchronizations, and the simulation time step.

---

## 6. Outputs

### 6.1 Terminal output
- A header describing the scenario and the node parameters.
- A **before-sync table** at each sync event showing every node's local clock
  and its error against the reference.
- The **four timestamps** of each exchange (T1–T4), in a table separate from
  the **estimate** it produced: round-trip delay, offset applied and residual.
- An **after-sync table** showing the corrected clock readings and errors.
- A final summary of how many syncs were performed and each node's resulting
  error.

### 6.2 Drift chart
A chart of **clock error against simulated time** over the whole run with one
row per node and a shared time axis, so each node's behaviour stays readable
instead of four lines competing for one vertical scale. Each row shows:

- the node's error in seconds, starting from its initial offset;
- a light grey vertical line at every sync event, aligned across all rows;
- the visible "snap to near zero, then drift away again" pattern across
  multiple cycles, sloping at that node's own drift rate.

This chart is the primary visual proof of the system's behaviour.

### 6.3 Optional animation
An animated version of the chart may also be produced, showing the lines
drawing themselves as virtual time advances, with sync events highlighted as
they occur.

---

## 7. Scope and Assumptions

**In scope**
- Simulation of multiple nodes with independent offsets and drift.
- Cristian's Algorithm implemented via an NTP-style four-timestamp exchange.
- Simulated network delay (asymmetric) and server processing delay.
- Terminal reporting of before/after state and full transaction details.
- A chart (and optionally an animation) of drift and synchronization over time.

**Out of scope**
- Real network communication or real distributed deployment.
- Full NTP protocol (clock selection, stratum, authentication, discipline
  loops, etc.).
- Real-time operation; the system deliberately uses virtual time.

---

## 8. What the Project Demonstrates

- Why physical clocks in a distributed system cannot be assumed to agree.
- How Cristian's Algorithm / the NTP exchange estimates the correct time using
  round-trip measurements.
- Why residual error remains after synchronization (asymmetric delay).
- Why periodic re-synchronization is necessary (ongoing drift).

---

## 9. Architecture

The simulator is one Python package, `src/clock_sync/`, with no sockets and no
threads. `simulation.py` owns the virtual-time loop and advances the model
(`clock.py` for offset and drift, `network.py` for seeded per-direction delays,
`server.py` for the perfect reference clock); `ntp.py` performs a single
four-timestamp exchange and returns the estimate. `report.py` and `chart.py`
render a finished run, `config.py` holds the node fleet and run parameters, and
`cli.py` wires everything to the command line.

![Component architecture](diagrams/architecture.png)

*Three clients share one lossy network and one reference server; every
synchronization is a two-way exchange, and the resulting error is recorded
before and after the correction so the improvement is visible.*

The Mermaid sources are in `diagrams/*.mmd`, with PNG and SVG renders beside
them. To regenerate after editing a source:

```bash
npx @mermaid-js/mermaid-cli -i diagrams/architecture.mmd -o diagrams/architecture.png --size 2000 -s 2
```

---

## 10. Running the Simulator

### Dependencies

- Python 3.12 or newer (pinned in `.python-version`)
- [uv](https://docs.astral.sh/uv/) to create the environment and install the package
- Runtime: `rich` for the terminal output and `matplotlib` for the chart
- Development: `pytest` for the tests

All four are declared in `pyproject.toml` and pinned in `uv.lock`; `uv sync`
creates `.venv`, installs the package in editable mode and installs them.

### Commands

From the project root:

```bash
uv sync
uv run clock-sync
```

The default run simulates four nodes over six simulated hours, synchronizing
every thirty minutes, prints the terminal report, and writes the chart to
`chart/drift.png`.

| Flag | Default | Meaning |
|------|---------|---------|
| `--nodes` | `4` | number of client nodes |
| `--duration` | `6h` | total simulated time |
| `--sync-interval` | `30m` | time between synchronizations |
| `--step` | `1s` | sampling resolution |
| `--delay-min`, `--delay-max` | `20ms`, `120ms` | one-way delay bounds, sampled per direction |
| `--server-processing` | `2ms` | server time between `T2` and `T3` |
| `--seed` | `42` | random seed; the same seed replays a run exactly |
| `--realtime`, `--speed` | off, `60` | pace the run instead of fast-forwarding; `--speed` is simulated seconds per real second |
| `--chart`, `--no-chart` | `chart/drift.png` | where to write the chart, or skip it |

Durations accept `ms`, `s`, `m` and `h` suffixes.

```bash
# three nodes, two simulated hours, a sync every ten minutes
uv run clock-sync --nodes 3 --duration 2h --sync-interval 10m

# watch six simulated hours in roughly six real minutes
uv run clock-sync --realtime --speed 60 --no-chart

# a harsher link: up to 200 ms each way
uv run clock-sync --delay-min 5ms --delay-max 200ms

# run the tests
uv run pytest
```

What to look for in the output: the before-sync table shows each node's error
at the moment of correction, the four timestamps show why the estimate has to
be an estimate, and the after-sync table shows the error collapsing to the
residual left by asymmetric delay — before drift reopens it in the next cycle.