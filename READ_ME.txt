 
Milestone 1 — NMR-to-MaRCoS pulse bridge

Implemented a first interface between the pulse-level NMR simulator and MaRCoS.

The NMR simulator represents physical single-qubit operations as tuples:

('gate', [qubit], [angle])

The bridge converts these operations into MaRCoS floating-point dictionaries (flodict), including:

RX pulses
RY pulses
virtual RZ rotations
wait/delay operations
accumulated virtual-Z phase
pulse timing/scheduling

The resulting sequence can be executed using the MaRCoS/MARGA simulator without physical Red Pitaya hardware.



ASSUMPTIONS / CURRENT LIMITATIONS

- Only single-qubit gates are currently supported.
- Qubit index currently maps directly to tx channel:
      qubit 0 -> tx0
      qubit 1 -> tx1
      ...
- RX and RY are implemented as constant-amplitude RF pulses.
- RZ is implemented virtually by accumulating a phase offset.
- Pulse duration is calculated from gamma and B1.
- No frequency/channel selection beyond the current MaRCoS Experiment setup.
- No two-qubit gates.
- No physical hardware has been tested yet.
- B1/gamma values in the current test are demonstration values.


But B0 isn't actually passed into gate_to_marcos().

That's okay for your current simplified experiment, because you're not yet doing frequency-dependent pulse generation.

B0
 ↓
Larmor frequency
 ↓
which qubit are we addressing?
 ↓
RF carrier / LO

B1
 ↓
Rabi frequency
 ↓
pulse duration / rotation angle

These are two different physical roles.

So I'd leave your current implementation alone for now, but document that frequency handling is still simplified.

1
	​

=0.1T

is enormous as an RF field for ordinary NMR hardware.

Toy value for simulation/testing only. Replace with experimentally calibrated B1 before hardware operation. B1 = 0.1

"We already have an NMR simulator. It produces tuples representing physical operations. I built the first bridge that converts those tuples into MaRCoS waveforms, 
and we can currently test it with MARGA without hardware. Your job is to continue validating and extending that bridge."


                    CURRENT
                       │
                       ▼
             ┌─────────────────┐
             │ Gate → MaRCoS   │
             │ bridge          │
             └────────┬────────┘
                      │
             ┌────────▼────────┐
             │ Test RX / RY /  │
             │ virtual RZ      │
             └────────┬────────┘
                      │
                      ▼
             Complete pulse
                schedule
                      │
                      ▼
             MARGA simulation
                      │
              ────────┼────────
                      │
             Hardware arrives
                      │
                      ▼
                Red Pitaya
                      │
                      ▼
              Real RF output
                      │
                      ▼
                    Probe
                      │
                      ▼
              Actual NMR signal
                      │
                      ▼
            Compare to simulator


2 qubits
   ↓
frequency selectivity
   ↓
simultaneous control
   ↓
CNOT / refocusing
   ↓
multiple qubits


NMR Control Software Lead

or, if you want it to sound less senior because this is a student association:

NMR Control Software Developer

I actually prefer NMR Control Software over MaRCoS in the title. MaRCoS is the current technology you're using, 
but the actual responsibility is broader: translating quantum/NMR operations into hardware control.

NMR simulator
     ↓
gate tuples
     ↓
nmr_to_marcos.py
     ↓
MaRCoS
     ↓
MARGA simulation


NMR simulator
     ↓
gate tuples
     ↓
NMR → MaRCoS backend
     ↓
MaRCoS
     ↓
Red Pitaya
     ↓
RF electronics
     ↓
probe

SCHIIQ
│
├── Probe / RF Hardware
│
└── NMR Control Software
       │
       ├── NMR simulator
       ├── pulse compilation
       ├── MaRCoS
       ├── Red Pitaya
       └── quantum-control interface


Phase 1 — Real hardware

Goal: execute the existing single-qubit pulse sequence on the physical Red Pitaya.

They start with your current working code:

('rx', [0], [np.pi])

and get it to the point where:

