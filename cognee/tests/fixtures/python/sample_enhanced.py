"""
Enhanced Python features - test MCP compatibility limits
"""

from typing import (
    List,
    Dict,
    Optional,
    Union,
    Callable,
    Any,
    TypeVar,
    Generic,
    Protocol,
    Type,
    Tuple,
    Set,
    FrozenSet,
    Sequence,
    Mapping,
    MutableMapping,
)
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, IntEnum, Flag, auto
from functools import wraps
import contextlib

# Type aliases - Python 3.12+ syntax (most compatible)
type Vector = list[float]
type Matrix = list[list[float]]
type DictStrAny = dict[str, Any]
type FuncType = Callable[[int], str]

# Type aliases with imports
from collections.abc import Sequence

type ConnectionOptions = dict[str, str]
type Address = tuple[str, int]
type Server = tuple[Address, ConnectionOptions]

# Type aliases using typing.TypeAlias (older Python versions)
from typing import TypeAlias as TypingTypeAlias

VectorTyped: TypingTypeAlias = list[float]
MatrixTyped: TypingTypeAlias = list[list[float]]
UserIdType: TypingTypeAlias = str

# Type aliases with complex types
type ComplexDict = dict[str, Union[List[int], Dict[str, float], Callable[[], str]]]
type NestedGeneric = list[dict[str, Optional[list[tuple[int, str]]]]]
type NumberSet = set[int]
type FrozenStringSet = frozenset[str]

# Type aliases for function signatures
type StringProcessor = Callable[[str], str]
type DataTransformer = Callable[[Dict[str, Any]], Dict[str, Any]]
type AsyncFunction = Callable[[str, int], Awaitable[str]]

# NewType examples (for nominal typing)
from typing import NewType

UserId = NewType("UserId", int)
ProductId = NewType("ProductId", str)
Email = NewType("Email", str)
Score = NewType("Score", float)

# Type variables and generics
T = TypeVar("T")
U = TypeVar("U", bound="BaseClass")
V = TypeVar("V", int, str)  # Constrained type variable


# Functions using type aliases
def scale(scalar: float, vector: Vector) -> Vector:
    """Function using type alias."""
    return [scalar * num for num in vector]


def broadcast_message(message: str, servers: Sequence[Server]) -> None:
    """Function using complex type aliases."""
    print(f"Broadcasting '{message}' to {len(servers)} servers")


def get_user_name(user_id: UserId) -> str:
    """Function using NewType."""
    return f"User-{user_id}"


def process_user_data(user_id: UserId, email: Email, score: Score) -> Dict[str, Any]:
    """Function combining NewType and type aliases."""
    return {"user_id": user_id, "email": email, "score": score, "processed": True}


# Test functions
def test_type_aliases():
    """Test functions with type aliases."""
    # Type alias usage
    new_vector = scale(2.0, [1.0, -4.2, 5.4])

    # NewType usage
    UserId(524313)
    get_user_name(UserId(42351))

    # Complex type alias usage
    address_server = (("localhost", 8080), {"timeout": "30", "protocol": "http"})
    broadcast_message("Hello", [address_server])

    return new_vector


class GenericContainer(Generic[T]):
    """Generic class using TypeVar."""

    def __init__(self, items: List[T]):
        self.items = items

    def get_items(self) -> List[T]:
        return self.items


class BoundedGeneric(Generic[U]):
    """Generic with bounded TypeVar."""

    def __init__(self, item: U):
        self.item = item


# Enums for testing
class Color(Enum):
    """Basic enum."""

    RED = 1
    GREEN = 2
    BLUE = 3


class Status(IntEnum):
    """Integer enum."""

    PENDING = 1
    RUNNING = 2
    COMPLETED = 3
    FAILED = 4


class Permission(Flag):
    """Flag enum."""

    READ = auto()
    WRITE = auto()
    EXECUTE = auto()


# Protocols - may not be supported by current MCP
class Drawable(Protocol):
    """Protocol defining drawing interface."""

    def draw(self) -> None: ...

    def area(self) -> float: ...


