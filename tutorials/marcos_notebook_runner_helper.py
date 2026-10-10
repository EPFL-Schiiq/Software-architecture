"""Helper for tutorials/run_experiment.ipynb: start the MaRCoS simulator, run an
experiment script from experiments/ unchanged, inspect it, stop the simulator.

Only uses `docker` and the Python standard library, so it behaves the same on macOS
(Colima), Linux and Windows (WSL2).
"""

from __future__ import annotations

import platform
import shutil
import socket
import subprocess
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
SETUP = REPO / "setup"
EXPERIMENTS = REPO / "experiments"
LOCAL_CONFIG = SETUP / "third_party" / "marcos_client" / "local_config.py"
LOCAL_CONFIG_EXAMPLE = SETUP / "local_config.example.py"

IMAGE = "marga-sim"
CONTAINER = "marga-sim-notebook"
HOST, PORT = "localhost", 11111


# ---------------------------------------------------------------- helpers
def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _ok(label: str, good: bool, hint: str = "") -> bool:
    print(f"  {'✓' if good else '✗'} {label}" + ("" if good or not hint else f"   → {hint}"))
    return good


def server_up(host: str = HOST, port: int = PORT, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_server(timeout: float = 30.0, host: str = HOST, port: int = PORT) -> bool:
    """Wait until something accepts connections on host:port (e.g. after the
    simulator restarts following close_server)."""
    t_end = time.time() + timeout
    while time.time() < t_end:
        if server_up(host, port):
            return True
        time.sleep(0.2)
    return False


def _docker_ok() -> bool:
    return shutil.which("docker") is not None and _run(["docker", "info"]).returncode == 0


def _image_ok() -> bool:
    return _run(["docker", "image", "inspect", IMAGE]).returncode == 0


def _our_container_running() -> bool:
    r = _run(["docker", "ps", "-q", "--filter", f"name=^{CONTAINER}$"])
    return r.returncode == 0 and r.stdout.strip() != ""


def _configured_ip() -> str | None:
    if not LOCAL_CONFIG.exists():
        return None
    ns: dict = {}
    exec(LOCAL_CONFIG.read_text(), ns)
    return ns.get("ip_address")


# ---------------------------------------------------------------- 1. checks
def check_setup() -> bool:
    """Print a ✓/✗ list of everything the notebook needs. Creates local_config.py
    from the template if it is missing."""
    print("Setup:")
    if not LOCAL_CONFIG.exists():
        LOCAL_CONFIG.write_text(LOCAL_CONFIG_EXAMPLE.read_text())
        print(f"  · created {LOCAL_CONFIG.relative_to(REPO)} from the template")
    ip = _configured_ip()
    good = _ok(f"local_config.py: ip_address = {ip!r}", ip == "localhost",
               "set ip_address = \"localhost\" to use the simulator")
    good &= _ok("docker installed", shutil.which("docker") is not None,
                "see setup/README.md, section 1")
    docker = _docker_ok()
    hint = ("run `colima start` in a terminal" if platform.system() == "Darwin"
            else "start Docker (Docker Desktop, or `sudo service docker start`)")
    good &= _ok("docker running", docker, hint)
    if docker:
        good &= _ok(f"image '{IMAGE}' built", _image_ok(),
                    "run `docker build -t marga-sim setup` from the repo root (~2 min, once)")
    names = sorted(p.name for p in EXPERIMENTS.glob("*.py"))
    good &= _ok(f"experiments found: {names}", bool(names))
    return good


# ---------------------------------------------------------------- 2. simulator
def start_sim(timeout: float = 30.0) -> None:
    """Start the simulator in the background, or reuse one that is already running
    (e.g. one you started in a terminal)."""
    if server_up():
        print(f"A MaRCoS server is already listening on {HOST}:{PORT}; reusing it.")
        return
    if not _docker_ok():
        raise RuntimeError("Docker is not running (macOS: `colima start`). See check_setup().")
    if not _image_ok():
        raise RuntimeError("Image 'marga-sim' missing: `docker build -t marga-sim setup`.")
    if _our_container_running():  # running but not yet listening
        print("Simulator container already running; waiting for it...")
    else:
        r = _run(["docker", "run", "-d", "--rm", "--name", CONTAINER,
                  "-p", f"{PORT}:{PORT}", IMAGE])
        if r.returncode != 0:
            raise RuntimeError(f"docker run failed:\n{r.stderr}")
    if not wait_for_server(timeout):
        raise RuntimeError(f"Simulator did not come up within {timeout:.0f} s.\n" + server_log())
    print(f"Simulator running on {HOST}:{PORT} (container '{CONTAINER}').")


def server_log(lines: int = 20) -> str:
    """Last lines of the simulator's output (only for the container started here)."""
    if not _our_container_running():
        return "(no simulator container started by this notebook)"
    r = _run(["docker", "logs", "--tail", str(lines), CONTAINER])
    return (r.stdout + r.stderr).strip()


def stop_sim() -> None:
    """Stop the simulator container started by start_sim(). Leaves alone a
    server you started yourself in a terminal."""
    if _our_container_running():
        _run(["docker", "stop", CONTAINER])
        print("Simulator stopped.")
    elif server_up():
        print(f"The server on {HOST}:{PORT} was not started by this notebook; "
              "stop it where you started it (Ctrl-C, or `docker ps` + `docker stop`).")
    else:
        print("No simulator running.")


# ---------------------------------------------------------------- 3. experiments
# Why the two functions below exist: the simulator only exits (and the Docker loop only
# restarts it) once the client *closes* its socket. marcos_client's close_server() sends
# the stop request but keeps the socket open, and %run keeps the script's `exp` object
# alive in the notebook, so without this the next experiment would hang forever.
_patched = False


def _patch_marcos_client() -> None:
    """In this notebook only: after close_server(), close the socket and wait for the
    restarted simulator. No file is changed."""
    global _patched
    if _patched:
        return
    import sys

    for p in (SETUP / "third_party", SETUP / "third_party" / "marcos_client"):
        if str(p) not in sys.path:
            sys.path.append(str(p))
    import importlib

    for modname in ("marcos_client.experiment", "experiment"):
        cls = importlib.import_module(modname).Experiment
        orig = cls.close_server

        def close_server(self, only_if_sim=False, _orig=orig):
            _orig(self, only_if_sim)
            if _configured_ip() == "localhost":
                self._s.close()
                t_end = time.time() + 3  # let the old simulator exit...
                while server_up(timeout=0.2) and time.time() < t_end:
                    time.sleep(0.05)
                wait_for_server(timeout=15)  # ...and the restarted one come up

        cls.close_server = close_server
    _patched = True


def _close_leftover_connections(ns: dict) -> None:
    """Close sockets of Experiment objects left in the notebook by a previous run."""
    for obj in list(ns.values()):
        s = getattr(obj, "_s", None)
        if isinstance(s, socket.socket) and s.fileno() != -1 and hasattr(obj, "run"):
            s.close()


def list_experiments() -> list[str]:
    names = sorted(p.name for p in EXPERIMENTS.glob("*.py"))
    for i, n in enumerate(names):
        print(f"  [{i}] {n}")
    return names


def run_experiment(name: str) -> None:
    """Run experiments/<name> unchanged, inside the notebook (its plots appear
    inline and its variables, e.g. `flodict`, become available in the notebook)."""
    path = EXPERIMENTS / name
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; choose one of {list_experiments()}")
    from IPython import get_ipython

    ip = get_ipython()
    if ip is None:
        raise RuntimeError("run_experiment() must be called from a notebook / IPython.")
    _patch_marcos_client()
    _close_leftover_connections(ip.user_ns)
    if not wait_for_server(timeout=15):
        raise RuntimeError("No MaRCoS server reachable; run start_sim() first.")
    print(f"Running experiments/{name}\n" + "-" * 60)
    ip.run_line_magic("run", f'"{path}"')
    _close_leftover_connections(ip.user_ns)


# ---------------------------------------------------------------- 4. diagnostics
def check_flodict(flodict: dict | None) -> None:
    """Read-only sanity check of a flodict: per channel, times must be > 0 and
    strictly increasing, TX amplitudes within the unit square."""
    if not flodict:
        print("No `flodict` variable found (this experiment adds events directly).")
        return
    print("flodict check:")
    for key, (t, v) in flodict.items():
        t = np.asarray(t, dtype=float)
        v = np.asarray(v)
        issues = []
        if np.any(t <= 0):
            issues.append(f"{np.sum(t <= 0)} time(s) ≤ 0")
        dup = np.unique(t[np.isclose(np.diff(t, prepend=np.nan), 0)])
        if dup.size:
            issues.append(f"repeated time(s) {np.round(dup, 3).tolist()} µs "
                          "(MaRCoS needs strictly increasing times; one event will be lost)")
        if np.any(np.diff(t) < 0):
            issues.append("times not sorted")
        if key.startswith("tx") and (np.any(np.abs(v.real) > 1) or np.any(np.abs(v.imag) > 1)):
            issues.append("|I| or |Q| > 1")
        print(f"  {'✓' if not issues else '✗'} {key}: {len(t)} events, "
              f"{t.min():.3f}–{t.max():.3f} µs" + ("" if not issues else "  ← " + "; ".join(issues)))
