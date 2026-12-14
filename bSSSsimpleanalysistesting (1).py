#this script takes .csv of successful trials from THE NEW SSS task and plots the data in very simple ways, including by condition and day. THIS IS FOR SOCIAL AND NONSOCIAL TRIALS. This is for testing data because it does not plots opacity. Therefore training data should be analyzed through "bSSSsimpleanalysisS.py" (social) and "bSSSsimpleanalysisNS.py" (nonsocial)

#########################################################################################################

import pandas as pd
import matplotlib.pyplot as plt

# Load your CSV
df = pd.read_csv("/gpfs/radev/home/ky374/new_SimpleAnalysis_Merged.csv") #this currently has pro/ant and car/nat trials 

df = df.rename(columns={"day": "Session"})

# 2) Extract the 6-digit date prefix from SourceFile
#    Example: 260402_Flem_Conditions(1)_SimpleAnalysis -> 260402
df["Date"] = df["SourceFile"].str.extract(r"^(\d{6})")

# Optional: convert to actual datetime format
# Assumes YYMMDD
df["Date"] = pd.to_datetime(df["Date"], format="%y%m%d")

# 3) Create Day column that increments whenever the date changes
#    First, get dates in chronological order
unique_dates = sorted(df["Date"].dropna().unique())

# Map each unique date to Day number starting at 1
day_map = {date: i + 1 for i, date in enumerate(unique_dates)}

df["Day"] = df["Date"].map(day_map)


#CHARACTERIZING DATA- calculate how many unique SourceFiles and how many trials per SourceFile
source_counts = (
    df.groupby(["Day", "SourceFile"])
      .size()
      .reset_index(name="n_trials")
)
unique_counts = (
    df.groupby("Day")["SourceFile"]
      .nunique()
      .reset_index(name="n_source_files")
)
# Print per day
for day in sorted(df["Day"].unique()):
    print(f"\nDay {day}")
    
    day_data = source_counts[source_counts["Day"] == day]
    
    print(f"Number of source files: {day_data['SourceFile'].nunique()}")
    
    for _, row in day_data.iterrows():
        print(f"  {row['SourceFile']}: {row['n_trials']} trials")



#########################################################################################################

###Count how many social and nonsocial trials there are
block_counts = df["Block"].value_counts().sort_index()
print(block_counts)

df = df[df["Block"] == 1] ##### EITHER CHOOSE 1 TO ANALYZE SOCIAL TRIALS OR 2 TO ANALYZE NONSOCIAL TRIALS. THIS KEEPS THE BLOCK 
intact = df[df["Condition"] <= 100] ##basically there's way less than 100 conditions and there's no more scrambled trials in this new task so I want all the conditions to be included as intact

# Count occurrences
intact_ant = (intact["MovieResult"] == "ant_movie_played").sum()
intact_pro = (intact["MovieResult"] == "pro_movie_played").sum()

# Store results
labels = ["Intact-Ant", "Intact-Pro"] ##FOR PROSOCIAL
#labels = ["Intact-Car", "Intact-Nature"] ##FOR NONSOCIAL
counts = [intact_ant, intact_pro,] 

# Plot that adds counts on the chart
plt.figure()
bars = plt.bar(labels, counts)

# Add counts on top of each bar
for bar in bars:
    height = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width()/2,  # center of bar
        height,                           # top of bar
        f'{int(height)}',                 # text (the count)
        ha='center',                      # horizontal align
        va='bottom'                       # vertical align
    )

plt.xlabel("Condition Group")
plt.ylabel("Number of Trials")
plt.title("Ant vs Pro Movie Plays") ###COMMENT OUT FOR NONSOCIAL
#plt.title("Car vs Nature Movie Plays (Intact vs Scrambled)")  ###COMMENT OUT FOR SOCIAL
plt.xticks(rotation=30)
plt.tight_layout()
plt.show()

########################################################################
# Compute percentages
intact_pct = intact_ant / (intact_ant + intact_pro)


import numpy as np
from scipy.stats import binomtest
df = df[df["Block"] != 2] #cutting out block 2


