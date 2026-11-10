"""
Output only: play two RF pulses on TX0 and look at them on the oscilloscope.

Wiring: TX0 -> scope, with the scope input at 50 ohm or through a 50 ohm terminator.
Scope:  trigger on the rising edge, about 50 mV, timebase about 100 us/div.

Expected on the scope:
    frequency:  5 MHz
    pulses:     two pulses of 100 us each, starting 200 us apart
    amplitude:  second pulse is half the first, roughly 0.25 and 0.125 Vpp
                (about double without 50 ohm)
"""

import os
import sys
import time

here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(here, "..", "setup", "third_party"))   # marcos_client
sys.path.append(os.path.join(here, "..", "setup", "third_party", "marcos_client"))   # local_config

import numpy as np
from marcos_client import experiment as ex

LO_MHZ = 5.0
REPEATS = 50   # keep the pulses repeating so they are easy to catch on the scope
PAUSE_S = 0.2

exp = ex.Experiment(lo_freq=LO_MHZ)
exp.add_flodict({
    "tx0": (np.array([100., 200., 300., 400.]), np.array([0.5, 0, 0.25, 0])),
})

print(f"Playing the pulses {REPEATS} times at {LO_MHZ} MHz; watch the scope.")
for i in range(REPEATS):
    rxd, msgs = exp.run()   # a "no RX data received" warning is expected: there is no RX here
    time.sleep(PAUSE_S)

exp.close_server(only_if_sim=True)
print("Done.")
