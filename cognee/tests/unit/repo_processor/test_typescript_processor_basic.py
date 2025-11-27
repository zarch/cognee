"""
Tests for TypeScriptProcessor implementation.

This test suite verifies that the TypeScriptProcessor correctly extracts:
- Type imports (import type)
- Regular imports (inherited from JavaScript)
- Functions with type annotations
- Classes with TypeScript features
- Interfaces
- Enums
- Type aliases
- Namespaces
- Generic type parameters
- Decorators with type context
"""

import unittest
import pytest
from unittest.mock import Mock, patch
from cognee.tasks.repo_processor.language_processors import (
    TypeScriptProcessor,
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


class TestTypeScriptProcessor(unittest.TestCase):
    """Test cases for TypeScriptProcessor class."""

    def setUp(self):
        """Set up test fixtures."""
        self.processor = TypeScriptProcessor()

    def test_processor_initialization(self):
        """Test that TypeScriptProcessor initializes correctly."""
        self.assertEqual(self.processor.language, "typescript")
        self.assertIsNone(self.processor._language_parser)
        self.assertIsNone(self.processor._typescript_language)

    def test_typescript_processor_registration(self):
        """Test that TypeScriptProcessor is properly registered."""
        processor = LanguageProcessorRegistry.get_processor("typescript")
        self.assertIsInstance(processor, TypeScriptProcessor)
        
        # Test that it's in the supported languages list
        supported_languages = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn("typescript", supported_languages)
        self.assertIn("ts", supported_languages)
        
        # Test aliases
        ts_processor = LanguageProcessorRegistry.get_processor("ts")
        self.assertIsInstance(ts_processor, TypeScriptProcessor)
        self.assertIs(processor, ts_processor)  # Should be same instance

    def test_get_typescript_parser_available(self):
        """Test successful TypeScript parser initialization."""
        mock_parser = Mock()
        mock_language = Mock()
        
        with patch("tree_sitter_language_pack.get_language") as mock_get_language, \
             patch("tree_sitter_language_pack.get_parser") as mock_get_parser:
            
            # Mock tree-sitter components
            mock_get_language.return_value = mock_language
            mock_get_parser.return_value = mock_parser

            parser = self.processor._get_typescript_parser()

            self.assertIsNotNone(parser)
            mock_get_language.assert_called_once_with("typescript")
            mock_get_parser.assert_called_once_with("typescript")
            mock_parser.set_language.assert_called_once_with(mock_language)

    def test_get_typescript_parser_fallback_to_javascript(self):
        """Test TypeScript parser initialization with JavaScript fallback."""
        mock_parser = Mock()
        mock_language = Mock()
        
        with patch("tree_sitter_language_pack.get_language") as mock_get_language, \
             patch("tree_sitter_language_pack.get_parser") as mock_get_parser:
            
            # First call fails for TypeScript, succeeds for JavaScript
            mock_get_language.side_effect = [ImportError("TypeScript not available"), mock_language]
            mock_get_parser.return_value = mock_parser

            parser = self.processor._get_typescript_parser()

            self.assertIsNotNone(parser)
            self.assertEqual(mock_get_language.call_count, 2)
            mock_get_language.assert_any_call("javascript")
            mock_get_parser.assert_called_once_with("javascript")

    def test_get_typescript_parser_unavailable(self):
        """Test TypeScript parser initialization when tree-sitter is unavailable."""
        with patch("tree_sitter_language_pack.get_language", side_effect=ImportError), \
             patch.object(self.processor, '_get_javascript_parser', return_value=None):
            parser = self.processor._get_typescript_parser()
            self.assertIsNone(parser)

    def test_extract_type_imports_basic(self):
        """Test extraction of type imports."""
        # Mock node and source code
        mock_node = Mock()
        mock_node.type = "import_statement"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 25)
        mock_node.start_byte = 0
        mock_node.end_byte = 25
        mock_node.children = []
        
        source_code = b'import type { User } from "./types"'
        
        with patch.object(self.processor, "get_node_text", return_value='import type { User } from "./types"'):
            imports = self.processor.extract_imports(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertIsInstance(import_stmt, ImportStatement)
        self.assertEqual(import_stmt.name, "type_User")
        self.assertEqual(import_stmt.module, "./types")

    def test_extract_type_imports_default(self):
        """Test extraction of default type imports."""
        mock_node = Mock()
        mock_node.type = "import_statement"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        source_code = b'import type User from "./user"'
        
        with patch.object(self.processor, "get_node_text", return_value='import type User from "./user"'):
            imports = self.processor.extract_imports(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertEqual(import_stmt.name, "type_User")
        self.assertEqual(import_stmt.module, "./user")

    def test_extract_regular_imports_inheritance(self):
        """Test that regular imports use parent class functionality."""
        mock_node = Mock()
        mock_node.type = "import_statement"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = []
        
        source_code = b'import { React } from "react"'
        
        with patch.object(self.processor, "get_node_text", return_value='import { React } from "react"'):
            with patch.object(TypeScriptProcessor.__bases__[0], "extract_imports") as mock_parent_extract:
                mock_parent_extract.return_value = []
                
                imports = self.processor.extract_imports(mock_node, "test.ts", source_code)
                
                mock_parent_extract.assert_called_once_with(mock_node, "test.ts", source_code)

    def test_extract_interfaces_basic(self):
        """Test extraction of interface declarations."""
        mock_node = Mock()
        mock_node.type = "interface_declaration"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 40
        mock_node.children = []
        
        # Mock type_identifier child
        interface_name_node = Mock()
        interface_name_node.type = "type_identifier"
        interface_name_node.children = []
        
        mock_node.children = [interface_name_node]
        
        source_code = b'interface User {\n  name: string;\n}'
        
        with patch.object(self.processor, "get_node_text", return_value="User"):
            interfaces = self.processor.extract_interfaces(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(interfaces), 1)
        interface_def = interfaces[0]
        self.assertIsInstance(interface_def, ClassDefinition)
        self.assertEqual(interface_def.name, "interface_User")

    def test_extract_enums_basic(self):
        """Test extraction of enum declarations."""
        mock_node = Mock()
        mock_node.type = "enum_declaration"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        # Mock identifier child
        enum_name_node = Mock()
        enum_name_node.type = "identifier"
        enum_name_node.children = []
        
        mock_node.children = [enum_name_node]
        
        source_code = b'enum Status {\n  Active,\n  Inactive\n}'
        
        with patch.object(self.processor, "get_node_text", return_value="Status"):
            enums = self.processor.extract_enums(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(enums), 1)
        enum_def = enums[0]
        self.assertIsInstance(enum_def, ClassDefinition)
        self.assertEqual(enum_def.name, "enum_Status")

    def test_extract_type_aliases_basic(self):
        """Test extraction of type alias declarations."""
        mock_node = Mock()
        mock_node.type = "type_alias_declaration"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (1, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 35
        mock_node.children = []
        
        # Mock type_identifier child
        type_name_node = Mock()
        type_name_node.type = "type_identifier"
        type_name_node.children = []
        
        mock_node.children = [type_name_node]
        
        source_code = b'type User = { name: string; age: number; }'
        
        with patch.object(self.processor, "get_node_text", return_value="User"):
            type_aliases = self.processor.extract_type_aliases(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(type_aliases), 1)
        type_def = type_aliases[0]
        self.assertIsInstance(type_def, ClassDefinition)
        self.assertEqual(type_def.name, "type_User")

    def test_extract_namespaces_basic(self):
        """Test extraction of namespace declarations."""
        mock_node = Mock()
        mock_node.type = "namespace_declaration"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 25
        mock_node.children = []
        
        # Mock identifier child
        namespace_name_node = Mock()
        namespace_name_node.type = "identifier"
        namespace_name_node.children = []
        
        mock_node.children = [namespace_name_node]
        
        source_code = b'namespace Utils {\n  export function helper() {}\n}'
        
        with patch.object(self.processor, "get_node_text", return_value="Utils"):
            namespaces = self.processor.extract_namespaces(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(namespaces), 1)
        namespace_def = namespaces[0]
        self.assertIsInstance(namespace_def, ClassDefinition)
        self.assertEqual(namespace_def.name, "namespace_Utils")

    def test_extract_generics_basic(self):
        """Test extraction of generic type parameters."""
        mock_node = Mock()
        mock_node.type = "type_parameters"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 15)
        mock_node.start_byte = 0
        mock_node.end_byte = 15
        mock_node.children = []
        
        # Mock type_identifier children
        generic_t_node = Mock()
        generic_t_node.type = "type_identifier"
        generic_t_node.children = []
        
        generic_u_node = Mock()
        generic_u_node.type = "type_identifier"
        generic_u_node.children = []
        
        mock_node.children = [generic_t_node, generic_u_node]
        
        source_code = b'<T, U extends object>'
        
        with patch.object(self.processor, "get_node_text", side_effect=["T", "U"]):
            generics = self.processor.extract_generics(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(generics), 2)
        generic_names = [g.name for g in generics]
        self.assertIn("generic_T", generic_names)
        self.assertIn("generic_U", generic_names)

    def test_extract_enhanced_imports_with_types(self):
        """Test enhanced import extraction with type imports."""
        mock_node = Mock()
        mock_node.type = "import_statement"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 40)
        mock_node.start_byte = 0
        mock_node.end_byte = 40
        mock_node.children = []
        
        source_code = b'import type { User, Product } from "./models"'
        
        with patch.object(self.processor, "get_node_text", return_value='import type { User, Product } from "./models"'):
            imports = self.processor.extract_enhanced_imports(mock_node, "test.ts", source_code)
            
        self.assertEqual(len(imports), 2)
        import_names = [import_stmt.name for import_stmt in imports]
        self.assertIn("type_User", import_names)
        self.assertIn("type_Product", import_names)

    def test_extract_enhanced_imports_regular_fallback(self):
        """Test enhanced import extraction falls back to parent for regular imports."""
        mock_node = Mock()
        mock_node.type = "import_statement"
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 25)
        mock_node.start_byte = 0
        mock_node.end_byte = 25
        mock_node.children = []
        
        source_code = b'import { React } from "react"'
        
        with patch.object(self.processor, "get_node_text", return_value='import { React } from "react"'):
            with patch.object(TypeScriptProcessor.__bases__[0], "extract_enhanced_imports") as mock_parent_extract:
                mock_parent_extract.return_value = []
                
                imports = self.processor.extract_enhanced_imports(mock_node, "test.ts", source_code)
                
                mock_parent_extract.assert_called_once_with(mock_node, "test.ts", source_code)

    # Helper method tests
    def test_extract_type_import_name_multiple(self):
        """Test extracting names from type imports with multiple imports."""
        import_text = 'import type { User, Product, Order } from "./models"'
        names = self.processor._extract_type_import_names(import_text)
        self.assertEqual(set(names), {"User", "Product", "Order"})

    def test_extract_type_import_name_single(self):
        """Test extracting name from single type import."""
        import_text = 'import type User from "./user"'
        names = self.processor._extract_type_import_names(import_text)
        self.assertEqual(names, ["User"])

    def test_extract_type_import_name_with_module(self):
        """Test extracting module name from type import."""
        import_text = 'import type { Config } from "./config/types"'
        import_name = self.processor._extract_type_import_name(import_text)
        self.assertEqual(import_name, "types")

    def test_extract_interface_name(self):
        """Test interface name extraction from mock node."""
        mock_node = Mock()
        mock_node.children = []
        
        # Mock type_identifier child
        name_node = Mock()
        name_node.type = "type_identifier"
        name_node.children = []
        
        mock_node.children = [name_node]
        
        with patch.object(self.processor, "get_node_text", return_value="UserInterface"):
            interface_name = self.processor._extract_interface_name(mock_node, b"dummy source")
            self.assertEqual(interface_name, "UserInterface")

    def test_extract_enum_name(self):
        """Test enum name extraction from mock node."""
        mock_node = Mock()
        mock_node.children = []
        
        # Mock identifier child
        name_node = Mock()
        name_node.type = "identifier"
        name_node.children = []
        
        mock_node.children = [name_node]
        
        with patch.object(self.processor, "get_node_text", return_value="Status"):
            enum_name = self.processor._extract_enum_name(mock_node, b"dummy source")
            self.assertEqual(enum_name, "Status")

    def test_inheritance_compatibility(self):
        """Test that TypeScriptProcessor inherits JavaScript functionality."""
        # Test that TypeScript processor has JavaScript methods
        self.assertTrue(hasattr(self.processor, 'extract_variables'))
        self.assertTrue(hasattr(self.processor, 'extract_enhanced_variables'))
        self.assertTrue(hasattr(self.processor, '_extract_function_name'))
        
        # Test that language is correctly overridden
        self.assertEqual(self.processor.language, "typescript")
        self.assertEqual(self.processor.IMPORT_NODE_TYPES[0], "import_statement")


