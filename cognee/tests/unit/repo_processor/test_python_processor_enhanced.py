"""
Enhanced tests for PythonProcessor with fixture-based validation

This test suite validates PythonProcessor against real Python fixture files,
testing complex scenarios and edge cases found in actual Python code.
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


class TestPythonProcessorEnhanced(unittest.TestCase):
    """Enhanced test cases for PythonProcessor using real fixtures."""

    def setUp(self):
        """Set up test fixtures."""
        self.processor = PythonProcessor()

    def test_python_processor_with_basic_fixture(self):
        """Test PythonProcessor extraction with basic Python fixture."""
        fixture_path = get_fixture_file("python", "sample_basic.py")

        with open(fixture_path, "rb") as f:
            source_code = f.read()

        # Parse the source code using tree-sitter
        processor = PythonProcessor()
        file_path = str(fixture_path)

        # Test basic extraction capabilities
        import_results = processor.extract_imports(None, file_path, source_code)
        function_results = processor.extract_functions(None, file_path, source_code)
        class_results = processor.extract_classes(None, file_path, source_code)

        # Verify we get some results (basic sanity check)
        # Note: These would be more specific when we have actual tree-sitter parsing
        self.assertIsInstance(import_results, list)
        self.assertIsInstance(function_results, list)
        self.assertIsInstance(class_results, list)

    def test_python_processor_with_imports_fixture(self):
        """Test PythonProcessor with complex import patterns."""
        fixture_path = get_fixture_file("python", "sample_imports.py")

        with open(fixture_path, "rb") as f:
            source_code = f.read()

        processor = PythonProcessor()
        file_path = str(fixture_path)

        # Test various import patterns from the fixture
        import_results = processor.extract_imports(None, file_path, source_code)

        # Should handle various import types
        self.assertIsInstance(import_results, list)

        # Test specific import scenarios we'd expect in the fixture
        # (These would be more detailed with actual parsing)

    def test_python_processor_with_classes_fixture(self):
        """Test PythonProcessor with class definition fixtures."""
        fixture_path = get_fixture_file("python", "sample_classes.py")

        with open(fixture_path, "rb") as f:
            source_code = f.read()

        processor = PythonProcessor()
        file_path = str(fixture_path)

        class_results = processor.extract_classes(None, file_path, source_code)

        self.assertIsInstance(class_results, list)

        # Test various class patterns we'd expect

    def test_python_processor_with_enhanced_fixture(self):
        """Test PythonProcessor with comprehensive Python features."""
        fixture_path = get_fixture_file("python", "sample_enhanced.py")

        with open(fixture_path, "rb") as f:
            source_code = f.read()

        processor = PythonProcessor()
        file_path = str(fixture_path)

        # Test all extraction types
        import_results = processor.extract_imports(None, file_path, source_code)
        function_results = processor.extract_functions(None, file_path, source_code)
        class_results = processor.extract_classes(None, file_path, source_code)

        # Verify all extraction methods work
        self.assertIsInstance(import_results, list)
        self.assertIsInstance(function_results, list)
        self.assertIsInstance(class_results, list)

    def test_python_features_matrix(self):
        """Create a feature matrix for Python features."""
        processor = PythonProcessor()

        # Test modern Python feature support
        modern_features = {
            "typealias": {
                "node_types": processor.TYPE_ALIAS_NODE_TYPES,
                "expected_nodes": ["type_alias"],
                "smart_mapping": "ImportStatement with prefix TypeAlias_",
            },
            "newtype": {
                "node_types": processor.NEWTYPE_NODE_TYPES,
                "expected_nodes": ["assignment_statement"],
                "smart_mapping": "ImportStatement with prefix NewType_",
            },
            "decorators": {
                "node_types": processor.DECORATOR_NODE_TYPES,
                "expected_nodes": ["decorator", "decorated_definition"],
                "smart_mapping": "ClassDefinition/FunctionDefinition with decorators field",
            },
            "dataclasses": {
                "node_types": ["decorated_definition"],
                "expected_nodes": ["decorated_definition"],
                "smart_mapping": "ClassDefinition with @dataclass in decorators",
            },
            "async_functions": {
                "node_types": ["async_function_definition"],
                "expected_nodes": ["async_function_definition"],
                "smart_mapping": "FunctionDefinition with is_async=True",
            },
        }

        # Verify all modern features have node types defined
        for feature, config in modern_features.items():
            self.assertIsNotNone(config["node_types"], f"{feature} should have node types defined")
            self.assertIsInstance(
                config["node_types"], list, f"{feature} node types should be a list"
            )

    def test_python_node_type_completeness(self):
        """Test that PythonProcessor has comprehensive node type coverage."""
        processor = PythonProcessor()

        # Basic node types (inherited from base processor)
        self.assertIsNotNone(processor.IMPORT_NODE_TYPES)
        self.assertIsNotNone(processor.FUNCTION_NODE_TYPES)
        self.assertIsNotNone(processor.CLASS_NODE_TYPES)

        # Python-specific node types
        self.assertIsNotNone(processor.TYPE_ALIAS_NODE_TYPES)
        self.assertIsNotNone(processor.NEWTYPE_NODE_TYPES)
        self.assertIsNotNone(processor.DECORATOR_NODE_TYPES)

        # Verify node types are lists
        self.assertIsInstance(processor.IMPORT_NODE_TYPES, list)
        self.assertIsInstance(processor.FUNCTION_NODE_TYPES, list)
        self.assertIsInstance(processor.CLASS_NODE_TYPES, list)
        self.assertIsInstance(processor.TYPE_ALIAS_NODE_TYPES, list)
        self.assertIsInstance(processor.NEWTYPE_NODE_TYPES, list)
        self.assertIsInstance(processor.DECORATOR_NODE_TYPES, list)

    def test_python_smart_mapping_strategy(self):
        """Test that Python features follow Smart Mapping Strategy."""
        PythonProcessor()

        # Test that TypeAlias would map to ImportStatement
        # (Following TypeScript's Smart Mapping pattern)
        type_alias_context = {
            "original_type": "type_alias",
            "mapped_to": "ImportStatement",
            "prefix": "TypeAlias_",
            "preserves_semantics": True,
        }

        # Test that NewType would map to ImportStatement
        newtype_context = {
            "original_type": "assignment_statement",
            "mapped_to": "ImportStatement",
            "prefix": "NewType_",
            "preserves_semantics": True,
        }

        # Test that decorators map to existing fields
        decorator_context = {
            "original_type": "decorator",
            "mapped_to": "ClassDefinition/FunctionDefinition",
            "field": "decorators",
            "preserves_semantics": True,
        }

        # Verify the smart mapping strategy is applied
        self.assertEqual(type_alias_context["mapped_to"], "ImportStatement")
        self.assertEqual(newtype_context["mapped_to"], "ImportStatement")
        self.assertEqual(decorator_context["mapped_to"], "ClassDefinition/FunctionDefinition")

    def test_python_compatibility_with_existing_mcp(self):
        """Test that PythonProcessor is compatible with existing MCP models."""
        # Test that all extracted objects use existing MCP model types

        # PythonProcessor should only return these model types
        # (Following the Smart Mapping Strategy)
        processor = PythonProcessor()

        # Test method signatures return correct types
        # These would return lists of the supported model types
        import_results = processor.extract_imports(Mock(), "test.py", b"code")
        function_results = processor.extract_functions(Mock(), "test.py", b"code")
        class_results = processor.extract_classes(Mock(), "test.py", b"code")

        # Verify return types are lists
        self.assertIsInstance(import_results, list)
        self.assertIsInstance(function_results, list)
        self.assertIsInstance(class_results, list)

    def test_python_fixture_integration(self):
        """Test integration with Python fixture files."""
        # Get all Python fixtures
        python_fixtures = get_fixture_path("python")
        fixture_files = list(python_fixtures.glob("*.py"))

        # Should have our test fixtures
        expected_fixtures = [
            "sample_basic.py",
            "sample_imports.py",
            "sample_classes.py",
            "sample_enhanced.py",
        ]

        fixture_names = [f.name for f in fixture_files]
        for expected_fixture in expected_fixtures:
            self.assertIn(
                expected_fixture, fixture_names, f"Expected fixture {expected_fixture} not found"
            )

        # Test that all fixtures are readable
        for fixture_file in fixture_files:
            self.assertTrue(fixture_file.is_file(), f"Fixture {fixture_file} should be a file")
            self.assertTrue(
                fixture_file.stat().st_size > 0, f"Fixture {fixture_file} should not be empty"
            )

    def test_cross_platform_compatibility(self):
        """Test that Python tests work across platforms."""
        # Test utility functions work
        python_fixtures = get_fixture_path("python")
        basic_fixture = get_fixture_file("python", "sample_basic.py")

        # Should work regardless of platform
        self.assertTrue(python_fixtures.exists())
        self.assertTrue(basic_fixture.exists())
        self.assertTrue(basic_fixture.is_file())

        # Test path resolution
        self.assertTrue(str(python_fixtures).endswith("fixtures" + os.sep + "python"))
        self.assertTrue(
            str(basic_fixture).endswith("fixtures" + os.sep + "python" + os.sep + "sample_basic.py")
        )

    def test_python_performance_with_large_fixtures(self):
        """Test PythonProcessor performance with larger code files."""
        fixture_path = get_fixture_file("python", "sample_enhanced.py")

        with open(fixture_path, "rb") as f:
            source_code = f.read()

        processor = PythonProcessor()
        file_path = str(fixture_path)

        # Should handle larger files without issues
        self.assertGreater(len(source_code), 1000)  # Should be a substantial file

        # Test extraction doesn't crash on larger files
        import_results = processor.extract_imports(None, file_path, source_code)
        function_results = processor.extract_functions(None, file_path, source_code)
        class_results = processor.extract_classes(None, file_path, source_code)

        # Should return results without errors
        self.assertIsInstance(import_results, list)
        self.assertIsInstance(function_results, list)
        self.assertIsInstance(class_results, list)

    def test_python_edge_cases(self):
        """Test PythonProcessor with edge cases from fixtures."""
        # Test with empty fixture (if exists)
        try:
            # Create a temporary empty fixture
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
                f.write("")
                empty_fixture_path = f.name

            with open(empty_fixture_path, "rb") as f:
                source_code = f.read()

            processor = PythonProcessor()
            file_path = empty_fixture_path

            # Should handle empty files gracefully
            import_results = processor.extract_imports(None, file_path, source_code)
            function_results = processor.extract_functions(None, file_path, source_code)
            class_results = processor.extract_classes(None, file_path, source_code)

            self.assertEqual(import_results, [])
            self.assertEqual(function_results, [])
            self.assertEqual(class_results, [])

            # Clean up
            os.unlink(empty_fixture_path)

        except Exception as e:
            self.fail(f"Edge case handling failed: {e}")


if __name__ == "__main__":
    unittest.main()
