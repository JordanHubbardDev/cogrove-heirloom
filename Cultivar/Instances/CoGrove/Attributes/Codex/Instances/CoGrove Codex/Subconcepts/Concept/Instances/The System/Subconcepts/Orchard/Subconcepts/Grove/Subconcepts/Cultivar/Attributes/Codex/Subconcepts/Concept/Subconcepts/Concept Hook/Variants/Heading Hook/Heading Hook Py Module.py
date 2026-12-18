from collections.abc import Iterator

import py_bootstrap

import concept_reference_py_module
import py_lib_py_module
import system_probe_py_module
from mdai_file_py_module import MDAI_SUFFIX, MdaiError, MdaiFile, MdaiHeadingNode


# The `@Mdai Heading` each offer sits under (`@Heading Hook Standard - Offering a Heading Hook`),
# as a `@Concept Reference` names it.
_OFFERS = "Offers a Heading Hook"

# An offer as its `@Concept Reference` names it: the stem of the `@Concept Hook - Provider`,
# then the path to the offer below it.
_Offer = tuple[str, tuple[str, ...]]


# An `@Mdai Heading` is matched without its case or the spaces around it, as `@Mdai Linter` matches one.
def _key(mdai_heading: str) -> str:
	return mdai_heading.strip().casefold()


def _split(name: str) -> _Offer:
	stem, mdai_heading_path = concept_reference_py_module.split_mdai_heading_path(name)
	return stem, tuple(_key(mdai_heading) for mdai_heading in mdai_heading_path)


def _offer(heading_hook: str) -> _Offer:
	name = heading_hook.strip().strip("`").removeprefix("@")
	stem, mdai_heading_path = _split(name)
	if len(mdai_heading_path) != 2 or mdai_heading_path[0] != _key(_OFFERS):
		raise ValueError(f"{name!r} names no offer, which is written as <Provider> - {_OFFERS} - <Name>")
	try:
		offered = MdaiFile.read_concept_reference(name, required=False)
	except MdaiError as exc:
		raise ValueError(f"{name!r} cannot be followed to an offer: {exc}") from None
	if offered is None:
		raise ValueError(f"{name!r} leads to no offer on the `@Spec` of {stem!r}")
	return stem, mdai_heading_path


# The offer a line answers, where the line is one `@Concept Reference` and nothing else.
def _answered(line: str) -> _Offer | None:
	match = concept_reference_py_module.CONCEPT_REFERENCE_RE.fullmatch(line.strip())
	return _split(match.group(1)) if match is not None else None


def _sections(mdai_heading_node: MdaiHeadingNode, *, offer: _Offer) -> Iterator[MdaiHeadingNode]:
	lines = mdai_heading_node.mdai_heading_body_text_lines
	if lines and _answered(lines[0]) == offer:
		yield mdai_heading_node
	for child in mdai_heading_node.mdai_headings:
		yield from _sections(child, offer=offer)


# What a section says below its first line, each `@Mdai Heading` under it included.
def _answer(mdai_heading_node: MdaiHeadingNode) -> str:
	lines = mdai_heading_node.mdai_heading_body_lines
	first = next(index for index, line in enumerate(lines) if line.strip())
	return "\n".join(lines[first + 1:]).strip()


def collect(heading_hook: str) -> list[dict]:
	offer = _offer(heading_hook)
	mention = f"@{offer[0]} - "
	sections: list[dict] = []
	for system_probe_record in system_probe_py_module.probe_system(filetype=[MDAI_SUFFIX])["system_probe_records"]:
		path = system_probe_record["path"]
		# `@Heading Hook Standard - Collecting - An Artifact Is Left Out`. A file that could
		# not be classified has no `@Concept` to answer for its section.
		if system_probe_record["concept"] is None or py_lib_py_module.is_artifact_path(path):
			continue
		text = (py_bootstrap.GROVE_FOLDER_ROOT / path).read_text(encoding="utf-8")
		# The parse decides; the substring only spares every other file a parse.
		if mention not in text:
			continue
		for mdai_body_section in MdaiFile.from_text(text).mdai_body_sections:
			for mdai_heading_node in _sections(mdai_body_section, offer=offer):
				sections.append({
					"concept": system_probe_record["concept"],
					"path": path,
					"mdai_heading": mdai_heading_node.mdai_heading,
					"answer": _answer(mdai_heading_node),
				})
	return sorted(sections, key=lambda section: (section["concept"].casefold(), section["path"]))
