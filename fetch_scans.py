"""Verify the four Apollo 8 JPEGs or retrieve missing copies. See SOURCES.md."""

import argparse
import hashlib
from pathlib import Path
import sys
from urllib.request import urlopen


IMAGES = Path(__file__).resolve().parent / "images"
RAW = "https://raw.githubusercontent.com/ankitpanda/Apollo8CHIC8/main/images/"
SCANS = {
    "AS08-16-2650.jpg": (1819840, "1a69d6675098ab44e63aadfc2f6656844faf69b969241303d741247bbe46df75"),
    "AS08-16-2651.jpg": (1819102, "c7b5c6fc8a69d97202e213df197d9739a5054aa31efc24c790fa2ab936bd9050"),
    "AS08-16-2652.jpg": (1814506, "eb3d958560bf23f5d8cfa62436d41effb9ac40f12b9619f074034d4d14a10760"),
    "as08-16-2650hr.jpg": (2562229, "2bda1c609cfe526049d0fd95efdf5606d20173d29ec48a635ab9ec4a41f00c32"),
}


def check(data, size, digest):
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("size or SHA-256 mismatch, see SOURCES.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify offline without writing")
    args = parser.parse_args()
    failed = False
    for name, (size, digest) in SCANS.items():
        path = IMAGES / name
        try:
            if path.exists() or args.check:
                with path.open("rb") as file:
                    check(file.read(size + 1), size, digest)
                print("Verified", name)
                continue
            url = RAW + name
            print("Fetching", url)
            with urlopen(url, timeout=60) as response:
                data = response.read(size + 1)
            check(data, size, digest)
            IMAGES.mkdir(exist_ok=True)
            with path.open("xb") as file:
                file.write(data)
            print("Saved", name)
        except (OSError, ValueError) as error:
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
