"""Draw interview questions from the companion chapter. No network required."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random


def cards():
    source = Path(__file__).with_name("README.md").read_text(encoding="utf-8")
    result = []
    for part in source.split("\n### ")[1:]:
        title, body = part.split("\n", 1)
        question, answer = body.strip().split("\n\n", 1)
        if not title.startswith(f"{len(result)+1}. ") or "**Reconsider" not in answer:
            raise ValueError(f"Check practice card: {title}")
        result.append((title, question, answer))
    if len(result) != 15:
        raise ValueError("Expected fifteen questions")
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, choices=range(1, 16), default=3)
    parser.add_argument("--seed", type=int, help="repeat a draw")
    parser.add_argument("--answers", action="store_true", help="show worked answers")
    args = parser.parse_args()
    for title, question, answer in Random(args.seed).sample(cards(), args.count):
        print(title, question, sep="\n")
        if args.answers:
            print(answer)
        print()
