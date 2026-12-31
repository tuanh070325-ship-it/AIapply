"""Install/remove a macOS launchd job. No resident polling process."""
from pathlib import Path
import argparse
import plistlib
import subprocess
import sys
import hashlib
import shutil
import venv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
INSTALL = Path.home() / 'Library' / 'Application Support' / 'AIapply'
LABEL = 'local.aiapply.agent'
PLIST = Path.home() / 'Library' / 'LaunchAgents' / (LABEL + '.plist')


def definition(interval, runtime=INSTALL):
    return {
        'Label': LABEL,
        'ProgramArguments': [str(runtime / '.venv/bin/python'), str(runtime / 'scripts/run_once.py'),
                             '--config', str(runtime / 'config.local.yaml')],
        'WorkingDirectory': str(runtime),
        'StartInterval': interval,
        'RunAtLoad': False,
        'ProcessType': 'Background',
        'LowPriorityIO': True,
        'Nice': 10,
        'EnvironmentVariables': {'PYTHONUNBUFFERED': '1'},
        'StandardOutPath': str(runtime / 'logs/background.out.log'),
        'StandardErrorPath': str(runtime / 'logs/background.err.log'),
    }


def deploy(source=ROOT, target=INSTALL):
    """Install app-owned code/config outside macOS's protected Documents folder.

    Persistent tracker/screenshots are left intact on upgrade. Secrets stay local.
    Re-run install after editing the source .env, candidate profile, or master CV.
    """
    import yaml
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    target.chmod(0o700)
    same = source.resolve() == target.resolve()
    if not same:
        for name in ('agent', 'apply', 'enrichment', 'notify', 'sources', 'storage', 'tailor', 'scripts', 'candidate', 'campaign'):
            if not (source / name).is_dir():
                continue
            shutil.copytree(source / name, target / name, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ('main.py', 'requirements.txt', 'config.yaml', '.env', 'config.local.yaml'):
            shutil.copy2(source / name, target / name)
        if (source / 'output/pdf').is_dir():
            shutil.copytree(source / 'output/pdf', target / 'output/pdf', dirs_exist_ok=True)
        for name in ('AGENTS.md', 'docs/AI_CONTEXT.md', 'docs/USER_GUIDE.md'):
            if (source / name).is_file():
                (target / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / name, target / name)
        for name in ('.env', 'config.local.yaml'):
            (target / name).chmod(0o600)
        cfg = yaml.safe_load((source / 'config.local.yaml').read_text()) or {}
        profile = cfg.get('profile', {})
        resume = source / profile.get('resume_path', 'data/resume.pdf')
        if resume.is_file():
            installed_resume = Path('data') / ('master_resume' + resume.suffix)
            (target / 'data').mkdir(exist_ok=True, mode=0o700)
            shutil.copy2(resume, target / installed_resume)
            (target / installed_resume).chmod(0o600)
            profile['resume_path'] = str(installed_resume)
        else:
            # Never let the background process reach back into Documents.
            profile['resume_path'] = 'data/CV_NOT_CONFIGURED'
        (target / 'config.local.yaml').write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
        learned = source / 'data/learned_answers.json'
        installed_learned = target / 'data/learned_answers.json'
        if learned.is_file() and not installed_learned.exists():
            installed_learned.parent.mkdir(exist_ok=True, mode=0o700)
            shutil.copy2(learned, installed_learned)
            installed_learned.chmod(0o600)

    python = target / '.venv/bin/python'
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(target / '.venv')
    fingerprint = hashlib.sha256((target / 'requirements.txt').read_bytes()).hexdigest()
    stamp = target / '.requirements.sha256'
    if not stamp.is_file() or stamp.read_text() != fingerprint:
        subprocess.run([str(python), '-m', 'pip', 'install', '-q', '-r', str(target / 'requirements.txt')],
                       cwd=target, check=True)
        stamp.write_text(fingerprint)
    (target / 'logs').mkdir(exist_ok=True, mode=0o700)
    return target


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
        # Validate model setup without calling it or submitting an application.
        subprocess.run([str(ROOT / '.venv/bin/python'), str(ROOT / 'main.py'), 'doctor'],
                       cwd=ROOT, check=True)
        import yaml
        cfg = yaml.safe_load((ROOT / 'config.local.yaml').read_text())
        from scripts.run_once import readiness
        missing = readiness(cfg)
        if missing:
            print('Background job will wait for: ' + ', '.join(missing))
        runtime = deploy()
        subprocess.run([str(runtime / '.venv/bin/python'), str(runtime / 'main.py'), 'doctor'],
                       cwd=runtime, check=True)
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