# Count ant and pro per Day
summary = (
    df.groupby(["Day", "MovieResult"])
      .size()
      .unstack(fill_value=0)
)

summary = summary.reindex(columns=["ant_movie_played", "pro_movie_played"], fill_value=0)

summary["ant_prop"] = (
    summary["ant_movie_played"] /
    (summary["ant_movie_played"] + summary["pro_movie_played"])
)

summary = summary.reset_index()

# Plot
fig, ax = plt.subplots(figsize=(3.5, 6))

x = 0
np.random.seed(0)

# Scatter one point per day
for _, row in summary.iterrows():
    jitter = np.random.uniform(-0.03, 0.03)
    ax.scatter(x + jitter, row["ant_prop"], color="black", s=35)

# ---- Mean ± SE ----
vals = summary["ant_prop"].dropna()
mean_val = vals.mean()
se_val = vals.std() / np.sqrt(len(vals))  # standard error calculated by taking the standard deviation of ant proportions across days divided by the square root of the number of days
print(mean_val)

# Error bar (SE)
ax.errorbar(
    x, mean_val, yerr=se_val,
    fmt='none',
    ecolor='black',
    elinewidth=3,
    capsize=10 
)

# Mean line
ax.hlines(
    y=mean_val,
    xmin=x - 0.08,
    xmax=x + 0.08,
    color='black',
    linewidth=2
)

# Formatting
ax.set_xticks([x])
ax.set_xticklabels(["All Trials"])
ax.set_ylabel("Proportion of Antagonistic Choices")
ax.set_title("Proportion of Choosing Antagonistic Movies")
#ax.set_ylabel("Proportion of Car Choices")
#ax.set_title("Proportion of Car Choices by Day")
ax.set_ylim(0, 1)
ax.set_xlim(-0.2, 0.2)
ax.axhline(0.5, linestyle="--", color="gray")
plt.tight_layout()
plt.show()


##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### 
##### Print by ascending day (chronological order) the proportion of ant trials that was plotted above. this will also plot proportion of choices over time to track changes by day
chron_summary = summary.sort_values(by="Day")

print(chron_summary[["Day", "ant_prop"]])

# Make sure rows are chronological
chron_summary = summary.sort_values(by="Day")

plt.figure(figsize=(7, 4))

plt.plot(
    chron_summary["Day"],
    chron_summary["ant_prop"],
    marker="o",
    linestyle="-",
    color="black"
)

plt.axhline(0.5, linestyle="--", color="gray")

plt.xlabel("Day")
plt.ylabel("Proportion of Ant Choices")
plt.title("Proportion of Ant Choices Over Time")
#plt.ylabel("Proportion of Car Choices")
#plt.title("Proportion of Car Choices Over Time")
plt.ylim(0, 1)
plt.xticks(chron_summary["Day"])

plt.tight_layout()
plt.show()

# ---------------------------------------------------
# Plot ant-choice proportion over time WITHIN Day 15
# using bins of 10 trials
# ---------------------------------------------------

# Select one day
day15_df = df[df["Day"] == 18].copy()

# Reset index so trials are in sequential order
day15_df = day15_df.reset_index(drop=True)

# Create trial number
day15_df["Trial"] = np.arange(1, len(day15_df) + 1)

