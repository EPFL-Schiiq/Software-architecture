"""
Author: Andrés Quesnel González
Take gate tuples in the simulator's format, convert them with lib/nmr_to_marcos.py, and drive MaRCoS.
"""

import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(here, "lib"))   # nmr_to_marcos
sys.path.append(os.path.join(here, "..", "setup", "third_party"))   # marcos_client
sys.path.append(os.path.join(here, "..", "setup", "third_party", "marcos_client"))   # local_config

import numpy as np
import matplotlib.pyplot as plt
from marcos_client import experiment as ex
from nmr_to_marcos import schedule_gates

gamma = [12e6]   # one qubit
B0 = 1.0
B1 = 0.1

lo_freq = (gamma[0] * B0) / (2*np.pi * 1e6)   # in MHz

random_sequence = [   # Test that the phases and the virtual z gates are correctly implemented, as well as having the correct delays between pulses
    ('rx', [0], [np.pi]),   # Rabi flip
    ('wait', [0], [25]),
    ('ry', [0], [np.pi/2]),   # 90 deg flip around Y
    ('rz', [0], [np.pi/4]),   # phase offset around Z
    ('wait', [0], [50]),
    ('rx', [0], [np.pi/2])   # 90 deg flip around X
]

flodict, t_end = schedule_gates(random_sequence, gamma, B1, t_start=25)

rx_start = t_end + 5.0
rx_end = rx_start + 200
flodict["rx0_en"] = (np.array([rx_start, rx_end]), np.array([1 ,0]))

print("Gate sequence:")
for g in random_sequence:
    print(rf"{g[0]}: qubit={g[1][0]}, angle={g[2][0]/np.pi:.2f}π")

print(f"Flodcit keys: {list(flodict.keys())}")

exp = ex.Experiment(lo_freq=lo_freq, rx_t=3.125)
exp.add_flodict(flodict)

exp.plot_sequence()
plt.tight_layout()
plt.show()

rxd, msgs = exp.run()
exp.close_server(only_if_sim=True)
print("Messages:", msgs)