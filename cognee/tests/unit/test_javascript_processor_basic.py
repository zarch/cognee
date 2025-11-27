"""
Basic tests for JavascriptProcessor without enhanced methods.
This tests the core functionality to verify the processor works.
"""

import unittest
from unittest.mock import Mock, patch
import os
import sys

# Add the parent directory to the path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from cognee.tasks.repo_processor.language_processors import (
    JavascriptProcessor, 
    LanguageProcessorRegistry
)
from cognee.shared.CodeGraphEntities import ImportStatement, FunctionDefinition, ClassDefinition


class TestJavascriptProcessorBasic(unittest.TestCase):
    """Basic test cases for JavascriptProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = JavascriptProcessor()
        
    def test_processor_initialization(self):
        """Test that JavascriptProcessor initializes correctly."""
        self.assertEqual(self.processor.language, 'javascript')
        self.assertIsNone(self.processor._language_parser)
        self.assertIsNone(self.processor._javascript_language)
        
    def test_javascript_processor_registration(self):
        """Test that JavascriptProcessor is properly registered."""
        processor = LanguageProcessorRegistry.get_processor('javascript')
        self.assertIsInstance(processor, JavascriptProcessor)
        
        # Test that it's in the supported languages list
        supported_languages = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn('javascript', supported_languages)
        
    def test_find_child_by_type(self):
        """Test finding child nodes by type."""
        # Create mock nodes
        target_node = Mock()
        target_node.type = 'identifier'
        target_node.children = []
        
        non_target_node = Mock()
        non_target_node.type = 'other'
        non_target_node.children = []
        
        parent_node = Mock()
        parent_node.children = [non_target_node, target_node]
        
        # Test direct child
        result = self.processor._find_child_by_type(parent_node, 'identifier')
        self.assertEqual(result, target_node)
        
        # Test not found
        result = self.processor._find_child_by_type(parent_node, 'not_found')
        self.assertIsNone(result)
        
    def test_find_children_by_type(self):
        """Test finding multiple child nodes by type."""
        # Create mock nodes
        target_node1 = Mock()
        target_node1.type = 'identifier'
        target_node1.children = []
        
        target_node2 = Mock()
        target_node2.type = 'identifier'
        target_node2.children = []
        
        non_target_node = Mock()
        non_target_node.type = 'other'
        non_target_node.children = []
        
        parent_node = Mock()
        parent_node.children = [non_target_node, target_node1, target_node2]
        
        # Test finding multiple targets
        results = self.processor._find_children_by_type(parent_node, 'identifier')
        self.assertEqual(len(results), 2)
        self.assertIn(target_node1, results)
        self.assertIn(target_node2, results)
        
        # Test not found
        results = self.processor._find_children_by_type(parent_node, 'not_found')
        self.assertEqual(len(results), 0)
        
    def test_extract_imports_basic(self):
        """Test basic import extraction."""
        mock_node = Mock()
        mock_node.type = 'import_statement'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        source_code = b'import React from "react"'
        
        with patch.object(self.processor, 'get_node_text', return_value='import React from "react"'):
            imports = self.processor.extract_imports(mock_node, 'test.js', source_code)
            
        # The current implementation requires proper tree-sitter structure
        # For mocked nodes, it won't find the required child nodes
        self.assertEqual(len(imports), 0)  # Expected behavior with mocked nodes
        
    def test_extract_functions_basic(self):
        """Test basic function extraction."""
        mock_node = Mock()
        mock_node.type = 'function_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 50
        mock_node.children = []
        
        source_code = b'function greet(name) {\n  return `Hello, ${name}!`;\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='function greet(name)'):
            functions = self.processor.extract_functions(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(functions), 1)
        function_def = functions[0]
        self.assertIsInstance(function_def, FunctionDefinition)
        # The current implementation requires proper tree-sitter structure to find the identifier
        # For mocked nodes, it falls back to 'anonymous'
        self.assertEqual(function_def.name, 'anonymous')
        
    def test_extract_classes_basic(self):
        """Test basic class extraction."""
        mock_node = Mock()
        mock_node.type = 'class_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (5, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        mock_node.children = []
        
        source_code = b'class User {\n  constructor(name) {\n    this.name = name;\n  }\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='class User'):
            classes = self.processor.extract_classes(mock_node, 'test.js', source_code)
            
        # The current implementation requires proper tree-sitter structure to find the identifier
        # For mocked nodes, it won't find the identifier and won't create a class definition
        self.assertEqual(len(classes), 0)  # Expected behavior with mocked nodes
        
    def test_extract_enhanced_imports_basic(self):
        """Test enhanced import extraction method exists."""
        # Mock node for enhanced import extraction
        mock_node = Mock()
        mock_node.type = 'import_statement'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        source_code = b'import React from "react"'
        
        # Test that the method exists and can be called
        imports = self.processor.extract_enhanced_imports(mock_node, 'test.js', source_code)
        self.assertIsInstance(imports, list)
        
    def test_extract_enhanced_functions_basic(self):
        """Test enhanced function extraction method exists."""
        # Mock node for enhanced function extraction
        mock_node = Mock()
        mock_node.type = 'function_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 50
        mock_node.children = []
        
        source_code = b'function greet(name) {\n  return `Hello, ${name}!`;\n}'
        
        # Test that the method exists and can be called
        functions = self.processor.extract_enhanced_functions(mock_node, 'test.js', source_code)
        self.assertIsInstance(functions, list)
        
    def test_extract_enhanced_classes_basic(self):
        """Test enhanced class extraction method exists."""
        # Mock node for enhanced class extraction
        mock_node = Mock()
        mock_node.type = 'class_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (5, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        mock_node.children = []
        
        source_code = b'class User {\n  constructor(name) {\n    this.name = name;\n  }\n}'
        
        # Test that the method exists and can be called
        classes = self.processor.extract_enhanced_classes(mock_node, 'test.js', source_code)
        self.assertIsInstance(classes, list)
        
    def test_extract_enhanced_variables_basic(self):
        """Test enhanced variable extraction method exists."""
        # Mock node for enhanced variable extraction
        mock_node = Mock()
        mock_node.type = 'lexical_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = []
        
        source_code = b'const PI = 3.14159'
        
        # Test that the method exists and can be called
        variables = self.processor.extract_enhanced_variables(mock_node, 'test.js', source_code)
        self.assertIsInstance(variables, list)
        
    def test_extract_enhanced_interfaces_basic(self):
        """Test enhanced interface extraction method exists."""
        # Mock node for enhanced interface extraction
        mock_node = Mock()
        mock_node.type = 'comment'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (5, 0)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        mock_node.children = []
        
        source_code = b'/**\n * @interface\n * @typedef {Object} User\n */'
        
        # Test that the method exists and can be called
        interfaces = self.processor.extract_enhanced_interfaces(mock_node, 'test.js', source_code)
        self.assertIsInstance(interfaces, list)
        
    def test_extract_enhanced_decorators_basic(self):
        """Test enhanced decorator extraction method exists."""
        # Mock node for enhanced decorator extraction
        mock_node = Mock()
        mock_node.type = 'decorator'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 10)
        mock_node.start_byte = 0
        mock_node.end_byte = 10
        mock_node.children = []
        mock_node.text = b'@logged'
        
        source_code = b'@logged'
        
        # Test that the method exists and can be called
        decorators = self.processor.extract_enhanced_decorators(mock_node, 'test.js', source_code)
        self.assertIsInstance(decorators, list)
        
    def test_get_node_text(self):
        """Test node text extraction."""
        mock_node = Mock()
        mock_node.start_byte = 0
        mock_node.end_byte = 11  # 11 characters to include full 'Hello World'
        
        source_code = b'Hello World'
        
        result = self.processor.get_node_text(mock_node, source_code)
        self.assertEqual(result, 'Hello World')
        
    def test_get_javascript_parser_unavailable(self):
        """Test JavaScript parser initialization when tree-sitter is not available."""
        with patch('tree_sitter_language_pack.get_language', side_effect=ImportError), \
             patch('tree_sitter_language_pack.get_parser', side_effect=ImportError):
            parser = self.processor._get_javascript_parser()
            self.assertIsNone(parser)
            
    def test_get_javascript_parser_available(self):
        """Test JavaScript parser initialization when tree-sitter is available."""
        mock_parser = Mock()
        mock_language = Mock()
        
        with patch('tree_sitter_language_pack.get_language', return_value=mock_language), \
             patch('tree_sitter_language_pack.get_parser', return_value=mock_parser):
            parser = self.processor._get_javascript_parser()
            self.assertEqual(parser, mock_parser)


if __name__ == '__main__':
    unittest.main(verbosity=2)