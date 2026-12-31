"""Install/remove a macOS launchd job. No resident polling process."""
from pathlib import Path
import argparse
import plistlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'local.aiapply.agent'
PLIST = Path.home() / 'Library' / 'LaunchAgents' / (LABEL + '.plist')


def definition(interval):
    return {
        'Label': LABEL,
        'ProgramArguments': [str(ROOT / '.venv/bin/python'), str(ROOT / 'main.py'),
                             'run', '--config', str(ROOT / 'config.local.yaml')],
        'WorkingDirectory': str(ROOT),
        'StartInterval': interval,
        'RunAtLoad': False,
        'ProcessType': 'Background',
        'LowPriorityIO': True,
        'Nice': 10,
        'StandardOutPath': str(ROOT / 'logs/background.out.log'),
        'StandardErrorPath': str(ROOT / 'logs/background.err.log'),
    }


def main():
    import os
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['write', 'install', 'remove'])
    parser.add_argument('--interval', type=int, default=3600)
    args = parser.parse_args()
    if args.interval < 300:
        parser.error('Use an interval of at least 300 seconds')
    domain = 'gui/' + str(os.getuid())
    if args.action == 'remove':
        subprocess.run(['launchctl', 'bootout', domain + '/' + LABEL], check=False)
        PLIST.unlink(missing_ok=True)
        return
    if args.action == 'install':
        # Validate endpoint and profile without sending an application.
        subprocess.run([str(ROOT / '.venv/bin/python'), str(ROOT / 'main.py'), 'doctor'],
                       cwd=ROOT, check=True)
        import yaml
        cfg = yaml.safe_load((ROOT / 'config.local.yaml').read_text())
        profile = cfg.get('profile', {})
        if not all(profile.get(k) for k in ('name', 'email', 'desired_titles')):
            sys.exit('Fill your name, email and desired_titles in config.local.yaml first')
        resume = ROOT / profile.get('resume_path', 'data/resume.pdf')
        if not resume.is_file():
            sys.exit('Add your master CV before installing the background job')
    (ROOT / 'logs').mkdir(exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    if args.action == 'install':
        subprocess.run(['launchctl', 'bootout', domain + '/' + LABEL], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    PLIST.write_bytes(plistlib.dumps(definition(args.interval)))
    print('Wrote', PLIST)
    if args.action == 'install':
        subprocess.run(['launchctl', 'bootstrap', domain, str(PLIST)], check=True)
        print('Installed. Runs every', args.interval, 'seconds while logged in.')


if __name__ == '__main__':
    main()
