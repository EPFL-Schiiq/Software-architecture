# Schiiq software architecture

NMR qubit control software for the EPFL Schiiq project. It drives a Red Pitaya
**SDRLab 122-16** through [MaRCoS](https://github.com/vnegnev/marcos_extras/wiki), on the real
board or on the MaRCoS simulator in Docker.

Status: MaRCoS runs on the board and a TX → RX loopback through a cable works. There are no
spin experiments yet.

## Layout

```
setup/          MaRCoS environment: pinned MaRCoS code, simulator (Docker), board deploy script
experiments/    test scripts, run against the simulator or the board
  lib/          helpers used by the scripts (not runnable on their own)
tutorials/      notebook that starts the simulator and runs a script from experiments/
schiiq/         the future package (compiler, calibration, hardware); a skeleton for now
```

The Python environment (`pyproject.toml`, `uv.lock`) is at the repository root and shared by
the whole repo.

## Getting started

Follow [setup/README.md](setup/README.md): install, configure, run the simulator, then deploy to
the Red Pitaya.

## Experiments

| Script | Runs on | Verified on the board |
|---|---|---|
| `experiments/tx_then_rx.py` | MaRCoS, TX0 → RX0 cable | 2026-11-17 |
| `experiments/tx_only.py` | MaRCoS, TX0 → oscilloscope | |
| `experiments/rx_only.py` | MaRCoS, signal generator → RX0 | |
| `experiments/first_marcos_pulse.py` | MaRCoS | |
| `experiments/test_bridge.py` | MaRCoS; gate tuples → pulses via `lib/nmr_to_marcos.py` | |

Each script's docstring gives its wiring and the expected result. All scripts drive the board
through MaRCoS; don't use Red Pitaya's own Python API.