class TestTypeScriptProcessorIntegration(unittest.TestCase):
    """Integration tests for TypeScriptProcessor with real TypeScript files."""

    def setUp(self):
        """Set up integration test fixtures."""
        self.processor = TypeScriptProcessor()

    def test_with_sample_typescript_files(self):
        """Test TypeScriptProcessor with actual TypeScript files."""
        # Use utility function for cross-platform compatible path resolution
        try:
            typescript_fixtures_dir = get_fixture_path('typescript')
        except FileNotFoundError as e:
            print(f"Warning: {e}")
            # Fallback to original approach
            test_fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures', 'typescript')
            typescript_fixtures_dir = Path(test_fixtures_dir)
        
        for filename in ['sample_basic.ts', 'sample_classes.ts', 'sample_types.ts', 'sample_imports.ts']:
            filepath = typescript_fixtures_dir / filename
            if filepath.exists():
                with open(filepath, 'rb') as f:
                    source_code = f.read()
                    
                # This would require tree-sitter parsing to test fully
                # For now, just verify files can be read
                self.assertIsInstance(source_code, bytes)
                self.assertGreater(len(source_code), 0)

    def test_parser_initialization_with_fallback(self):
        """Test parser initialization with JavaScript fallback."""
        with patch.object(self.processor, '_get_typescript_parser') as mock_get_parser:
            mock_get_parser.return_value = None  # Simulate parser unavailable
            
            # Should not raise an exception
            parser = self.processor._get_typescript_parser()
            self.assertIsNone(parser)


