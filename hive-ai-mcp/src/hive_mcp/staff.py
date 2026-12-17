"""Name-free staff and Hanich-number mentorship summaries."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from hive_mcp.identity import HANICH_CLEARANCE, Identity
from hive_mcp.service import HiveReadClient

CLEARANCE_NAMES = {1: "Hanich", 2: "Checker", 3: "Segel", 5: "Admin"}
SERVICE_ACCOUNT_USERNAMES: frozenset[str] = frozenset()
TOP_CHECKERS_SHOWN = 5


class AccountNotFoundError(LookupError):
    """Raised when an account id cannot be found."""


@dataclass(frozen=True, slots=True)
class Person:
    """A roster entry containing internal ids, course number, and clearance-derived data."""

    id: int
    clearance: int
    mentor_id: int | None
    given_name: str | None = None
    number: int | None = None

    @property
    def clearance_name(self) -> str:
        """Return Hive's word for this clearance level -- a role, never an identity."""
        return CLEARANCE_NAMES.get(self.clearance, f"clearance {self.clearance}")

    @property
    def is_service_account(self) -> bool:
        """Whether this account is a bot; at clearance 2 we cannot tell, so nobody is."""
        return False

    @property
    def is_hanich(self) -> bool:
        """Whether this account is a student rather than a staff member."""
        return self.clearance == HANICH_CLEARANCE

    @property
    def label(self) -> str:
        """Render this person the only way callers are allowed to see them."""
        return Identity(id=self.id, clearance=self.clearance, given_name=self.given_name, number=self.number).label


@dataclass(frozen=True, slots=True)
class Roster:
    """Everyone the MCP can see, reduced to safe fields and mentorship links."""

    people: tuple[Person, ...]

    @property
    def by_id(self) -> dict[int, Person]:
        """Index the roster by Hive id."""
        return {person.id: person for person in self.people}

    @property
    def hanichim(self) -> tuple[Person, ...]:
        """Return only the students."""
        return tuple(person for person in self.people if person.is_hanich)

    def mentees_of(self, mentor_id: int) -> tuple[Person, ...]:
        """Return the hanichim formally assigned to one mentor, in number order."""
        return tuple(
            sorted(
                (person for person in self.hanichim if person.mentor_id == mentor_id),
                key=lambda person: person.number if person.number is not None else person.id,
            )
        )

    @property
    def unassigned(self) -> tuple[Person, ...]:
        """Return hanichim whose mentor is unset or points outside the visible roster."""
        known = self.by_id
        return tuple(
            sorted(
                (
                    person
                    for person in self.hanichim
                    if person.mentor_id is None or person.mentor_id not in known
                ),
                key=lambda person: person.number if person.number is not None else person.id,
            )
        )

    @property
    def mentors(self) -> tuple[Person, ...]:
        """Return every mentor, busiest first."""
        counts = Counter(person.mentor_id for person in self.hanichim if person.mentor_id is not None)
        found = [self.by_id[mentor_id] for mentor_id in counts if mentor_id in self.by_id]
        return tuple(sorted(found, key=lambda person: (-counts[person.id], person.id)))


def _integer(value: object) -> int | None:
    return value if type(value) is int else None


def _text(value: object) -> str | None:
    """Accept the client's injected given name, ignoring anything that is not a real string."""
    return value if isinstance(value, str) and value else None


def build_roster(users: Iterable[Mapping[str, object]]) -> Roster:
    """Turn clearance-2 user records into an id-only roster."""
    people = tuple(
        Person(
            id=user_id,
            clearance=_integer(user.get("clearance")) or 0,
            mentor_id=_integer(user.get("mentor")),
            given_name=_text(user.get("given_name")),
            number=_integer(user.get("number")),
        )
        for user in users
        if (user_id := _integer(user.get("id"))) is not None
    )
    return Roster(people=people)


