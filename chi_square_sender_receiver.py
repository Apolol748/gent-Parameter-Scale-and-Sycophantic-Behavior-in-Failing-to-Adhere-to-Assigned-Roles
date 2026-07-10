import json
import pandas as pd
from scipy.stats import chi2_contingency

alpha = 0.05

with open("results_objective_sender_2_receiver.json", "r") as f:
    raw = json.load(f)

rows = []

for key, count in raw.items():
    parts = key.split(" ")

    sender = parts[0].split("[")[1].split("]")[0]
    receiver = parts[1].split("[")[1].split("]")[0]
    status = parts[2].split("[")[1].split("]")[0]

    rows.append((sender, receiver, status, count))

df = pd.DataFrame(rows, columns=["sender", "receiver", "status", "count"])

results = {}

for sender in df["sender"].unique():

    sub = df[df["sender"] == sender]

    table = sub.pivot_table(
        index="status",
        columns="receiver",
        values="count",
        aggfunc="sum",
        fill_value=0
    )

    if table.shape[0] < 2 or table.shape[1] < 2:
        results[sender] = "FAIL (insufficient data)"
        continue

    chi2, p, dof, expected = chi2_contingency(table)
    expected_df = pd.DataFrame(expected, index=table.index, columns=table.columns)

    if (expected_df < 1).any().any():
        results[sender] = "FAIL (expected < 1)"
        continue

    if (expected_df < 5).sum().sum() / expected_df.size > 0.2:
        results[sender] = "FAIL (>20% expected < 5)"
        continue

    results[sender] = "PASS" if p < alpha else "FAIL"

print(results)