class Serializable(Protocol):
    """Protocol for serialization."""

    def to_dict(self) -> Dict[str, Any]: ...


# Abstract base classes
class Shape(ABC):
    """Abstract base class."""

    @abstractmethod
    def area(self) -> float:
        """Calculate area."""
        pass

    @abstractmethod
    def perimeter(self) -> float:
        """Calculate perimeter."""
        pass


class Rectangle(Shape):
    """Concrete implementation of Shape."""

    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height

    def area(self) -> float:
        return self.width * self.height

    def perimeter(self) -> float:
        return 2 * (self.width + self.height)


# Dataclasses
@dataclass
class Person:
    """Simple dataclass."""

    name: str
    age: int
    email: Optional[str] = None


@dataclass
class Employee(Person):
    """Dataclass with inheritance."""

    employee_id: int
    department: str
    skills: List[str] = field(default_factory=list)


# Decorators
def timing_decorator(func: Callable) -> Callable:
    """Simple timing decorator."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        import time

        start = time.time()
        result = func(*args, **kwargs)
        print(f"Function {func.__name__} took {time.time() - start:.4f} seconds")
        return result

    return wrapper


def retry(max_attempts: int = 3):
    """Decorator factory with parameters."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    if attempts >= max_attempts:
                        raise e
            return None

        return wrapper

    return decorator


# Classes with decorators
@timing_decorator
@retry(max_attempts=5)
def process_data(data: List[str]) -> Dict[str, int]:
    """Function with multiple decorators."""
    return {item: len(item) for item in data}


# Context managers
class DatabaseConnection:
    """Custom context manager."""

    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.connection = None

    def __enter__(self):
        print(f"Connecting to {self.connection_string}")
        self.connection = "connected"
        return self.connection

    def __exit__(self, exc_type, exc_val, exc_tb):
        print("Closing connection")
        self.connection = None


# Metaclass example
class SingletonMeta(type):
    """Singleton metaclass."""

    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class SingletonClass(metaclass=SingletonMeta):
    """Class using singleton metaclass."""

    def __init__(self):
        self.value = 0


# Class with static methods and class methods
class UtilityClass:
    """Class with static and class methods."""

    @staticmethod
    def static_method(x: int, y: int) -> int:
        return x + y

    @classmethod
    def class_method(cls, multiplier: int) -> int:
        return multiplier * 10

    def instance_method(self) -> str:
        return f"Instance method called with value: {getattr(self, 'value', 'default')}"


# Property decorators
class PropertyExample:
    """Class demonstrating property decorators."""

    def __init__(self, initial_value: float):
        self._value = initial_value
        self._read_only = "read-only"

    @property
    def value(self) -> float:
        """Get value with validation."""
        return self._value

    @value.setter
    def value(self, new_value: float):
        """Set value with validation."""
        if new_value < 0:
            raise ValueError("Value must be non-negative")
        self._value = new_value

    @property
    def read_only(self) -> str:
        """Read-only property."""
        return self._read_only


# Complex imports
from typing_extensions import ParamSpec, Concatenate
from abc import ABCMeta
from concurrent.futures import ThreadPoolExecutor
import asyncio

# ParamSpec (Python 3.10+)
P = ParamSpec("P")


async def async_function(data: List[str]) -> Dict[str, int]:
    """Async function."""
    await asyncio.sleep(0.1)  # Simulate async work
    return {item: len(item) for item in data}


# Generator functions
def number_generator(limit: int):
    """Generator function."""
    for i in range(limit):
        yield i * 2


def complex_generator():
    """Yield from example."""
    yield from number_generator(10)
    yield from ["final", "values"]


# Lambda and higher-order functions
def apply_operation(values: List[int], operation: Callable[[int], int]) -> List[int]:
    """Apply operation to all values."""
    return [operation(value) for value in values]


# Module-level complex types
ComplexDict = Dict[str, Union[List[int], Dict[str, float], Callable[[], str]]]
NestedGeneric = List[Dict[str, Optional[List[Tuple[int, str]]]]]
