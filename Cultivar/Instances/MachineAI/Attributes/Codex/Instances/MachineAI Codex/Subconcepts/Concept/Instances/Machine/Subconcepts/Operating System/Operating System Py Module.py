import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from platform import freedesktop_os_release, release as platform_release

from concept_py_module import Concept
from mdai_file_py_module import MdaiFile, MdaiKeyLine


NO_SYSTEM_DETECTED = "no `@Operating System` `@Instance` matches this `@Machine`"
# What a `@Machine` goes by where no `@Instance` matches it: the family `@The System` is
# built for.
_NEAREST = "Unix OS"


class OperatingSystemError(RuntimeError):
	pass


@dataclass(frozen=True)
class SystemRecord:
	name: str
	detection: tuple[MdaiKeyLine, ...]
	amends: str | None
	text: str


def system_records() -> list[SystemRecord]:
	home = Concept.parse(value="Operating System")
	folder = home.collector("Instances")
	if not folder.is_dir():
		return []
	records: list[SystemRecord] = []
	for child in sorted(folder.iterdir()):
		spec = child / f"{child.name}.mdai"
		if not spec.is_file():
			continue
		text = spec.read_text(encoding="utf-8")
		doc = MdaiFile.from_text(text)
		records.append(
			SystemRecord(
				name=child.name,
				detection=doc.key_block("Detection", required=False) or (),
				amends=doc.base_stem,
				text=text,
			)
		)
	return records


def release_fields() -> dict[str, str]:
	# The release file is a Linux convention, and an `@Operating System` without one has no field.
	try:
		return freedesktop_os_release()
	except OSError:
		return {}


def kernel_release() -> str:
	# What `uname -r` prints. It reads the same to every process, where a job cron
	# starts holds none of the variables a login session is given.
	return platform_release()


def _holds(
	test: MdaiKeyLine,
	*,
	environ: Mapping[str, str],
	platform: str,
	release: Mapping[str, str],
	kernel: str,
) -> bool:
	kind, value = test.key, test.value
	if kind == "env":
		found = environ.get(value)
		return found is not None and str(found).strip() != ""
	if kind == "platform":
		return platform == value
	if kind == "release" and "=" in value:
		key, _, wanted = value.partition("=")
		return release.get(key.strip()) == wanted.strip()
	if kind == "kernel" and value:
		return value.casefold() in kernel.casefold()
	written = f"{kind} {value}".rstrip()
	raise ValueError(f"unknown detection test {written!r}")


def resolve_systems(
	records: list[SystemRecord],
	*,
	environ: Mapping[str, str],
	platform: str,
	release: Mapping[str, str],
	kernel: str,
) -> tuple[list[SystemRecord], list[str]]:
	warnings: list[str] = []
	matched: list[SystemRecord] = []
	for record in records:
		# An `@Operating System` `@Instance` with no test is reached only through one that amends it.
		if not record.detection:
			continue
		try:
			holds = all(
				_holds(
					test,
					environ=environ,
					platform=platform,
					release=release,
					kernel=kernel,
				)
				for test in record.detection
			)
		except ValueError as exc:
			warnings.append(f"{record.name}: {exc}")
			continue
		if holds:
			matched.append(record)
	by_name = {record.name: record for record in records}
	carried: list[SystemRecord] = []
	for record in matched:
		step: SystemRecord | None = record
		while step is not None and step not in carried:
			carried.append(step)
			step = by_name.get(step.amends) if step.amends else None
	if not matched:
		warnings.append(NO_SYSTEM_DETECTED)
	return carried, warnings


def this_system() -> str:
	carried, _ = resolve_systems(
		system_records(),
		environ=os.environ,
		platform=sys.platform,
		release=release_fields(),
		kernel=kernel_release(),
	)
	# The one no other amends: on WSL, `@WSL OS` and not the `@Ubuntu OS` it runs.
	amended = {record.amends for record in carried}
	return next((record.name for record in carried if record.name not in amended), _NEAREST)


def way_here[Way](ways: Mapping[str, Way | None], *, job: str) -> Way:
	system = this_system()
	way = ways.get(system)
	if way is None:
		raise OperatingSystemError(f"`@{system}` has no way to {job}")
	return way
