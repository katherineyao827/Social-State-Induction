

from pathlib import Path
import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.signal import butter, sosfiltfilt, find_peaks


# Folder containing the three CSV files
data_folder = Path("/gpfs/radev/home/ky374/FLEMXDF")

files = [
    "260810soctesting.csv",
    "260811soctesting.csv",
    "260813soctesting.csv",
]

# PSTH settings
alignments = {
    "MovieStart": (-5, 8),
    "RewardStart": (-7, 4),
}

hr_grid_step = 0.1      # HR interpolation resolution
psth_bin_width = 0.5    # Width of plotted PSTH bins
min_bpm = 60
max_bpm = 240




def split_marker_cell(value):
    """Split cells containing multiple markers separated by |."""
    
    if pd.isna(value):
        return []
    
    return [
        marker.strip()
        for marker in str(value).split("|")
        if marker.strip()
    ]


def get_marker_events(df):
    """Create a chronological list of individual marker events."""
    
    events = []

    marker_rows = df.loc[
        df["ML_marker"].notna(),
        ["Time_s", "ML_marker"]
    ]

    for _, row in marker_rows.iterrows():
        for marker in split_marker_cell(row["ML_marker"]):
            events.append({
                "Time_s": float(row["Time_s"]),
                "Marker": marker
            })

    return events


def parse_trials(df, day):
    """Create one row per trial and identify completed trials."""
    
    events = get_marker_events(df)

    all_trials = []
    current_trial = None

    for event in events:
        
        if event["Marker"] == "trial_start":
            
            # Save unfinished previous trial if necessary
            if current_trial is not None:
                all_trials.append(current_trial)
            
            current_trial = [event]
            continue

        if current_trial is None:
            continue

        current_trial.append(event)

        if event["Marker"] == "trial_end":
            all_trials.append(current_trial)
            current_trial = None

    if current_trial is not None:
        all_trials.append(current_trial)

    trial_rows = []

    for trial_number, trial in enumerate(all_trials, start=1):
        
        labels = [event["Marker"] for event in trial]

        def get_event_time(marker):
            for event in trial:
                if event["Marker"] == marker:
                    return event["Time_s"]
            return np.nan

        trial_start = get_event_time("trial_start")
        movie_start = get_event_time("MovieStart")
        reward_start = get_event_time("RewardStart")

        # User-defined completed trial
        completed = all(
            marker in labels
            for marker in [
                "trial_start",
                "MovieStart",
                "RewardStart"
            ]
        )

        # Extract condition number
        condition = np.nan

        for label in labels:
            match = re.fullmatch(r"condition_(\d+)", label)

            if match:
                condition = int(match.group(1))
                break

        # Find final accepted choice before SceneFix_complete
        choice = np.nan

        if "SceneFix_complete" in labels:
            scene_index = labels.index("SceneFix_complete")

            choices_before_completion = [
                label
                for label in labels[:scene_index]
                if label in ["Choice_pro", "Choice_ant"]
            ]

            if choices_before_completion:
                choice = choices_before_completion[-1].replace(
                    "Choice_", ""
                )

        movie_delay = movie_start - trial_start
        reward_delay = reward_start - movie_start

        # Exclude markers collapsed onto the same timestamp
        timing_valid = (
            completed
            and np.isfinite(movie_delay)
            and np.isfinite(reward_delay)
            and 0.25 < movie_delay < 20
            and 1 < reward_delay < 20
        )

        trial_rows.append({
            "Day": day,
            "Trial": trial_number,
            "Condition": condition,
            "Choice": choice,
            "TrialStart_s": trial_start,
            "MovieStart_s": movie_start,
            "RewardStart_s": reward_start,
            "Completed": completed,
            "TimingValid": timing_valid,
            "UseInPSTH": completed and timing_valid
        })

    return pd.DataFrame(trial_rows)



def calculate_continuous_hr(df):
    """Filter PPG, detect pulse peaks, and calculate BPM."""
    
    time = df["Time_s"].to_numpy(dtype=float)
    ppg = df["PPG_mV"].to_numpy(dtype=float)

    # Estimate sampling rate
    fs = 1 / np.median(np.diff(time))

    # Replace zero/dropout samples before filtering
    ppg_clean = (
        pd.Series(ppg)
        .replace(0, np.nan)
        .interpolate(limit_direction="both")
        .to_numpy()
    )

    # Bandpass filter for cardiac frequencies
    sos = butter(
        3,
        [0.8, 5],
        btype="bandpass",
        fs=fs,
        output="sos"
    )

    filtered_ppg = sosfiltfilt(sos, ppg_clean)

    # Adaptive peak prominence
    prominence = max(
        5,
        0.5 * np.std(filtered_ppg)
    )

    minimum_peak_distance = int(
        fs * 60 / max_bpm
    )

    peaks, _ = find_peaks(
        filtered_ppg,
        distance=minimum_peak_distance,
        prominence=prominence
    )

    peak_times = time[peaks]

    # Interbeat intervals
    ibi = np.diff(peak_times)

    # Assign BPM to midpoint between adjacent peaks
    hr_times = (
        peak_times[:-1] + peak_times[1:]
    ) / 2

    bpm = 60 / ibi

    # Keep physiologically plausible BPM
    valid = (
        np.isfinite(bpm)
        & (bpm >= min_bpm)
        & (bpm <= max_bpm)
    )

    hr_times = hr_times[valid]
    bpm = bpm[valid]

    return hr_times, bpm, fs, filtered_ppg, peaks



