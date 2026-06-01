"""
monads.py — Maybe and Either Monad Implementations
====================================================
Both Maybe and Either are functors (they support map()).
Both are monads (they support bind() / flat_map()).
No bare try/except blocks anywhere in the pipeline — errors
are values carried inside Either.
"""

from __future__ import annotations
from typing import TypeVar, Callable, Generic, Any

A = TypeVar("A")
B = TypeVar("B")


# ─────────────────────────────────────────────
#  MAYBE MONAD  (also known as Optional)
#  Wraps a value that might be None / missing.
#  Two variants: Just(value)  |  Nothing
# ─────────────────────────────────────────────

class Maybe(Generic[A]):
    """
    Base class for the Maybe monad.
    Represents a computation that might produce no result.
    """

    def map(self, func: Callable[[A], B]) -> "Maybe[B]":
        """Apply func to the inner value if it exists (Functor)."""
        raise NotImplementedError

    def bind(self, func: Callable[[A], "Maybe[B]"]) -> "Maybe[B]":
        """Chain a Maybe-returning function (Monad / flat_map)."""
        raise NotImplementedError

    def get_or_else(self, default: A) -> A:
        """Return inner value or a default if Nothing."""
        raise NotImplementedError

    def is_nothing(self) -> bool:
        raise NotImplementedError

    @staticmethod
    def of(value: Any) -> "Maybe":
        """Wrap a value: None / NaN / empty-string → Nothing, else → Just."""
        if value is None:
            return Nothing()
        if isinstance(value, float) and value != value:   # NaN check
            return Nothing()
        if isinstance(value, str) and value.strip() == "":
            return Nothing()
        return Just(value)


class Just(Maybe[A]):
    """Maybe variant that holds a real value."""

    def __init__(self, value: A):
        self._value = value

    def map(self, func: Callable[[A], B]) -> Maybe[B]:
        return Maybe.of(func(self._value))

    def bind(self, func: Callable[[A], Maybe[B]]) -> Maybe[B]:
        return func(self._value)

    def get_or_else(self, default: A) -> A:
        return self._value

    def is_nothing(self) -> bool:
        return False

    def __repr__(self) -> str:
        return f"Just({self._value!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Just) and self._value == other._value


class Nothing(Maybe):
    """Maybe variant representing the absence of a value."""

    def map(self, func):
        return self

    def bind(self, func):
        return self

    def get_or_else(self, default):
        return default

    def is_nothing(self) -> bool:
        return True

    def __repr__(self) -> str:
        return "Nothing"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Nothing)


# ─────────────────────────────────────────────
#  EITHER MONAD  (also known as Result)
#  Two variants: Right(value) = success
#                Left(error)  = failure
# ─────────────────────────────────────────────

class Either(Generic[A]):
    """
    Base class for the Either monad.
    Represents a computation that can succeed (Right) or fail (Left).
    """

    def map(self, func: Callable[[A], B]) -> "Either[B]":
        raise NotImplementedError

    def bind(self, func: Callable[[A], "Either[B]"]) -> "Either[B]":
        raise NotImplementedError

    def get_or_else(self, default: A) -> A:
        raise NotImplementedError

    def is_left(self) -> bool:
        raise NotImplementedError

    def is_right(self) -> bool:
        return not self.is_left()

    @staticmethod
    def try_apply(func: Callable, *args, **kwargs) -> "Either":
        """
        Lift a potentially-throwing function into Either.
        This replaces bare try/except blocks throughout the codebase.
        """
        try:
            return Right(func(*args, **kwargs))
        except Exception as exc:
            return Left(str(exc))


class Right(Either[A]):
    """Either variant representing a successful computation."""

    def __init__(self, value: A):
        self._value = value

    def map(self, func: Callable[[A], B]) -> Either[B]:
        return Either.try_apply(func, self._value)

    def bind(self, func: Callable[[A], Either[B]]) -> Either[B]:
        return func(self._value)

    def get_or_else(self, default: A) -> A:
        return self._value

    def is_left(self) -> bool:
        return False

    def __repr__(self) -> str:
        return f"Right({self._value!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Right) and self._value == other._value


class Left(Either):
    """Either variant representing a failed computation."""

    def __init__(self, error: str):
        self._error = error

    def map(self, func):
        return self

    def bind(self, func):
        return self

    def get_or_else(self, default):
        return default

    def is_left(self) -> bool:
        return True

    @property
    def error(self) -> str:
        return self._error

    def __repr__(self) -> str:
        return f"Left({self._error!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Left) and self._error == other._error


# ── Demo / self-test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Chained .map() on Maybe
    result = (
        Maybe.of("  Turkey  ")
        .map(str.strip)
        .map(str.upper)
        .map(lambda s: f"Country: {s}")
    )
    print(result)    # Just('Country: TURKEY')

    missing = Maybe.of(None).map(str.strip).map(str.upper)
    print(missing)   # Nothing

    # Chained .map() on Either
    ok = Right(1000).map(lambda x: x * 2).map(lambda x: x + 7)
    print(ok)        # Right(2007)

    fail = Left("bad data").map(lambda x: x * 2).map(lambda x: x + 7)
    print(fail)      # Left('bad data')

    # try_apply wrapping a dangerous call
    safe = Either.try_apply(lambda: 10 / 0)
    print(safe)      # Left('division by zero')
