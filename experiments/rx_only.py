"""
Input only: record a sine from the oscilloscope's generator on RX0.

Wiring: scope generator -> RX0 (the board's IN1).
Signal: 5.010 MHz sine, 200 mVpp or less. Check the amplitude on the scope before connecting it.

SAFETY: the RF input is rated for 1 Vpp at most, and exceeding that can permanently damage the
board. Do NOT use the scope's probe-compensation output (a few volts at about 1 kHz).

Expected:
    samples:    about 1024
    FFT peak:   about 10 kHz (SIGNAL_MHZ - LO_MHZ)
    5.020 MHz:  peak moves to about 20 kHz
    generator off: the peak disappears
"""

import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(here, "..", "setup", "third_party"))   # marcos_client
sys.path.append(os.path.join(here, "..", "setup", "third_party", "marcos_client"))   # local_config

import numpy as np
import matplotlib.pyplot as plt
from marcos_client import experiment as ex

LO_MHZ = 5.0
RX_T_US = 3.125   # 320 kHz sample rate, so we can see offsets up to about +-160 kHz

exp = ex.Experiment(lo_freq=LO_MHZ, rx_t=RX_T_US)
exp.add_flodict({
    "rx0_en": (np.array([100., 3300.]), np.array([1, 0])),
})

rxd, msgs = exp.run()
exp.close_server(only_if_sim=True)
print("Messages:", msgs)

rx = rxd["rx0"]
dt_s = exp.get_rx_ts()[0] * 1e-6
freqs = np.fft.fftshift(np.fft.fftfreq(rx.size, dt_s))
spectrum = np.abs(np.fft.fftshift(np.fft.fft(rx - rx.mean())))
peak_hz = freqs[np.argmax(spectrum)]

print(f"Samples: {rx.size}")
print(f"FFT peak: {peak_hz/1e3:.2f} kHz (bin size {1e-3/(rx.size*dt_s):.3f} kHz)")
print(f"Peak / median of the spectrum: {spectrum.max()/max(np.median(spectrum), 1e-30):.1f}")

t_us = np.arange(rx.size) * dt_s * 1e6
fig, (ax_t, ax_f) = plt.subplots(2, 1)
ax_t.plot(t_us, rx.real, label="I")
ax_t.plot(t_us, rx.imag, label="Q")
ax_t.set_xlabel("time in RX window (us)")
ax_t.legend()
ax_f.plot(freqs/1e3, spectrum)
ax_f.set_xlabel("offset from LO (kHz)")
fig.suptitle("rx0: scope generator")
plt.tight_layout()
plt.show()
