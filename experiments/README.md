# experiments

Test scripts that drive the Red Pitaya through MaRCoS. Each one runs against the simulator or
the board, whichever `ip_address` in `setup/third_party/marcos_client/local_config.py` points
to (`"localhost"` for the simulator). Don't use Red Pitaya's own Python API here.

Run a script from the repository root, e.g. `uv run python experiments/tx_then_rx.py`, or from
`tutorials/run_experiment.ipynb` (simulator only). Each script's docstring gives the wiring and
the expected result in more detail.

| Script | What it does | Wiring on the board | Verified on the board |
|---|---|---|---|
| `tx_then_rx.py` | Pulse on TX0, recorded on RX0 | TX0 → RX0 SMA cable | 2026-11-17 |
| `tx_only.py` | Two RF pulses on TX0 | TX0 → oscilloscope, 50 Ω | |
| `rx_only.py` | Records a sine from a signal generator on RX0 | generator → RX0, ≤ 200 mVpp | |
| `first_marcos_pulse.py` | Rx(π) and Ry(π) pulses on TX0/TX1 | | |
| `gate_bridge.py` | Gate tuples → pulse sequence via `lib/nmr_to_marcos.py` | | |

`lib/` holds helpers that the scripts import; they are not experiments, and the notebook does
not list them.

When a script works on the board, put the date in the last column.
