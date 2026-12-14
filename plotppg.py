####this is a basic code to plot ppg over time with a csv file of data that has one column with time and one column with ppg
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


df = pd.read_csv("/gpfs/radev/home/ky374/try.csv")  #change the file name, newppgtest325 is a test to align ML markers and my own HR, using new python script to connect ppg to LSL

# Plot
plt.figure()
plt.plot(df["RelHRtime"], df["PPG_mV"])

plt.xlabel("Relative Time (s)")
plt.ylabel("PPG (mV)")
plt.title("PPG Signal Over Time")

plt.show()


##this is a plot to see the first 500 data points which ends up being a few seconds worth of data since it was collected at 128Hz
df_short = df.iloc[:500]  # first ~few seconds

plt.figure()
plt.plot(df_short["RelHRtime"], df_short["PPG_mV"])
plt.xlabel("Time (s)")
plt.ylabel("PPG (mV)")
plt.title("Zoomed in PPG Signal")
plt.show()



########this is a plot to see accelerometer signals and ppg data at the same time, over time. there are dual y-axis

fig, ax1 = plt.subplots()

# ----- Left axis: PPG -----
ax1.plot(df["RelHRtime"], df["PPG_mV"], label="PPG")
ax1.set_xlabel("Relative Time (s)")
ax1.set_ylabel("PPG (mV)")
ax1.set_title("PPG and Accelerometer Signals")

# ----- Right axis: Accelerometer -----
ax2 = ax1.twinx()

ax2.plot(df["RelHRtime"], df["Accel_X"], linestyle='--', label="Accel X")
ax2.plot(df["RelHRtime"], df["Accel_Y"], linestyle='--', label="Accel Y")
ax2.plot(df["RelHRtime"], df["Accel_Z"], linestyle='--', label="Accel Z")

ax2.set_ylabel("Acceleration (m/(s^2)")

# ----- Combine legends -----
lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax2.get_legend_handles_labels()

ax1.legend(lines_1 + lines_2, labels_1 + labels_2)

plt.show()



######this is a plot to combine accelerometer signals and plot that and ppg data at the same time, over time. there are dual y-axis
# compute accel magnitude
accel_mag = np.sqrt(
    df["Accel_X"]**2 +
    df["Accel_Y"]**2 +
    df["Accel_Z"]**2
)

fig, ax1 = plt.subplots()

# ----- PPG (LEFT axis) -----
ax1.plot(df["RelHRtime"], df["PPG_mV"], color="purple", label="PPG")
ax1.set_xlabel("Relative Time (s)")
ax1.set_ylabel("PPG (mV)", color="purple")
ax1.tick_params(axis='y', labelcolor='purple')

# ----- Accel magnitude (RIGHT axis) -----
ax2 = ax1.twinx()

ax2.plot(df["RelHRtime"], accel_mag, color="red", linestyle="--", label="Accel Magnitude")
ax2.set_ylabel("Acceleration Magnitude (m/(s^2))", color="red")
ax2.tick_params(axis='y', labelcolor='red')

# 🔥 set accel y-axis range
ax2.set_ylim(4080, 4170)

# ----- Title -----
plt.title("PPG and Accelerometer Magnitude")

# ----- Combined legend -----
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

plt.show()
