"""
Output then read: play a pulse on TX0 and record it on RX0 through a cable.

Wiring: TX0 -> RX0 with a single SMA cable.

RX starts before the pulse and stops after it, so we read something in all three phases. TX and
RX use different LOs on purpose: with a shared LO the tone would sit at DC.

Expected:
    before and after the pulse: only noise
    during the pulse:           a 10 kHz tone for about 320 of the 640 samples
    TX_AMP 0.1 -> 0.2:          the tone amplitude doubles
"""

import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(here, "..", "setup", "third_party"))   # marcos_client
sys.path.append(os.path.join(here, "..", "setup", "third_party", "marcos_client"))   # local_config

import numpy as np
import matplotlib.pyplot as plt
from marcos_client import experiment as ex

TX_MHZ = 5.01
RX_MHZ = 5.0
TX_AMP = 0.1
RX_T_US = 3.125

TX_START, TX_END = 500., 1500.   # us
RX_START, RX_END = 100., 2100.   # us
MARGIN_US = 30.   # skip the edges of the pulse when comparing the three phases

exp = ex.Experiment(lo_freq=(TX_MHZ, TX_MHZ, RX_MHZ), rx_lo=2, rx_t=RX_T_US)   # RX uses NCO 2
exp.add_flodict({
    "tx0": (np.array([TX_START, TX_END]), np.array([TX_AMP, 0])),
    "rx0_en": (np.array([RX_START, RX_END]), np.array([1, 0])),
})

rxd, msgs = exp.run()
exp.close_server(only_if_sim=True)
print("Messages:", msgs)

rx = rxd["rx0"]
dt_us = exp.get_rx_ts()[0]
t_us = RX_START + np.arange(rx.size) * dt_us

before = rx[t_us < TX_START - MARGIN_US]
during = rx[(t_us > TX_START + MARGIN_US) & (t_us < TX_END - MARGIN_US)]
after = rx[t_us > TX_END + MARGIN_US]

rms = lambda y: np.sqrt(np.mean(np.abs(y)**2))
print(f"Samples: {rx.size}")
print(f"RMS before: {rms(before):.4g}  during: {rms(during):.4g}  after: {rms(after):.4g}")

freqs = np.fft.fftshift(np.fft.fftfreq(during.size, dt_us * 1e-6))
spectrum = np.abs(np.fft.fftshift(np.fft.fft(during - during.mean())))
print(f"FFT peak during the pulse: {freqs[np.argmax(spectrum)]/1e3:.2f} kHz "
      f"(expected magnitude {abs(TX_MHZ - RX_MHZ)*1e3:.2f} kHz)")

fig, (ax_t, ax_f) = plt.subplots(2, 1)
ax_t.plot(t_us, rx.real, label="I")
ax_t.plot(t_us, rx.imag, label="Q")
ax_t.axvspan(TX_START, TX_END, alpha=0.15, label="TX on")
ax_t.set_xlabel("sequence time (us)")
ax_t.legend()
ax_f.plot(freqs/1e3, spectrum)
ax_f.set_xlabel("offset from RX LO (kHz)")
fig.suptitle(f"TX0 -> RX0 loopback, TX amplitude {TX_AMP}")
plt.tight_layout()
plt.show()