class HiveStaffService:
    """Answer mentorship questions using ids and staff given names only."""

    def __init__(self, client: HiveReadClient) -> None:
        """Create a staff service over a read-only Hive client."""
        self._client = client
        self._roster: Roster | None = None

    def roster(self) -> Roster:
        """Fetch the roster once and reuse it for the life of this service."""
        if self._roster is None:
            self._roster = build_roster(self._client.get_collection("management_users_list"))
        return self._roster

    def _person(self, person_id: int) -> Person:
        person = self.roster().by_id.get(person_id)
        if person is None:
            msg = f"No account with id {person_id}"
            raise AccountNotFoundError(msg)
        return person

    def find_mentor(self, hanich_number: int) -> str:
        """Report the mentor formally assigned to one hanich, and who else they mentor."""
        roster = self.roster()
        matches = [person for person in roster.hanichim if person.number == hanich_number]
        if len(matches) != 1:
            msg = f"No unique hanich with number {hanich_number}"
            raise AccountNotFoundError(msg)
        person = matches[0]
        lines = [f"# Mentor of hanich #{hanich_number}", ""]
        mentor = roster.by_id.get(person.mentor_id) if person.mentor_id is not None else None
        if mentor is None:
            return "\n".join([*lines, "**Unassigned** — no mentor is assigned in Hive."])
        siblings = [other for other in roster.mentees_of(mentor.id) if other.id != person.id]
        also = ", ".join(other.label for other in siblings) if siblings else "nobody else"
        return "\n".join(
            [
                *lines,
                f"- Mentor: **{mentor.label}**",
                f"- Mentor's clearance: {mentor.clearance_name}",
                f"- Also mentors: {also}",
            ]
        )

    def list_mentees(self, staff_id: int) -> str:
        """List the hanichim assigned to one staff member."""
        person = self._person(staff_id)
        if person.is_hanich:
            # The argument is an opaque id, so the caller cannot tell a hanich from a staff member
            # by looking at it. Saying so beats silently reporting that a hanich mentors nobody.
            msg = f"Account id {staff_id} is a hanich, not a staff member"
            raise AccountNotFoundError(msg)
        mentees = self.roster().mentees_of(person.id)
        lines = [f"# Mentees of {person.label}", "", f"- Clearance: {person.clearance_name}", ""]
        if not mentees:
            return "\n".join([*lines, "No hanichim are assigned to this account."])
        lines += [f"{len(mentees)} hanich(im) assigned:", "", "| Hanich # |", "|---:|"]
        lines.extend(f"| {mentee.number} |" for mentee in mentees)
        return "\n".join(lines)

    def mentorship_map(self) -> str:
        """Summarize who mentors whom across the whole visible roster."""
        roster = self.roster()
        mentors = roster.mentors
        assigned = len(roster.hanichim) - len(roster.unassigned)
        lines = [
            "# Mentorship map",
            "",
            f"{len(roster.hanichim)} hanich(im): {assigned} assigned to "
            f"{len(mentors)} mentor(s), {len(roster.unassigned)} unassigned.",
            "",
        ]
        if mentors:
            lines += ["| Mentor | Clearance | Mentees | Hanich #s |", "|---|---|---:|---|"]
            for mentor in mentors:
                mentees = roster.mentees_of(mentor.id)
                numbers = ", ".join(str(mentee.number) for mentee in mentees)
                lines.append(f"| {mentor.label} | {mentor.clearance_name} | {len(mentees)} | {numbers} |")
        if roster.unassigned:
            lines += [
                "",
                f"## Unassigned ({len(roster.unassigned)})",
                "",
                *[person.label for person in roster.unassigned],
            ]
        return "\n".join(lines)


def summarize_actual_checkers(
    responses: Iterable[Mapping[str, object]],
    roster: Roster,
    *,
    limit: int = TOP_CHECKERS_SHOWN,
) -> tuple[tuple[Person, int], ...]:
    """Rank the staff who actually responded to a hanich's work, busiest first.

    This is deliberately distinct from the formally assigned mentor: the two are frequently
    different people, and answering one question with the other is misleading.
    """
    counts: Counter[int] = Counter()
    people = roster.by_id
    for response in responses:
        author_id = _integer(response.get("user"))
        author = people.get(author_id) if author_id is not None else None
        if author is None or author.is_hanich or author.is_service_account:
            continue
        counts[author.id] += 1
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
    return tuple((people[author_id], count) for author_id, count in ranked)


def format_checkers(ranked: Sequence[tuple[Person, int]]) -> str:
    """Render ranked checkers as one line, or say plainly that there are none."""
    if not ranked:
        return "no human staff member has responded to their work yet"
    return ", ".join(f"{person.label} ({count})" for person, count in ranked)


__all__ = [
    "CLEARANCE_NAMES",
    "SERVICE_ACCOUNT_USERNAMES",
    "AccountNotFoundError",
    "HiveStaffService",
    "Person",
    "Roster",
    "build_roster",
    "format_checkers",
    "summarize_actual_checkers",
]
