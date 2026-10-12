# setup: MaRCoS environment

A self-contained folder for driving the Red Pitaya **SDRLab 122-16** with
[MaRCoS](https://github.com/vnegnev/marcos_extras/wiki). It works the same on macOS, Linux and
Windows (WSL2). Run the commands below from **inside `setup/`**. The Python environment
(`pyproject.toml`, `uv.lock`) lives at the **repository root** and is shared by the whole repo.

```
setup/
├── third_party/            pinned MaRCoS: marcos_client, marcos_server, marcos_extras, marga
├── Dockerfile              simulator (Linux container): FPGA model + server
├── deploy.sh               loads the bitstream and builds the server on the board
├── local_config.example.py template for marcos_client's per-machine config
├── examples/               first_experiment.py, plus external.py (path helper)
└── ci-sim.yml              optional CI; copy to <repo>/.github/workflows/sim.yml
```

## 1. Install (once per machine)

| OS | Install |
|---|---|
| **macOS** | `brew install uv colima docker`, then `colima start --cpu 4 --memory 4` |
| **Linux** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` and `sudo apt install docker.io`, then `sudo usermod -aG docker $USER` and log in again |
| **Windows** | Work **inside WSL2 Ubuntu** (not PowerShell) and follow the Linux row. Keep the repo in the WSL home (`~/…`), not under `/mnt/c/…` |

## 2. Configure

```bash
cd setup
uv sync
cp local_config.example.py third_party/marcos_client/local_config.py
uv run nbstripout --install
```

`uv sync` creates `.venv/` at the repo root. `nbstripout --install` makes git strip notebook
outputs on commit; it is needed once per clone.

`local_config.py` is per machine and gitignored. It holds the server address: `"localhost"`
for the simulator, or the board's IP.

## 3. Simulator

On macOS, run `colima start` first. [DON'T forget to do `colima stop` when you are done, otherwise your terminal will stay in linux] Then:

```bash
docker build -t marga-sim .
docker run --rm marga-sim test
```

The build takes about 2 min and only runs once. The test is the MaRCoS self-test (wiki
tutorial 1) and should report `Ran 49 tests … OK`.

To use the simulator as a server, start it in terminal 1 (Ctrl-C stops it):

```bash
docker run --rm -it -p 11111:11111 marga-sim
```

Then, from `setup/` in terminal 2:

```bash
uv run python examples/first_experiment.py
cd third_party/marcos_client && uv run python test_server.py
```

`first_experiment.py` should print `received 160 RX samples` and show two plots;
`test_server.py` should report `Ran 15 tests … OK (skipped=6)`.

Expected messages in the simulator log:
- a `Usage: … DUMPTYPE` banner on every start;
- a restart after each experiment;
- `Parsing the MPack tree failed` during `test_server`, which deliberately sends a malformed
  packet.

**Notebook:** `uv run jupyter lab`, then open `tutorials/run_experiment.ipynb`. It starts the
simulator, runs a script from `experiments/` of your choice and shows the results, with no
second terminal.

## 4. Red Pitaya

1. Flash the MaRCoS SD-card image and connect the board by Ethernet. See the
   [setup guide](https://github.com/vnegnev/marcos_extras/wiki/guide_setting_marcos_up).
2. Give the laptop a static IP on the board's subnet and check with `ping <ip>`.
   **WSL2:** if the ping fails, add `networkingMode=mirrored` under `[wsl2]` in
   `%UserProfile%\.wslconfig`, then run `wsl --shutdown`.
3. Run `ssh-copy-id root@<ip>` once (the default password is `root`).
4. Deploy and start the server:
   ```bash
   ./deploy.sh <ip>
   ssh root@<ip> ~/marcos_server
   ```
   `deploy.sh` loads the bitstream and compiles the server on the board (1–2 min); the
   second command runs the server (leave it running).

   After every board reboot, reload the bitstream:
   `cd third_party/marcos_extras && ./copy_bitstream.sh <ip> rp-122`.
5. Set `ip_address = "<ip>"` in `third_party/marcos_client/local_config.py`. Then run the
   same commands as for the simulator.

## Pinned versions

| Repo | Commit |
|---|---|
| [marcos_client](https://github.com/vnegnev/marcos_client) | `35b90668cbd6` |
| [marcos_server](https://github.com/vnegnev/marcos_server) | `f484ef959aa6` |
| [marcos_extras](https://github.com/vnegnev/marcos_extras) | `57e02138df4f` (incl. the rp-122 bitstream) |
| [marga](https://github.com/vnegnev/marga) | `5bddc130a2db` |

All four are MIT-licensed; keep their `LICENSE` files.

Local patches, all in `marcos_client`:

| File | Change | Why |
|---|---|---|
| `experiment.py`, `grad_board.py` | float → `int64` → `uint16`/`uint32`, instead of float → unsigned directly | A negative float cast to an unsigned integer wraps on x86 but becomes **0 on ARM** (Apple Silicon, arm64 Linux). Negative I/Q TX amplitudes and OCRA1 gradient values were zeroed |
| `test_base.py` | simulator shut-down wait 1 s → 10 s | Test-only; 1 s is too short in a VM |

To update a component, download that repo at the new commit, replace its folder in
`third_party/`, re-apply the patches above and re-run the self-test.

## Notes

- The simulator needs ≥ 4 CPUs available to Docker. That is the default on Linux and WSL2; on
  macOS it is Colima's `--cpu 4`.
- Don't build the simulator natively on macOS: upstream assumes Linux (page size, socket
  options). Docker avoids this.
