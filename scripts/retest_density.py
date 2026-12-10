"""Compare the repository's two RWARE policies on paired calibration and test seeds."""

import argparse
import csv
import json
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from importlib.metadata import version
from itertools import product
from pathlib import Path
from statistics import mean

from warehouse_sim.config import SimulationConfig
from warehouse_sim.rware_runner import POLICIES, run_simulation


SCENARIOS = {
    "S1": SimulationConfig(n_robots=2, request_queue_size=2),
    "S2": SimulationConfig(n_robots=4, request_queue_size=2),
    "S0": SimulationConfig(n_robots=4, request_queue_size=4),
    "S3": SimulationConfig(height=20, n_robots=4, request_queue_size=2),
    "S4": SimulationConfig(height=20, n_robots=4, request_queue_size=4),
    "T6": SimulationConfig(n_robots=6, request_queue_size=6, delivery_start=4, delivery_end=4),
    "S6": SimulationConfig(height=20, n_robots=6, request_queue_size=6,
                           delivery_start=4, delivery_end=4),
}
CALIBRATION = range(42, 52)
TEST = range(100, 120)
GRID = tuple(product((0.5, 1.0, 2.0, 4.0), (1, 2, 3)))
DEFAULT = (2.0, 2)
BASELINE = (0.0, 2)
METRICS = ("orders", "reached_target", "steps", "mean_completion", "blocked", "distance", "throughput")


def episode(job):
    scenario, seed, group, (alpha, radius) = job
    config = replace(SCENARIOS[scenario], congestion_weight=alpha, congestion_radius=radius)
    result = run_simulation(config, POLICIES[int(group != "baseline")], seed=seed)
    return {
        "scenario": scenario, "seed": seed, "group": group, "alpha": alpha, "radius": radius,
        "orders": result.orders_completed, "reached_target": int(result.orders_completed == config.n_orders),
        "steps": result.steps_executed, "mean_completion": result.mean_completion_time,
        "blocked": result.blocked_steps, "distance": result.distance_travelled,
        "throughput": result.throughput,
    }


def metric_mean(rows, metric):
    values = [row[metric] for row in rows if row[metric] is not None]
    return mean(values) if values else None


def summarize(rows, keys):
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[key] for key in keys), []).append(row)
    return [{**dict(zip(keys, key)), "episodes": len(group),
             **{metric: metric_mean(group, metric) for metric in METRICS}}
            for key, group in groups.items()]


def pick(calibration):
    selected = {}
    for scenario in SCENARIOS:
        candidates = [row for row in calibration if row["scenario"] == scenario and row["group"] == "grid"]
        winner = max(candidates, key=lambda row: (row["orders"], row["throughput"],
                                                -row["alpha"], -row["radius"]))
        selected[scenario] = (winner["alpha"], winner["radius"])
    return selected


def bootstrap_interval(deltas):
    rng = random.Random(642)
    draws = sorted(mean(rng.choices(deltas, k=len(deltas))) for _ in range(10_000))
    return draws[250], draws[9750]


def paired_effects(test):
    indexed = {(row["scenario"], row["group"], row["seed"]): row for row in test}
    rows = []
    for scenario, group in product(SCENARIOS, ("default", "tuned")):
        pairs = [(indexed[scenario, group, seed], indexed[scenario, "baseline", seed]) for seed in TEST]
        deltas = [usulan["throughput"] - baseline["throughput"] for usulan, baseline in pairs]
        low, high = bootstrap_interval(deltas)
        rows.append({"scenario": scenario, "group": group, "pairs": len(deltas),
                     "throughput_delta": mean(deltas), "bootstrap_low": low, "bootstrap_high": high,
                     "wins": sum(x > 0 for x in deltas), "ties": sum(x == 0 for x in deltas),
                     "losses": sum(x < 0 for x in deltas)})
    return rows


def check_ablation(pool, test):
    cases = list(product(("S4", "T6", "S6"), range(100, 103)))
    baselines = {(row["scenario"], row["seed"]): row for row in test if row["group"] == "baseline"}
    ablations = list(pool.map(episode, ((scenario, seed, "ablation", BASELINE) for scenario, seed in cases)))
    for ablation in ablations:
        key = ablation["scenario"], ablation["seed"]
        if any(ablation[metric] != baselines[key][metric] for metric in METRICS):
            raise RuntimeError(f"Ablation differs from baseline: {key}")
    return ablations


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=Path("results/rware-retest"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        calibration_jobs = ((scenario, seed, group, params) for scenario in SCENARIOS for seed in CALIBRATION
                            for group, params in [("baseline", BASELINE), *(("grid", p) for p in GRID)])
        calibration = list(pool.map(episode, calibration_jobs, chunksize=2))
        calibration_summary = summarize(calibration, ("scenario", "group", "alpha", "radius"))
        selected = pick(calibration_summary)
        write_csv(args.output / "calibration_episodes.csv", calibration)
        write_csv(args.output / "calibration_summary.csv", calibration_summary)
        metadata = {
            "rware": version("rware"), "gymnasium": version("gymnasium"), "numpy": version("numpy"),
            "calibration_seeds": list(CALIBRATION), "test_seeds": list(TEST),
            "calibration_grid": GRID, "selected": selected,
            "scenarios": {name: {k: v for k, v in asdict(config).items()
                                 if k not in {"seed", "repetitions", "congestion_weight", "congestion_radius"}}
                          for name, config in SCENARIOS.items()},
        }
        (args.output / "config.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        print(f"Calibration complete ({len(calibration)} episodes): {selected}", flush=True)

        test_jobs = ((scenario, seed, group, params) for scenario in SCENARIOS for seed in TEST
                     for group, params in (("baseline", BASELINE), ("default", DEFAULT), ("tuned", selected[scenario])))
        test = list(pool.map(episode, test_jobs, chunksize=2))
        ablations = check_ablation(pool, test)

    write_csv(args.output / "test_episodes.csv", test)
    write_csv(args.output / "test_summary.csv", summarize(test, ("scenario", "group", "alpha", "radius")))
    write_csv(args.output / "paired_throughput.csv", paired_effects(test))
    write_csv(args.output / "ablation_episodes.csv", ablations)
    print(f"Test complete ({len(test)} episodes): {args.output}", flush=True)


if __name__ == "__main__":
    main()
