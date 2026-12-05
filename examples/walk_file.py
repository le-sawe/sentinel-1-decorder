"""Usage:
    python examples/walk_file.py <path to a measurement .dat file>

Prints the first packets, then a summary of the whole file, using the fast
headers-only pass. Finally reads one packet in full with read_packet_at.
"""
import os
import sys
import time
from collections import Counter

from s1raw.packet.packet_reader import iter_packet_headers, read_packet_at
from s1raw.packet.primary_header import PRIMARY_HEADER_LENGTH

SIGNAL_TYPES = {0: "echo", 1: "noise"}  # 8-15 are calibration types


def main(path: str) -> None:
    start = time.perf_counter()
    n_packets = 0
    signal_counts = Counter()
    last = None

    for h in iter_packet_headers(path):
        if h.index < 5:
            print(
                f"packet {h.index}: offset {h.offset:>8}  "
                f"count {h.primary.packet_sequence_count:>5}  "
                f"user data {h.user_data_length:>6} B  "
                f"quads {h.secondary.number_of_quads}"
            )
        n_packets += 1
        code = h.secondary.signal_type_code
        signal_counts[SIGNAL_TYPES.get(code, f"cal {code}")] += 1
        last = h

    elapsed = time.perf_counter() - start
    end = last.offset + PRIMARY_HEADER_LENGTH + last.primary.packet_data_field_length

    print()
    print(f"packets             : {n_packets}")
    print(f"signal types        : {dict(signal_counts)}")
    print(f"last packet ends at : {end} B")
    print(f"file size           : {os.path.getsize(path)} B")
    print(f"header pass took    : {elapsed:.2f} s")

    p = read_packet_at(path, last.offset)
    print(f"read_packet_at(last): {len(p.user_data)} B of user data")


if __name__ == "__main__":
    main(sys.argv[1])
