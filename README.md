# csv-slicer

Split a large CSV into a folder tree by the values of one or more columns, without loading the file into memory.

## Why

Public record extracts and data exports often arrive as one giant CSV: every state, every year, millions of rows in a single file. Most tools want the opposite shape, one folder per state, one file per year, small enough to open, diff, and ship. csv-slicer reads the input row by row and writes each row straight into its slice, so a file far larger than your RAM is fine.

## Usage

No install. Python 3, standard library only. Clone and run:

```bash
python3 csv_slicer.py businesses.csv out --columns state
python3 csv_slicer.py businesses.csv out --columns state,year
```

The second command produces a tree like this:

```
out/
  LA/
    2025/part-00000.csv
    2026/part-00000.csv
  TX/
    2026/part-00000.csv
```

Every output file carries the original header row. Empty split values land in an `UNKNOWN` folder instead of being dropped.

## Options

- `--columns` (required): comma separated split columns, in nesting order.
- `--filename-template`: output file name pattern. `{n}` is the rolling file number, and split column names are available too, for example `"{state}-{year}.csv"`.
- `--rows-per-file`: start a new file after this many rows in the same slice. Default 100000.
- `--missing`: folder name for empty values. Default `UNKNOWN`.

Values are cleaned before they become folder names, so `New York` becomes `New_York` and a stray slash cannot escape the output tree.

## As a library

```python
from csv_slicer import slice_csv

result = slice_csv("businesses.csv", "out", ["state", "year"])
print(result)  # {"rows": 123456, "files": 84}
```

## Tests

```bash
python3 -m unittest discover -s tests
```

Covers multi column splits, missing values, header handling, unknown split columns, and file rollover.

## License

MIT. See LICENSE.
