# SPDX-License-Identifier: GPL-3.0-or-later
"""Build, validate, install, test and remove the extension using isolated Blender processes."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
META = tomllib.loads((ROOT / "blender_manifest.toml").read_text(encoding="utf-8"))
PACKAGE = DIST / f"{META['id']}-{META['version']}.zip"
FLAGS = ["--background", "--factory-startup", "--disable-autoexec", "--offline-mode",
         "-t", "2", "--python-exit-code", "1"]


def verify_zip():
    expected = {"LICENSE", "__init__.py", "blender_manifest.toml"}
    for folder in ("core", "operators", "panels", "properties", "utils"):
        expected.update(path.relative_to(ROOT).as_posix() for path in (ROOT / folder).rglob("*.py"))
    with ZipFile(PACKAGE) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == sorted(expected), archive.namelist()
        for name in archive.namelist():
            assert archive.read(name) == (ROOT / name).read_bytes(), name
    print(f"Verified {len(expected)} package files against source")


def check(blender, temp, benchmark):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("BLENDER_", "PYTHON"))}
    env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp), PYTHONNOUSERSITE="1")
    for key in ("RESOURCES", "CONFIG", "SCRIPTS", "EXTENSIONS", "DATAFILES", "CACHE"):
        folder = temp / key.lower()
        folder.mkdir()
        env["BLENDER_USER_" + key] = str(folder)
    (temp / "extensions" / "blender_org").mkdir()

    def run(*args):
        print("Blender", *args, flush=True)
        result = subprocess.run([blender, *FLAGS, *args], env=env, cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        print(result.stdout, flush=True)
        result.check_returncode()
        return result.stdout

    def extension(*args):
        return run("--command", "extension", *args)

    extension("validate")
    extension("build", "--output-filepath", str(PACKAGE))
    extension("validate", str(PACKAGE))
    verify_zip()
    # Confirm the writable repository path before using package management.
    info = extension("repo-list")
    assert str(temp / "extensions" / "user_default") in info
    installed = temp / "extensions" / "user_default" / META["id"]
    assert not installed.exists()
    extension("install-file", "--repo", "user_default", "--enable", "--no-prefs", str(PACKAGE))
    assert (installed / "__init__.py").is_file()
    count = 0
    try:
        for file in sorted((ROOT / "tests").glob("test_*.py")):
            output = run("--python", str(file))
            match = re.search(r"Ran (\d+) tests?", output)
            assert match and re.search(r"^OK\s*$", output, re.M), file.name
            count += int(match.group(1))
        if benchmark:
            run("--python", "scripts/benchmark.py")
    finally:
        extension("remove", "--no-prefs", "user_default." + META["id"])
    assert not installed.exists()
    run("--python-expr", "import addon_utils; assert not any(m.__name__.endswith('."
        + META["id"] + "') for m in addon_utils.modules())")
    digest = hashlib.sha256(PACKAGE.read_bytes()).hexdigest()
    PACKAGE.with_suffix(".zip.sha256").write_text(f"{digest}  {PACKAGE.name}\n",
                                                 encoding="ascii", newline="\n")
    print(f"PASS {count} unittest methods. ZIP verified, installed, enabled and removed. SHA-256 {digest}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the checks without Python optimization")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    DIST.mkdir(exist_ok=True)
    (ROOT / ".local").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="verify-", dir=ROOT / ".local") as work:
        check(args.blender, Path(work).resolve(), args.benchmark)
