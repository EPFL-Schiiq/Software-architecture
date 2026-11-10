"""
Output then read, with Red Pitaya's own API (no MaRCoS): play a sine burst on OUT1 and record
it on IN1 through a cable. Runs on the board, in its JupyterLab.

Wiring: OUT1 -> IN1 with a single SMA cable. Close the Oscilloscope web app first.
Run:    from a notebook in the same folder:  %run test_us.py

The acquisition is triggered by the generator, so the burst lands at a fixed place in the
buffer, with input recorded before and after it.

Expected:
    before and after the burst: only noise
    during the burst:           a 5 MHz sine lasting about PULSE_US
    AMP_V 0.1 -> 0.2:           the burst amplitude doubles
"""

import sys
sys.path.append("/opt/redpitaya/lib/python")   # Red Pitaya's Python API

import time
import numpy as np
import matplotlib.pyplot as plt
from rp_overlay import overlay
import rp

CH = rp.RP_CH_1
FREQ_HZ = 5e6
AMP_V = 0.1          # keep small: the input is rated for 1 Vpp at most
PULSE_US = 200.
DEC = rp.RP_DEC_8    # 122.88 MS/s / 8 = 15.36 MS/s: the 16384-sample buffer covers about 1.07 ms
FS_HZ = 122.88e6 / 8
N = 16384
TIMEOUT_S = 5.
MARGIN_US = 5.       # skip the edges of the burst when comparing the three phases

fpga = overlay()
rp.rp_Init()
rp.rp_GenReset()
rp.rp_AcqReset()

# Generation: one burst of PULSE_US at FREQ_HZ
rp.rp_GenWaveform(CH, rp.RP_WAVEFORM_SINE)
rp.rp_GenFreqDirect(CH, FREQ_HZ)
rp.rp_GenAmp(CH, AMP_V)
rp.rp_GenMode(CH, rp.RP_GEN_MODE_BURST)
rp.rp_GenBurstCount(CH, int(round(FREQ_HZ * PULSE_US * 1e-6)))
rp.rp_GenBurstRepetitions(CH, 1)
rp.rp_GenBurstPeriod(CH, int(2 * PULSE_US))   # us; only matters for repeated bursts
rp.rp_GenTriggerSource(CH, rp.RP_GEN_TRIG_SRC_INTERNAL)
rp.rp_GenOutEnableSync(True)

# Acquisition: triggered by the generator
rp.rp_AcqSetDecimation(DEC)
rp.rp_AcqSetTriggerDelay(0)
rp.rp_AcqStart()
rp.rp_AcqSetTriggerSrc(rp.RP_TRIG_SRC_AWG_PE)
time.sleep(0.5)   # let the buffer fill with samples from before the trigger
rp.rp_GenTriggerOnly(CH)


def wait_for(cond, what):
    t_end = time.time() + TIMEOUT_S
    while not cond():
        if time.time() > t_end:
            rp.rp_Release()
            raise TimeoutError(f"timed out waiting for {what}")
        time.sleep(0.01)


wait_for(lambda: rp.rp_AcqGetTriggerState()[1] == rp.RP_TRIG_STATE_TRIGGERED, "the trigger")
wait_for(lambda: rp.rp_AcqGetBufferFillState()[1], "the buffer to fill")

fbuff = rp.fBuffer(N)
rp.rp_AcqGetOldestDataV(rp.RP_CH_1, N, fbuff)
x = np.array([fbuff[i] for i in range(N)])
rp.rp_Release()

# Find the burst from its envelope (moving RMS over about 1 us)
t_us = np.arange(N) / FS_HZ * 1e6
w = 16
env = np.sqrt(np.convolve(x**2, np.ones(w) / w, mode="same"))
on = env > 0.5 * env.max()
start, end = t_us[on][0], t_us[on][-1]

before = x[t_us < start - MARGIN_US]
during = x[(t_us > start + MARGIN_US) & (t_us < end - MARGIN_US)]
after = x[t_us > end + MARGIN_US]

rms = lambda y: np.sqrt(np.mean(y**2)) if y.size else float("nan")
print(f"Burst found from {start:.1f} to {end:.1f} us: {end - start:.1f} us long (expected {PULSE_US:.0f})")
print(f"RMS before: {rms(before):.4g} V  during: {rms(during):.4g} V  after: {rms(after):.4g} V")
print(f"Peak amplitude during: {np.sqrt(2) * rms(during):.4g} V (set {AMP_V} V)")

freqs = np.fft.rfftfreq(during.size, 1 / FS_HZ)
spectrum = np.abs(np.fft.rfft(during - during.mean()))
print(f"FFT peak during the burst: {freqs[np.argmax(spectrum)]/1e6:.4f} MHz (expected {FREQ_HZ/1e6:.4f})")

fig, (ax_t, ax_f) = plt.subplots(2, 1, figsize=(8, 6))
ax_t.plot(t_us, x, lw=0.5)
ax_t.axvspan(start, end, alpha=0.15, label="burst found")
ax_t.set_xlabel("time in buffer (us)")
ax_t.set_ylabel("IN1 (V)")
ax_t.legend()
ax_f.plot(freqs / 1e6, spectrum)
ax_f.set_xlabel("frequency (MHz)")
fig.suptitle(f"OUT1 -> IN1 loopback, {FREQ_HZ/1e6:g} MHz burst at {AMP_V} V")
plt.tight_layout()
plt.savefig("test_us.png")
plt.show()
