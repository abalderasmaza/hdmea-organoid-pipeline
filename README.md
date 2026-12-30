# hdmea-organoid-pipeline
From raw MaxWell HD-MEA recordings to network analysis and recording during stimulation: spike sorting, firing, network bursts and synchrony in a developing human brain organoid, and a benchmark of stimulation-artifact removal with known ground truth.

**Status:** work in progress. Pipeline validated on a MaxOne test file and applied to an organoid development series (5–8 months). Stimulation artifacts are simulated on the test recording.

## Results

### Organoid development

Organoid L1 (Sharf et al., 2022) recorded on a MaxOne HD-MEA (1,020 electrodes, 20 kHz, 3 min) at 5, 6, 7 and 8 months, spike sorted with SpyKING CIRCUS 2 on a laptop CPU.

- **Network bursts emerge with maturation.** At 5 months activity is irregular with no clear network events. From 6 months on, synchronised bursts appear every few seconds and become more frequent (≈8 → 14 per min from 6 to 8 months).
- **Population activity increases** by about 50% from 5 to 8 months (1,810 → 2,712 spikes/s).
- **Firing is bursty at all ages:** the median CV of inter-spike intervals is 1.4–2.0, above the Poisson value of 1.
- **Pairwise synchrony rises from 5 to 7 months, then drops at 8** (median STTC, spike time tiling coefficient, 0.01, 0.03, 0.16 and 0.08 at 5–8 months, ±50 ms window, all unit pairs). It peaks at 7 months, when bursts are sharpest relative to baseline.

<table>
  <tr>
    <td><img src="figures/population_rate.png" width="380"><br><sub>Population rate, 5–8 months</sub></td>
    <td><img src="figures/development_summary.png" width="380"><br><sub>Units, rates, CV, bursts</sub></td>
  </tr>
  <tr>
    <td><img src="figures/sttc.png" width="380"><br><sub>Pairwise synchrony (STTC)</sub></td>
    <td></td>
  </tr>
</table>

**Sorting quality.** Few units pass strict single-unit criteria (SNR ≥ 5, < 1% ISIs under 1.5 ms), since organoid spikes are small (median SNR ~2–3). Network-level measures therefore use all units (single + multi-unit activity). Unit counts and per-unit rates at 5 months are likely affected by merged units.

### Recording during stimulation (simulated artifacts)

Closed-loop stimulation and stimulation-response experiments need the neural response in the first milliseconds after each pulse, exactly where the stimulation artifact is. To compare removal methods with a known answer, toy biphasic artifacts (A0 = 2000 µV, τ = 2 ms, 10 Hz, 596 pulses) are added to the MaxOne test recording, whose own spikes and later planted evoked spikes are the ground truth.

**First approximation: artifact added after filtering.**

- **Every electrode gains one fake spike per pulse**, even 49 µm from the stimulating electrode. On quiet electrodes almost all detections are artifacts.
- **Real spikes are lost only inside the blind window:** 35 of 291 on channel 881 (12%), against 11% expected by chance.
- **Fake spikes are time-locked to the pulse**, so in a PSTH (peri-stimulus time histogram) they look like a precise evoked response.

<img src="figures/stim_artifacts_fig1.png" width="760"><br><sub>A: detections per electrode with and without artifacts. B: PSTH of channel 881</sub>

**Realistic order: artifact added to the raw signal and filtered with it, as in a real recording.** Filtering spreads each artifact into about 5.6 fake spikes per pulse on channel 881, instead of one.

**Scoring.** Evoked spikes are planted: copies of the electrode's average spike added 2–8 ms after half the pulses. Each detection is matched to a true spike within ±0.5 ms. Precision is the share of detections that are real. Background recall is the share of the recording's own spikes that are found, and evoked recall the share of planted evoked spikes. The no-artifact ceiling is the same electrode with evoked spikes but no artifact, the best any removal method could reach.

- **Blanking in the realistic order removes every fake spike, at a price.** Filtering spreads the artifact to 14.45 ms (offline, forward + backward), so blanking loses 16.8% of real spikes on channel 881, exactly the share of time blanked.
- **Blanking deletes the response it is meant to reveal.** With evoked spikes planted 2–8 ms after half the pulses as ground truth, blanking reaches 100% precision but recovers only 10% of evoked spikes (83% of background spikes). Without removal, precision drops to 12%: most detections are fake.
- **Template subtraction keeps the response.** Averaging the 596 pulse-aligned windows estimates the artifact to within 1.2 µV of the true one. Subtracting it gives 100% precision and recovers 99% of evoked spikes, against 10% for blanking. When the artifact size varies by up to ±10% per pulse, one template leaves residuals that create 1,212 fake spikes (31% precision). Fitting the template's size to each pulse brings it back to 100% precision and 99% evoked recall, with no data blanked.
- **On every electrode, template subtraction matches the no-artifact ceiling.** Here the artifact shrinks with distance from the stimulating electrode (toy length constant 50 µm), so channel 881, 17.5 µm away, sees 1,409 µV instead of the 2,000 µV used above, and blanking keeps 14% of its evoked spikes instead of 10%. 
- **Blanking depends on the electrode, subtraction does not.** Blanking keeps 9–41% of evoked spikes depending on the electrode: near the source the artifact is bigger, the blanked span longer (up to 14.6 ms) and more of the 2–8 ms responses fall inside it. Template subtraction scaled per pulse reaches 99–100% precision and stays within 1.4 points of the ceiling on all 21 electrodes. The lowest evoked recalls (76–83%) come from electrodes whose average spike is barely deeper than the threshold, and are the same without any artifact.

