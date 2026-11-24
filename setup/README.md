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
└── ci-sim.yml              optional CI, not enabled: needs a runner with ≥ 4 CPUs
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

On macOS, run `colima start` first, and `colima stop` when you are done: otherwise Colima's Linux VM
keeps running in the background and holding its memory. Then:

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
second terminal. The notebook is for the simulator only: it always talks to `localhost`.
For the board, run the scripts directly, e.g. `uv run python experiments/tx_then_rx.py`.

## 4. Red Pitaya

Tested on 2026-11-17: `experiments/tx_then_rx.py` with an OUT1 → IN1 SMA cable gives the
10 kHz tone during the pulse only, and its amplitude doubles with `TX_AMP`. TX0 is OUT1, RX0
is IN1.

1. **Flash the MaRCoS SD-card image** (`sdimage-bootpart-202004030120-mmcblk0.direct`, from
   the [setup guide](https://github.com/vnegnev/marcos_extras/wiki/guide_setting_marcos_up)).
   The official Red Pitaya OS does **not** work: OS 3.00 has no `/dev/xdevcfg`, and
   `copy_bitstream.sh` then writes a plain file there and reports success while the FPGA keeps
   the stock design.

   On macOS: find the card with `diskutil list external physical`, then
   ```bash
   diskutil unmountDisk /dev/diskN
   sudo dd if=sdimage-bootpart-202004030120-mmcblk0.direct of=/dev/rdiskN bs=1m status=progress
   sync
   ```
   macOS mounts the card's `boot` partition straight after writing and adds `.fseventsd`,
   so a checksum of the whole card never matches the image. Compare the boot files and the
   checksum of the Linux partition instead.
2. **Network.** The image asks for DHCP on `eth0`. On a direct cable with no DHCP server it
   still gets an IPv6 link-local address and advertises itself as `redpitaya.local`, which is
   enough for SSH and `deploy.sh`. `marcos_server` listens on IPv4 only, so give the board a
   fixed IPv4 in the laptop's link-local range, once:
   ```bash
   ssh root@redpitaya.local 'cp -n /etc/network/interfaces /etc/network/interfaces.orig;
     grep -q 169.254.122.16 /etc/network/interfaces || sed -i "/^iface eth0 inet dhcp$/a\\	up ip addr add 169.254.122.16/16 dev eth0 || true" /etc/network/interfaces'
   ```
   It applies from the next boot (now: `ssh root@redpitaya.local 'ip addr add 169.254.122.16/16 dev eth0'`).
   The `up` line runs after the DHCP client has cleared `eth0`, so the address stays.

   **macOS:** if the laptop is also on Wi-Fi, macOS may send `169.254.x.x` traffic out over
   Wi-Fi and the board does not answer. Turn Wi-Fi off, or run
   `ping -c 1 -b <interface> 169.254.122.16` once (find the USB adapter's name, e.g. `en8`,
   with `networksetup -listallhardwareports`). Internet Sharing, which would give the board a
   DHCP address, is refused when the Wi-Fi uses 802.1X (as eduroam/EPFL does).

   **WSL2:** if the ping fails, add `networkingMode=mirrored` under `[wsl2]` in
   `%UserProfile%\.wslconfig`, then run `wsl --shutdown`.
3. **SSH.** The MaRCoS image lets `root` in without a password. On other images run
   `ssh-copy-id root@<ip>` once.
4. **Deploy and start the server:**
   ```bash
   ./deploy.sh redpitaya.local
   ssh root@redpitaya.local './marcos_server'
   ```
   `deploy.sh` loads the bitstream and compiles the server on the board (1–2 min); the
   second command runs the server (leave it running, Ctrl-C stops it). Keep the quotes: in
   zsh an unquoted `~/marcos_server` becomes the *laptop's* home folder.

   After every board reboot, reload the bitstream and start the server again:
   ```bash
   cd third_party/marcos_extras && ./copy_bitstream.sh redpitaya.local rp-122
   ssh root@redpitaya.local './marcos_server'
   ```
5. Set `ip_address = "169.254.122.16"` in `third_party/marcos_client/local_config.py`
   (`"localhost"` for the simulator). Then run the experiment scripts as for the simulator.
   `gpa-fhdo gradient error` in the messages is expected when no gradient board is attached.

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
