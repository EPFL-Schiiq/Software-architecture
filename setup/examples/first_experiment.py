"""One RF pulse on TX0, then an RX window. Runs against the simulator or the board,
whichever ip_address in third_party/marcos_client/local_config.py points to.

    uv run python examples/first_experiment.py   (from inside setup/)
"""
import matplotlib.pyplot as plt
import numpy as np

import external  # noqa: F401  (adds marcos_client to the path)
import experiment as ex

lo_freq = 2.0   # MHz
rx_period = 3.125  # µs per RX sample (an exact multiple of the 122.88 MHz clock)

seq = {
    "tx0":     (np.array([50, 70]),   np.array([0.5, 0])),   # 20 µs pulse, half amplitude
    "tx_gate": (np.array([48, 71]),   np.array([1, 0])),     # RF amplifier gate
    "rx0_en":  (np.array([100, 600]), np.array([1, 0])),     # 500 µs acquisition
}

expt = ex.Experiment(lo_freq=lo_freq, rx_t=rx_period)
expt.add_flodict(seq)
expt.plot_sequence()

rxd, msgs = expt.run()
print(f"received {rxd['rx0'].size} RX samples")
expt.close_server(only_if_sim=True)

plt.figure()
plt.plot(rxd["rx0"].real, label="I")
plt.plot(rxd["rx0"].imag, label="Q")
plt.xlabel("sample"); plt.legend(); plt.title(f"rx0: {rxd['rx0'].size} samples")
plt.show()
