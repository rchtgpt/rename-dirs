"""Local filename suggestions. Only interactive review can change a file."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import sys
import time
import unicodedata

HOME = Path.home()
LABEL = "com.rchtgpt.rename-dirs"
AGENT = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
STATE = HOME / "Library/Application Support" / LABEL / "seen"
STYLES = ("Example File", "Example-File", "Example-file", "Example_File",
          "example file", "example-file", "example_file")
EXT = set(".pdf .txt .doc .docx .xls .xlsx .ppt .pptx .rtf .csv .jpeg .jpg .png .heic .webp".split())
SKIP = set("library applications system public shared sites music movies bin dev etc opt usr var tmp cores volumes network users home private node_modules vendor build dist target venv env downloads.tmp dropbox onedrive".split())
SKIP.update(["google drive", "icloud drive", "creative cloud files", "virtual machines", "photo booth library"])
PROJECT = set(".git .svn .hg .venv .idea .vscode package.json pyproject.toml setup.py cargo.toml go.mod pom.xml requirements.txt makefile .rename-dirs-ignore".split())
CODE = (".py", ".js", ".ts", ".java", ".cpp", ".swift", ".html", ".xcodeproj")


def proposed(path, style):
    words = re.split(r"[ _-]+", path.stem.strip(" _-"))
    if not words[0]:
        return path
    words = [w.capitalize() if style in (1, 2, 4) or (style == 3 and i == 0)
             else w.lower() for i, w in enumerate(words)]
    return path.with_name(" --_ -_"[style - 1].join(words) + path.suffix)


def key(name):
    return unicodedata.normalize("NFC", name).casefold()


def allowed_dir(path):
    name = path.name.casefold()
    return (path != Path("/") and "." not in name and name not in SKIP
            and not name.startswith(("onedrive -", "dropbox (", "google drive "))
            and not path.is_symlink() and not path.is_mount()
            and path.stat().st_uid == os.getuid())


def project(names, base):
    if base == HOME:
        return ".rename-dirs-ignore" in names
    return any(n.casefold() in PROJECT or n.casefold().endswith(CODE) for n in names)


def scan(roots, style, age, *, recursive=True):
    visited = set()
    for root in roots:
        root = Path(os.path.abspath(root.expanduser()))
        if not root.is_relative_to(HOME):
            raise ValueError(f"Choose a directory inside {HOME}")
        try:
            parents = [p for p in root.parents if p.is_relative_to(HOME)]
            if any(not allowed_dir(p) or project(os.listdir(p), p) for p in reversed(parents)):
                continue
            if not allowed_dir(root):
                continue
        except OSError as exc:
            print(exc, file=sys.stderr)
            continue
        for folder, dirs, files in os.walk(root, onerror=lambda e: print(e, file=sys.stderr)):
            base = Path(folder)
            names = dirs + files
            if base in visited or project(names, base):
                dirs.clear()
                continue
            visited.add(base)
            try:
                dirs[:] = sorted(d for d in dirs if allowed_dir(base / d)) if recursive else []
            except OSError as exc:
                print(exc, file=sys.stderr)
                dirs.clear()
            occupied = {key(n) for n in names}
            candidates = {}
            for name in sorted(files):
                src = base / name
                if (src.suffix.lower() not in EXT or "." in src.stem
                        or not name.isprintable() or name.startswith(("~", ".", "-"))
                        or src.stem.lower() in ("readme", "license", "changelog")):
                    continue
                try:
                    info = src.lstat()
                    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                            or info.st_uid != os.getuid() or not info.st_mode & stat.S_IWUSR
                            or time.time() - max(info.st_mtime, info.st_ctime) < age
                            or not base.stat().st_mode & stat.S_IWUSR):
                        continue
                    dst = proposed(src, style)
                    k = key(dst.name)
                    if k in occupied or os.path.lexists(dst) or len(os.fsencode(dst.name)) > 255:
                        continue
                    fingerprint = (info.st_dev, info.st_ino, info.st_ctime_ns,
                                   info.st_mtime_ns, info.st_size)
                    candidates[k] = None if k in candidates else (src, dst, fingerprint)
                except OSError:
                    continue
            yield from filter(None, candidates.values())


def move(src, dst):
    # Atomic no-replace, including targets created after the preview.
    if sys.platform == "darwin":
        fn = ctypes.CDLL(None, use_errno=True).renamex_np
        result = fn(os.fsencode(src), os.fsencode(dst), 4)  # RENAME_EXCL
    elif sys.platform.startswith("linux"):
        fn = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
        if fn is None:
            raise OSError("renameat2 unavailable")
        result = fn(-100, os.fsencode(src), -100, os.fsencode(dst), 1)
    else:
        raise OSError("Review supports macOS and Linux")
    if result:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))


def apply_batch(chosen, style, age):
    renamed = 0
    for row in chosen:
        src, dst, _ = row
        if row not in scan([src.parent], style, age, recursive=False):
            print(f"Skipped {str(src)!r} (file, target or folder changed)")
            continue
        try:
            move(src, dst)
            renamed += 1
        except OSError as exc:
            print(f"Skipped {str(src)!r} ({exc})", file=sys.stderr)
    return renamed


def review(rows, style, age, *, plain=False):
    if not rows:
        print("No suggestions. Nothing changed.")
        return
    if plain:
        for row in rows:
            src, dst, _ = row
            print(f"{str(src)!r} -> {dst.name!r}")
            answer = input("Rename? [y/N/q] ").strip().lower()
            if answer == "q":
                return
            if answer == "y" and apply_batch([row], style, age):
                print("Renamed.")
        return
    from .review import pick
    chosen = pick(rows)
    if not chosen:
        print("Cancelled. No changes made.")
        return
    renamed = apply_batch(chosen, style, age)
    print(f"{renamed} renamed  •  {len(rows)-len(chosen)} deselected  •  "
          f"{len(chosen)-renamed} skipped during checks")


def notify(rows):
    current = {hashlib.sha256(repr(row).encode()).hexdigest() for row in rows}
    previous = set(STATE.read_text().splitlines()) if STATE.exists() else set()
    count = len(current - previous)
    if count:
        subprocess.run(["/usr/bin/osascript", "-e",
                        f'display notification "{count} new suggestions. Run rename-dirs review." '
                        'with title "Rename Dirs"'], check=True)
    STATE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    STATE.write_text("\n".join(sorted(current)))


def service(enable):
    if sys.platform != "darwin":
        raise ValueError("Background reminders require macOS")
    domain = f"gui/{os.getuid()}"
    if enable:
        config = dict(Label=LABEL, RunAtLoad=True, StartInterval=3600,
                      ProgramArguments=[sys.executable, "-I", "-m", "rename_dirs", "notify"])
        subprocess.run(config["ProgramArguments"][:4] + ["--help"],
                       stdout=subprocess.DEVNULL, check=True)
        AGENT.parent.mkdir(parents=True, exist_ok=True)
        with AGENT.open("xb") as stream:
            plistlib.dump(config, stream)
        subprocess.run(["launchctl", "bootstrap", domain, str(AGENT)], check=True)
    elif AGENT.exists():
        if subprocess.run(["launchctl", "print", domain + "/" + LABEL],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            subprocess.run(["launchctl", "bootout", domain + "/" + LABEL], check=True)
        AGENT.unlink()
        STATE.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="review" if sys.stdin.isatty() and sys.stdout.isatty() else "scan",
                        choices=["scan", "review", "notify", "enable", "disable"])
    parser.add_argument("folders", type=Path, nargs="*", help="Default: home directory")
    parser.add_argument("--style", type=int, choices=range(1, 8), default=6,
                        help=", ".join(f"{i}={s}" for i, s in enumerate(STYLES, 1)))
    parser.add_argument("--plain", action="store_true", help="Review one file at a time")
    args = parser.parse_args()
    try:
        if args.action in ("enable", "disable"):
            if args.folders or args.style != 6:
                parser.error("Background reminders use the home directory and style 6")
            service(args.action == "enable")
            return
        rows = list(scan(args.folders or [HOME], args.style, 3600))
        if args.action == "notify":
            notify(rows)
        elif args.action == "review":
            plain = (args.plain or not sys.stdin.isatty() or not sys.stdout.isatty()
                     or os.environ.get("TERM", "dumb") in ("", "dumb"))
            review(rows, args.style, 3600, plain=plain)
        else:
            for src, dst, _ in rows:
                print(f"{str(src)!r} -> {dst.name!r}")
            print(f"{len(rows)} suggestions. No changes made.")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    except (KeyboardInterrupt, EOFError):
        return 130


if __name__ == "__main__":
    sys.exit(main())
