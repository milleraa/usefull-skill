#!/usr/bin/env python3
"""Read-only checks for binary STL exported in millimetres. Python 3.9+, stdlib."""

import argparse
import json
import math
import os
import struct
import sys


RECORD = struct.Struct('<12x9f2x')


def line_test(value):
    axis, u, v = value
    if axis.lower() not in ('x', 'y', 'z'):
        raise ValueError('--clear axis must be x, y or z')
    i = 'xyz'.index(axis.lower())
    j, k = [n for n in range(3) if n != i]
    return j, k, float(u), float(v)


def intersects(triangle, probe):
    # A line parallel to one axis hits a face iff its projection lies in the
    # projected triangle. Count edge contact, including end-on faces, as blocked.
    j, k, u, v = probe
    if not min(p[j] for p in triangle) <= u <= max(p[j] for p in triangle):
        return False
    if not min(p[k] for p in triangle) <= v <= max(p[k] for p in triangle):
        return False
    signs = [(a[j]-u)*(b[k]-v) - (b[j]-u)*(a[k]-v)
             for a, b in zip(triangle, triangle[1:] + triangle[:1])]
    return min(signs) >= 0 or max(signs) <= 0


def measure(stream, probes):
    header = stream.read(84)
    if len(header) != 84:
        raise ValueError('Missing binary STL header. Export with --export-format binstl.')
    count, = struct.unpack_from('<I', header, 80)
    if not count or os.fstat(stream.fileno()).st_size != 84 + RECORD.size * count:
        raise ValueError('Empty, truncated or non-binary STL. Re-export with --export-format binstl.')

    parent = list(range(count))

    def root(index):
        while index != parent[index]:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    vertices, edges = {}, {}
    lo, hi = [math.inf]*3, [-math.inf]*3
    volume = 0.0
    flat = 0
    clear = [True]*len(probes)
    for index in range(count):
        xyz = RECORD.unpack(stream.read(RECORD.size))
        if not all(map(math.isfinite, xyz)):
            raise ValueError(f'Non-finite vertex in triangle {index}. Check the source geometry.')
        tri = (xyz[:3], xyz[3:6], xyz[6:])
        if not index:
            origin = tri[0]
        a, b, c = tri
        x, y, z = (b[i]-a[i] for i in range(3))
        u, v, w = (c[i]-a[i] for i in range(3))
        normal = (y*w-z*v, z*u-x*w, x*v-y*u)
        flat += not any(normal)
        volume += sum((a[i]-origin[i])*normal[i] for i in range(3)) / 6
        for i in range(3):
            lo[i] = min(lo[i], a[i], b[i], c[i])
            hi[i] = max(hi[i], a[i], b[i], c[i])
        ids = [vertices.setdefault(p, len(vertices)) for p in tri]
        for start, end in zip(ids, ids[1:] + ids[:1]):
            key = (min(start, end), max(start, end))
            if key not in edges:
                edges[key] = [index, 0, 0]
            entry = edges[key]
            parent[root(index)] = root(entry[0])
            entry[1] += 1
            entry[2] += 1 if start < end else -1
        for n, probe in enumerate(probes):
            if clear[n] and intersects(tri, probe):
                clear[n] = False

    for j, k, u, v in probes:
        if not (lo[j] <= u <= hi[j] and lo[k] <= v <= hi[k]):
            raise ValueError(f'Probe ({u}, {v}) outside mesh bounds. Check axes and origin.')
    return dict(triangles=count, shells=sum(n == p for n, p in enumerate(parent)),
                size_mm=[hi[i]-lo[i] for i in range(3)], z_min_mm=lo[2],
                signed_volume_mm3=volume, degenerate=flat,
                bad_edges=sum(n != 2 or balance != 0 for _, n, balance in edges.values()),
                clear=clear)


def main():
    parser = argparse.ArgumentParser(
        description='Check binary STL edges, bounds and optional through-lines (mm). JSON on stdout.',
        epilog='Example: check_stl.py body.stl --shells 1 --clear x 0 30. '
               'Exit: 0 checks passed, 1 geometry mismatch, 2 arguments, 3 file/format error.')
    parser.add_argument('file', help='binary STL, coordinates in mm')
    parser.add_argument('--size', type=float, nargs=3, metavar=('X','Y','Z'), help='expected extents')
    parser.add_argument('--tol', type=float, default=0.01, help='absolute size tolerance in mm (default 0.01)')
    parser.add_argument('--shells', type=int, help='expected number of edge-connected surfaces')
    parser.add_argument('--clear', action='append', nargs=3, default=[], metavar=('AXIS','U','V'),
                        help='require an unobstructed line: x Y Z, y X Z or z X Y; repeatable')
    args = parser.parse_args()
    if args.shells is not None and args.shells < 1:
        parser.error('--shells must be positive')
    if not math.isfinite(args.tol) or args.tol < 0:
        parser.error('--tol must be finite and nonnegative')
    if args.size and not all(math.isfinite(x) and x > 0 for x in args.size):
        parser.error('--size requires three finite positive dimensions')
    try:
        probes = [line_test(p) for p in args.clear]
    except ValueError as exc:
        parser.error(f'--clear expects AXIS U V: {exc}')
    if any(not math.isfinite(n) for probe in probes for n in probe):
        parser.error('--clear coordinates must be finite')
    try:
        with open(args.file, 'rb') as stream:
            data = measure(stream, probes)
    except (OSError, ValueError, struct.error) as exc:
        print(f'{args.file}: {exc}', file=sys.stderr)
        return 3

    errors = []
    if data['bad_edges'] or data['degenerate'] or data['signed_volume_mm3'] <= 0:
        errors.append('Check for open, overlapping, degenerate or reversed faces.')
    if args.shells is not None and data['shells'] != args.shells:
        errors.append(f'Expected {args.shells} shells, found {data["shells"]}.')
    if args.size and any(abs(a-b) > args.tol for a, b in zip(args.size, data['size_mm'])):
        errors.append(f'Expected extents {args.size} mm within {args.tol} mm.')
    for query, clear in zip(args.clear, data['clear']):
        if not clear:
            errors.append(f'Blocked line: {" ".join(query)}. Inspect the section for obstructions.')
    print(json.dumps(dict(ok=not errors, **data), allow_nan=False))
    for issue in errors:
        print(issue, file=sys.stderr)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
