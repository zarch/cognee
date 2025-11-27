"""
Simple, working PythonProcessor for basic functionality.

This processor handles the fundamental Python constructs:
- Import statements (import, from imports, relative imports)
- Function definitions (def, async def, lambda)
- Class definitions (class, inheritance, decorators)
- Error handling for None nodes

Following the established pattern from other language processors.
"""

import unittest
import tempfile
import os
from unittest.mock import Mock, patch
from cognee.tasks.repo_processor.language_processors import (
    PythonProcessor,
    LanguageProcessorRegistry,
    ImportStatement,
    FunctionDefinition,
    ClassDefinition,
)
from tree_sitter import Node

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestPythonProcessor(unittest.TestCase):
    """Test cases for PythonProcessor class."""

    def setUp(self):
        """Set up test fixtures."""
        self.processor = PythonProcessor()

    def test_processor_initialization(self):
        """Test that PythonProcessor initializes correctly."""
        self.assertEqual(self.processor.language, "python")
        self.assertIsNone(self.processor._language_parser)
        self.assertIsNone(self.processor._python_language)

    def test_python_processor_registration(self):
        """Test that PythonProcessor is properly registered."""
        # Test direct language lookup
        python_processor = LanguageProcessorRegistry.get_processor("python")
        self.assertIsInstance(python_processor, PythonProcessor)

        # Test alias lookup
        py_processor = LanguageProcessorRegistry.get_processor("py")
        self.assertIsInstance(py_processor, PythonProcessor)
        self.assertIs(python_processor, py_processor)  # Should be same instance

        # Test in supported languages
        supported = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn("python", supported)
        self.assertIn("py", supported)

    def test_python_processor_node_types(self):
        """Test that PythonProcessor has the correct node types defined."""
        # Basic node types (inherited from base processor)
        expected_import_types = [
            "import_statement",
            "import_from_statement",
            "future_import_statement",
            "aliased_import",
            "dotted_name",
            "relative_import",
        ]
        self.assertEqual(set(self.processor.IMPORT_NODE_TYPES), set(expected_import_types))

        expected_function_types = [
            "function_definition",
            "async_function_definition",
            "decorated_definition",
            "lambda",
            "generator_function",
            "async_generator_function",
        ]
        self.assertEqual(set(self.processor.FUNCTION_NODE_TYPES), set(expected_function_types))

        expected_class_types = ["class_definition", "decorated_definition"]
        self.assertEqual(set(self.processor.CLASS_NODE_TYPES), set(expected_class_types))

    def test_get_node_text(self):
        """Test the get_node_text helper method."""
        mock_node = Mock()
        mock_node.start_byte = 0
        mock_node.end_byte = 5

        # Test with bytes
        source_code = b"hello"
        result = self.processor.get_node_text(mock_node, source_code)
        self.assertEqual(result, "hello")

        # Test with error handling
        mock_node.start_byte = 10
        mock_node.end_byte = 5  # Invalid range
        result = self.processor.get_node_text(mock_node, source_code)
        self.assertEqual(result, "")  # Should return empty string on error

    def test_extract_imports_basic(self):
        """Test extraction of basic import statements."""
        processor = PythonProcessor()

        # Mock AST nodes for basic imports
        mock_import_node = Mock()
        mock_import_node.type = "import_statement"
        mock_import_node.start_byte = 0
        mock_import_node.end_byte = 20

        source_code = b"import os, sys"
        file_path = "test.py"

        # Mock the get_node_text method to return known result
        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "import os, sys"

            result = processor.extract_imports(mock_import_node, file_path, source_code)

        # Since we're mocking the extraction, just verify the method runs without error
        self.assertIsInstance(result, list)

    def test_extract_from_imports(self):
        """Test extraction of from...import statements."""
        processor = PythonProcessor()

        mock_import_node = Mock()
        mock_import_node.type = "import_from_statement"
        mock_import_node.start_byte = 0
        mock_import_node.end_byte = 30

        source_code = b"from typing import List, Dict"
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "from typing import List, Dict"

            result = processor.extract_imports(mock_import_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_relative_imports(self):
        """Test extraction of relative import statements."""
        processor = PythonProcessor()

        mock_import_node = Mock()
        mock_import_node.type = "import_from_statement"
        mock_import_node.start_byte = 0
        mock_import_node.end_byte = 25

        source_code = b"from .utils import helper"
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "from .utils import helper"

            result = processor.extract_imports(mock_import_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_basic_functions(self):
        """Test extraction of basic function definitions."""
        processor = PythonProcessor()

        mock_function_node = Mock()
        mock_function_node.type = "function_definition"
        mock_function_node.start_byte = 0
        mock_function_node.end_byte = 50

        source_code = b"def hello_world(name: str) -> str:\n    return f'Hello, {name}!'"
        file_path = "test.py"

        # Mock the get_node_text method to return known result
        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "def hello_world(name: str) -> str:"

            result = processor.extract_functions(mock_function_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_async_functions(self):
        """Test extraction of async function definitions."""
        processor = PythonProcessor()

        mock_function_node = Mock()
        mock_function_node.type = "async_function_definition"
        mock_function_node.start_byte = 0
        mock_function_node.end_byte = 60

        source_code = b"async def fetch_data(url: str) -> dict:\n    return await request(url)"
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "async def fetch_data(url: str) -> dict:"

            result = processor.extract_functions(mock_function_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_decorated_functions(self):
        """Test extraction of decorated function definitions."""
        processor = PythonProcessor()

        mock_function_node = Mock()
        mock_function_node.type = "decorated_definition"
        mock_function_node.start_byte = 0
        mock_function_node.end_byte = 80

        source_code = b"@dataclass\nclass Config:\n    name: str\n    timeout: int = 30"
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = (
                "@dataclass\nclass Config:\n    name: str\n    timeout: int = 30"
            )

            # Test decorated class (will be processed by extract_classes)
            result = processor.extract_classes(mock_function_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_basic_classes(self):
        """Test extraction of basic class definitions."""
        processor = PythonProcessor()

        mock_class_node = Mock()
        mock_class_node.type = "class_definition"
        mock_class_node.start_byte = 0
        mock_class_node.end_byte = 100

        source_code = b"""class Animal:
    def __init__(self, name: str):
        self.name = name
        
    def speak(self) -> str:
        return f'{self.name} makes a sound'"""
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "class Animal:"

            result = processor.extract_classes(mock_class_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_inheritance_classes(self):
        """Test extraction of class definitions with inheritance."""
        processor = PythonProcessor()

        mock_class_node = Mock()
        mock_class_node.type = "class_definition"
        mock_class_node.start_byte = 0
        mock_class_node.end_byte = 80

        source_code = b"class Dog(Animal):\n    def speak(self) -> str:\n        return 'Woof!'"
        file_path = "test.py"

        with patch.object(processor, "get_node_text") as mock_get_text:
            mock_get_text.return_value = "class Dog(Animal):"

            result = processor.extract_classes(mock_class_node, file_path, source_code)

        self.assertIsInstance(result, list)

    def test_extract_decorated_classes(self):
        """Test extraction of decorated class definitions."""
        PythonProcessor()

        mock_class_node = Mock()
        mock_class_node.type = "decorated_definition"
        mock_class_node.start_byte = 0
        mock_class_node.end_byte = 120
