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

The test scripts, their wiring and which ones have worked on the board are listed in
[experiments/README.md](experiments/README.md). All of them drive the board through MaRCoS.
