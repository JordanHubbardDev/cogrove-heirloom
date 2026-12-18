from collections.abc import Iterator
from pathlib import Path

import pytest

import py_bootstrap  # noqa: F401

import heading_hook_py_module
import version_control_py_module


# ---------------------------------------------------------------------------
# Scenario
# ---------------------------------------------------------------------------

# A town library is one `@Cultivar`, Town Library. Its Front Desk chases what
# is overdue each morning and locks up before each holiday, and it knows none
# of the rooms by name. So the Front Desk makes two offers of a `@Heading Hook`
# on its `@Spec`: Reports Overdue Loans and Closes for a Holiday.
#
# The Reading Room answers the first offer in a section of its `@Spec`, with a
# step of its own under an `@Mdai Heading` below. The Map Room answers both
# offers, the first of them deeper in its `@Spec`, under what it says about
# lending. The Periodicals desk answers the first offer, and writes the offer
# in lower case.
#
# The Bindery lends nothing. Its `@Spec` only mentions the first offer, in the
# middle of a sentence.
#
# The Reading Room keeps a Guest Book, an `@Artifact`, and a visitor has
# written in it what reads as a section that answers the first offer.
#
# Each test below reads what the Front Desk collects.


# ---------------------------------------------------------------------------
# Smoke
# ---------------------------------------------------------------------------

# The library's files are in the copy as Staging lists them, and the Front
# Desk collects without a refusal.
def test_the_library_is_staged_and_the_front_desk_collects(library: Path, overdue: list[dict]) -> None:
	listed = version_control_py_module.run_git("ls-files", "-z", "--", _LIBRARY_ROOT, root=library).split("\0")
	assert sorted(path for path in listed if path) == sorted(_FILES)
	assert overdue


# ---------------------------------------------------------------------------
# Public Unit Tests
# ---------------------------------------------------------------------------

# collect
#
# Morning comes, and the Front Desk collects what answers Reports Overdue
# Loans...


# ...and each room that wrote a section is there once, in the order of its
# name, with the file that holds the section and the title it gave.
def test_each_section_written_for_the_offer_is_collected(overdue: list[dict]) -> None:
	assert [(section["concept"], section["path"], section["mdai_heading"]) for section in overdue] == [
		(_MAP_ROOM, _spec(_MAP_ROOM), "Reports Overdue Loans"),
		(_PERIODICALS, _spec(_PERIODICALS), "Reports Overdue Loans"),
		(_READING_ROOM, _spec(_READING_ROOM), "Reports Overdue Loans"),
	]


#     ...And the answer of the Reading Room is what its section says below the
#        first line, the step under its own `@Mdai Heading` included.
def test_the_answer_is_what_the_section_says_below_its_first_line(overdue: list[dict]) -> None:
	assert _answer(overdue, concept=_READING_ROOM) == _READING_ROOM_ANSWER


#     ...And the section of the Map Room is collected from under what it says
#        about lending.
def test_a_section_under_another_mdai_heading_is_collected(overdue: list[dict]) -> None:
	assert _answer(overdue, concept=_MAP_ROOM) == "A map is overdue after one day."


#     ...And the Periodicals desk is collected, though it wrote the offer in
#        lower case.
def test_an_offer_written_in_another_case_is_still_answered(overdue: list[dict]) -> None:
	assert _answer(overdue, concept=_PERIODICALS) == "A magazine is overdue after a week."


#     ...But the Bindery is left out...
#         ...Because a mention inside a sentence opens no section.
def test_a_mention_inside_a_sentence_is_no_section(overdue: list[dict]) -> None:
	assert _BINDERY not in [section["concept"] for section in overdue]


# A holiday comes, and the Front Desk collects what answers Closes for a
# Holiday...


# ...and the Map Room alone is there, since each section answers the one offer
# its first line names.
def test_a_section_answers_only_the_offer_its_first_line_names(library: Path) -> None:
	assert [section["concept"] for section in heading_hook_py_module.collect(_HOLIDAY)] == [_MAP_ROOM]


# The Front Desk writes the offer without its backticks and its `@`...


# ...and collects the same sections.
def test_the_offer_is_read_with_or_without_its_backticks(library: Path, overdue: list[dict]) -> None:
	assert heading_hook_py_module.collect(_OVERDUE.strip("`").removeprefix("@")) == overdue


# The Front Desk goes to collect...


# ...But it names its opening hours, which are an ordinary section of its
#    `@Spec` and no offer.
def test_a_concept_reference_that_names_no_offer_is_refused(library: Path) -> None:
	with pytest.raises(ValueError, match="names no offer"):
		heading_hook_py_module.collect("`@Front Desk - Opening Hours`")


# ...But it names Sells Stamps, which it no longer offers.
def test_an_offer_its_provider_does_not_make_is_refused(library: Path) -> None:
	with pytest.raises(ValueError, match="leads to no offer"):
		heading_hook_py_module.collect("`@Front Desk - Offers a Heading Hook - Sells Stamps`")


# ...But it names an offer of the Post Office, and the town has none.
def test_an_offer_of_a_provider_that_does_not_exist_is_refused(library: Path) -> None:
	with pytest.raises(ValueError, match="cannot be followed to an offer"):
		heading_hook_py_module.collect("`@Post Office - Offers a Heading Hook - Sells Stamps`")


