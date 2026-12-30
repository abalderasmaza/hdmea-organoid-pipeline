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
    n_ph = int(round(phase * fs)) # samples per phase
    tmpl = A0 * np.exp(-(t - 2 * phase) / tau) # recovery tail, starting after both phases
    tmpl[:n_ph] = A0 # first phase
    tmpl[n_ph:2 * n_ph] = -A0 # opposite phase: net injected charge ~0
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
    out = v.copy() # leave the original recording untouched
    tmpl = np.asarray(tmpl, dtype=out.dtype) # round the template to the trace's type once, so sums match adding a pre-built train
    for i in np.round(np.asarray(pulse_times) * fs).astype(int):
        if i + len(tmpl) > len(out):
            raise ValueError("a pulse is too close to the end of the trace for the whole template to fit")
        out[i:i + len(tmpl)] += tmpl # identical shape each pulse: artifact is stimulus-locked
    return out

def artifact_window(art_f, fs, onset, level):
    """Span (s) around the pulse where a filtered artifact is bigger than level (µV).
    art_f: one artifact filtered on its own, pulse at sample onset.
    level: the noise σ, so the rest of the artifact can no longer push noise over the threshold.
    Returns (start, end) relative to the pulse. start is negative when the filter spreads the artifact before the pulse.
    """
    above = np.flatnonzero(np.abs(art_f) > level)
    return (above[0] - onset) / fs, (above[-1] - onset) / fs

def blank_after_pulses(x, fs, pulse_times, start, end):
    """Copy of trace x (µV) with the span [start, end] (s, relative to each pulse time) set to 0.
    Apply to the filtered trace: blanking before filtering makes the filter ring on the blanked edges.
    """
    out = x.copy() # leave the input trace untouched
    i0, i1 = int(round(start * fs)), int(round(end * fs))
    for i in np.round(np.asarray(pulse_times) * fs).astype(int):
        out[max(i + i0, 0):i + i1 + 1] = 0 # max(.., 0): a negative start would wrap to the end of the array
    return out

def match_spikes(detected, true, tol):
    """Match detected to true spike times, each true spike used at most once.
    detected, true: sorted sample indices. tol: tolerance (samples).
    Returns (hit_det, hit_true): True where a detection or a true spike was matched.
    TP = hit_det.sum(), FP = (~hit_det).sum(), FN = (~hit_true).sum().
    """
    hit_det = np.zeros(len(detected), dtype=bool)
    hit_true = np.zeros(len(true), dtype=bool)
    j = 0
    for i, d in enumerate(detected):
        while j < len(true) and true[j] < d - tol: # true spikes too early for this detection, so too early for all later ones
            j += 1
        if j < len(true) and true[j] <= d + tol: # the next unused true spike is within tolerance
            hit_det[i] = True
            hit_true[j] = True
            j += 1 # move past it: each true spike can only be matched once
    return hit_det, hit_true

def subtract_template(x, fs, pulse_times, start, end):
    """Stimulus-triggered average (STA) of x around each pulse, subtracted after every pulse.
    x: filtered trace (µV). pulse_times: pulse times (s). start, end: window relative to each pulse (s), start negative.
    Returns (cleaned copy of x, template). The template is the artifact estimate: what repeats after every pulse.
    """
    i0, i1 = int(round(start * fs)), int(round(end * fs))
    idx = np.round(np.asarray(pulse_times) * fs).astype(int)
    idx = idx[(idx + i0 >= 0) & (idx + i1 < len(x))] # only pulses whose whole window fits inside the trace
    windows = np.array([x[i + i0:i + i1 + 1] for i in idx]) # one row per pulse, aligned on the pulse
    template = windows.mean(axis=0) # spikes and noise land at different times after each pulse and average out, the artifact does not
    out = x.copy() # leave the input trace untouched
    for i in idx:
        out[i + i0:i + i1 + 1] -= template
    return out, template

def subtract_template(x, fs, pulse_times, start, end, scale=False):
    """Stimulus-triggered average (STA) of x around each pulse, subtracted after every pulse.
    x: filtered trace (µV). pulse_times: pulse times (s). start, end: window relative to each pulse (s), start negative.
    scale: if True, fit the template's size to each pulse (least squares), for artifacts whose size drifts.
    Returns (cleaned copy of x, template). The template is the artifact estimate: what repeats after every pulse.
    """
    i0, i1 = int(round(start * fs)), int(round(end * fs))
    idx = np.round(np.asarray(pulse_times) * fs).astype(int)
    idx = idx[(idx + i0 >= 0) & (idx + i1 < len(x))] # only pulses whose whole window fits inside the trace
    windows = np.array([x[i + i0:i + i1 + 1] for i in idx]) # one row per pulse, aligned on the pulse
    template = windows.mean(axis=0) # spikes and noise land at different times after each pulse and average out, the artifact does not
    out = x.copy() # leave the input trace untouched
    for i, w in zip(idx, windows):
        alpha = w @ template / (template @ template) if scale else 1.0 # least-squares size: the artifact dwarfs spikes and noise, so they barely move it
        out[i + i0:i + i1 + 1] -= alpha * template
    return out, template