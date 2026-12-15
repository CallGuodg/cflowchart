"""Build every release artifact: Windows exe, wheel, sdist, and the two zips.

    python packaging/build.py                 # full build
    python packaging/build.py --skip-exe      # wheel + zips only (no PyInstaller)
    python packaging/build.py --only-exe      # just the exe

The Windows build is a PyInstaller one-file bundle.  It cannot be smoke-run on
a machine that enforces an application-control policy, so the script verifies
the archive contents instead, and ``serve``'s asset lookup is covered by a
separate frozen-mode test (tests/test_packaging.py).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGING = ROOT / "packaging"
DIST = ROOT / "dist"
BUILD = ROOT / ".build" / "pyi"


def version() -> str:
    sys.path.insert(0, str(ROOT / "src"))
    from cflowchart import __version__

    return __version__


def run(cmd: list[str], cwd: Path = ROOT, env: dict[str, str] | None = None) -> None:
    print("\n$", " ".join(cmd))
    result = subprocess.run(cmd, cwd=cwd, env=env)
    if result.returncode != 0:
        raise SystemExit(f"command failed ({result.returncode}): {cmd[0]}")


def build_python_packages() -> list[Path]:
    """Wheel + sdist, so a Linux host can install without cloning the repo."""
    run([sys.executable, "-m", "build", "--wheel", "--sdist",
         "--outdir", str(DIST), str(ROOT)])
    return sorted(DIST.glob("cflowchart-*.whl")) + sorted(DIST.glob("cflowchart-*.tar.gz"))


def build_exe() -> Path:
    exe = DIST / "cflowchart.exe"
    if exe.exists():
        exe.unlink()
    run([sys.executable, "-m", "PyInstaller", str(PACKAGING / "cflowchart.spec"),
         "--noconfirm", "--clean",
         "--distpath", str(DIST), "--workpath", str(BUILD)])
    if not exe.is_file():
        raise SystemExit("PyInstaller reported success but produced no cflowchart.exe")
    verify_exe(exe)
    return exe


def verify_exe(exe: Path) -> None:
    """Check the bundle really carries what the UI needs at runtime.

    A missing Mermaid bundle or a missing tree-sitter extension still builds
    fine and only fails when a user clicks something, so this is the cheapest
    place to catch it.
    """
    from PyInstaller.archive.readers import CArchiveReader

    archive = CArchiveReader(str(exe))
    names = [name.replace("\\", "/") for name in archive.toc]
    required = [
        "cflowchart/web_assets/app.html",
        "cflowchart/web_assets/app.js",
        "cflowchart/web_assets/app.css",
        "cflowchart/web_assets/mermaid.min.js",
    ]
    missing = [name for name in required if name not in names]
    if missing:
        raise SystemExit(f"exe is missing bundled assets: {missing}")

    extensions = [n for n in names if n.endswith(".pyd") and "tree_sitter" in n]
    if len(extensions) < 2:
        raise SystemExit(f"exe is missing tree-sitter extensions: {extensions}")

    print(f"  verified {len(names)} entries, tree-sitter: "
          f"{', '.join(Path(n).name for n in extensions)}")


def zip_tree(target: Path, root: Path, extra: dict[Path, Path] | None = None) -> None:
    """Zip ``root`` so the archive unpacks into a single named folder."""
    if target.exists():
        target.unlink()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(root.parent).as_posix())
        for source, arcname in (extra or {}).items():
            zf.write(source, arcname)


def stage_launcher(stage: Path, ver: str) -> None:
    """Copy ``start-web.bat`` into ``stage`` with the version baked in.

    The launcher checks the installed ``cflowchart.__version__`` before reusing
    it, so a stale 0.1.0 in site-packages does not silently win over the wheel
    that sits right next to the script.
    """
    text = (PACKAGING / "start-web.bat").read_text(encoding="ascii")
    (stage / "start-web.bat").write_text(
        text.replace("__WANT_VERSION__", ver), encoding="ascii", newline="\r\n")


def make_windows_zip(exe: Path, wheel: Path | None, ver: str) -> Path:
    stage = BUILD / "win64" / f"cflowchart-{ver}-win64"
    if stage.parent.exists():
        shutil.rmtree(stage.parent)
    stage.mkdir(parents=True)

    shutil.copy2(exe, stage / "cflowchart.exe")
    if wheel is not None:
        # The wheel is the fallback for hosts where Smart App Control blocks
        # the unsigned exe: same code, started through Python instead.
        shutil.copy2(wheel, stage / wheel.name)
    stage_launcher(stage, ver)
    shutil.copy2(PACKAGING / "START-HERE.txt", stage / "START-HERE.txt")
    shutil.copy2(ROOT / "README.md", stage / "README.md")
    shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
    shutil.copytree(ROOT / "examples", stage / "examples")

    # One offline demo so a reader can see the output before running anything.
    demo = stage / "demo" / "protection_v2.html"
    demo.parent.mkdir()
    demo_args = [str(ROOT / "examples" / "protection_v2.c"),
                 "-f", "run_protection", "-F", "html", "--inline-mermaid",
                 "-o", str(demo)]
    if _exe_runnable(exe):
        run([str(exe), *demo_args])
    else:
        # Policy-blocked host: same code path, just without the bootloader.
        print("  exe is not runnable here (application-control policy); "
              "generating the demo through the module instead")
        run([sys.executable, "-m", "cflowchart.cli", *demo_args],
            env=dict(os.environ, PYTHONPATH=str(ROOT / "src")))

    target = DIST / f"cflowchart-{ver}-win64.zip"
    zip_tree(target, stage)
    return target


def _exe_runnable(exe: Path) -> bool:
    try:
        return subprocess.run([str(exe), "--version"], capture_output=True,
                              timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def make_web_zip(wheel: Path, ver: str) -> Path:
    stage = BUILD / "web" / f"cflowchart-{ver}-web"
    if stage.parent.exists():
        shutil.rmtree(stage.parent)
    stage.mkdir(parents=True)

    for name in ("Dockerfile", "docker-compose.yml", "DEPLOY.md"):
        shutil.copy2(PACKAGING / name, stage / name)
    shutil.copy2(wheel, stage / wheel.name)
    shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
    stage_launcher(stage, ver)
    shutil.copytree(ROOT / "examples", stage / "examples")

    target = DIST / f"cflowchart-{ver}-web.zip"
    zip_tree(target, stage)
    return target


def write_checksums(files: list[Path], target: Path | None = None) -> Path:
    """Write a ``sha256sum -c`` compatible file.

    ``newline="\\n"`` is load-bearing: on Windows ``write_text`` would emit
    CRLF, and ``sha256sum -c`` then treats the trailing ``\\r`` as part of the
    file name, so every line fails on Linux and macOS.
    """
    target = target or DIST / "SHA256SUMS.txt"
    lines = []
    for path in sorted(files):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-exe", action="store_true")
    parser.add_argument("--only-exe", action="store_true")
    parser.add_argument("--keep", action="store_true",
                        help="do not delete dist/ first")
    args = parser.parse_args(argv)

    ver = version()
    DIST.mkdir(exist_ok=True)
    if not args.keep:
        for stale in DIST.iterdir():
            if stale.is_file():
                stale.unlink()

    print(f"building cflowchart {ver}")

    artifacts: list[Path] = []
    wheel: Path | None = None

    if not args.only_exe:
        for path in build_python_packages():
            artifacts.append(path)
            if path.suffix == ".whl":
                wheel = path

    exe: Path | None = None
    if not args.skip_exe:
        exe = build_exe()
        artifacts.append(exe)

    if exe is not None:
        artifacts.append(make_windows_zip(exe, wheel, ver))
    if wheel is not None:
        artifacts.append(make_web_zip(wheel, ver))

    sums = write_checksums(artifacts)
    print("\nartifacts")
    for path in artifacts:
        print(f"  {path.name:<40} {path.stat().st_size / 1024 / 1024:6.1f} MB")
    print(f"  {sums.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