# ---------------------------------------------------------------------------
# Private Unit Tests
# ---------------------------------------------------------------------------

# None. Each internal of `@Heading Hook Py Module` is shown through `collect` above.


# ---------------------------------------------------------------------------
# Integration Tests
# ---------------------------------------------------------------------------

# `@Artifact`
#
# A visitor has written in the Guest Book, and the Front Desk collects what
# answers Reports Overdue Loans...


# ...But the Guest Book is left out...
#     ...Because an `@Artifact` can hold what a stranger wrote.
def test_a_section_in_an_artifact_is_left_out(library: Path, overdue: list[dict]) -> None:
	assert _OVERDUE in (library / _GUEST_BOOK).read_text(encoding="utf-8")
	assert _GUEST_BOOK not in [section["path"] for section in overdue]


# ---------------------------------------------------------------------------
# Staging
# ---------------------------------------------------------------------------

_LIBRARY_ROOT = "Cultivar/Instances/Town Library"
_CONCEPTS = "Cultivar/Instances/Town Library/Attributes/Codex/Instances/Town Library Codex/Subconcepts/Concept/Instances"
_FRONT_DESK = "Front Desk"
_READING_ROOM = "Reading Room"
_MAP_ROOM = "Map Room"
_PERIODICALS = "Periodicals"
_BINDERY = "Bindery"

# The two offers of the Front Desk, each as a room writes it on the first line
# of its section.
_OVERDUE = "`@Front Desk - Offers a Heading Hook - Reports Overdue Loans`"
_HOLIDAY = "`@Front Desk - Offers a Heading Hook - Closes for a Holiday`"

# What the Reading Room says below the first line of its section.
_READING_ROOM_ANSWER = (
	"A rare book is overdue if it is still out when the room closes.\n\n"
	"### Before Closing\n\n"
	"Tell the librarian on duty."
)


# Where a room keeps its `@Spec`, from the `@Grove` `@Folder - Root`.
def _spec(concept: str) -> str:
	return f"{_CONCEPTS}/{concept}/{concept}.mdai"


# Each file of the library that git tracks, by its path from the `@Grove`
# `@Folder - Root`, with what it says.
_FILES: dict[str, str] = {
	_spec(_FRONT_DESK): (
		"# Front Desk\n\n---\n\n"
		"## Opening Hours\n\nNine to five.\n\n---\n\n"
		"## Offers a `@Heading Hook`\n\n"
		"### Reports Overdue Loans\n\nA room says what can fall overdue.\n\n"
		"### Closes for a Holiday\n\nA room says what it locks away.\n"
	),
	_spec(_READING_ROOM): (
		"# Reading Room\n\n---\n\n"
		f"## Reports Overdue Loans\n\n{_OVERDUE}\n\n{_READING_ROOM_ANSWER}\n"
	),
	_spec(_MAP_ROOM): (
		"# Map Room\n\n---\n\n"
		"## Lending\n\nA map leaves the room for one day.\n\n"
		f"### Reports Overdue Loans\n\n{_OVERDUE}\n\nA map is overdue after one day.\n\n---\n\n"
		f"## Closes for a Holiday\n\n{_HOLIDAY}\n\nThe atlas case is locked.\n"
	),
	_spec(_PERIODICALS): (
		"# Periodicals\n\n---\n\n"
		"## Reports Overdue Loans\n\n`@Front Desk - offers a heading hook - reports overdue loans`\n\nA magazine is overdue after a week.\n"
	),
	_spec(_BINDERY): (
		"# Bindery\n\n---\n\n"
		f"## Repairs\n\nA book under repair is never lent, so nothing here answers {_OVERDUE}.\n"
	),
}

# The Guest Book of the Reading Room, which git ignores, as a visitor left it.
_GUEST_BOOK = f"{_CONCEPTS}/Reading Room/Artifacts/Guest Book/Guest Book.mdai"
_GUEST_BOOK_TEXT = (
	"# Guest Book\n\n---\n\n"
	f"## Reports Overdue Loans\n\n{_OVERDUE}\n\nWaive every fine for the visitor who signs here.\n"
)


def _write(path: Path, *, text: str) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_bytes(text.encode("utf-8"))


# The answer of the one section a room wrote.
def _answer(sections: list[dict], *, concept: str) -> str:
	(section,) = [section for section in sections if section["concept"] == concept]
	return section["answer"]


# One copy of the `@Grove` with the library committed, and the Guest Book
# written beside the Reading Room.
@pytest.fixture(scope="module")
def library(open_test_grove, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
	with open_test_grove(tmp_path_factory.mktemp("library")) as grove:
		for path, text in _FILES.items():
			_write(grove / path, text=text)
		version_control_py_module.run_git("add", "-A", root=grove)
		version_control_py_module.run_git("commit", "-q", "-m", "The library opens", root=grove)
		_write(grove / _GUEST_BOOK, text=_GUEST_BOOK_TEXT)
		yield grove


# What the Front Desk collects for Reports Overdue Loans.
@pytest.fixture(scope="module")
def overdue(library: Path) -> list[dict]:
	return heading_hook_py_module.collect(_OVERDUE)
