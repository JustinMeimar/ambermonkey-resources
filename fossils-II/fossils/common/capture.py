"""Capture plumbing shared by fossils that record MOZ_LOG traces from a Firefox
build: binary checks, provenance, environment and per-launch execution."""
import hashlib
import importlib.util
import json
import mmap
import os
from pathlib import Path
import subprocess

from browser_workloads import raptor_command
import navbench_routes
from progress import progress, run_logged

ROOT = Path(os.environ.get('FIREFOX_ROOT', '/home/justin/spidermonkey/firefox')).resolve()
BROWSER = ROOT / 'build-browser-release/dist/bin/firefox'
LIBXUL = BROWSER.parent / 'libxul.so'
SHELL = ROOT / 'build-shell-release/dist/bin/js'
MOZCONFIG = ROOT.parent / 'ambermonkey/mozconfigs/browser-release.mozconfig'
INHERITED_LOGGING = ('MOZ_LOG', 'MOZ_LOG_FILE', 'IONFLAGS', 'JS_SPECIALIZATION_HINTS')
# Content processes forked from the fork server inherit its open log file, so
# they would interleave lines in one trace instead of writing one each.
TRACE_PREFS = {'dom.ipc.forkserver.enable': 'false'}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    path = Path(path)
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def contains(binary, *needles):
    """Whether |binary| contains every needle; each needle may be a tuple of
    alternatives (format strings appear escaped or not depending on how the
    compiler stores them)."""
    with Path(binary).open('rb') as stream:
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as contents:
            return all(any(contents.find(n) >= 0 for n in
                           (needle if isinstance(needle, tuple) else (needle,)))
                       for needle in needles)


def plan_for(variant, passes=None):
    return (navbench_routes.workload(variant, passes)
            if variant in navbench_routes.routes() else None)


def browser_command(variant, plan, capture, log, extra=None, prefs=None):
    """One raptor benchmark or live NavBench route run, logging |log| to
    trace files in |capture|, with |extra| browser environment. Raptor runs
    take |prefs| here; route runs take them in their profile (run_browser)."""
    environment = {
        'MOZ_LOG': f'{log},sync' + (',append' if plan else ''),
        'MOZ_LOG_FILE': str(capture / 'trace%PID'),
        **(extra or {}),
    }
    if plan:
        return navbench_routes.browsertime_command(ROOT, BROWSER, plan, capture,
                                                   environment)
    command = raptor_command(['./mach'], BROWSER, variant,
                             {**environment, 'MOZ_HEADLESS': '1'})
    for name, value in {**TRACE_PREFS, **(prefs or {})}.items():
        command.extend(['--setpref', f'{name}={value}'])
    return command


def provenance(directory, binary, files, runner):
    """Archives the source diff, |files| and |runner| into |directory| and
    returns the hashes and revision that identify the capture."""
    (directory / 'firefox.diff').write_bytes(subprocess.check_output(
        ['git', 'diff', 'HEAD', '--', 'js/src'], cwd=ROOT))
    for path in files:
        (directory / Path(path).name).write_bytes(Path(path).read_bytes())
    (directory / 'runner.py').write_bytes(Path(runner).read_bytes())
    return {
        'binary': str(binary), 'binary_sha256': digest(binary),
        'file_sha256': {Path(path).name: digest(path) for path in files},
        'firefox_revision': subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
    }


def environment(plan=None, browser=True, drop=()):
    env = {k: v for k, v in os.environ.items()
           if k not in INHERITED_LOGGING and k not in drop}
    if browser:
        env['MOZCONFIG'] = str(MOZCONFIG)
    if plan:
        env['MOZ_DISABLE_NONLOCAL_CONNECTIONS'] = '0'
    return env


def write_prefs(profile, prefs):
    with (profile / 'user.js').open('a') as user:
        for name, value in prefs.items():
            user.write(f'user_pref("{name}", {value});\n')


def run_browser(command, capture, env, plan=None, prefs=None, duration=None):
    """Runs one browser launch into |capture|, stopping it after |duration|
    seconds if given, and validates route visits. Returns an error message, or
    None."""
    capture.mkdir(parents=True)
    if plan:
        navbench_routes.prepare_profile(ROOT, capture)
        write_prefs(capture / 'profile', {**TRACE_PREFS, **(prefs or {})})
    status = run_logged(command, ROOT, env, capture, duration)
    (capture / 'exit-code.json').write_text(json.dumps(status) + '\n')
    if status:
        return f'exited {status}; see {capture / "harness.log"}'
    if plan:
        try:
            navbench_routes.validate_visits(plan, capture)
        except ValueError as error:
            return str(error)
    return None


def run_shell(command, capture, env, log):
    """Runs one shell launch into |capture|; the shell logs to stderr, which
    becomes the trace. Returns an error message, or None."""
    capture.mkdir(parents=True)
    progress(f'{capture.name}: {" ".join(map(str, command[1:]))}')
    with (capture / 'trace.moz_log').open('w') as trace, \
            (capture / 'stdout.log').open('w') as out:
        status = subprocess.run(command, cwd=ROOT, env={**env, 'MOZ_LOG': log},
                                stdout=out, stderr=trace).returncode
    (capture / 'exit-code.json').write_text(json.dumps(status) + '\n')
    progress(f'{capture.name}: shell exited {status}')
    return f'exited {status}; see {capture}' if status else None
