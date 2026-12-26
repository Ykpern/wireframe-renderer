"""Run the advanced workflow with a JSON scenario, and optionally save a report."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from render_report import run


def load_scenario(path):
    with Path(path).open(encoding="utf-8") as handle:
        data=json.load(handle)
    if not isinstance(data,dict):
        raise ValueError("Scenario must be a JSON object")
    return data


def execute(path):
    result=run(load_scenario(path))
    if not isinstance(result,dict):
        raise ValueError("Workflow must return a structured report")
    return result


def atomic_write(path,text):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as handle:
        temp=Path(handle.name)
        try:
            handle.write(text)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=Path(__file__).parent/"examples"/"scenario.json")
    parser.add_argument("--output",type=Path,help="Write the report to a JSON file")
    parser.add_argument("--compact",action="store_true",help="Return compact JSON")
    args=parser.parse_args(argv)
    try:
        result=execute(args.input)
        report=json.dumps(result,ensure_ascii=False,indent=None if args.compact else 2,allow_nan=False)
        if args.output:
            atomic_write(args.output,report+"\n")
        print(report)
    except (ValueError,KeyError,TypeError,OSError,IndexError,RuntimeError,ArithmeticError) as exc:
        parser.exit(2,f"Scenario error: {exc}\n")
    return 0


if __name__=="__main__":
    # Redirected JSON is UTF-8 on Windows as well as POSIX.
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
