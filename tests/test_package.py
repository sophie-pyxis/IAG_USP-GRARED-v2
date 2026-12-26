"""Prove that the installed package is complete and stays on this computer.

What it does: builds the wheel, runs it from a folder of its own, and blocks the network.
Who calls it: pytest, on every push.
What it returns: nothing; a missing data file or a call to the network stops the CI.

    source -> wheel -> unpacked in an empty folder -> reduce the example with sockets blocked
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Runs the build and the package in their own processes.
import subprocess

# The Python of the tests.
import sys

# A wheel is a zip file.
import zipfile

# Paths work the same on all systems.
from pathlib import Path

# The repository is the folder above tests/.
ROOT = Path(__file__).resolve().parents[1]
# A program that fails as soon as anything opens a connection, and says where the package came from.
OFFLINE = """
import socket, sys
def refuse(*_a, **_k): raise RuntimeError("the network was used")
socket.socket.connect = socket.create_connection = socket.getaddrinfo = refuse
sys.path.insert(0, sys.argv[1])
import grared, grared.cli
assert grared.__file__.startswith(sys.argv[1]), grared.__file__
sys.exit(grared.cli.main(sys.argv[2:]))
"""


# People install a wheel, not a folder of sources.
def test_the_wheel_works_alone_and_offline(tmp_path: Path) -> None:
    """The unpacked wheel reduces the example without sources and without network."""
    # Built without isolation, so that the build needs no network either.
    build = [sys.executable, "-m", "pip", "wheel", "--quiet", "--no-deps", "--no-build-isolation"]
    # Build into the folder of the test; a copy of the sources keeps the repository clean.
    source = tmp_path / "source"
    # setuptools writes into the source folder, so it gets its own.
    source.mkdir()
    # Only what the build needs.
    for name in ("pyproject.toml", "README.md", "LICENSE", "THIRD_PARTY_LICENSES.txt"):
        # Bytes, so that line ends stay the same.
        (source / name).write_bytes((ROOT / name).read_bytes())
    # The package with its data.
    for path in (ROOT / "src" / "grared").rglob("*"):
        # Compiled files of the tests do not belong in a wheel.
        if path.is_file() and "__pycache__" not in path.parts:
            # The same place under the new folder.
            target = source / path.relative_to(ROOT)
            # Folders come before files.
            target.parent.mkdir(parents=True, exist_ok=True)
            # Then the file.
            target.write_bytes(path.read_bytes())
    # The build prints its reason when it fails.
    subprocess.run([*build, "--wheel-dir", str(tmp_path), str(source)], check=True, capture_output=True)
    # Exactly one wheel.
    (wheel,) = tmp_path.glob("*.whl")
    # An empty folder of its own.
    alone = tmp_path / "alone"
    # Unpacking is what an install does.
    with zipfile.ZipFile(wheel) as archive:
        # All files of the wheel.
        archive.extractall(alone)
        # The licence of the tide code must travel with the code.
        assert any(name.endswith("THIRD_PARTY_LICENSES.txt") for name in archive.namelist())
    # The command of the README.
    words = [str(ROOT / "examples" / "survey.csv"), "--meter", "965", "--base-gravity", "978789.852", "--utc-offset=-3"]
    # The program above, started with its folder and the words of the command.
    command = [sys.executable, "-c", OFFLINE, str(alone), *words]
    # The working folder holds no sources, so only the wheel can answer.
    done = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=False)
    # The summit is in the table.
    assert "-135.4224" in done.stdout, done.stderr
