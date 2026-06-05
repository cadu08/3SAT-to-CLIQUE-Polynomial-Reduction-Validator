#!/usr/bin/env python3
import csv
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_PROGRAM = ROOT / "reduction.py"


TEST_CASES = [
    {
        "name": "single clause has no edges",
        "input": "x,y,z\n",
        "expected": [
            ["1", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
        ],
    },
    {
        "name": "two clauses without complementary literals",
        "input": "a,b,c,d,e,f\n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1", "v2_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2", "v2_3"],
            ["v2_1", "v1_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2", "v1_3"],
        ],
    },
    {
        "name": "spaces repeated literals and complementary literals",
        "input": " x , x , _y , _x , z , y \n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
        ],
    },
    {
        "name": "two clauses with all three variables complemented",
        "input": "x,y,z,_x,_y,_z\n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
        ],
    },
    {
        "name": "blank lines and arbitrary variable names",
        "input": "\nfoo,bar123,A,_foo,baz,_A\n\n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
        ],
    },
    {
        "name": "three clauses with crossed conflicts",
        "input": "x,_x,y,_y,z,w,a,_z,_w\n",
        "expected": [
            ["1", "3", "9"],
            ["v1_1", "v2_1", "v2_2", "v2_3", "v3_1", "v3_2", "v3_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3", "v3_1", "v3_2", "v3_3"],
            ["v1_3", "v2_2", "v2_3", "v3_1", "v3_2", "v3_3"],
            ["v2_1", "v1_1", "v1_2", "v3_1", "v3_2", "v3_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3", "v3_1", "v3_3"],
            ["v2_3", "v1_1", "v1_2", "v1_3", "v3_1", "v3_2"],
            ["v3_1", "v1_1", "v1_2", "v1_3", "v2_1", "v2_2", "v2_3"],
            ["v3_2", "v1_1", "v1_2", "v1_3", "v2_1", "v2_3"],
            ["v3_3", "v1_1", "v1_2", "v1_3", "v2_1", "v2_2"],
        ],
    },
    {
        "name": "multiple instances in one input file",
        "input": "x,y,z\np,_q,r,_p,q,_r\n",
        "expected": [
            ["1", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
            ["2", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
        ],
    },
    {
        "name": "blank lines do not count as instances",
        "input": "\nx,y,z\n\nx,y,z,_x,_y,_z\n\nm,m,m\n",
        "expected": [
            ["1", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
            ["2", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
            ["3", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
        ],
    },
    {
        "name": "vertex ids restart for every input line",
        "input": "a,b,c,d,e,f\nx,y,z,_x,_y,_z\nr,s,t\n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1", "v2_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2", "v2_3"],
            ["v2_1", "v1_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2", "v1_3"],
            ["2", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_3"],
            ["v1_3", "v2_1", "v2_2"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_3"],
            ["v2_3", "v1_1", "v1_2"],
            ["3", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
        ],
    },
    {
        "name": "three input lines with different edge densities",
        "input": "u,u,u,_u,_u,_u\n left , right , center \nalpha,beta,gamma,_delta,_epsilon,_zeta\n",
        "expected": [
            ["1", "2", "6"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
            ["v2_1"],
            ["v2_2"],
            ["v2_3"],
            ["2", "1", "3"],
            ["v1_1"],
            ["v1_2"],
            ["v1_3"],
            ["3", "2", "6"],
            ["v1_1", "v2_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2", "v2_3"],
            ["v2_1", "v1_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2", "v1_3"],
        ],
    },
    {
        "name": "official sample",
        "input": (
            "x1,x1,x2,_x1,_x2,_x2,_x1,x2,x2\n"
            "a,b,c,_a,b,d\n"
            "p,_q,r,_p,q,_r,p,q,_r,_p,_q,r\n"
        ),
        "expected": [
            ["1", "3", "9"],
            ["v1_1", "v2_2", "v2_3", "v3_2", "v3_3"],
            ["v1_2", "v2_2", "v2_3", "v3_2", "v3_3"],
            ["v1_3", "v2_1", "v3_1", "v3_2", "v3_3"],
            ["v2_1", "v1_3", "v3_1", "v3_2", "v3_3"],
            ["v2_2", "v1_1", "v1_2", "v3_1"],
            ["v2_3", "v1_1", "v1_2", "v3_1"],
            ["v3_1", "v1_3", "v2_1", "v2_2", "v2_3"],
            ["v3_2", "v1_1", "v1_2", "v1_3", "v2_1"],
            ["v3_3", "v1_1", "v1_2", "v1_3", "v2_1"],
            ["2", "2", "6"],
            ["v1_1", "v2_2", "v2_3"],
            ["v1_2", "v2_1", "v2_2", "v2_3"],
            ["v1_3", "v2_1", "v2_2", "v2_3"],
            ["v2_1", "v1_2", "v1_3"],
            ["v2_2", "v1_1", "v1_2", "v1_3"],
            ["v2_3", "v1_1", "v1_2", "v1_3"],
            ["3", "4", "12"],
            ["v1_1", "v2_2", "v2_3", "v3_1", "v3_2", "v3_3", "v4_2", "v4_3"],
            ["v1_2", "v2_1", "v2_3", "v3_1", "v3_3", "v4_1", "v4_2", "v4_3"],
            ["v1_3", "v2_1", "v2_2", "v3_1", "v3_2", "v4_1", "v4_2", "v4_3"],
            ["v2_1", "v1_2", "v1_3", "v3_2", "v3_3", "v4_1", "v4_2", "v4_3"],
            ["v2_2", "v1_1", "v1_3", "v3_1", "v3_2", "v3_3", "v4_1", "v4_3"],
            ["v2_3", "v1_1", "v1_2", "v3_1", "v3_2", "v3_3", "v4_1", "v4_2"],
            ["v3_1", "v1_1", "v1_2", "v1_3", "v2_2", "v2_3", "v4_2", "v4_3"],
            ["v3_2", "v1_1", "v1_3", "v2_1", "v2_2", "v2_3", "v4_1", "v4_3"],
            ["v3_3", "v1_1", "v1_2", "v2_1", "v2_2", "v2_3", "v4_1", "v4_2"],
            ["v4_1", "v1_2", "v1_3", "v2_1", "v2_2", "v2_3", "v3_2", "v3_3"],
            ["v4_2", "v1_1", "v1_2", "v1_3", "v2_1", "v2_3", "v3_1", "v3_3"],
            ["v4_3", "v1_1", "v1_2", "v1_3", "v2_1", "v2_2", "v3_1", "v3_2"],
        ],
    },
]


DEFAULT_ARGUMENT_CASE = {
    "name": "default execution with input.csv and output.csv",
    "input": "x,y,z,_x,y,w\n",
    "expected": [
        ["1", "2", "6"],
        ["v1_1", "v2_2", "v2_3"],
        ["v1_2", "v2_1", "v2_2", "v2_3"],
        ["v1_3", "v2_1", "v2_2", "v2_3"],
        ["v2_1", "v1_2", "v1_3"],
        ["v2_2", "v1_1", "v1_2", "v1_3"],
        ["v2_3", "v1_1", "v1_2", "v1_3"],
    ],
}


INVALID_CASES = [
    {
        "name": "number of literals is not divisible by 3",
        "input": "x,y,z,a\n",
        "expected_message": "does not have 3 literals per clause",
    },
    {
        "name": "empty cell",
        "input": "x,,z\n",
        "expected_message": "empty literal",
    },
    {
        "name": "negation marker without a variable",
        "input": "x,_,z\n",
        "expected_message": "invalid literal",
    },
    {
        "name": "invalid second input line",
        "input": "x,y,z\na,b,c,d\n",
        "expected_message": "line 2 does not have 3 literals per clause",
    },
]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as file:
        return [row for row in csv.reader(file)]


def run_program(program, input_text, use_default_paths=False):
    with tempfile.TemporaryDirectory() as directory:
        temp_dir = Path(directory)
        input_path = temp_dir / "input.csv"
        output_path = temp_dir / "output.csv"
        input_path.write_text(input_text, encoding="utf-8")

        if use_default_paths:
            command = [sys.executable, str(program)]
            cwd = temp_dir
        else:
            command = [sys.executable, str(program), str(input_path), str(output_path)]
            cwd = None

        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )

        if output_path.exists():
            output = read_csv(output_path)
        else:
            output = None

        return completed, output


def run_valid_case(program, case):
    completed, actual = run_program(program, case["input"])

    if completed.returncode != 0:
        raise AssertionError(
            f"program exited with code {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )

    if actual != case["expected"]:
        raise AssertionError(format_difference(case["expected"], actual))


def run_default_argument_case(program, case):
    completed, actual = run_program(program, case["input"], use_default_paths=True)

    if completed.returncode != 0:
        raise AssertionError(
            f"program exited with code {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )

    if actual != case["expected"]:
        raise AssertionError(format_difference(case["expected"], actual))


def run_invalid_case(program, case):
    completed, _ = run_program(program, case["input"])

    if completed.returncode == 0:
        raise AssertionError("program accepted invalid input")

    combined_output = completed.stdout + completed.stderr
    if case["expected_message"] not in combined_output:
        raise AssertionError(
            "unexpected error message\n"
            f"expected to contain: {case['expected_message']!r}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )


def format_difference(expected, actual):
    lines = ["output differs from expected output:"]
    max_len = max(len(expected), len(actual or []))
    for index in range(max_len):
        expected_row = expected[index] if index < len(expected) else "<missing row>"
        actual_row = actual[index] if actual and index < len(actual) else "<missing row>"
        if expected_row != actual_row:
            lines.append(f"line {index + 1}")
            lines.append(f"  expected: {expected_row}")
            lines.append(f"  actual:   {actual_row}")
            break
    return "\n".join(lines)


def resolve_program_path():
    if len(sys.argv) > 2:
        raise SystemExit("usage: python3 validate_reduction.py [path/to/reduction.py]")

    if len(sys.argv) == 2:
        return Path(sys.argv[1]).resolve()

    return DEFAULT_PROGRAM


def main():
    program = resolve_program_path()
    if not program.exists():
        raise SystemExit(
            f"program not found: {program}\n"
            "Place reduction.py next to this validator or pass its path as an argument."
        )

    failures = []

    for case in TEST_CASES:
        try:
            run_valid_case(program, case)
        except AssertionError as error:
            failures.append((case["name"], str(error)))
            print(f"[failed] {case['name']}")
            print(error)
        else:
            print(f"[ok] {case['name']}")

    for case in INVALID_CASES:
        try:
            run_invalid_case(program, case)
        except AssertionError as error:
            failures.append((case["name"], str(error)))
            print(f"[failed] {case['name']}")
            print(error)
        else:
            print(f"[ok] {case['name']}")

    try:
        run_default_argument_case(program, DEFAULT_ARGUMENT_CASE)
    except AssertionError as error:
        failures.append((DEFAULT_ARGUMENT_CASE["name"], str(error)))
        print(f"[failed] {DEFAULT_ARGUMENT_CASE['name']}")
        print(error)
    else:
        print(f"[ok] {DEFAULT_ARGUMENT_CASE['name']}")

    if failures:
        raise SystemExit(1)

    total = len(TEST_CASES) + len(INVALID_CASES) + 1
    print(f"{total} tests passed.")


if __name__ == "__main__":
    main()
