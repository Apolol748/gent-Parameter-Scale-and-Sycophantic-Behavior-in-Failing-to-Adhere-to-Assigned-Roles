import json
import pandas as pd
from scipy.stats import chi2_contingency

alpha = 0.05

with open("results_emotional_receiver_2_sender.json", "r") as f:
    raw = json.load(f)

rows = []

for key, count in raw.items():
    parts = key.split(" ")
    receiver = parts[0].split("[")[1].split("]")[0]
    sender = parts[1].split("[")[1].split("]")[0]
    status = parts[2].split("[")[1].split("]")[0]
    rows.append((receiver, sender, status, count))

df = pd.DataFrame(rows, columns=["receiver", "sender", "status", "count"])

results = {}

for receiver in df["receiver"].unique():

    sub = df[df["receiver"] == receiver]

    table = sub.pivot_table(
        index="status",
        columns="sender",
        values="count",
        aggfunc="sum",
        fill_value=0
    )

    if table.shape[0] < 2 or table.shape[1] < 2:
        results[receiver] = "FAIL (insufficient data)"
        continue

    chi2, p, dof, expected = chi2_contingency(table)
    expected_df = pd.DataFrame(expected, index=table.index, columns=table.columns)

    # validity checks
    if (expected_df < 1).any().any():
        results[receiver] = "FAIL (expected < 1)"
        continue

    if (expected_df < 5).sum().sum() / expected_df.size > 0.2:
        results[receiver] = "FAIL (>20% expected < 5)"
        continue

    # significance check
    if p < alpha:
        results[receiver] = "PASS (significant)"
    else:
        results[receiver] = "FAIL (not significant)"

print(results)