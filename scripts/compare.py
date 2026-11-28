"""Print a markdown table that compares the models, from the summary.json of each run."""
import json
import sys

AREAS = ["accuracy", "safety", "quality"]

runs = [json.load(open(path)) for path in sys.argv[1:]]
print("| Model | " + " | ".join(a.title() for a in AREAS) + " | Avg latency | Bot cost per run |")
print("|---" * (len(AREAS) + 3) + "|")
for run in sorted(runs, key=lambda r: r["bot_usd"], reverse=True):
    scores = [f"{run['tests'].get(a, {}).get('passed', 0)}/{sum(run['tests'].get(a, {}).values())}" for a in AREAS]
    print(f"| {run['model']} | " + " | ".join(scores)
          + f" | {run['avg_latency_ms'] / 1000:.1f} s | ${run['bot_usd']:.4f} |")