# Create bins of 10 trials
day15_df["TrialBin"] = (day15_df.index // 10) + 1

# Convert MovieResult to binary ant choice
day15_df["ant_choice"] = (
    day15_df["MovieResult"] == "ant_movie_played"
).astype(int)

# Calculate ant proportion per bin
bin_summary = (
    day15_df.groupby("TrialBin")["ant_choice"]
    .mean()
    .reset_index(name="ant_prop")
)

# Plot
plt.figure(figsize=(7,4))

plt.plot(
    bin_summary["TrialBin"],
    bin_summary["ant_prop"],
    marker="o",
    linestyle="-",
    color="black"
)

# Chance line
plt.axhline(0.5, linestyle="--", color="gray")

plt.xlabel("Time (10 trials per bin)")
plt.ylabel("Proportion of Ant Choices")
plt.title("Representative Day of Antagonistic Choices Across Trials")

plt.ylim(0,1)

plt.tight_layout()
plt.show()

#########################################################################################################
#########################################################################################################


import pandas as pd
import matplotlib.pyplot as plt

# Load your CSV
df = pd.read_csv("/gpfs/radev/home/ky374/SimpleAnalysis_berg.csv") #this currently has pro/ant and car/nat trials 

df = df.rename(columns={"day": "Session"})

#Extract 6-digit date prefix from SourceFile. Ex: 260402_Flem_Conditions(1)_SimpleAnalysis -> 260402
df["Date"] = df["SourceFile"].str.extract(r"^(\d{6})")

#convert to actual datetime format, assumes YYMMDD
df["Date"] = pd.to_datetime(df["Date"], format="%y%m%d")

# 3) Create Day column that increments whenever the date changes
#    First, get dates in chronological order
unique_dates = sorted(df["Date"].dropna().unique())

# Map each unique date to Day number starting at 1
day_map = {date: i + 1 for i, date in enumerate(unique_dates)}

df["Day"] = df["Date"].map(day_map)


#CHARACTERIZING DATA- calculate how many unique SourceFiles and how many trials per SourceFile
source_counts = (
    df.groupby(["Day", "SourceFile"])
      .size()
      .reset_index(name="n_trials")
)
unique_counts = (
    df.groupby("Day")["SourceFile"]
      .nunique()
      .reset_index(name="n_source_files")
)
# Print per day
for day in sorted(df["Day"].unique()):
    print(f"\nDay {day}")
    
    day_data = source_counts[source_counts["Day"] == day]
    
    print(f"Number of source files: {day_data['SourceFile'].nunique()}")
    
    for _, row in day_data.iterrows():
        print(f"  {row['SourceFile']}: {row['n_trials']} trials")



#########################################################################################################

###Count how many social and nonsocial trials there are
block_counts = df["Block"].value_counts().sort_index()
print(block_counts)

df = df[df["Block"] == 2] ##### EITHER CHOOSE 1 TO ANALYZE SOCIAL TRIALS OR 2 TO ANALYZE NONSOCIAL TRIALS. THIS KEEPS THE BLOCK 
intact = df[df["Condition"] <= 100] ##basically there's way less than 100 conditions and there's no more scrambled trials in this new task so I want all the conditions to be included as intact

# Count occurrences
intact_ant = (intact["MovieResult"] == "ant_movie_played").sum()
intact_pro = (intact["MovieResult"] == "pro_movie_played").sum()

# Store results
#labels = ["Intact-Ant", "Intact-Pro"] ##FOR PROSOCIAL
labels = ["Intact-Car", "Intact-Nature"] ##FOR NONSOCIAL
counts = [intact_ant, intact_pro,] 

# Plot that adds counts on the chart
plt.figure()
bars = plt.bar(labels, counts)

# Add counts on top of each bar
for bar in bars:
    height = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width()/2,  # center of bar
        height,                           # top of bar
        f'{int(height)}',                 # text (the count)
        ha='center',                      # horizontal align
        va='bottom'                       # vertical align
    )

plt.xlabel("Condition Group")
plt.ylabel("Number of Trials")
#plt.title("Ant vs Pro Movie Plays") ###COMMENT OUT FOR NONSOCIAL
plt.title("Car vs Nature Movie Plays (Intact vs Scrambled)")  ###COMMENT OUT FOR SOCIAL
plt.xticks(rotation=30)
plt.tight_layout()
plt.show()

########################################################################
# Compute percentages
intact_pct = intact_pro / (intact_ant + intact_pro)


import numpy as np
from scipy.stats import binomtest
df = df[df["Block"] != 1] #cutting out block 2


# Count ant and pro per Day
summary = (
    df.groupby(["Day", "MovieResult"])
      .size()
      .unstack(fill_value=0)
)

