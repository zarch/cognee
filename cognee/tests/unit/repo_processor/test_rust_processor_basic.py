"""
Tests for RustProcessor implementation.

This test suite verifies that the RustProcessor correctly extracts:
- Use statements (including various forms)
- Function definitions (free functions and methods)
- Type definitions (structs, enums, traits)
- Error handling and edge cases
"""

import unittest
import pytest
from unittest.mock import Mock, patch
from cognee.tasks.repo_processor.language_processors import (
    RustProcessor,
    LanguageProcessorRegistry,
    ImportStatement,
    FunctionDefinition,
    ClassDefinition,
)
import asyncio
import tempfile
import os

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestRustProcessor(unittest.TestCase):
    """Test cases for RustProcessor class."""

    def setUp(self):
        """Set up test fixtures."""
        self.processor = RustProcessor()
        
        # Use utility function for cross-platform compatible path resolution
        try:
            rust_fixtures_dir = get_fixture_path('rust')
            # Rust files are in src/ subdirectory
            rust_src_dir = rust_fixtures_dir / 'src'
            self.test_rust_files = {
                "sample_basic": str(rust_src_dir / "sample_basic.rs"),
                "sample_use": str(rust_src_dir / "sample_use.rs"),
                "sample_types": str(rust_src_dir / "sample_types.rs"),
                "sample_impl": str(rust_src_dir / "sample_impl.rs"),
                "sample_complex": str(rust_src_dir / "sample_complex.rs"),
            }
        except FileNotFoundError as e:
            print(f"Warning: {e}")
            # Fallback to original paths
            self.test_rust_files = {
                "sample_basic": "cognee/tests/fixtures/rust/src/sample_basic.rs",
                "sample_use": "cognee/tests/fixtures/rust/src/sample_use.rs",
                "sample_types": "cognee/tests/fixtures/rust/src/sample_types.rs",
                "sample_impl": "cognee/tests/fixtures/rust/src/sample_impl.rs",
                "sample_complex": "cognee/tests/fixtures/rust/src/sample_complex.rs",
            }

    def test_processor_initialization(self):
        """Test RustProcessor initialization."""
        self.assertEqual(self.processor.language, "rust")
        self.assertIsNone(self.processor._language_parser)
        self.assertIsNone(self.processor._rust_language)

    def test_rust_processor_registration(self):
        """Test RustProcessor registration in LanguageProcessorRegistry."""
        processor = LanguageProcessorRegistry.get_processor("rust")
        self.assertIsInstance(processor, RustProcessor)

        # Test singleton behavior
        processor2 = LanguageProcessorRegistry.get_processor("rust")
        self.assertIs(processor, processor2)

    def test_rust_processor_available_in_supported_languages(self):
        """Test that rust is in supported languages list."""
        supported_languages = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn("rust", supported_languages)
        self.assertIn("go", supported_languages)

    def test_get_rust_parser_available(self):
        """Test successful Rust parser initialization."""
        with patch("tree_sitter_language_pack.get_language") as mock_get_language, \
             patch("tree_sitter_language_pack.get_parser") as mock_get_parser:
            
            # Mock tree-sitter components
            mock_language = Mock()
            mock_parser = Mock()
            mock_get_language.return_value = mock_language
            mock_get_parser.return_value = mock_parser

            parser = self.processor._get_rust_parser()

            self.assertIsNotNone(parser)
            mock_get_language.assert_called_once_with("rust")
            mock_get_parser.assert_called_once_with("rust")
            mock_parser.set_language.assert_called_once_with(mock_language)

    def test_get_rust_parser_unavailable(self):
        """Test Rust parser initialization when tree-sitter is unavailable."""
        with patch("tree_sitter_language_pack.get_language") as mock_get_language:
            mock_get_language.side_effect = ImportError("Tree-sitter Rust language pack not available")

            parser = self.processor._get_rust_parser()
            self.assertIsNone(parser)

    def test_extract_use_path(self):
        """Test use statement path extraction."""
        # Test simple use
        self.assertEqual(
            self.processor._extract_use_path("use std::collections::HashMap;"),
            "std::collections::HashMap",
        )

        # Test use with alias
        self.assertEqual(
            self.processor._extract_use_path("use std::io::Result as IoResult;"), "std::io::Result"
        )

        # Test use with comments
        self.assertEqual(
            self.processor._extract_use_path("use std::vec::Vec; // for vectors"), "std::vec::Vec"
        )

    def test_extract_use_alias(self):
        """Test use statement alias extraction."""
        # Test with alias
        self.assertEqual(
            self.processor._extract_use_alias("use std::io::Result as IoResult;"), "IoResult"
        )

        # Test wildcard alias
        self.assertEqual(self.processor._extract_use_alias("use std::io::*;"), "*")

        # Test wildcard with path
        self.assertEqual(self.processor._extract_use_alias("use std::collections::*;"), "*")

        # Test no alias
        self.assertEqual(self.processor._extract_use_alias("use std::collections::HashMap;"), "")

    def test_find_child_by_type(self):
        """Test finding child nodes by type."""
        # Create mock nodes with proper children attribute
        target_node = Mock(type="identifier")
        target_node.children = []
        
        other_node = Mock(type="other")
        other_node.children = []

        # Create parent with children
        parent = Mock(type="parent")
        parent.children = [other_node, target_node]

        # Test finding the target node
        found = self.processor._find_child_by_type(parent, "identifier")
        self.assertIs(found, target_node)

        # Test not finding a node
        not_found = self.processor._find_child_by_type(parent, "nonexistent")
        self.assertIsNone(not_found)

        # Test recursive search
        parent.children = []
        target_node.children = []
        parent.children = [target_node]
        
        found_deep = self.processor._find_child_by_type(parent, "identifier")
        self.assertIs(found_deep, target_node)

    def test_extract_imports_with_mock_node(self):
        """Test import extraction with mock AST nodes."""
        # Create mock node for use_declaration with proper children
        mock_node = Mock(type="use_declaration")
        mock_node.start_point = (1, 0)
        mock_node.end_point = (1, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []  # Empty children list

        mock_source = b"use std::collections::HashMap;"

        # Mock get_node_text
        with patch.object(
            self.processor, "get_node_text", return_value="use std::collections::HashMap;"
        ):
            imports = self.processor.extract_imports(mock_node, "test.rs", mock_source)

        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertIsInstance(import_stmt, ImportStatement)
        self.assertEqual(import_stmt.name, "HashMap")
        self.assertEqual(import_stmt.module, "std::collections::HashMap")

    def test_extract_functions_with_mock_node(self):
        """Test function extraction with mock AST nodes."""
        # Create mock node for function_item with proper children
        mock_node = Mock(type="function_item")
        mock_node.start_point = (1, 0)
        mock_node.end_point = (5, 10)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        
        # Mock identifier child
        mock_identifier = Mock(type="identifier")
        mock_identifier.children = []
        
        mock_node.children = [mock_identifier]

        mock_source = b"fn test_function() {}"

        # Mock get_node_text and _find_child_by_type
        with patch.object(self.processor, "get_node_text", return_value="test_function"):
            with patch.object(self.processor, "_find_child_by_type", return_value=mock_identifier):
                functions = self.processor.extract_functions(mock_node, "test.rs", mock_source)

        self.assertEqual(len(functions), 1)
        function_def = functions[0]
        self.assertIsInstance(function_def, FunctionDefinition)
        self.assertEqual(function_def.name, "test_function")

    def test_extract_classes_with_mock_node(self):
        """Test class extraction with mock AST nodes."""
        # Create mock node for struct_item with proper children
        mock_node = Mock(type="struct_item")
        mock_node.start_point = (1, 0)
        mock_node.end_point = (4, 10)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        
        # Mock identifier child
        mock_identifier = Mock(type="type_identifier")
        mock_identifier.children = []
        
        mock_node.children = [mock_identifier]

        mock_source = b"struct User { name: String }"

        # Mock get_node_text and _find_child_by_type
        with patch.object(self.processor, "get_node_text", return_value="User"):
            with patch.object(self.processor, "_find_child_by_type", return_value=mock_identifier):
                classes = self.processor.extract_classes(mock_node, "test.rs", mock_source)

        self.assertEqual(len(classes), 1)
        class_def = classes[0]
        self.assertIsInstance(class_def, ClassDefinition)
        self.assertEqual(class_def.name, "User")

    def test_extract_use_alias_edge_cases(self):
        """Test use statement alias extraction with edge cases."""
        # Test with whitespace around 'as'
        self.assertEqual(
            self.processor._extract_use_alias("use std::io::Result  as  IoResult ;"), "IoResult"
        )
        
        # Test with no alias and no wildcard
        self.assertEqual(
            self.processor._extract_use_alias("use std::path::Path;"), ""
        )
        
        # Test with complex path and wildcard
        self.assertEqual(
            self.processor._extract_use_alias("use std::collections::hash_map::*;"), "*"
        )

    def test_extract_use_path_edge_cases(self):
        """Test use statement path extraction with edge cases."""
        # Test with comments and whitespace
        self.assertEqual(
            self.processor._extract_use_path("use  std::io  ;  // for I/O"),
            "std::io"
        )
        
        # Test with nested modules
        self.assertEqual(
            self.processor._extract_use_path("use crate::module::submodule::Item;"),
            "crate::module::submodule::Item"
        )


class TestRustProcessorIntegration(unittest.TestCase):
    """Integration tests for RustProcessor with real Rust files."""

    def setUp(self):
        """Set up integration test fixtures."""
        self.processor = RustProcessor()

        # Use utility function for cross-platform compatible path resolution
        try:
            rust_fixtures_dir = get_fixture_path('rust')
            # Rust files are in src/ subdirectory
            rust_src_dir = rust_fixtures_dir / 'src'
            self.test_files = {
                "basic": str(rust_src_dir / "sample_basic.rs"),
                "use": str(rust_src_dir / "sample_use.rs"),
                "types": str(rust_src_dir / "sample_types.rs"),
                "impl": str(rust_src_dir / "sample_impl.rs"),
                "complex": str(rust_src_dir / "sample_complex.rs"),
            }
        except FileNotFoundError as e:
            print(f"Warning: {e}")
            # Fallback to original paths
            self.test_files = {
                "basic": "cognee/tests/fixtures/rust/src/sample_basic.rs",
                "use": "cognee/tests/fixtures/rust/src/sample_use.rs",
                "types": "cognee/tests/fixtures/rust/src/sample_types.rs",
                "impl": "cognee/tests/fixtures/rust/src/sample_impl.rs",
                "complex": "cognee/tests/fixtures/rust/src/sample_complex.rs",
            }

        for name, path in self.test_files.items():
            if not os.path.exists(path):
                self.skipTest(f"Test fixture {name} not found at {path}")

    def test_with_sample_rust_files(self):
        """Test RustProcessor with actual Rust files."""
        try:
            from tree_sitter_language_pack import get_language, get_parser

            rust_language = get_language("rust")
            parser = get_parser("rust")

            if hasattr(parser, "set_language"):
                parser.set_language(rust_language)
            else:
                from tree_sitter import Parser
                parser = Parser(rust_language)

            for file_type, file_path in self.test_files.items():
                with self.subTest(file_type=file_type):
                    # Read the file
                    with open(file_path, "r", encoding="utf-8") as f:
                        source_code = f.read()

                    # Parse the file
                    tree = parser.parse(bytes(source_code, "utf-8"))

                    # Test extraction methods
                    imports = self.processor.extract_imports(
                        tree.root_node, file_path, bytes(source_code, "utf-8")
                    )
                    functions = self.processor.extract_functions(
                        tree.root_node, file_path, bytes(source_code, "utf-8")
                    )
                    classes = self.processor.extract_classes(
                        tree.root_node, file_path, bytes(source_code, "utf-8")
                    )

                    # Validate results
                    self.assertIsInstance(imports, list)
                    self.assertIsInstance(functions, list)
                    self.assertIsInstance(classes, list)

                    # Check that we have some results (depending on file content)
                    if file_type == "basic":
                        self.assertGreater(len(functions), 0, "Basic file should have functions")
                    elif file_type == "use":
                        self.assertGreater(len(imports), 0, "Use file should have imports")
                    elif file_type == "types":
                        self.assertGreater(
                            len(classes), 0, "Types file should have structs/enums/traits"
                        )

                    print(
                        f"✅ {file_type}: {len(imports)} imports, {len(functions)} functions, {len(classes)} classes"
                    )

                    # Verify all extracted entities have required attributes
                    for import_stmt in imports:
                        self.assertIsInstance(import_stmt, ImportStatement)
                        self.assertIsNotNone(import_stmt.name)
                        self.assertIsNotNone(import_stmt.module)

                    for function_def in functions:
                        self.assertIsInstance(function_def, FunctionDefinition)
                        self.assertIsNotNone(function_def.name)

                    for class_def in classes:
                        self.assertIsInstance(class_def, ClassDefinition)
                        self.assertIsNotNone(class_def.name)

        except ImportError:
            self.skipTest("tree-sitter-language-pack not available for integration testing")
        except Exception as e:
            self.fail(f"Integration test failed: {e}")


class TestRustProcessorMCPCompatibility(unittest.TestCase):
    """Test RustProcessor compatibility with MCP server requirements."""

    def setUp(self):
        """Set up MCP compatibility tests."""
        self.processor = RustProcessor()

    @pytest.mark.asyncio
    async def test_with_real_rust_file_integration(self):
        """Test full integration with real Rust file through get_language_specific_dependencies."""
        # Create a temporary Rust file
        test_rust_code = """
use std::collections::HashMap;
use std::fmt::Display;

struct User {
    name: String,
    age: u32,
}

impl User {
    fn new(name: String, age: u32) -> Self {
        Self { name, age }
    }
}

fn main() {
    let user = User::new("Alice".to_string(), 30);
    println!("User: {}", user.name);
}
"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".rs", delete=False) as f:
            f.write(test_rust_code)
            temp_path = f.name

        try:
            # Test the integration function that uses RustProcessor
            from cognee.tasks.repo_processor.get_local_dependencies import (
                get_language_specific_dependencies,
            )

            result = await get_language_specific_dependencies(
                temp_path, temp_path, "rust", detailed_extraction=True
            )

            # Verify MCP compatibility
            self.assertIsNotNone(result)
            self.assertEqual(result.language, "rust")
            self.assertIsNotNone(result.id)
            self.assertIsNotNone(result.name)
            self.assertIsNotNone(result.source_code)
            self.assertIsNotNone(result.file_path)

            # Check extracted entities
            self.assertIsInstance(result.depends_on, list)
            self.assertIsInstance(result.provides_function_definition, list)
            self.assertIsInstance(result.provides_class_definition, list)

            # Should have found at least one function (main)
            self.assertGreater(len(result.provides_function_definition), 0)

            # Should have found at least one struct (User)
            self.assertGreater(len(result.provides_class_definition), 0)

            print("✅ MCP Integration Test:")
            print(f"  - Language: {result.language}")
            print(f"  - Dependencies: {len(result.depends_on)}")
            print(f"  - Functions: {len(result.provides_function_definition)}")
            print(f"  - Types: {len(result.provides_class_definition)}")

        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    # Run the MCP compatibility test
    test_case = TestRustProcessorMCPCompatibility()
    test_case.setUp()
    asyncio.run(test_case.test_with_real_rust_file_integration())
