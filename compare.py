#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["maxminddb"]
# ///

"""Compare two MMDB files by computing Jaccard similarity of IP sets per country."""

import argparse
import sys
from collections import defaultdict

import maxminddb


def load_mmdb(path):
    """Load an MMDB file and return dicts of country_code -> sorted (start, end) intervals.

    Returns (ipv4_countries, ipv6_countries) where each is a dict mapping
    country code to a sorted list of (start_int, end_int) intervals.
    """
    ipv4 = defaultdict(list)
    ipv6 = defaultdict(list)

    with maxminddb.open_database(path) as reader:
        for network, record in reader:
            if not record:
                continue
            country = record.get("country", {})
            iso_code = country.get("iso_code")
            if not iso_code:
                continue

            start = int(network.network_address)
            end = int(network.broadcast_address)

            if network.version == 4:
                ipv4[iso_code].append((start, end))
            else:
                ipv6[iso_code].append((start, end))

    for intervals in ipv4.values():
        intervals.sort()
    for intervals in ipv6.values():
        intervals.sort()

    return ipv4, ipv6


def compute_total_ips(intervals):
    """Compute total number of IPs in a list of (start, end) intervals."""
    return sum(end - start + 1 for start, end in intervals)


def compute_intersection(intervals_a, intervals_b):
    """Compute the number of IPs in the intersection of two sorted, non-overlapping interval lists.

    Uses a linear two-pointer sweep: O(n + m).
    """
    i = j = 0
    intersection = 0

    while i < len(intervals_a) and j < len(intervals_b):
        overlap_start = max(intervals_a[i][0], intervals_b[j][0])
        overlap_end = min(intervals_a[i][1], intervals_b[j][1])

        if overlap_start <= overlap_end:
            intersection += overlap_end - overlap_start + 1

        # Advance the pointer whose current interval ends first
        if intervals_a[i][1] < intervals_b[j][1]:
            i += 1
        else:
            j += 1

    return intersection


def jaccard_similarity(intervals_a, intervals_b):
    """Compute Jaccard similarity between two sets of IP intervals.

    Returns (jaccard, total_a, total_b, intersection_size, union_size).
    """
    total_a = compute_total_ips(intervals_a)
    total_b = compute_total_ips(intervals_b)
    intersection = compute_intersection(intervals_a, intervals_b)
    union = total_a + total_b - intersection

    jaccard = intersection / union if union > 0 else 0.0

    return jaccard, total_a, total_b, intersection, union


def format_number(n):
    """Format large numbers with SI suffixes and 3 significant figures."""
    if n == 0:
        return "0"
    suffixes = [
        (10**39, "??"),
        (10**36, "U"),
        (10**33, "D"),
        (10**30, "N"),
        (10**27, "R"),
        (10**24, "Y"),
        (10**21, "Z"),
        (10**18, "E"),
        (10**15, "P"),
        (10**12, "T"),
        (10**9, "G"),
        (10**6, "M"),
        (10**3, "k"),
    ]
    for threshold, suffix in suffixes:
        if n >= threshold:
            val = n / threshold
            if val >= 100:
                return f"{val:.0f}{suffix}"
            elif val >= 10:
                return f"{val:.1f}{suffix}"
            else:
                return f"{val:.2f}{suffix}"
    return str(n)


def main():
    parser = argparse.ArgumentParser(
        description="Compare two MMDB files by Jaccard similarity of IP sets per country."
    )
    parser.add_argument("mmdb1", help="First MMDB file")
    parser.add_argument("mmdb2", help="Second MMDB file")
    parser.add_argument(
        "country_code",
        nargs="?",
        default=None,
        help="Country code to compare (e.g., US, TW). If omitted, compare all countries.",
    )
    args = parser.parse_args()

    print(f"Loading {args.mmdb1}...", file=sys.stderr)
    v4_1, v6_1 = load_mmdb(args.mmdb1)
    print(f"Loading {args.mmdb2}...", file=sys.stderr)
    v4_2, v6_2 = load_mmdb(args.mmdb2)

    if args.country_code:
        codes = [args.country_code.upper()]
    else:
        all_codes = set(v4_1) | set(v6_1) | set(v4_2) | set(v6_2)
        codes = sorted(all_codes)

    # IPv4 section
    print("=== IPv4 ===")
    print(
        f"{'Country':<10} {'Jaccard':>10} {'MMDB1':>10} {'MMDB2':>10} "
        f"{'Intersection':>15} {'Union':>15}"
    )
    print("-" * 72)

    for code in codes:
        a = v4_1.get(code, [])
        b = v4_2.get(code, [])
        j, total_a, total_b, inter, union = jaccard_similarity(a, b)
        if total_a == 0 and total_b == 0:
            continue
        print(
            f"{code:<10} {j:>10.6f} {format_number(total_a):>10} {format_number(total_b):>10} "
            f"{format_number(inter):>15} {format_number(union):>15}"
        )

    # IPv6 section
    print()
    print("=== IPv6 ===")
    print(
        f"{'Country':<10} {'Jaccard':>10} {'MMDB1':>10} {'MMDB2':>10} "
        f"{'Intersection':>15} {'Union':>15}"
    )
    print("-" * 72)

    for code in codes:
        a = v6_1.get(code, [])
        b = v6_2.get(code, [])
        j, total_a, total_b, inter, union = jaccard_similarity(a, b)
        if total_a == 0 and total_b == 0:
            continue
        print(
            f"{code:<10} {j:>10.6f} {format_number(total_a):>10} {format_number(total_b):>10} "
            f"{format_number(inter):>15} {format_number(union):>15}"
        )


if __name__ == "__main__":
    main()
