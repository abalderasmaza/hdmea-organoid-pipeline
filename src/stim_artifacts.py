"""Simulated stimulation artifacts for HD-MEA recordings.

Units: time in s, voltage in µV, distance in µm.
Toy values (A0, tau, lam...) are chosen in the notebook, not here.
"""
import numpy as np


def artifact_template(fs, A0, tau, phase, length=0.012):
    """One artifact: biphasic pulse (charge-balanced) followed by exponential amplifier recovery.

    fs: sampling rate (Hz). A0: peak size (µV). tau: decay time constant (s).
    phase: duration of each phase (s). length: template length (s), long enough for the tail to fall below noise.
    Returns an array of round(length * fs) samples, in µV.
    """
    n = int(round(length * fs))
    t = np.arange(n) / fs
    n_ph = int(round(phase * fs))                  # samples per phase
    tmpl = A0 * np.exp(-(t - 2 * phase) / tau)     # recovery tail, starting after both phases
    tmpl[:n_ph] = A0                               # first phase
    tmpl[n_ph:2 * n_ph] = -A0                      # opposite phase: net injected charge ~0
    return tmpl


def blind_window(A0, tau, threshold, phase):
    """Time (s) the artifact stays above the detection threshold (positive size, µV).

    Biphasic part + tau * ln(A0 / threshold), in continuous time.
    On sampled data the window is rounded up to the next sample.
    """
    return 2 * phase + tau * np.log(A0 / threshold)


def scale_by_distance(A0, d, lam):
    """Artifact size (µV) at distance d (µm) from the source, lam = length constant (µm)."""
    return A0 * np.exp(-d / lam)


def add_pulse_train(v, fs, tmpl, pulse_times):
    """Copy of trace v (µV) with the template added after each pulse time (s)."""
    out = v.copy()                                 # leave the original recording untouched
    tmpl = np.asarray(tmpl, dtype=out.dtype)       # round the template to the trace's type once, so sums match adding a pre-built train
    for i in np.round(np.asarray(pulse_times) * fs).astype(int):
        if i + len(tmpl) > len(out):
            raise ValueError("a pulse is too close to the end of the trace for the whole template to fit")
        out[i:i + len(tmpl)] += tmpl               # identical shape each pulse: artifact is stimulus-locked
    return out