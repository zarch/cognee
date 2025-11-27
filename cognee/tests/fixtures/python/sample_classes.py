"""
Python classes and objects module - test class-related features
"""

from typing import List, Dict, Optional, Any, Union, TypeVar, Generic
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, IntEnum, Flag, auto


# Basic classes
class SimpleClass:
    """Basic class without inheritance."""

    def __init__(self, name: str):
        self.name = name

    def get_name(self) -> str:
        return self.name


class ClassWithMethods:
    """Class with various method types."""

    def __init__(self, value: int):
        self.value = value

    def instance_method(self) -> str:
        """Instance method."""
        return f"instance method: {self.value}"

    @classmethod
    def class_method(cls, multiplier: int) -> int:
        """Class method."""
        return multiplier * 10

    @staticmethod
    def static_method(x: int, y: int) -> int:
        """Static method."""
        return x + y


# Inheritance examples
class BaseClass:
    """Base class for inheritance."""

    def __init__(self, base_value: str):
        self.base_value = base_value

    def base_method(self) -> str:
        return f"base: {self.base_value}"


class DerivedClass(BaseClass):
    """Class inheriting from BaseClass."""

    def __init__(self, base_value: str, derived_value: int):
        super().__init__(base_value)
        self.derived_value = derived_value

    def derived_method(self) -> str:
        return f"derived: {self.derived_value}, {self.base_method()}"


class MultipleInheritance(DerivedClass, ClassWithMethods):
    """Class with multiple inheritance."""

    def __init__(self, base_value: str, derived_value: int, method_value: int):
        DerivedClass.__init__(self, base_value, derived_value)
        ClassWithMethods.__init__(self, method_value)

    def combined_method(self) -> str:
        return f"combined: {self.derived_value} + {self.value}"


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

    def description(self) -> str:
        """Non-abstract method."""
        return "This is a shape"


class Circle(Shape):
    """Circle implementation."""

    def __init__(self, radius: float):
        self.radius = radius

    def area(self) -> float:
        return 3.14159 * self.radius**2

    def perimeter(self) -> float:
        return 2 * 3.14159 * self.radius


class Rectangle(Shape):
    """Rectangle implementation."""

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
    salary: float = 50000.0

    def __post_init__(self):
        if self.age < 18:
            raise ValueError("Employee must be at least 18 years old")


@dataclass(frozen=True)
class ImmutablePoint:
    """Frozen dataclass."""

    x: float
    y: float


@dataclass
class ComplexData:
    """Dataclass with complex types."""

    items: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Union[str, int, float]] = field(default_factory=dict)
    tags: set = field(default_factory=set)


# Enums
class Color(Enum):
    """Basic enum."""

    RED = "red"
    GREEN = "green"
    BLUE = "blue"


class Priority(IntEnum):
    """Integer enum."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class Permission(Flag):
    """Flag enum."""

    READ = auto()
    WRITE = auto()
    EXECUTE = auto()
    ADMIN = READ | WRITE | EXECUTE


# Property decorators
class PropertyExample:
    """Class demonstrating properties."""

    def __init__(self, initial_value: float):
        self._value = initial_value
        self._read_only = "cannot change"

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

    @property
    def computed(self) -> str:
        """Computed property."""
        return f"computed: {self._value * 2}"


# Generic classes
T = TypeVar("T")


class Container(Generic[T]):
    """Generic container."""

    def __init__(self, items: List[T]):
        self.items = items

    def add(self, item: T) -> None:
        self.items.append(item)

    def get_items(self) -> List[T]:
        return self.items.copy()

    def find_first(self, predicate) -> Optional[T]:
        for item in self.items:
            if predicate(item):
                return item
        return None


class Pair(Generic[T, U]):
    """Generic pair with two types."""

    def __init__(self, first: T, second: U):
        self.first = first
        self.second = U

    def swap(self) -> "Pair[U, T]":
        return Pair(self.second, self.first)


# Metaclasses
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

    def increment(self) -> int:
        self.value += 1
        return self.value


# Class with special methods
class SpecialMethods:
    """Class demonstrating special methods."""

    def __init__(self, data: Dict[str, Any]):
        self.data = data

    def __str__(self) -> str:
        return f"SpecialMethods({len(self.data)} items)"

    def __repr__(self) -> str:
        return f"SpecialMethods(data={self.data})"

    def __len__(self) -> int:
        return len(self.data)

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.data[key] = value

    def __contains__(self, key: str) -> bool:
        return key in self.data

    def __iter__(self):
        return iter(self.data.items())

    def __call__(self, prefix: str = "result") -> Dict[str, Any]:
        return {f"{prefix}_{k}": v for k, v in self.data.items()}


# Class with descriptors
class ValidatedAttribute:
    """Descriptor for validated attributes."""

    def __init__(self, name: str, validator: callable, default=None):
        self.name = name
        self.validator = validator
        self.default = default

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return obj.__dict__.get(self.name, self.default)

    def __set__(self, obj, value):
        if not self.validator(value):
            raise ValueError(f"Invalid value for {self.name}: {value}")
        obj.__dict__[self.name] = value


class ValidatedPerson:
    """Class using descriptors."""

    name = ValidatedAttribute("name", lambda x: isinstance(x, str) and len(x) > 0)
    age = ValidatedAttribute("age", lambda x: isinstance(x, int) and 0 <= x <= 150)
    email = ValidatedAttribute("email", lambda x: isinstance(x, str) and "@" in x, default="")


# Nested classes
class OuterClass:
    """Class with nested classes."""

    def __init__(self, outer_value: str):
        self.outer_value = outer_value

    class InnerClass:
        """Nested class."""

        def __init__(self, inner_value: int):
            self.inner_value = inner_value

    class NestedGeneric(Generic[T]):
        """Nested generic class."""

        def __init__(self, value: T):
            self.value = value


# Mixin classes
class JsonMixin:
    """Mixin for JSON serialization."""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        for key, value in self.__dict__.items():
            if hasattr(value, "to_dict"):
                result[key] = value.to_dict()
            else:
                result[key] = value
        return result

    def from_dict(self, data: Dict[str, Any]) -> "JsonMixin":
        """Load from dictionary."""
        for key, value in data.items():
            setattr(self, key, value)
        return self


class LogMixin:
    """Mixin for logging."""

    def log(self, message: str) -> None:
        """Simple logging."""
        print(f"[{self.__class__.__name__}] {message}")


class CompleteClass(JsonMixin, LogMixin):
    """Class using multiple mixins."""

    def __init__(self, name: str, data: Dict[str, Any]):
        self.name = name
        self.data = data

    def process(self) -> Dict[str, Any]:
        self.log(f"Processing {self.name}")
        return self.to_dict()
