# 3SAT to CLIQUE Reduction Validator

This repository contains a small standalone validator for the Theory of
Computation assignment that asks students to implement the polynomial-time
reduction from **3SAT** to **CLIQUE**.

The validator does not solve 3SAT. It runs a submitted Python implementation
against several input files and checks whether the generated `output.csv`
matches the expected graph adjacency lists exactly.

## Expected Student Program

By default, the validator expects a file named:

```text
reduction.py
```

in the same directory as `validate_reduction.py`.

The implementation should support the assignment interface:

```bash
python3 reduction.py input.csv output.csv
```

It should also support the default execution mode:

```bash
python3 reduction.py
```

where it reads `input.csv` and writes `output.csv` in the current working
directory.

## How to Use

Copy or rename your implementation to `reduction.py` and place it next to the
validator:

```text
.
├── README.md
├── reduction.py
└── validate_reduction.py
```

Then run:

```bash
python3 validate_reduction.py
```

You can also validate a file stored elsewhere:

```bash
python3 validate_reduction.py /path/to/your_solution.py
```

## What It Tests

The validator checks:

- one-clause formulas, where no edges should be produced;
- formulas with no complementary literals;
- formulas with complementary literals in different positions;
- repeated literals;
- spaces around CSV cells;
- blank lines;
- arbitrary variable names such as `foo`, `bar123`, and `A`;
- multiple instances in the same input file;
- case numbering across several input lines;
- vertex identifiers restarting from `v1_1` for each new input line;
- input files with several formulas of different sizes;
- the official sample input and output;
- invalid inputs such as empty cells and a number of literals not divisible by 3;
- invalid data appearing after an earlier valid input line;
- default execution using `input.csv` and `output.csv`.

## Interpreting Results

If everything passes, the output ends with something like:

```text
16 tests passed.
```

If a test fails, the validator prints the first line where the generated CSV
differs from the expected CSV. For example:

```text
[failed] spaces repeated literals and complementary literals
output differs from expected output:
line 3
  expected: ['v1_2', 'v2_2', 'v2_3']
  actual:   ['v1_2', 'v2_1', 'v2_2', 'v2_3']
```

That usually means the implementation added a forbidden edge, missed a required
edge, or produced vertices/neighbors in the wrong order.

## Requirements

- Python 3
- No third-party dependencies

The validator itself uses only the Python standard library.