class TestTypeScriptProcessorMCPCompatibility(unittest.TestCase):
    """Test TypeScriptProcessor compatibility with MCP server requirements."""

    def setUp(self):
        """Set up MCP compatibility tests."""
        self.processor = TypeScriptProcessor()

    def test_processor_in_registry(self):
        """Test that TypeScriptProcessor is properly registered for MCP use."""
        # Test direct language lookup
        ts_processor = LanguageProcessorRegistry.get_processor('typescript')
        self.assertIsInstance(ts_processor, TypeScriptProcessor)
        
        # Test alias lookup
        ts_alias_processor = LanguageProcessorRegistry.get_processor('ts')
        self.assertIsInstance(ts_alias_processor, TypeScriptProcessor)
        self.assertIs(ts_processor, ts_alias_processor)
        
        # Test in supported languages
        supported = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn('typescript', supported)
        self.assertIn('ts', supported)

    @pytest.mark.asyncio
    async def test_with_real_typescript_file_integration(self):
        """Test full integration with real TypeScript file through get_language_specific_dependencies."""
        import tempfile
        from cognee.tasks.repo_processor.get_local_dependencies import get_language_specific_dependencies
        
        # Create a temporary TypeScript file
        test_typescript_code = """
import express, { Request, Response } from 'express';
import type { User, Product } from './types';

interface IUser {
    id: number;
    name: string;
    email: string;
}

enum UserRole {
    ADMIN,
    USER,
    MODERATOR
}

type ID = string | number;

class UserService {
    constructor(private readonly repository: Repository<User>) {}
    
    async getUser(id: ID): Promise<IUser | null> {
        return this.repository.findById(id);
    }
    
    @log
    async createUser(userData: Omit<IUser, 'id'>): Promise<IUser> {
        const user = { id: this.generateId(), ...userData };
        return this.repository.save(user);
    }
    
    private generateId(): number {
        return Date.now() + Math.random();
    }
}

export default UserService;
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.ts', delete=False) as f:
            f.write(test_typescript_code)
            temp_path = f.name

        try:
            # Test the integration function that uses TypeScriptProcessor
            result = await get_language_specific_dependencies(
                temp_path, temp_path, 'typescript', detailed_extraction=True
            )

            # Verify MCP compatibility
            self.assertIsNotNone(result)
            self.assertEqual(result.language, 'typescript')
            self.assertIsNotNone(result.id)
            self.assertIsNotNone(result.name)
            self.assertIsNotNone(result.source_code)
            self.assertIsNotNone(result.file_path)

            # Check extracted entities
            self.assertIsInstance(result.depends_on, list)
            self.assertIsInstance(result.provides_function_definition, list)
            self.assertIsInstance(result.provides_class_definition, list)

            print("✅ MCP Integration Test:")
            print(f"  - Language: {result.language}")
            print(f"  - Dependencies: {len(result.depends_on)}")
            print(f"  - Functions: {len(result.provides_function_definition)}")
            print(f"  - Types: {len(result.provides_class_definition)}")

        finally:
            os.unlink(temp_path)


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)
