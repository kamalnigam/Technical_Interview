"""Timed interview prompts from practice.md. No dependencies beyond Python 3."""
from argparse import ArgumentParser
from pathlib import Path
import re
import time


def schedule():
    text = Path(__file__).with_name("practice.md").read_text(encoding="utf-8")
    prompts = {0: next(line[2:] for line in text.splitlines() if line.startswith("> ")),
               10: "Write the publish, activation and basket contracts. Identify the owner of each fact.",
               45: "Stop. Open scorecard.md and cite evidence before reading the worked answer."}
    for minute, body in re.findall(r"<summary>Minute (\d+).*?</summary>\s*(.*?)\s*</details>",
                                   text, re.S):
        prompts[int(minute)] = body
    if sorted(prompts) != [0, 5, 10, 16, 25, 33, 39, 43, 45]:
        raise ValueError("Check the disclosure times in practice.md")
    return sorted(prompts.items())


def run(preview=False, clock=time.monotonic, wait=time.sleep):
    start = clock()
    for minute, prompt in schedule():
        remaining = start + minute * 60 - clock()
        if not preview and remaining > 0:
            wait(remaining)
        print(f"\n{minute:02d}:00\n{prompt}", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="show all prompts now")
    run(parser.parse_args().preview)
