import sys

import click

from csvl.transform import clean_rows


@click.command()
@click.argument("path", type=click.Path(exists=True))
def main(path: str) -> None:
    """Clean a bank CSV export and write it to stdout."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in clean_rows(f):
            sys.stdout.write(",".join(row) + "\n")
