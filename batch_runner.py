"""Bounded batch processing with ordered results and per-scenario failure isolation."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from render_report import run
from report_cli import atomic_write

MAX_SCENARIOS = 16
MAX_WORKERS = 4


def normalize(items):
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_SCENARIOS:
        raise ValueError(f"Expected 1 to {MAX_SCENARIOS} scenarios")
    seen = set()
    normalized = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Batch entries must be objects")
        key = item.get("id")
        if not isinstance(key, str) or not key.strip() or len(key) > 100 or key in seen:
            raise ValueError("Each scenario needs a unique nonempty id")
        seen.add(key)
        normalized.append((key, item.get("scenario")))
    return normalized


def execute_one(entry):
    key, scenario = entry
    try:
        if not isinstance(scenario, dict):
            raise ValueError("Scenario must be an object")
        canonical = json.dumps(scenario, sort_keys=True, allow_nan=False, separators=(",", ":"))
        result = run(json.loads(canonical))
        if not isinstance(result, dict):
            raise ValueError("Expected a report object")
        json.dumps(result, allow_nan=False)
        return {"id": key, "status": "ok", "input_sha256": hashlib.sha256(canonical.encode()).hexdigest(), "report": result}
    except (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError, ArithmeticError) as error:
        return {"id": key, "status": "error", "error_type": type(error).__name__, "error": str(error)}


def execute_batch(items, workers=2):
    entries = normalize(items)
    if type(workers) is not int or not 1 <= workers <= MAX_WORKERS:
        raise ValueError(f"Workers must be 1 to {MAX_WORKERS}")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(execute_one, entries))
    succeeded = sum(result["status"] == "ok" for result in results)
    return {"results": results, "total": len(results), "succeeded": succeeded, "failed": len(results)-succeeded}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON array of {id, scenario} objects")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        items = json.loads(args.input.read_text(encoding="utf-8"))
        result = execute_batch(items, args.workers)
        document = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
        if args.output:
            atomic_write(args.output, document+"\n")
        print(document)
        return 0 if result["failed"] == 0 else 1
    except (ValueError, OSError) as error:
        parser.exit(2, f"Batch error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