<img src="figures/stim_artifacts_fig2.png" width="760"><br><sub>Precision and recall of each method on 21 electrodes. Dots: electrodes, line: median, diamond: channel 881. No artifact: the best any removal could reach</sub>

**Limitations.** The artifacts are simulated: one fixed shape that adds linearly to the signal, with no amplifier saturation, no timing jitter between pulses and no change in shape over time. Evoked spikes are copies of each electrode's average spike at uniform 2–8 ms latencies. Real stimulation recordings are the next test, where the artifact shape is unknown and has to be estimated from the data.

## Pipeline

| Notebook | Content |
|---|---|
| `01_load_and_inspect_maxwell.ipynb` | Load a MaxOne file, convert ADC counts to µV, band-pass filter (300–6000 Hz), threshold detection (−5σ) |
| `02_spike_sorting.ipynb` | Sort with SpyKING CIRCUS 2, remove duplicate spikes, label units single vs MUA |
| `03_organoid_development.ipynb` | Sort the 4 development recordings, quality check, firing rates, CV, population rate, network bursts and STTC |
| `04_stimulation_artifacts.ipynb` | Simulated biphasic stimulation artifacts on a MaxOne recording: blind window per electrode, fake spikes and PSTH (Figure 1), blanking in the realistic order, planted evoked spikes as ground truth, template subtraction (stimulus-triggered average, scaled per pulse), benchmark on 21 electrodes against a no-artifact ceiling (Figure 2) |
| `src/spike_metrics.py` | Reusable functions: CV, population rate, network bursts, STTC |
| `src/stim_artifacts.py` | Simulated stimulation artifacts: biphasic template, blind window, spatial decay, pulse train, filtered-artifact window, blanking, spike matching (precision, recall), template subtraction, scoring against labelled ground truth |

Notes: MaxWell files need the HDF5 decompression plugin (`HDF5_PLUGIN_PATH`). The organoid files contain 1,028 data rows for 1,020 electrodes, so channels are selected explicitly before sorting.

## Data

Raw data is **not** stored in this repo (see `.gitignore`).

| Data | Source | Size | Use |
|---|---|---|---|
| `maxone_record_000011.raw.h5` | GIN `NeuralEnsemble/ephy_testing_data`, `maxwell/MaxOne_data/Record/000011/data.raw.h5` | 18 MB | Test file → `data/raw/` |
| `Development_2953_{5,6,7,8}month.raw.h5` | Dryad, doi:10.25349/D9031Z (Sharf et al., 2022, *Nat. Commun.* 13:4403) | ~1.8 GB each | Organoid development series; download manually and set `data_dir` in notebook 03 |

Test file download:

    curl -L -o data/raw/maxone_record_000011.raw.h5 https://gin.g-node.org/NeuralEnsemble/ephy_testing_data/raw/master/maxwell/MaxOne_data/Record/000011/data.raw.h5

## Setup

    conda create -n hdmea python=3.11 -y
    conda activate hdmea
    pip install -r requirements.txt

## Future work

- Apply template subtraction to real stimulation recordings, where the artifact shape is unknown and may saturate the amplifier
- Closed-loop control of the organoid network with a toy reinforcement-learning agent (notebook 05)
- Re-sort the 5-month recording and compare unit yield with the authors' Kilosort2 results
- Reduce duplicate spikes by tuning template matching
- Diazepam dose-response recordings from the same dataset

## References

- Sharf T, van der Molen T, et al. (2022). Functional neuronal circuitry and oscillatory dynamics in human brain organoids. *Nature Communications* 13:4403. doi:10.1038/s41467-022-32115-4
- Data: Dryad, doi:10.25349/D9031Z (released under CC0)
- Test file: NeuralEnsemble `ephy_testing_data` (GIN)
- Müller J, et al. (2015). High-resolution CMOS MEA platform to study neurons at subcellular, cellular, and network levels. *Lab on a Chip* 15:2767–2780 (MaxOne HD-MEA)
- Buccino AP, et al. (2020). SpikeInterface, a unified framework for spike sorting. *eLife* 9:e61834
- Quiroga RQ, Nadasdy Z, Ben-Shaul Y (2004). Unsupervised spike detection and sorting with wavelets and superparamagnetic clustering. *Neural Computation* 16:1661–1687 (noise estimate for threshold detection)
- Yger P, et al. (2018). A spike sorting toolbox for up to thousands of electrodes validated with ground truth recordings in vitro and in vivo. *eLife* 7:e34518 (SpyKING CIRCUS)
- Cutts CS, Eglen SJ (2014). Detecting pairwise correlations in spike trains: an objective comparison of methods and application to the study of retinal waves. *J Neurosci* 34:14288–14303 (STTC)
- Merrill DR, Bikson M, Jefferys JGR (2005). Electrical stimulation of excitable tissue: design of efficacious and safe protocols. *J Neurosci Methods* 141:171–198 (biphasic, charge-balanced pulses)
- Wagenaar DA, Potter SM (2002). Real-time multi-channel stimulus artifact suppression by local curve fitting. *J Neurosci Methods* 120:113–120. doi:10.1016/S0165-0270(02)00149-8 (SALPA, artifact removal on MEAs)
- O'Shea DJ, Shenoy KV (2018). ERAASR: an algorithm for removing electrical stimulation artifacts from multielectrode array recordings. *J Neural Eng* 15:026020. doi:10.1088/1741-2552/aaa365 (artifact removal across array channels)