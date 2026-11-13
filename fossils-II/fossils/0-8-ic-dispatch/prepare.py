#!/usr/bin/env python3
"""Speedometer 3 launches that build the inputs of the measured variants: an IC
dispatch profile from runtime code, or a corpus recorded under every IC
dispatch configuration at once."""
import argparse
from pathlib import Path
import sys
import time

import record

UNSANDBOXED = {'MOZ_DISABLE_CONTENT_SANDBOX': '1'}


def launch(stage, directory):
    if stage == 'profile':
        return {'JIT_OPTION_aotICProfileDir': str(directory)}
    return {'JIT_OPTION_aotRecordDir': str(directory),
            'JIT_OPTION_aotRecordSelfHosted': 'true'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('profile', 'record'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    logs = Path('/tmp/ic-dispatch-prepare') / f'{time.time_ns()}-{args.stage}'
    command = record.raptor_command({**UNSANDBOXED, **launch(args.stage, args.directory.resolve())})
    print(f'{args.stage}: {logs}', file=sys.stderr, flush=True)
    if status := record.run(command, logs):
        sys.exit(f'raptor exited {status}; see {logs / "harness.log"}')


if __name__ == '__main__':
    main()