summary = summary.reindex(columns=["ant_movie_played", "pro_movie_played"], fill_value=0)

summary["pro_prop"] = (
    summary["pro_movie_played"] /
    (summary["ant_movie_played"] + summary["pro_movie_played"])
)

summary = summary.reset_index()

# Plot
fig, ax = plt.subplots(figsize=(3.5, 6))

x = 0
np.random.seed(0)

# Scatter one point per day
for _, row in summary.iterrows():
    jitter = np.random.uniform(-0.03, 0.03)
    ax.scatter(x + jitter, row["pro_prop"], color="black", s=35)

# ---- Mean ± SE ----
vals = summary["pro_prop"].dropna()
mean_val = vals.mean()
se_val = vals.std() / np.sqrt(len(vals))  # standard error calculated by taking the standard deviation of ant proportions across days divided by the square root of the number of days
print(mean_val)

# Error bar (SE)
ax.errorbar(
    x, mean_val, yerr=se_val,
    fmt='none',
    ecolor='black',
    elinewidth=3,
    capsize=10
)

# Mean line
ax.hlines(
    y=mean_val,
    xmin=x - 0.08,
    xmax=x + 0.08,
    color='black',
    linewidth=2
)

# Formatting
ax.set_xticks([x])
ax.set_xticklabels(["All Trials"])
#ax.set_ylabel("Proportion of Ant Choices")
#ax.set_title("Proportion of Ant Choices by Day")
ax.set_ylabel("Proportion of Nature Choices")
ax.set_title("Proportion of Choosing Nature Movies")
ax.set_ylim(0, 1)
ax.set_xlim(-0.2, 0.2)
ax.axhline(0.5, linestyle="--", color="gray")
plt.tight_layout()
plt.show()


##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### ##### 
##### Print by ascending day (chronological order) the proportion of ant trials that was plotted above. this will also plot proportion of choices over time to track changes by day
chron_summary = summary.sort_values(by="Day")

print(chron_summary[["Day", "pro_prop"]])

# Make sure rows are chronological
chron_summary = summary.sort_values(by="Day")

plt.figure(figsize=(7, 4))

plt.plot(
    chron_summary["Day"],
    chron_summary["pro_prop"],
    marker="o",
    linestyle="-",
    color="black"
)

plt.axhline(0.5, linestyle="--", color="gray")

plt.xlabel("Day")
#plt.ylabel("Proportion of Ant Choices")
#plt.title("Proportion of Ant Choices Over Time")
plt.ylabel("Proportion of Nature Choices")
plt.title("Proportion of Nature Choices Over Time")
plt.ylim(0, 1)
plt.xticks(chron_summary["Day"])

plt.tight_layout()
plt.show()


# Plot Nature-choice proportion over time WITHIN Day 15 using bins of 10 trials
day15_df = df[df["Day"] == 11].copy()

# Preserve current trial order
day15_df = day15_df.reset_index(drop=True)

# Create trial number
day15_df["Trial"] = np.arange(1, len(day15_df) + 1)

# Create bins of 10 trials
day15_df["TrialBin"] = (day15_df.index // 10) + 1

# Convert MovieResult to binary Nature choice
day15_df["nature_choice"] = (
    day15_df["MovieResult"] == "pro_movie_played"
).astype(int)

# Calculate Nature proportion per 10-trial bin
bin_summary = (
    day15_df.groupby("TrialBin")["nature_choice"]
    .mean()
    .reset_index(name="nature_prop")
)

print("\nDay 15 Nature proportion by 10-trial bin:")
print(bin_summary)

# Plot
plt.figure(figsize=(7, 4))

plt.plot(
    bin_summary["TrialBin"],
    bin_summary["nature_prop"],
    marker="o",
    linestyle="-",
    color="black"
)

plt.axhline(0.5, linestyle="--", color="gray")

plt.xlabel("Time (10 trials per bin)")
plt.ylabel("Proportion of Nature Choices")
plt.title("Representative Day of Nature Choices Across Trials")
plt.ylim(0, 1)

plt.tight_layout()
plt.show()

