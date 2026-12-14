###This is my code to convert PPG signals to BPM and plots this. the x axis doesn't have units because it is plotting the inter beat interval. Currently commented out is "add a random number for the decision" as this added a column with a random binary number so I could have fake data to begin setting up logistic regression

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv("/gpfs/radev/home/ky374/3_25_26.csv", header=0) 

ppg = df["PPG_mV"].dropna().values
fs = 128


def ppg_to_bpm(x, fs):

    from scipy.signal import butter, filtfilt, find_peaks
    import numpy as np

    x = x - np.mean(x)

    b, a = butter(3, [0.7/(fs/2), 3.5/(fs/2)], btype='band') #supposed to remove drift and high freqs
    xf = filtfilt(b, a, x)

    peaks, _ = find_peaks(xf,
                          distance=int(0.3*fs),
                          prominence=np.std(xf)*0.5)

    ibi = np.diff(peaks)/fs
    bpm = 60/ibi

    return bpm, peaks
bpm, peaks = ppg_to_bpm(ppg, fs)
print(np.mean(bpm))
plt.plot(bpm)
plt.xlabel("Inter-beat interval)")
plt.ylabel("Heart rate (BPM)")
plt.title("Instantaneous Heart Rate from PPG")
plt.show()

#MAKING A DATA TABLE
beat_times = peaks / fs #peaks are samples, fs is 128 hz samples/s
#going to create a datafram with time and bpm 


bpm_df = pd.DataFrame({
    "time_sec": beat_times[:-1],  # bpm is length len(peaks)-1, label bpm at start of interval
    "bpm": bpm
})

#make 2 second bins
bin_size = 2  # seconds
max_time = bpm_df["time_sec"].max()

bins = np.arange(0, max_time + bin_size, bin_size) #to make the bin edges
bpm_df["time_bin"] = pd.cut(
    bpm_df["time_sec"],
    bins=bins,
    right=False #prevents overlapping times
)
#find the average of the interval
binned_bpm = (
    bpm_df
    .groupby("time_bin", observed=True)
    .agg(avg_bpm=("bpm", "mean"))
    .reset_index()
)

binned_bpm["time_sec"] = binned_bpm["time_bin"].apply(lambda x: x.left) #take the left edge and make that into a time column
binned_bpm = binned_bpm.drop(columns="time_bin")

#add a random number for the decision 
#binned_bpm["ground"] = np.random.randint(0, 2, size=len(binned_bpm))


print(binned_bpm.head())

binned_bpm.to_csv("Soc_3_19_BPM.csv", index=False)

