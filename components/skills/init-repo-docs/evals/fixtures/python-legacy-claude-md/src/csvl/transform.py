import csv
import logging

log = logging.getLogger(__name__)


def clean_rows(f):
    # Dialect sniffing is deliberately off: bank exports use ';' and csv.Sniffer guesses ','.
    reader = csv.reader(f, delimiter=";")
    for row in reader:
        if not any(cell.strip() for cell in row):
            log.debug("skipping blank row")
            continue
        yield [cell.strip() for cell in row]
