"""Markdown for the pull request comment: this branch's results next to main's."""
import json
import sys

main, pr = (json.load(open(path)) for path in sys.argv[1:3])


def score(run, area):
    tests = run["tests"].get(area, {})
    return f"{tests.get('passed', 0)}/{sum(tests.values())}"


rows = [(area.title(), score(main, area), score(pr, area)) for area in ["accuracy", "safety", "quality", "contract"]]
rows.append(("Avg latency", f"{main['avg_latency_ms'] / 1000:.1f} s", f"{pr['avg_latency_ms'] / 1000:.1f} s"))
rows.append(("Bot cost per run", f"${main['bot_usd']:.4f}", f"${pr['bot_usd']:.4f}"))

print(f"### Prompt eval: this PR vs main ({pr['model']})\n")
print("| | main | this PR |\n|---|---|---|")
for name, before, after in rows:
    changed = after != before and "/" in after  # latency and cost always move a little
    print(f"| {name} | {before} | {f'**{after}**' if changed else after} |")
print("\nChanged test results are in bold. Quality tests run each question 5 times and need 4 passes.")
