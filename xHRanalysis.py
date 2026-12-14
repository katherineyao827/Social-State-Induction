

import pandas as pd
import numpy as np
from scipy.signal import find_peaks
import matplotlib.pyplot as plt


df = pd.read_csv("/gpfs/radev/home/ky374/try.csv", low_memory=False)

# Keep relevant columns
df = df[["RelHRtime", "ML_marker", "PPG_mV"]]

# Sampling rate
fs = 128

# FIND EVENTS, basically find the smallest number of complete event sets
movie_start_rows = df[
    df["ML_marker"].astype(str).str.contains("MovieStart", na=False)
]
movie_end_rows = df[
    df["ML_marker"].astype(str).str.contains("MovieEnd", na=False)
]
reward_rows = df[
    df["ML_marker"].astype(str).str.contains("RewardStart", na=False)
]

movie_start_times = movie_start_rows["RelHRtime"].values
movie_end_times = movie_end_rows["RelHRtime"].values
reward_times = reward_rows["RelHRtime"].values

# Ensure equal lengths
n_trials = min(
    len(movie_start_times),
    len(movie_end_times),
    len(reward_times)
)
print("Trials detected:", n_trials)

#cOMPUTE HR
def compute_hr(segment_df, fs=128):

    ppg = segment_df["PPG_mV"].values
    time = segment_df["RelHRtime"].values
    # Detect peaks
    peaks, _ = find_peaks(
        ppg,
        distance=fs*0.3,      # minimum spacing between beats
        prominence=20
    )

    if len(peaks) < 2:
        return np.nan

    peak_times = time[peaks]

    ibi = np.diff(peak_times)

    hr = 60 / ibi

    return np.mean(hr)


# ANALYZE EACH TRIAL

results = []

for i in range(n_trials):

    movie_start = movie_start_times[i]
    movie_end = movie_end_times[i]
    reward = reward_times[i]
    # BASELINE WINDOW
    baseline_df = df[
        (df["RelHRtime"] >= movie_start - 3) &
        (df["RelHRtime"] < movie_start)
    ]

    # MOVIE WINDOW
    movie_df = df[
        (df["RelHRtime"] >= movie_start) &
        (df["RelHRtime"] <= movie_end)
    ]

    
    # REWARD WINDOW
    reward_df = df[
        (df["RelHRtime"] >= reward) &
        (df["RelHRtime"] <= reward + 4)
    ]

    # Compute HR
    baseline_hr = compute_hr(baseline_df)
    movie_hr = compute_hr(movie_df)
    reward_hr = compute_hr(reward_df)

    results.append({
        "trial": i,
        "baseline_hr": baseline_hr,
        "movie_hr": movie_hr,
        "reward_hr": reward_hr
    })

# RESULTS 
results_df = pd.DataFrame(results)
print(results_df.head())



import matplotlib.pyplot as plt
import numpy as np

plt.figure(figsize=(8,6))

x_positions = [0, 1, 2]

# Number of trials
n = len(results_df)

# Choose a colormap
cmap = plt.cm.Blues  # try viridis, plasma, coolwarm, etc.

for i, (_, row) in enumerate(results_df.iterrows()):

    y = [
        row["baseline_hr"],
        row["movie_hr"],
        row["reward_hr"]
    ]

    # Color based on trial number
    color = cmap(i / (n - 1))

    plt.plot(
        x_positions,
        y,
        marker='o',
        color=color,
        alpha=0.8
    )

# Plot mean in black
means = [
    results_df["baseline_hr"].mean(),
    results_df["movie_hr"].mean(),
    results_df["reward_hr"].mean()
]

plt.plot(
    x_positions,
    means,
    marker='o',
    color='black',
    linewidth=4,
    markersize=10,
    label='Mean'
)

plt.xticks(
    x_positions,
    ["Baseline", "Movie", "Reward"]
)

plt.ylabel("Heart Rate (BPM)")
plt.title("Heart Rate Across Trial Phases")

# Colorbar showing trial number
sm = plt.cm.ScalarMappable(
    cmap=cmap,
    norm=plt.Normalize(vmin=1, vmax=n)
)
sm.set_array([])

cbar = plt.colorbar(sm)
cbar.set_label("Trial Number")

plt.tight_layout()
plt.show()