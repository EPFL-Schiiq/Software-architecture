"""
Author: Andrés Quesnel González
Basic example of a MaRCoS experiment, with a single qubit and a single pulse. The pulse is a pi rotation around the X axis.
"""

import numpy as np
import matplotlib.pyplot as plt

import os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(here, "..", "setup", "third_party"))
sys.path.append(os.path.join(here, "..", "setup", "third_party", "marcos_client"))

from marcos_client import experiment as ex

gamma0 = 12e6
B0 = 1
B1 = 0.1
w0 = gamma0*B0
w1 = gamma0*B1
lo_freq = w0 / (2*np.pi*1e6) # local oscillator frequency in Hz
phase = np.pi/2

T_rabi = (np.pi/w1) * 1e6  # time for a pi flip
dt = 3.125   # hardware (rx) sample period in us
t_start = 50   # padding time
t_y_pulse = abs(phase/np.pi) * T_rabi  # pulse time is simply the Rabi period if phase_xy is 0 while it is half a Rabi period if phase_xy is pi/2

print(f"Local Oscillator Frequency: {lo_freq:.3f} MHz")
print(rf"Rabi period: {T_rabi:.3} $\mu$ s")

### Build the Rx(pi) pulse as a MaRCoS event list, phase = 0 (I = 1, Q = 0) ###
# The pulse is constant for T_rabi microseconds, then turns off.
tx0_time = np.array([t_start, t_start+T_rabi])
tx0_amp = np.array([1, 0])  # Rx(pi) pulse
rx0_time = np.array([t_start+dt, t_start+dt+T_rabi])
rx0_amp = np.array([1, 0])

tx1_time = np.array([t_start/2, t_start/2+t_y_pulse])
tx1_amp = np.array([1j, 0])   # Ry(pi) pulse
rx1_time = np.array([t_start/2+dt, t_start/2+dt+t_y_pulse])
rx1_amp = np.array([1, 0])

exp = ex.Experiment(lo_freq=lo_freq, rx_t=dt)

exp.add_flodict({"tx0": (tx0_time, tx0_amp)})
exp.add_flodict({"rx0_en": (rx0_time, rx0_amp)})
exp.add_flodict({"tx1": (tx1_time, tx1_amp)})
exp.add_flodict({"rx1_en": (rx1_time, rx1_amp)})

exp.plot_sequence()
plt.suptitle(fr"Rx($\pi$) on qubit 0 | duration = {T_rabi:.2f} $\mu s$")
plt.tight_layout()
plt.show()

rxd, msgs = exp.run()
exp.close_server(only_if_sim=True)

print("Messages: ", msgs)


import pdb


st = pdb.set_trace

def my_first_experiment():
    exp = ex.Experiment(lo_freq=5, rx_t=3.125)

    event_dict = {
	  "tx0": (np.array([50, 130, 200, 360]), np.array([0.5, 0, 0.5j, 0])),
	  "tx1": (np.array([500, 700]), np.array([0.2, 0])),
	  "rx0_en": (np.array([400, 800]), np.array([1, 0])),
	  "rx1_en": (np.array([400, 800]), np.array([1, 0])),
    }
    
    exp.add_flodict(event_dict)
    exp.plot_sequence()

    rxd, msgs = exp.run()
    exp.close_server(only_if_sim=True)

    plt.figure()
    plt.plot(np.abs(rxd["rx1"]))
    plt.show()


if __name__ == "__main__":
    my_first_experiment()