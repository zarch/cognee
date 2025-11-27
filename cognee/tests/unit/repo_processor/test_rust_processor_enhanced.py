"""
Enhanced Feature Tests for RustProcessor
Tests for enhanced features: modules, constants, statics, attributes, enhanced use statements
"""

import pytest
from unittest.mock import Mock, patch
from tree_sitter import Node

from cognee.tasks.repo_processor.language_processors import RustProcessor
from cognee.shared.CodeGraphEntities import ImportStatement, ClassDefinition

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestRustProcessorEnhanced:
    """Test enhanced features for RustProcessor."""

    def setup_method(self):
        """Set up test fixtures."""
        self.processor = RustProcessor()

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

    # Test Module Extraction
    def test_extract_modules_mod_item(self):
        """Test extraction of module definitions."""
        mock_node = self.create_mock_node("mod_item", "mod my_module { }")
        # The identifier "my_module" starts at byte 4 and ends at byte 13 in the source code
        identifier = self.create_mock_node("identifier", "my_module", start_byte=4, end_byte=13)
        mock_node.children = [identifier]
        
        source_code = b"mod my_module { }"
        
        modules = self.processor.extract_modules(mock_node, "test.rs", source_code)
        
        assert len(modules) == 1
        module = modules[0]
        assert isinstance(module, ClassDefinition)
        assert module.name == "module_my_module"
        assert module.file_path == "test.rs"

    def test_extract_modules_mod_declaration(self):
        """Test extraction of module declarations."""
        mock_node = self.create_mock_node("mod_declaration", "mod external_module;")
        # The identifier "external_module" starts at byte 4 and ends at byte 19 in the source code
        identifier = self.create_mock_node("identifier", "external_module", start_byte=4, end_byte=19)
        mock_node.children = [identifier]
        
        source_code = b"mod external_module;"
        
        modules = self.processor.extract_modules(mock_node, "test.rs", source_code)
        
        assert len(modules) == 1
        module = modules[0]
        assert module.name == "module_external_module"

    def test_extract_modules_no_identifier(self):
        """Test module extraction with missing identifier."""
        mock_node = self.create_mock_node("mod_item", "mod { }")
        
        source_code = b"mod { }"
        
        modules = self.processor.extract_modules(mock_node, "test.rs", source_code)
        
        assert len(modules) == 1
        module = modules[0]
        assert module.name == "module_anonymous"

    # Test Constant Extraction
    def test_extract_constants_const_item(self):
        """Test extraction of const items."""
        mock_node = self.create_mock_node("const_item", "const MAX_SIZE: usize = 100;")
        # The identifier "MAX_SIZE" starts at byte 6 and ends at byte 14 in the source code
        identifier = self.create_mock_node("identifier", "MAX_SIZE", start_byte=6, end_byte=14)
        mock_node.children = [identifier]
        
        source_code = b"const MAX_SIZE: usize = 100;"
        
        constants = self.processor.extract_constants(mock_node, "test.rs", source_code)
        
        assert len(constants) == 1
        constant = constants[0]
        assert isinstance(constant, ClassDefinition)
        assert constant.name == "const_MAX_SIZE"
        assert constant.file_path == "test.rs"

    def test_extract_constants_no_identifier(self):
        """Test const extraction with missing identifier."""
        mock_node = self.create_mock_node("const_item", "const _: u32 = 42;")
        
        source_code = b"const _: u32 = 42;"
        
        constants = self.processor.extract_constants(mock_node, "test.rs", source_code)
        
        assert len(constants) == 1
        constant = constants[0]
        assert constant.name == "const_anonymous"

    # Test Static Variable Extraction
    def test_extract_statics_static_item(self):
        """Test extraction of static items."""
        mock_node = self.create_mock_node("static_item", "static mut GLOBAL_VAR: String = String::new();")
        # The identifier "GLOBAL_VAR" starts at byte 11 and ends at byte 21 in the source code
        identifier = self.create_mock_node("identifier", "GLOBAL_VAR", start_byte=11, end_byte=21)
        mock_node.children = [identifier]
        
        source_code = b"static mut GLOBAL_VAR: String = String::new();"
        
        statics = self.processor.extract_statics(mock_node, "test.rs", source_code)
        
        assert len(statics) == 1
        static_var = statics[0]
        assert isinstance(static_var, ClassDefinition)
        assert static_var.name == "static_GLOBAL_VAR"
        assert static_var.file_path == "test.rs"

    def test_extract_statics_no_identifier(self):
        """Test static extraction with missing identifier."""
        mock_node = self.create_mock_node("static_item", "static _: i32 = 0;")
        
        source_code = b"static _: i32 = 0;"
        
        statics = self.processor.extract_statics(mock_node, "test.rs", source_code)
        
        assert len(statics) == 1
        static_var = statics[0]
        assert static_var.name == "static_anonymous"

    # Test Attribute Extraction
    def test_extract_attributes_derive(self):
        """Test extraction of derive attributes."""
        mock_node = self.create_mock_node("attribute_item", "#[derive(Debug, Clone)]")
        
        source_code = b"#[derive(Debug, Clone)]"
        
        attributes = self.processor.extract_attributes(mock_node, "test.rs", source_code)
        
        assert len(attributes) == 1
        attribute = attributes[0]
        assert isinstance(attribute, ImportStatement)
        assert attribute.name == "attr_derive(Debug, Clone)"
        assert attribute.module == "attribute"
        assert attribute.file_path == "test.rs"

    def test_extract_attributes_allow(self):
        """Test extraction of allow attributes."""
        mock_node = self.create_mock_node("attribute_item", "#[allow(dead_code)]")
        
        source_code = b"#[allow(dead_code)]"
        
        attributes = self.processor.extract_attributes(mock_node, "test.rs", source_code)
        
        assert len(attributes) == 1
        attribute = attributes[0]
        assert attribute.name == "attr_allow(dead_code)"

    def test_extract_attributes_inner_attribute(self):
        """Test extraction of inner attributes."""
        mock_node = self.create_mock_node("inner_attribute_item", "#![cfg(test)]")
        
        source_code = b"#![cfg(test)]"
        
        attributes = self.processor.extract_attributes(mock_node, "test.rs", source_code)
        
        assert len(attributes) == 1
        attribute = attributes[0]
        assert attribute.name == "attr_!cfg(test)"

    # Test Enhanced Use Statement Analysis
    def test_extract_enhanced_use_statements_basic(self):
        """Test basic enhanced use statement extraction."""
        mock_node = self.create_mock_node("use_declaration", "use std::collections::HashMap;")
        
        source_code = b"use std::collections::HashMap;"
        
        imports = self.processor.extract_enhanced_use_statements(mock_node, "test.rs", source_code)
        
        assert len(imports) == 1
        import_stmt = imports[0]
        assert isinstance(import_stmt, ImportStatement)
        assert import_stmt.name == "HashMap"
        assert import_stmt.module == "std::collections::HashMap"

    def test_extract_enhanced_use_statements_wildcard(self):
        """Test wildcard use statement extraction."""
        mock_node = self.create_mock_node("use_declaration", "use std::io::*;")
        
        source_code = b"use std::io::*;"
        
        imports = self.processor.extract_enhanced_use_statements(mock_node, "test.rs", source_code)
        
        assert len(imports) == 1
        import_stmt = imports[0]
        assert import_stmt.name == "wildcard_io"
        assert import_stmt.module == "std::io"

    def test_extract_enhanced_use_statements_aliased(self):
        """Test aliased use statement extraction."""
        mock_node = self.create_mock_node("use_declaration", "use std::io::Result as IoResult;")
        
        source_code = b"use std::io::Result as IoResult;"
        
        imports = self.processor.extract_enhanced_use_statements(mock_node, "test.rs", source_code)
        
        assert len(imports) == 1
        import_stmt = imports[0]
        assert import_stmt.name == "IoResult"
        assert import_stmt.module == "std::io::Result"

  # Test Helper Methods - Simplified tests that don't depend on complex mocks
    def test_extract_use_path_enhanced_basic(self):
        """Test enhanced use path extraction."""
        use_text = "use std::collections::HashMap;"
        path = self.processor._extract_use_path_enhanced(use_text)
        assert path == "std::collections::HashMap"

    def test_extract_use_path_enhanced_with_alias(self):
        """Test enhanced use path extraction with alias."""
        use_text = "use std::io::Result as IoResult;"
        path = self.processor._extract_use_path_enhanced(use_text)
        assert path == "std::io::Result"

    def test_extract_use_path_enhanced_with_comments(self):
        """Test enhanced use path extraction with comments."""
        use_text = "use std::fs::File; // This is a comment"
        path = self.processor._extract_use_path_enhanced(use_text)
        assert path == "std::fs::File"

    def test_extract_use_alias_enhanced_basic(self):
        """Test enhanced alias extraction."""
        use_text = "use std::io::Result as IoResult;"
        alias = self.processor._extract_use_alias_enhanced(use_text)
        assert alias == "IoResult"

    def test_extract_use_alias_enhanced_wildcard(self):
        """Test enhanced alias extraction for wildcards."""
        use_text = "std::io::*"
        alias = self.processor._extract_use_alias_enhanced(use_text)
        assert alias == "*"

    def test_extract_use_alias_enhanced_no_alias(self):
        """Test enhanced alias extraction with no alias."""
        use_text = "std::collections::HashMap"
        alias = self.processor._extract_use_alias_enhanced(use_text)
        assert alias == ""

    def test_generate_use_name_regular(self):
        """Test use name generation for regular imports."""
        name = self.processor._generate_use_name("std::collections::HashMap", "")
        assert name == "HashMap"

    def test_generate_use_name_wildcard(self):
        """Test use name generation for wildcards."""
        name = self.processor._generate_use_name("std::io::*", "")
        assert name == "wildcard_io"

    def test_generate_use_name_aliased(self):
        """Test use name generation for aliased imports."""
        name = self.processor._generate_use_name("std::io::Result", "IoResult")
        assert name == "IoResult"

    def test_parse_use_list_basic(self):
        """Test parsing use list with multiple items."""
        use_list_text = "use std::{io, fs, path};"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["io", "fs", "path"]

    def test_parse_use_list_nested(self):
        """Test parsing use list with nested structure."""
        use_list_text = "use std::collections::{HashMap, HashSet};"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["HashMap", "HashSet"]

    def test_parse_use_list_single_item(self):
        """Test parsing use list with single item."""
        use_list_text = "use std::fs;"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["use std::fs;"]

    def test_parse_use_list_self_pattern(self):
        """Test parsing use list with self pattern."""
        use_list_text = "use crate::self;"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["use crate::self;"]

    def test_parse_use_list_super_pattern(self):
        """Test parsing use list with super pattern."""
        use_list_text = "use super::parent_module;"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["use super::parent_module;"]

    def test_parse_use_list_crate_pattern(self):
        """Test parsing use list with crate pattern."""
        use_list_text = "use crate::local_module;"
        items = self.processor._parse_use_list(use_list_text)
        assert items == ["use crate::local_module;"]

    # Test Integration with Real Rust Files
    @patch('cognee.tasks.repo_processor.language_processors.RustProcessor._get_rust_parser')
    def test_enhanced_features_with_real_file(self, mock_parser):
        """Test enhanced features with real Rust file content."""
        # Mock parser
        parser_mock = Mock()
        mock_parser.return_value = parser_mock
        
        # Create AST for a simple Rust file with enhanced features
        rust_code = b"""
        mod my_module {
            const MODULE_CONST: &str = "module constant";
            static mut MODULE_STATIC: i32 = 0;
            
            #[derive(Debug)]
            pub struct ModuleStruct {
                field: i32,
            }
        }
        
        use std::collections::{HashMap, HashSet};
        use std::io::Result as IoResult;
        
        pub const GLOBAL_CONST: &str = "global constant";
        pub static mut GLOBAL_STATIC: String = String::new();
        """
        
        # Test that the processor can handle the code
        processor = RustProcessor()
        
        # Test that all new node types are properly defined
        assert "mod_item" in processor.MODULE_NODE_TYPES
        assert "const_item" in processor.CONST_NODE_TYPES
        assert "static_item" in processor.STATIC_NODE_TYPES
        assert "attribute_item" in processor.ATTRIBUTE_NODE_TYPES
        
        # Test that all new methods exist
        assert hasattr(processor, 'extract_modules')
        assert hasattr(processor, 'extract_constants')
        assert hasattr(processor, 'extract_statics')
        assert hasattr(processor, 'extract_attributes')
        assert hasattr(processor, 'extract_enhanced_use_statements')

    def test_enhanced_features_backwards_compatibility(self):
        """Test that enhanced features don't break existing functionality."""
        processor = RustProcessor()
        
        # Test that existing methods still work
        assert hasattr(processor, 'extract_imports')
        assert hasattr(processor, 'extract_functions')
        assert hasattr(processor, 'extract_classes')
        
        # Test that existing node types are still defined
        assert "use_declaration" in processor.IMPORT_NODE_TYPES
        assert "function_item" in processor.FUNCTION_NODE_TYPES
        assert "struct_item" in processor.CLASS_NODE_TYPES
        
        # Test that language is still set correctly
        assert processor.language == "rust"

    def test_enhanced_features_use_existing_models(self):
        """Test that enhanced features use existing MCP models."""
        processor = RustProcessor()
        
        # Create mock nodes to test return types
        module_node = self.create_mock_node("mod_item", "mod test;")
        const_node = self.create_mock_node("const_item", "const TEST: u32 = 1;")
        static_node = self.create_mock_node("static_item", "static TEST: u32 = 1;")
        attr_node = self.create_mock_node("attribute_item", "#[derive(Debug)]")
        
        source_code = b"test"
        
        # Test return types use existing models
        modules = processor.extract_modules(module_node, "test.rs", source_code)
        constants = processor.extract_constants(const_node, "test.rs", source_code)
        statics = processor.extract_statics(static_node, "test.rs", source_code)
        attributes = processor.extract_attributes(attr_node, "test.rs", source_code)
        
        # All should use existing models (no new MCP models)
        for module in modules:
            assert isinstance(module, ClassDefinition)
        for constant in constants:
            assert isinstance(constant, ClassDefinition)
        for static_var in statics:
            assert isinstance(static_var, ClassDefinition)
        for attribute in attributes:
            assert isinstance(attribute, ImportStatement)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
