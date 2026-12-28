"""Compare construction, first scoring and reuse across three catalog builds."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess

import workload


def run(program, reference):
    output = subprocess.check_output([program], timeout=120)
    header, scores = output.split(b"\n", 1)
    build, combined, repeat = map(int, header.split())
    if not 0 < build < combined or repeat <= 0:
        raise ValueError("Invalid timings")
    check = workload.check(scores.decode().splitlines(), reference)
    return {
        "build": build,
        "first": combined - build,
        "build_and_first": combined,
        "repeat": repeat,
    }, hashlib.sha256(scores).hexdigest(), check


def compare(programs):
    workload.setup()
    _, reference = workload.peer()
    _, digest, expected = run(programs["precache"], reference)
    for name in ("before", "after"):
        _, actual, check = run(programs[name], reference)
        if (actual, check) != (digest, expected):
            raise ValueError(f"Warmup mismatch in {name}")

    samples = []
    names = list(programs)
    for i in range(12):
        cycle, offset = divmod(i, len(names))
        order = names[offset:] + names[:offset]
        if cycle % 2:
            order.reverse()
        timings = {}
        for name in order:
            times, actual, check = run(programs[name], reference)
            if (actual, check) != (digest, expected):
                raise ValueError(f"Mismatch in {name} on round {i + 1}")
            timings[name] = times
        samples.append({"order": order, "elapsed_ns": timings})
    fields = ("build", "first", "build_and_first", "repeat")
    return {
        "workload": workload.describe(),
        "check": expected,
        "output_sha256": digest,
        "binary_sha256": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in programs.items()
        },
        "samples": samples,
        "medians_ns": {
            name: {
                field: median(s["elapsed_ns"][name][field] for s in samples)
                for field in fields
            }
            for name in programs
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("precache", "before", "after"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    print(json.dumps(compare({k: v.resolve() for k, v in vars(args).items()}), indent=2))
