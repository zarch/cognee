"""
Basic Python constructs - test current MCP compatibility
"""

# Basic imports
import os
import sys
from typing import List, Dict, Optional
import numpy as np
import pandas as pd
from collections import defaultdict


# Basic functions
def simple_function():
    """Simple function with no parameters."""
    return "Hello, World!"


def function_with_parameters(name: str, age: int) -> str:
    """Function with type hints."""
    return f"{name} is {age} years old"


def function_with_return_type() -> List[str]:
    """Function with return type annotation."""
    return ["item1", "item2", "item3"]


# Basic classes
class SimpleClass:
    """Simple class with no inheritance."""

    def __init__(self, value: str):
        self.value = value

    def get_value(self) -> str:
        return self.value


class ClassWithMethods:
    """Class with multiple methods."""

    def __init__(self):
        self.data = []

    def add_item(self, item) -> None:
        self.data.append(item)

    def get_items(self) -> List:
        return self.data.copy()

    def clear_items(self) -> None:
        self.data.clear()


# Module-level variables
CONSTANT_VALUE = "constant"
config_dict = {"key": "value"}


# Basic class with inheritance
class ExtendedClass(SimpleClass):
    """Class inheriting from SimpleClass."""

    def __init__(self, value: str, extra: str):
        super().__init__(value)
        self.extra = extra

    def get_all(self) -> str:
        return f"{self.value} + {self.extra}"
