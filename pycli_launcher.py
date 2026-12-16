"""``pycli`` console-script launcher — the one file a `@Grove` installs.

Installed once per `@Machine` by ``pip install --user .`` (non-editable):
pip copies this module into site-packages and binds the `@Command`
``pycli`` to ``main``. Nothing here names a `@Grove`. On every run the
launcher walks up from the current directory (or from ``-C <path>``)
to the nearest directory holding both ``py_entry.py`` and
``py_bootstrap.py`` — the way ``git`` finds the nearest ``.git``.
It runs the ``py_entry.py`` of that `@Grove` with its ``.venv`` Python
when that file exists, and with this process's Python otherwise. One
install serves every `@Grove` on the `@Machine` and survives any of them
moving.

The launcher only chooses which entry file and which Python to run.
It names no `@Py Script` and refuses nothing. Root authority stays with
``py_bootstrap.GROVE_FOLDER_ROOT`` inside the process it starts.
"""

import subprocess
import sys
from pathlib import Path

MARKERS = ("py_entry.py", "py_bootstrap.py")
USAGE = "usage: pycli [-C <path>] <py_cli_command> [args...]"


def venv_python(root: Path) -> Path | None:
	# Same path as `py_entry.py`. Duplicated because this file is copied
	# into site-packages and cannot import from a `@Grove`.
	candidate = root / ".venv/bin/python"
	return candidate if candidate.is_file() else None


def find_grove_folder_root(start: Path) -> Path | None:
	start = start.resolve()
	for candidate in (start, *start.parents):
		if all((candidate / marker).is_file() for marker in MARKERS):
			return candidate
	return None


def split_args(argv: list[str]) -> tuple[Path | None, list[str]]:
	# Only a leading `-C` belongs to the launcher; everything after it
	# names a `@Py Script` or a `@Py Service` and gives its arguments, and
	# is forwarded untouched.
	if len(argv) >= 2 and argv[0] == "-C":
		return Path(argv[1]), argv[2:]
	if argv and argv[0].startswith("-C") and len(argv[0]) > 2:
		return Path(argv[0][2:]), argv[1:]
	return None, argv


def main(argv: list[str] | None = None) -> int:
	args = list(sys.argv[1:] if argv is None else argv)
	start_arg, forwarded = split_args(args)
	start = Path.cwd() if start_arg is None else start_arg
	if start_arg is not None and not start.is_dir():
		print(f"pycli: -C {start_arg}: not a directory", file=sys.stderr)
		return 1
	root = find_grove_folder_root(start)
	if root is None:
		print(
			f"pycli: no `@Grove` found from {start.resolve()} upward "
			f"(looking for {' + '.join(MARKERS)}). "
			"Run inside a `@Grove`, or pass -C <path>.",
			file=sys.stderr,
		)
		print(USAGE, file=sys.stderr)
		return 1
	# `-C` mirrors git: whatever `pycli` runs is run as if started there.
	python = sys.executable
	venv = venv_python(root)
	if venv is not None:
		python = str(venv)
	completed = subprocess.run(
		[python, str(root / "py_entry.py"), *forwarded],
		cwd=str(start) if start_arg is not None else None,
	)
	return completed.returncode


if __name__ == "__main__":
	sys.exit(main())
