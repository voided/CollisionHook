#!/usr/bin/env python3
"""Reject Linux extension exports that can conflict with SourceMod's symbols warden."""
import argparse
import os
import shlex
import subprocess
from pathlib import Path


def exported_symbols(binary):
    output = subprocess.check_output(
        ['nm', '-D', '--defined-only', '--format=posix', str(binary)], text=True)
    # ELF symbol versions are stored separately from names.
    return {line.split()[0].split('@', 1)[0] for line in output.splitlines() if line.strip()}


def verify_package(package):
    extension_dir = package / 'addons/sourcemod/extensions'
    cxx = shlex.split(os.environ.get('CXX', 'clang++'))
    count = 0
    for directory, bits in ((extension_dir, '32'), (extension_dir / 'x64', '64')):
        binaries = sorted(directory.glob('*.so'))
        if not binaries:
            continue
        runtime = Path(subprocess.check_output(
            cxx + ['-m' + bits, '-print-file-name=libstdc++.so.6'], text=True).strip())
        if not runtime.is_file():
            raise FileNotFoundError(f'Cannot locate {bits}-bit libstdc++.so.6: {runtime}')
        protected = exported_symbols(runtime)
        for binary in binaries:
            exports = exported_symbols(binary)
            if 'GetSMExtAPI' not in exports:
                raise ValueError(f'Missing SourceMod entry point in {binary}')
            collisions = exports & protected
            if collisions:
                raise ValueError(f'{binary} exports libstdc++ symbols: {", ".join(sorted(collisions))}')
            print(f'Verified ELF symbol visibility: {binary}')
            count += 1
    if not count:
        raise FileNotFoundError(f'No Linux extensions found in {extension_dir}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    verify_package(parser.parse_args().package)
