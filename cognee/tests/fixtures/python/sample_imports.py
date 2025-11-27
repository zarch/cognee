"""
Python imports module - test various import patterns
"""

# Standard library imports
import os
import sys
import json
from typing import List, Dict, Optional, Union, Any
from collections import defaultdict, Counter
from pathlib import Path

# Third-party imports
import numpy as np
import pandas as pd
import requests
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split

# Relative imports (would work in actual package)
# from .local_module import LocalClass
# from ..parent_module import parent_function

# Alias imports
import numpy as numpy_alias
from pandas import DataFrame as DF
from typing import Dict as TypingDict

# Multiple imports from same module
from typing import Callable, TypeVar, Generic
from dataclasses import dataclass, field
from enum import Enum, IntEnum, Flag

# Star imports (should be handled carefully)
from math import *
from random import random, choice, randint

# Conditional imports
try:
    import torch

    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    torch = None

# Dynamic imports
import importlib

json_module = importlib.import_module("json")

# Import with statement for context managers
from contextlib import contextmanager, suppress

# Type checking imports
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing_extensions import ParamSpec
    from dataclasses import Field

# Import specific items with fallback
try:
    from typing_extensions import ParamSpec, Concatenate
except ImportError:
    try:
        from typing import ParamSpec, Concatenate
    except ImportError:
        ParamSpec = None
        Concatenate = None

# Protocol imports
from typing import Protocol, runtime_checkable

# Abstract base class imports
from abc import ABC, abstractmethod, ABCMeta

# Functional imports
from functools import wraps, partial, lru_cache
from operator import itemgetter, attrgetter

# Threading and async imports
import threading
import asyncio
from concurrent.futures import ThreadPoolExecutor, Future

# Logging imports
import logging
from logging import getLogger, basicConfig

# Testing imports (would be in test files)
import unittest
import pytest
from unittest.mock import Mock, patch

# Module re-export pattern
__all__ = ["imported_function", "ImportedClass", "IMPORTED_CONSTANT"]


# Define items for re-export
def imported_function():
    return "imported"


class ImportedClass:
    pass


IMPORTED_CONSTANT = 42

# Import all for re-export with filtering
from datetime import datetime, date, time

__all__.extend(["datetime", "date", "time"])
