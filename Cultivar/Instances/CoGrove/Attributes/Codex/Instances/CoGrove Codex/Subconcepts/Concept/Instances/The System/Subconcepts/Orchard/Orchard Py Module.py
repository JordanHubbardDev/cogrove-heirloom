from pathlib import Path

import py_lib_py_module
import grove_version_control_py_module


# No third-party imports. `@Check a Grove` reads this on a `@Grove` with nothing
# installed.

HEIRLOOM_GROVE = "heirloom_grove"
INSIDE_GROVES = "inside_groves"
NO_ORCHARD = "no_orchard"

# Each `@Heirloom - Channel`: the `@Main Branch` for each `@Release`, or the
# `@Staging Branch` for each `@Landing`.
HEIRLOOM_CHANNELS = (
	grove_version_control_py_module.MAIN_BRANCH,
	grove_version_control_py_module.STAGING_BRANCH,
)

# The two root files that make every other file of a `@Grove` importable.
GROVE_MARKERS = ("py_entry.py", "py_bootstrap.py")

_HEIRLOOM_FOLDER = "Heirloom"
_GROVES_FOLDER = "Groves"


def is_grove(folder: Path) -> bool:
	return all((folder / marker).is_file() for marker in GROVE_MARKERS)


def _place(folder: Path) -> tuple[str, Path | None]:
	# Read from where the folder sits, so a folder not yet made has a place.
	if folder.name == _HEIRLOOM_FOLDER and (folder.parent / _GROVES_FOLDER).is_dir():
		return HEIRLOOM_GROVE, folder.parent
	groves = folder.parent
	if groves.name == _GROVES_FOLDER and (groves.parent / _HEIRLOOM_FOLDER).is_dir():
		return INSIDE_GROVES, groves.parent
	return NO_ORCHARD, None


def orchard_place(*, root: Path | None = None) -> tuple[str, Path | None]:
	# A `@Work Grove` answers as the `@Grove` it sits in does.
	return _place(py_lib_py_module.primary_grove_folder(root=root))


def orchard_of(folder: Path) -> Path | None:
	return _place(folder.resolve())[1]


def heirloom_folder(orchard: Path) -> Path:
	return orchard / _HEIRLOOM_FOLDER


def orchard_groves(orchard: Path) -> list[Path]:
	folders = [heirloom_folder(orchard), *sorted((orchard / _GROVES_FOLDER).iterdir())]
	return [folder for folder in folders if is_grove(folder)]
