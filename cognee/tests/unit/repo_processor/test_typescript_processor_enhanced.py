"""
Enhanced TypeScriptProcessor tests with comprehensive type system features.

This test suite covers TypeScript-specific features that extend beyond basic JavaScript:
- Advanced type imports and exports
- Interface inheritance and extensions
- Generic classes and functions with constraints
- Decorators with type parameters
- Namespace and module declarations
- Complex type aliases (unions, intersections, mapped types)
- Abstract classes and method signatures
- Type assertions and type guards
"""

import pytest
from unittest.mock import Mock, patch
from tree_sitter import Node

from cognee.tasks.repo_processor.language_processors import TypeScriptProcessor
from cognee.shared.CodeGraphEntities import ImportStatement, ClassDefinition

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestTypeScriptProcessorEnhanced:
    """Test enhanced features for TypeScriptProcessor."""

    def setup_method(self):
        """Set up test fixtures."""
        self.processor = TypeScriptProcessor()

    def create_mock_node(self, node_type: str, text: str = "", children=None, start_byte=0, end_byte=None):
        """Create a mock tree-sitter node."""
        text_bytes = text.encode()
        mock_node = Mock(spec=Node)
        mock_node.type = node_type
        mock_node.start_point = (0, start_byte)
        mock_node.end_point = (0, end_byte if end_byte is not None else len(text) + start_byte)
        mock_node.start_byte = start_byte
        mock_node.end_byte = end_byte if end_byte is not None else len(text_bytes) + start_byte
        mock_node.children = children or []
        return mock_node

    # Test Enhanced Type Import Processing
    
    def test_extract_enhanced_imports_type_only(self):
        """Test extraction of type-only imports."""
        mock_node = self.create_mock_node("import_statement", 'import type { User, Product } from "./models"')
        source_code = b'import type { User, Product } from "./models"'
        
        imports = self.processor.extract_enhanced_imports(mock_node, "test.ts", source_code)
        
        assert len(imports) == 2
        import_names = [import_stmt.name for import_stmt in imports]
        assert "type_User" in import_names
        assert "type_Product" in import_names
        assert all(imp.module == "./models" for imp in imports)

    def test_extract_enhanced_imports_type_default(self):
        """Test extraction of default type imports."""
        mock_node = self.create_mock_node("import_statement", 'import type Config from "./config"')
        source_code = b'import type Config from "./config"'
        
        imports = self.processor.extract_enhanced_imports(mock_node, "test.ts", source_code)
        
        assert len(imports) == 1
        import_stmt = imports[0]
        assert import_stmt.name == "type_Config"
        assert import_stmt.module == "./config"

    def test_extract_enhanced_imports_mixed_type_and_value(self):
        """Test that mixed type and value imports use parent class functionality."""
        mock_node = self.create_mock_node("import_statement", 'import React, { type Component } from "react"')
        source_code = b'import React, { type Component } from "react"'
        
        # Should fall back to parent class for mixed imports
        with patch.object(TypeScriptProcessor.__bases__[0], "extract_enhanced_imports") as mock_parent:
            mock_parent.return_value = []
            
            imports = self.processor.extract_enhanced_imports(mock_node, "test.ts", source_code)
            mock_parent.assert_called_once()

    # Test Interface Extraction Enhancements
    
    def test_extract_interfaces_with_inheritance(self):
        """Test extraction of interfaces with inheritance."""
        # Mock parent interface
        parent_node = self.create_mock_node("type_identifier", "Person")
        
        # Mock child interface extending parent
        interface_node = self.create_mock_node("interface_declaration", 'interface Employee extends Person {')
        interface_name_node = self.create_mock_node("type_identifier", "Employee")
        interface_node.children = [interface_name_node, parent_node]
        
        source_code = b'interface Employee extends Person { department: string; }'
        
        with patch.object(self.processor, "get_node_text", return_value="Employee"):
            interfaces = self.processor.extract_interfaces(interface_node, "test.ts", source_code)
        
        assert len(interfaces) == 1
        interface_def = interfaces[0]
        assert interface_def.name == "interface_Employee"

    def test_extract_interfaces_with_generics(self):
        """Test extraction of interfaces with generics."""
        interface_node = self.create_mock_node("interface_declaration", 'interface Repository<T> {')
        interface_name_node = self.create_mock_node("type_identifier", "Repository")
        
        # Mock type parameters
        type_param_node = self.create_mock_node("type_parameters", "<T>")
        type_identifier_node = self.create_mock_node("type_identifier", "T")
        type_param_node.children = [type_identifier_node]
        
        interface_node.children = [interface_name_node, type_param_node]
        
        source_code = b'interface Repository<T> { findById(id: T): Promise<T | null>; }'
        
        with patch.object(self.processor, "get_node_text", return_value="Repository"):
            interfaces = self.processor.extract_interfaces(interface_node, "test.ts", source_code)
        
        assert len(interfaces) == 1
        interface_def = interfaces[0]
        assert interface_def.name == "interface_Repository"

    # Test Enum Extraction Enhancements
    
    def test_extract_enums_with_values(self):
        """Test extraction of enums with explicit values."""
        enum_node = self.create_mock_node("enum_declaration", 'enum HttpStatus {')
        enum_name_node = self.create_mock_node("identifier", "HttpStatus")
        
        # Mock enum members
        member1 = self.create_mock_node("enum_member", 'OK = 200')
        member2 = self.create_mock_node("enum_member", 'NOT_FOUND = 404')
        
        enum_node.children = [enum_name_node, member1, member2]
        
        source_code = b'enum HttpStatus { OK = 200, NOT_FOUND = 404 }'
        
        with patch.object(self.processor, "get_node_text", return_value="HttpStatus"):
            enums = self.processor.extract_enums(enum_node, "test.ts", source_code)
        
        assert len(enums) == 1
        enum_def = enums[0]
        assert enum_def.name == "enum_HttpStatus"

    def test_extract_enums_string_enums(self):
        """Test extraction of string enums."""
        enum_node = self.create_mock_node("enum_declaration", 'enum Direction {')
        enum_name_node = self.create_mock_node("identifier", "Direction")
        
        enum_node.children = [enum_name_node]
        
        source_code = b'enum Direction { NORTH = "N", SOUTH = "S", EAST = "E", WEST = "W" }'
        
        with patch.object(self.processor, "get_node_text", return_value="Direction"):
            enums = self.processor.extract_enums(enum_node, "test.ts", source_code)
        
        assert len(enums) == 1
        enum_def = enums[0]
        assert enum_def.name == "enum_Direction"

    # Test Type Alias Extraction
    
    def test_extract_type_aliases_union_types(self):
        """Test extraction of union type aliases."""
        type_node = self.create_mock_node("type_alias_declaration", 'type Status = "active" | "inactive" | "pending";')
        type_name_node = self.create_mock_node("type_identifier", "Status")
        
        type_node.children = [type_name_node]
        
        source_code = b'type Status = "active" | "inactive" | "pending";'
        
        with patch.object(self.processor, "get_node_text", return_value="Status"):
            type_aliases = self.processor.extract_type_aliases(type_node, "test.ts", source_code)
        
        assert len(type_aliases) == 1
        type_def = type_aliases[0]
        assert type_def.name == "type_Status"

    def test_extract_type_aliases_intersection_types(self):
        """Test extraction of intersection type aliases."""
        type_node = self.create_mock_node("type_alias_declaration", 'type User = Person & { department: string; }')
        type_name_node = self.create_mock_node("type_identifier", "User")
        
        type_node.children = [type_name_node]
        
        source_code = b'type User = Person & { department: string; };'
        
        with patch.object(self.processor, "get_node_text", return_value="User"):
            type_aliases = self.processor.extract_type_aliases(type_node, "test.ts", source_code)
        
        assert len(type_aliases) == 1
        type_def = type_aliases[0]
        assert type_def.name == "type_User"

    def test_extract_type_aliases_generic_types(self):
        """Test extraction of generic type aliases."""
        type_node = self.create_mock_node("type_alias_declaration", 'type ApiResponse<T> = { data: T; success: boolean; };')
        type_name_node = self.create_mock_node("type_identifier", "ApiResponse")
        
        # Mock type parameters
        type_param_node = self.create_mock_node("type_parameters", "<T>")
        type_identifier_node = self.create_mock_node("type_identifier", "T")
        type_param_node.children = [type_identifier_node]
        
        type_node.children = [type_name_node, type_param_node]
        
        source_code = b'type ApiResponse<T> = { data: T; success: boolean; };'
        
        with patch.object(self.processor, "get_node_text", return_value="ApiResponse"):
            type_aliases = self.processor.extract_type_aliases(type_node, "test.ts", source_code)
        
        assert len(type_aliases) == 1
        type_def = type_aliases[0]
        assert type_def.name == "type_ApiResponse"

    # Test Namespace Extraction
    
    def test_extract_namespaces_nested(self):
        """Test extraction of nested namespaces."""
        namespace_node = self.create_mock_node("namespace_declaration", 'namespace Utils {')
        namespace_name_node = self.create_mock_node("identifier", "Utils")
        
        namespace_node.children = [namespace_name_node]
        
        source_code = b'namespace Utils { export function helper() { return "hello"; } }'
        
        with patch.object(self.processor, "get_node_text", return_value="Utils"):
            namespaces = self.processor.extract_namespaces(namespace_node, "test.ts", source_code)
        
        assert len(namespaces) == 1
        namespace_def = namespaces[0]
        assert namespace_def.name == "namespace_Utils"

    def test_extract_namespaces_module_declarations(self):
        """Test extraction of module declarations."""
        module_node = self.create_mock_node("module_declaration", 'module "path" {')
        module_name_node = self.create_mock_node("identifier", "path")
        
        module_node.children = [module_name_node]
        
        source_code = b'module "path" { export const value = 42; }'
        
        with patch.object(self.processor, "get_node_text", return_value="path"):
            namespaces = self.processor.extract_namespaces(module_node, "test.ts", source_code)
        
        assert len(namespaces) == 1
        namespace_def = namespaces[0]
        assert namespace_def.name == "namespace_path"

    # Test Generic Type Parameter Extraction
    
    def test_extract_generics_with_constraints(self):
        """Test extraction of generics with constraints."""
        type_param_node = self.create_mock_node("type_parameters", "<T extends object, U extends string>")
        
        # Mock type identifiers
        t_node = self.create_mock_node("type_identifier", "T")
        u_node = self.create_mock_node("type_identifier", "U")
        
        type_param_node.children = [t_node, u_node]
        
        source_code = b'<T extends object, U extends string>'
        
        with patch.object(self.processor, "get_node_text", side_effect=["T", "U"]):
            generics = self.processor.extract_generics(type_param_node, "test.ts", source_code)
        
        assert len(generics) == 2
        generic_names = [g.name for g in generics]
        assert "generic_T" in generic_names
        assert "generic_U" in generic_names

    def test_extract_generics_default_types(self):
        """Test extraction of generics with default types."""
        type_param_node = self.create_mock_node("type_parameters", "<T = string, U = number>")
        
        # Mock type identifiers
        t_node = self.create_mock_node("type_identifier", "T")
        u_node = self.create_mock_node("type_identifier", "U")
        
        type_param_node.children = [t_node, u_node]
        
        source_code = b'<T = string, U = number>'
        
        with patch.object(self.processor, "get_node_text", side_effect=["T", "U"]):
            generics = self.processor.extract_generics(type_param_node, "test.ts", source_code)
        
        assert len(generics) == 2
        generic_names = [g.name for g in generics]
        assert "generic_T" in generic_names
        assert "generic_U" in generic_names

    # Test Decorator Extraction Enhancements
    
    def test_extract_decorators_with_type_parameters(self):
        """Test extraction of decorators with type parameters."""
        decorator_node = self.create_mock_node("decorator", '@Component<Config>({')
        
        source_code = b'@Component<Config>({ selector: "app-root" })'
        
        with patch.object(self.processor, "get_node_text", return_value="@Component<Config>"):
            decorators = self.processor.extract_decorators(decorator_node, "test.ts", source_code)
            
        assert len(decorators) == 1
        decorator_def = decorators[0]
        assert decorator_def.name.startswith("decorator_")

    def test_extract_decorators_multiple(self):
        """Test extraction of multiple decorators."""
        decorator1_node = self.create_mock_node("decorator", '@Injectable()')
        decorator2_node = self.create_mock_node("decorator", '@Log()')
        
        source_code1 = b'@Injectable()'
        source_code2 = b'@Log()'
        
        with patch.object(self.processor, "get_node_text", side_effect=["@Injectable()", "@Log()"]):
            decorators1 = self.processor.extract_decorators(decorator1_node, "test.ts", source_code1)
            decorators2 = self.processor.extract_decorators(decorator2_node, "test.ts", source_code2)
            
        assert len(decorators1) == 1
        assert len(decorators2) == 1
        assert decorators1[0].name == "decorator_Injectable()"
        assert decorators2[0].name == "decorator_Log()"

    # Test Helper Methods
    
    def test_extract_type_import_names_complex(self):
        """Test extracting multiple names from complex type imports."""
        import_text = 'import type { User, Product, Order as OrderEntity, Cart } from "./models"'
        names = self.processor._extract_type_import_names(import_text)
        expected_names = ["User", "Product", "Order as OrderEntity", "Cart"]
        assert set(names) == set(expected_names)

    def test_extract_type_import_names_with_as(self):
        """Test extracting names with type aliasing."""
        import_text = 'import type { UserProfile as Profile } from "./types"'
        names = self.processor._extract_type_import_names(import_text)
        assert names == ["UserProfile as Profile"]

    def test_extract_type_import_name_nested_module(self):
        """Test extracting module name from nested path."""
        import_text = 'import type { Config } from "./config/types/database"'
        import_name = self.processor._extract_type_import_name(import_text)
        assert import_name == "database"

    def test_extract_interface_name_fallback(self):
        """Test interface name extraction fallback."""
        mock_node = Mock()
        mock_node.children = []  # No type_identifier child
        
        interface_name = self.processor._extract_interface_name(mock_node, b"dummy")
        assert interface_name == "interface"

    def test_extract_type_alias_name_fallback(self):
        """Test type alias name extraction fallback."""
        mock_node = Mock()
        mock_node.children = []  # No type_identifier child
        
        type_name = self.processor._extract_type_alias_name(mock_node, b"dummy")
        assert type_name == "type_alias"

    def test_extract_generic_type_names_empty(self):
        """Test generic type names extraction with no identifiers."""
        mock_node = Mock()
        mock_node.children = []  # No type_identifier children
        
        names = self.processor._extract_generic_type_names(mock_node, b"<>")
        assert names == []

    # Test Parser Initialization
    
    @patch('tree_sitter_language_pack.get_language')
    @patch('tree_sitter_language_pack.get_parser')
    def test_parser_initialization_typescript_available(self, mock_get_parser, mock_get_language):
        """Test parser initialization when TypeScript is available."""
        mock_language = Mock()
        mock_parser = Mock()
        mock_get_language.return_value = mock_language
        mock_get_parser.return_value = mock_parser
        
        parser = self.processor._get_typescript_parser()
        
        assert parser == mock_parser
        mock_get_language.assert_called_once_with("typescript")
        mock_get_parser.assert_called_once_with("typescript")
        mock_parser.set_language.assert_called_once_with(mock_language)

    @patch('tree_sitter_language_pack.get_language')
    @patch('tree_sitter_language_pack.get_parser')
    def test_parser_initialization_fallback_to_javascript(self, mock_get_parser, mock_get_language):
        """Test parser initialization falls back to JavaScript when TypeScript unavailable."""
        mock_language = Mock()
        mock_parser = Mock()
        
        # TypeScript unavailable, JavaScript available
        mock_get_language.side_effect = [ImportError("TypeScript not available"), mock_language]
        mock_get_parser.return_value = mock_parser
        
        parser = self.processor._get_typescript_parser()
        
        assert parser == mock_parser
        assert mock_get_language.call_count == 2
        mock_get_language.assert_any_call("javascript")
        mock_get_parser.assert_called_once_with("javascript")

    @patch('tree_sitter_language_pack.get_language')
    def test_parser_initialization_unavailable(self, mock_get_language):
        """Test parser initialization when both TypeScript and JavaScript unavailable."""
        mock_get_language.side_effect = ImportError("Tree-sitter not available")
        
        with patch.object(self.processor, '_get_javascript_parser') as mock_js_parser:
            mock_js_parser.return_value = None
            
            parser = self.processor._get_typescript_parser()
            
            assert parser is None

    # Test Integration with JavaScript Parent Class
    
    def test_inherits_javascript_functionality(self):
        """Test that TypeScriptProcessor inherits JavaScript processor functionality."""
        # Should have JavaScript methods available
        assert hasattr(self.processor, 'extract_variables')
        assert hasattr(self.processor, 'extract_enhanced_functions')
        assert hasattr(self.processor, 'extract_enhanced_classes')
        assert hasattr(self.processor, '_extract_function_name')
        assert hasattr(self.processor, '_extract_class_name')
        
        # Should have TypeScript-specific methods
        assert hasattr(self.processor, 'extract_interfaces')
        assert hasattr(self.processor, 'extract_enums')
        assert hasattr(self.processor, 'extract_type_aliases')
        assert hasattr(self.processor, 'extract_namespaces')
        assert hasattr(self.processor, 'extract_generics')

    def test_language_override(self):
        """Test that language is correctly overridden from JavaScript."""
        assert self.processor.language == "typescript"
        
        # Should still have JavaScript node types but extended
        assert "import_statement" in self.processor.IMPORT_NODE_TYPES
        assert "type_import" in self.processor.IMPORT_NODE_TYPES  # TypeScript-specific

    def test_node_type_extensions(self):
        """Test that TypeScript processor has extended node types."""
        # Should have JavaScript node types
        assert "class_declaration" in self.processor.CLASS_NODE_TYPES
        
        # Should have additional TypeScript node types
        assert "interface_declaration" in self.processor.CLASS_NODE_TYPES
        assert "enum_declaration" in self.processor.CLASS_NODE_TYPES
        assert "type_alias_declaration" in self.processor.CLASS_NODE_TYPES
        
        # TypeScript-specific node type collections
        assert len(self.processor.INTERFACE_NODE_TYPES) > 0
        assert len(self.processor.ENUM_NODE_TYPES) > 0
        assert len(self.processor.TYPE_NODE_TYPES) > 0


if __name__ == '__main__':
    pytest.main([__file__, "-v"])
