# mmdb-comparison

Compare two MMDB (MaxMind DB) country-level databases by computing [Jaccard similarity](https://en.wikipedia.org/wiki/Jaccard_index) of their IP address sets, per country code.

## Features

- Compares any two MMDB files that contain `country.iso_code` records
- Computes Jaccard similarity weighted by **IP count** (respects CIDR block sizes)
- Reports IPv4 and IPv6 results separately
- Filter by a single country code or scan all countries at once
- Uses an efficient **O(n + m) two-pointer sweep** on sorted intervals

## Requirements

- [uv](https://docs.astral.sh/uv/) — dependencies are managed via inline script metadata, no manual install needed

## Usage

```sh
# Compare all countries
uv run compare.py <mmdb1> <mmdb2>

# Compare a specific country
uv run compare.py <mmdb1> <mmdb2> TW
```

### Example Output

```
=== IPv4 ===
Country       Jaccard      MMDB1      MMDB2    Intersection           Union
------------------------------------------------------------------------
TW           0.955107      37.7M      36.2M           36.1M           37.8M

=== IPv6 ===
Country       Jaccard      MMDB1      MMDB2    Intersection           Union
------------------------------------------------------------------------
TW           0.974660       211N       207N            206N            212N
```

### Columns

| Column         | Description                                |
| -------------- | ------------------------------------------ |
| **Country**    | ISO 3166-1 alpha-2 country code            |
| **Jaccard**    | Jaccard similarity (0 = disjoint, 1 = identical) |
| **MMDB1**      | Total IP count in the first MMDB           |
| **MMDB2**      | Total IP count in the second MMDB          |
| **Intersection** | Number of IPs present in both databases  |
| **Union**      | Number of IPs present in either database   |

Large numbers are displayed with SI suffixes (k, M, G, T, P, E, Z, Y, …) and 3 significant figures.

## Algorithm

1. **Load** each MMDB by iterating all `(network, record)` pairs and grouping CIDR ranges by country code, split into IPv4 and IPv6
2. **Sort** intervals by start address (naturally ordered from the MMDB tree traversal)
3. **Two-pointer sweep** over the sorted interval lists from both databases to compute the intersection size in linear time
4. **Jaccard** = intersection / union, where union = |A| + |B| − intersection

## License

See [LICENSE](LICENSE) for details.
