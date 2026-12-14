"""Run NuSMV on both versions; preserve actual output, validate six results."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--nusmv', default='NuSMV', help='path to NuSMV executable')
    args = parser.parse_args()
    exe = shutil.which(args.nusmv)
    if not exe:
        parser.exit(1, 'NuSMV not found. Install NuSMV or pass --nusmv PATH.\n')
    (ROOT / 'logs').mkdir(exist_ok=True)
    for name, expected in [('buggy', ['true', 'true', 'true', 'false', 'true', 'false']),
                           ('fixed', ['true', 'true', 'true', 'true', 'true', 'false'])]:
        model = ROOT / f'model_{name}.smv'
        result = subprocess.run([exe, str(model)], cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors='replace')
        output = result.stdout
        (ROOT / 'logs' / f'nusmv_{name}.log').write_text(output, encoding='utf-8')
        print(output)
        # NuSMV may group CTL before LTL; match by formula text rather than order.
        rows = re.findall(r'-- specification\s+(.+?)\s+is\s+(true|false)', output)
        keys = [lambda s: s.startswith('G') and '!error' in s,
                lambda s: s.startswith('G') and 'req' in s and 'X' in s,
                lambda s: s.startswith('G') and 'ack' in s and 'X' in s and 'idle' in s,
                lambda s: s.startswith('G') and 'req' in s and 'F' in s,
                lambda s: s.startswith('EF') and 'ack' in s,
                lambda s: s.startswith('EF') and 'error' in s]
        actual = [[value for formula, value in rows if key(re.sub(r'\s+', '', formula).lstrip('('))] for key in keys]
        if result.returncode or actual != [[v] for v in expected]:
            print(f'Unexpected results for {name}: {actual}; inspect the saved log.', file=sys.stderr)
            return 1
    print('All expected NuSMV results confirmed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