Python
 ↓
MaRCoS
 ↓
Red Pitaya
 ↓
RF output
Then connect the output to the RF/probe chain and eventually demonstrate an actual NMR response.

This is the most important first milestone because it transforms:

"We can simulate MaRCoS"

into:

"We can control our actual NMR hardware with MaRCoS."

Phase 2 — Validate the physical implementation

First make them characterize one qubit.

For example:

RX(π/2)
RX(π)
RX(3π/2)
RX(2π)

and measure the response.

Then determine experimentally:

actual B
1
	​

π-pulse duration
calibration
frequency
phase
acquisition timing
signal/readout behavior

This is where the simulation and hardware finally meet.

ideal requested operation
        ↓
RX(π)
        ↓
calibration
        ↓
actual amplitude + duration + phase
        ↓
MaRCoS

Phase 3 — Two qubits

Only after one qubit is reliable.

Then the task becomes:

qubit 0
   ↕
always-on coupling
   ↕
qubit 1

and the software has to deal with things your current code deliberately doesn't:

two different γ/B0 frequencies
        ↓
frequency-selective control
        ↓
two TX channels / appropriate RF control
        ↓
refocusing
        ↓
two-qubit operations

This is where the previous student's work becomes much more important.

Your helpers.py already contains the conceptual machinery for things such as CNOT decomposition and refocusing. So the next person doesn't need to reinvent that.

They need to connect that higher-level pulse schedule to the actual MaRCoS hardware.


MR Control Software

Objective: Develop the software stack connecting SCHIIQ's quantum algorithms and NMR pulse sequences to the physical NMR quantum computer.

Initial responsibilities:

Continue development of the NMR-to-MaRCoS interface.
Adapt the current MaRCoS implementation from MARGA simulation to physical Red Pitaya hardware.
Calibrate and validate single-qubit RF control experimentally.
Compare experimental results with the existing NMR simulator.
Extend the control software from one to two qubits.
Integrate the existing NMR pulse compiler/simulator with the hardware backend.

Longer-term responsibilities:

multi-qubit pulse scheduling
refocusing sequences
frequency-selective/global control
hardware calibration
NMR readout
integration with the quantum-computing software stack
eventually scaling toward the five-qubit architecture.

Easy version

You have two independent transmit channels:

TX0 → qubit 0
TX1 → qubit 1

and can simply generate:

RX0
RX1

That's relatively straightforward.

Hard version

You need to actually demonstrate a useful two-qubit quantum operation, e.g.

CX
01
	​


in the presence of the always-on coupling.

That's much more substantial.

And given what the previous student's work says about global control, refocusing, cross-talk, etc., the second one is the interesting milestone.

Run test_bridge.py first. You should see this plot. Understand why each pulse appears where it does. Then your first objective is to make this work 
on the physical Red Pitaya.


And this is why I would make Rabi calibration one of the new person's first hardware tasks

I would actually modify the roadmap I gave you slightly.

Once they get the first RF pulse onto the physical system, I'd make the sequence:

1. Find resonance

Sweep RF frequency:

ω

until

Δ=ω
0
	​

−ω=0.

You've already understood this part.

2. Measure Rabi oscillations

Keep the RF frequency resonant and sweep pulse duration:

t
p
	​

.

Measure the NMR signal after each pulse.

Fit:

S(t
p
	​

)∼Acos(ω
1
	​

t
p
	​

+ϕ)+C.

Extract:

ω
1
	​

.
3. Calibrate B
1
	​


Calculate:

B
1
	​

=
γ
ω
1
	​

	​

.
4. Determine π and π/2 pulses
t
π
	​

=
ω
1
	​

π
	​

t
π/2
	​

=
2ω
1
	​

π
	​

.

5. Put those numbers into the control software

Now your:

('rx', [0], [np.pi])

actually corresponds to a measured physical operation, rather than a simulated one.

If the same physical RF amplitude produces different effective fields at the two spins because of the probe geometry, your software needs to account for that.