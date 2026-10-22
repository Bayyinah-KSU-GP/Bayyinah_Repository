"""Runs the evaluation of every registered category, one after another (requires the key in app/backend/.env).

    python -m extraction.eval_all              run the model where results are missing, then evaluate
    python -m extraction.eval_all --no-run     evaluate saved results only
    python -m extraction.eval_all DISP COPY    only these categories

Each category saves its results per model and prompt version and resumes where it stopped, so the command can
be run again after an interruption. A category that fails does not stop the others.
"""
import subprocess
import sys

from extraction.registry import CATEGORIES


def main():
    args = sys.argv[1:]
    flags = [a for a in args if a.startswith("--")]
    chosen = [a.upper() for a in args if not a.startswith("--")] or list(CATEGORIES)
    failed = []
    for cat in chosen:
        print(f"\n################ {cat}")
        r = subprocess.run([sys.executable, "-m", f"extraction.{cat.lower()}.code.eval", *flags])
        if r.returncode != 0:
            failed.append(cat)
    print("\nDone." + (f" Failed: {', '.join(failed)}" if failed else " All categories evaluated."))


if __name__ == "__main__":
    main()
