# compiler

Turns a QASM circuit into a pulse sequence for the FPGA.

```
QASM circuit → gates → calibrated pulses → MaRCoS sequence
```

The pulses come from `calibration`. No new bitstream is needed: the MaRCoS bitstream stays the
same, and each circuit only changes the sequence sent to it.
