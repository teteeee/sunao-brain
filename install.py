"""Install or update only the managed block and the application files."""

from pathlib import Path
import datetime, os, tempfile, sys

os.umask(0o077)
src = Path(__file__).resolve().parent
home = Path.home() / ".codex"
dest = home / "sunao-brain"
agents = home / "AGENTS.md"
start, end = b"<!-- sunao-brain:start -->", b"<!-- sunao-brain:end -->"


def put(p, data, mode):
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(data)
        os.fchmod(f.fileno(), mode)
    os.replace(f.name, p)


def main():
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9+ required")
    if sys.argv[1:] not in ([], ["--disable"]):
        raise SystemExit("usage: python3 install.py [--disable]")
    disable = len(sys.argv) > 1
    if agents.is_symlink() or dest.is_symlink():
        raise SystemExit("Review symlinked installation manually")
    old = agents.read_bytes() if agents.exists() else b""
    block = b"" if disable else (src / "instructions.md").read_bytes().strip()
    if start in old or end in old:
        if (
            old.count(start) != 1
            or old.count(end) != 1
            or old.index(end) < old.index(start)
        ):
            raise SystemExit("Malformed markers; no changes made")
        new = old[: old.index(start)] + block + old[old.index(end) + len(end) :]
    elif disable:
        return
    else:
        new = old + b"\n" + block + b"\n"
    updates = (
        {}
        if disable
        else {
            dest / n: (src / n).read_bytes()
            for n in (
                "router.py",
                "domains.json",
                "brain",
                "instructions.md",
                "README.md",
                "GUIDE.ja.md",
                "EVALS.md",
            )
        }
    )
    updates[agents] = new
    backup = dest / "backup" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for p, data in updates.items():
        if (
            p.exists()
            and p.read_bytes() == data
            and (p.name != "brain" or os.access(p, os.X_OK))
        ):
            continue
        backup.mkdir(parents=True, exist_ok=True)
        if p.exists():
            put(backup / p.name, p.read_bytes(), 0o600)
        put(p, data, 0o700 if p.name == "brain" else 0o600)
        print("Updated", p)


if __name__ == "__main__":
    main()
