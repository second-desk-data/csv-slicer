"""Split a large CSV into a folder tree by column values, streaming row by row.

Example:
    python csv_slicer.py big.csv out --columns state,year
creates files like out/LA/2026/part-00001.csv
"""
import argparse
import csv
import os
import re
import sys
from collections import defaultdict

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_component(value, missing="UNKNOWN"):
    if value is None:
        return missing
    text = str(value).strip()
    if not text:
        return missing
    text = _UNSAFE.sub("_", text)
    return text.strip("._") or missing


class Slicer:
    def __init__(self, output_dir, columns, filename_template="part-{n:05d}.csv",
                 rows_per_file=100000, missing="UNKNOWN"):
        self.output_dir = output_dir
        self.columns = columns
        self.filename_template = filename_template
        self.rows_per_file = max(1, rows_per_file)
        self.missing = missing
        self._writers = {}
        self._handles = {}
        self._counts = defaultdict(int)
        self._file_index = defaultdict(int)
        self.fieldnames = None
        self.rows_written = 0
        self.files_created = 0

    def _path_for(self, key):
        folder = os.path.join(self.output_dir, *key)
        idx = self._file_index[key]
        name = self.filename_template.format(n=idx, **{c: v for c, v in zip(self.columns, key)})
        return os.path.join(folder, name)

    def _writer_for(self, key):
        if key in self._writers and self._counts[key] < self.rows_per_file:
            return self._writers[key]
        if key in self._handles:
            self._handles[key].close()
            self._file_index[key] += 1
            self._counts[key] = 0
        path = self._path_for(key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        handle = open(path, "w", newline="", encoding="utf-8")
        writer = csv.DictWriter(handle, fieldnames=self.fieldnames)
        writer.writeheader()
        self._handles[key] = handle
        self._writers[key] = writer
        self.files_created += 1
        return writer

    def slice_stream(self, reader):
        self.fieldnames = reader.fieldnames
        if not self.fieldnames:
            raise ValueError("input CSV has no header row")
        missing_cols = [c for c in self.columns if c not in self.fieldnames]
        if missing_cols:
            raise ValueError("split columns not in header: " + ", ".join(missing_cols))
        for row in reader:
            key = tuple(safe_component(row.get(c), self.missing) for c in self.columns)
            writer = self._writer_for(key)
            writer.writerow(row)
            self._counts[key] += 1
            self.rows_written += 1
        return self

    def close(self):
        for handle in self._handles.values():
            handle.close()
        self._handles.clear()
        self._writers.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def slice_csv(input_path, output_dir, columns, **kwargs):
    with open(input_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        with Slicer(output_dir, columns, **kwargs) as slicer:
            slicer.slice_stream(reader)
            return {"rows": slicer.rows_written, "files": slicer.files_created}


def main(argv=None):
    p = argparse.ArgumentParser(description="Split a CSV into folders by column values.")
    p.add_argument("input", help="input CSV file")
    p.add_argument("output_dir", help="output directory")
    p.add_argument("--columns", required=True, help="comma separated split columns, in order")
    p.add_argument("--filename-template", default="part-{n:05d}.csv")
    p.add_argument("--rows-per-file", type=int, default=100000)
    p.add_argument("--missing", default="UNKNOWN", help="folder name for empty values")
    args = p.parse_args(argv)
    columns = [c.strip() for c in args.columns.split(",") if c.strip()]
    if not columns:
        p.error("--columns must name at least one column")
    result = slice_csv(args.input, args.output_dir, columns,
                       filename_template=args.filename_template,
                       rows_per_file=args.rows_per_file, missing=args.missing)
    print(f"Wrote {result['rows']} rows into {result['files']} files under {args.output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