all_trial_tables = []
recordings = {}

qc_rows = []

for filename in files:
    
    filepath = data_folder / filename
    day = filename[:6]

    df = pd.read_csv(filepath)

    trials = parse_trials(df, day)
    hr_times, bpm, fs, filtered_ppg, peaks = (
        calculate_continuous_hr(df)
    )

    all_trial_tables.append(trials)

    recordings[day] = {
        "df": df,
        "hr_times": hr_times,
        "bpm": bpm,
        "fs": fs,
        "filtered_ppg": filtered_ppg,
        "peaks": peaks
    }

    qc_rows.append({
        "Day": day,
        "All_trials": len(trials),
        "Completed_by_markers": trials["Completed"].sum(),
        "Bad_timing": (
            trials["Completed"]
            & ~trials["TimingValid"]
        ).sum(),
        "Used_in_PSTH": trials["UseInPSTH"].sum(),
        "Median_BPM": np.median(bpm)
    })


trial_table = pd.concat(
    all_trial_tables,
    ignore_index=True
)

qc_table = pd.DataFrame(qc_rows)

display(qc_table)


def create_aligned_matrix(event_name, window):
    """Align continuous HR to one event for every usable trial."""
    
    relative_time = np.arange(
        window[0],
        window[1] + hr_grid_step / 2,
        hr_grid_step
    )

    aligned_trials = []

    usable_trials = trial_table[
        trial_table["UseInPSTH"]
    ]

    event_column = f"{event_name}_s"

    for _, trial in usable_trials.iterrows():
        
        day = trial["Day"]
        event_time = trial[event_column]

        hr_times = recordings[day]["hr_times"]
        bpm = recordings[day]["bpm"]

        target_times = event_time + relative_time

        trial_hr = np.interp(
            target_times,
            hr_times,
            bpm,
            left=np.nan,
            right=np.nan
        )

        aligned_trials.append(trial_hr)

    return relative_time, np.vstack(aligned_trials)


def bin_psth(relative_time, aligned_matrix):
    """Bin each trial first, then calculate across-trial mean and SEM."""
    
    edges = np.arange(
        relative_time[0],
        relative_time[-1] + psth_bin_width,
        psth_bin_width
    )

    centers = (
        edges[:-1] + edges[1:]
    ) / 2

    binned_trials = np.full(
        (aligned_matrix.shape[0], len(centers)),
        np.nan
    )

    for bin_index in range(len(centers)):
        
        in_bin = (
            (relative_time >= edges[bin_index])
            & (relative_time < edges[bin_index + 1])
        )

        binned_trials[:, bin_index] = np.nanmean(
            aligned_matrix[:, in_bin],
            axis=1
        )

    n_trials = np.sum(
        np.isfinite(binned_trials),
        axis=0
    )

    mean_hr = np.nanmean(
        binned_trials,
        axis=0
    )

    sem_hr = (
        np.nanstd(
            binned_trials,
            axis=0,
            ddof=1
        )
        / np.sqrt(n_trials)
    )

    return centers, mean_hr, sem_hr, n_trials


fig, axes = plt.subplots(
    1,
    2,
    figsize=(13, 5)
)

psth_summary_tables = []

for ax, (event_name, window) in zip(
    axes,
    alignments.items()
):
    
    relative_time, aligned_matrix = (
        create_aligned_matrix(
            event_name,
            window
        )
    )

    bin_centers, mean_hr, sem_hr, n_trials = (
        bin_psth(
            relative_time,
            aligned_matrix
        )
    )

    ax.plot(
        bin_centers,
        mean_hr,
        color="#4C2A85",
        linewidth=2.5
    )

    ax.fill_between(
        bin_centers,
        mean_hr - sem_hr,
        mean_hr + sem_hr,
        color="#8E75B8",
        alpha=0.3,
        label="Mean ± SEM"
    )

    ax.axvline(
        0,
        color="black",
        linestyle="--"
    )

    ax.set_title(f"Aligned to {event_name}")
    ax.set_xlabel("Time from event (seconds)")
    ax.set_ylabel("Heart rate (BPM)")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False)

    psth_summary_tables.append(
        pd.DataFrame({
            "Alignment": event_name,
            "RelativeTime_s": bin_centers,
            "MeanHR_BPM": mean_hr,
            "SEM_BPM": sem_hr,
            "N_trials": n_trials
        })
    )


fig.suptitle(
    "Peri-event heart rate: completed trials (n = 170)",
    fontsize=14
)

plt.tight_layout()
plt.show()



