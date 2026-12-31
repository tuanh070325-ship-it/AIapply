"""One scheduled pipeline run, or a cheap no-op while setup is incomplete."""

from pathlib import Path
import argparse
import fcntl
import logging
import os
import signal
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def readiness(cfg: dict, root: Path = ROOT) -> list[str]:
    profile = cfg.get("profile", {})
    missing = ["profile." + key for key in ("name", "email", "desired_titles") if not profile.get(key)]
    if not (root / profile.get("resume_path", "data/resume.pdf")).is_file():
        missing.append("master CV")
    sources = cfg.get("sources", {})
    active = any(
        isinstance(source, dict) and source.get("enabled") and
        (name == "ycombinator" or any(source.get(key) for key in
                                     ("company_tokens", "company_slugs", "urls", "queries", "path")))
        for name, source in sources.items()
    )
    if not active:
        missing.append("company boards or career URLs")
    return missing


def main(config: Path = ROOT / "config.local.yaml") -> int:
    import yaml
    from dotenv import load_dotenv

    os.chdir(ROOT)
    load_dotenv(ROOT / ".env")
    runtime = ROOT / ".runtime"
    runtime.mkdir(mode=0o700, exist_ok=True)
    with (runtime / "pipeline.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("AIapply: another scheduled/manual run is active; skipped.", flush=True)
            return 0
        if not config.is_file():
            print("AIapply: waiting for config.local.yaml.", flush=True)
            return 0
        cfg = yaml.safe_load(config.read_text()) or {}
        missing = readiness(cfg, ROOT)
        if missing:
            print("AIapply: waiting for " + ", ".join(missing) + ".", flush=True)
            return 0

        # Heavy browser/model imports only happen after readiness passes.
        from agent.opencode_llm import OpenCodeError
        logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
        try:
            if cfg.get('applications', {}).get('mode') == 'review_only':
                from agent.review_pipeline import run as review_run
                report = review_run(cfg)
                print('AIapply: review report updated at ' + str(report.resolve()), flush=True)
            else:
                from agent.orchestrator import run
                run(str(config))
        except OpenCodeError as exc:
            print(f"AIapply: model unavailable; waiting until the next scheduled run. {exc}", flush=True)
            return 75
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.local.yaml")
    args = parser.parse_args()

    def stop(signum, frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, stop)
    raise SystemExit(main(args.config.resolve()))
