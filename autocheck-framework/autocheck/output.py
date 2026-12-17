from enum import StrEnum

from pydantic import BaseModel

HiveFieldContentDict = dict[str, int | str]


class ResponseType(StrEnum):
    """A response type Hive accepts in output.json.

    These mirror Hive's own ``AssignmentResponseType``. ``Comment`` is the only status-neutral
    one: ``Assignment.recalculate_status`` recomputes from the last *non-Comment* response, so
    a Comment delivers text to the thread without moving the assignment anywhere.
    """

    Comment = "Comment"
    AutoCheck = "AutoCheck"
    Done = "Done"
    Redo = "Redo"

    @property
    def decisiveness(self) -> int:
        """How decisive this response is, for the max() the framework aggregates with."""
        return _DECISIVENESS[self]

    # All four comparisons are defined deliberately. Defining only __lt__ does not work here:
    # max() compares with >, StrEnum inherits str.__gt__, and 'AutoCheck' < 'Done' < 'Redo'
    # happens to hold lexicographically too -- so the intended ordering was never consulted and
    # nothing looked wrong. 'Comment' sorts after 'AutoCheck', which is where that coincidence
    # ends. The parameter is typed str because that is what str declares; narrowing it would
    # break substitutability.
    def __lt__(self, other: str) -> bool:
        return self.decisiveness < _rank(other)

    def __le__(self, other: str) -> bool:
        return self.decisiveness <= _rank(other)

    def __gt__(self, other: str) -> bool:
        return self.decisiveness > _rank(other)

    def __ge__(self, other: str) -> bool:
        return self.decisiveness >= _rank(other)


_DECISIVENESS = {
    ResponseType.Comment: -1,
    ResponseType.AutoCheck: 0,
    ResponseType.Done: 1,
    ResponseType.Redo: 2,
}


def _rank(value: str) -> int:
    """Return how decisive a response type is, by name."""
    return _DECISIVENESS[ResponseType(value)]

class AutocheckOutput(BaseModel):
    type: ResponseType
    segel_only: bool = True
    hide_checker_name: bool = True
    contents: list[HiveFieldContentDict] = []
