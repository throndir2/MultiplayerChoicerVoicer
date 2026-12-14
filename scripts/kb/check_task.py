"""Check a local task record. Never execute commands from the record."""

import argparse
import json
from pathlib import Path


def require_text(record, fields, location):
    for field in fields:
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{location}.{field} needs nonempty text")


def check(task, plan):
    if not isinstance(task, dict):
        raise ValueError("task must be a JSON object")
    require_text(task, ("goal", "inputs", "output", "constraints"), "task")
    criteria = task.get("done_when")
    if not isinstance(criteria, dict) or not criteria:
        raise ValueError("done_when needs at least one named check")
    for name, result in criteria.items():
        if not name.strip() or not isinstance(result, dict):
            raise ValueError("each done_when entry needs a name and a check object")
        require_text(result, ("check", "expected"), name)
        if not plan:
            require_text(result, ("observed",), name)
            if result.get("passed") is not True:
                raise ValueError(f"{name}.passed must be true")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--plan", action="store_true", help="check only the contract before edits")
    args = parser.parse_args()
    try:
        check(json.loads(args.record.read_text(encoding="utf-8-sig")), args.plan)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{args.record}: {error}\n")
    print("Task plan valid" if args.plan else "Task evidence complete")


if __name__ == "__main__":
    main()
