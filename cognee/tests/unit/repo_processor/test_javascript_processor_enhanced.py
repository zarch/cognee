"""
Unit tests for JavascriptProcessor

This test suite verifies that the JavascriptProcessor correctly extracts:
- Import statements (ES6 imports, CommonJS requires, dynamic imports)
- Function definitions (regular functions, arrow functions, methods, async functions)
- Class definitions (ES6 classes, inheritance, constructors)
- Variable declarations (const, let, var)
- Enhanced features (JSDoc types, decorators, interfaces)
- Error handling and edge cases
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

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestJavascriptProcessor(unittest.TestCase):
    """Test cases for JavascriptProcessor class."""
    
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
        
        # Test aliases
        js_processor = LanguageProcessorRegistry.get_processor('js')
        self.assertIsInstance(js_processor, JavascriptProcessor)
        self.assertIs(processor, js_processor)  # Should be same instance
        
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
            # Note: set_language is not called since get_parser() returns pre-configured parser
            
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
        
    def test_extract_import_path(self):
        """Test import path extraction from import text."""
        # Test ES6 import
        result = self.processor._extract_import_path('import { useState } from "react"')
        self.assertEqual(result, 'react')
        
        # Test CommonJS require
        result = self.processor._extract_import_path('const fs = require("fs")')
        self.assertEqual(result, 'fs')
        
        # Test no quotes found
        result = self.processor._extract_import_path('invalid import statement')
        self.assertEqual(result, '')
        
    def test_extract_import_alias(self):
        """Test import alias extraction."""
        # Test default import
        result = self.processor._extract_import_alias('import React from "react"')
        self.assertEqual(result, 'React')
        
        # Test aliased import
        result = self.processor._extract_import_alias('import { useState as useStateHook } from "react"')
        self.assertEqual(result, 'useStateHook')
        
        # Test namespace import
        result = self.processor._extract_import_alias('import * as utils from "./utils"')
        self.assertEqual(result, 'utils')
        
        # Test CommonJS require with assignment
        result = self.processor._extract_import_alias('const fs = require("fs")')
        self.assertEqual(result, 'fs')
        
        # Test destructured require
        result = self.processor._extract_import_alias('const { readFile } = require("fs")')
        self.assertEqual(result, 'readFile')
        
        # Test no match
        result = self.processor._extract_import_alias('import "styles.css"')
        self.assertEqual(result, 'import')
        
    def test_extract_function_name(self):
        """Test function name extraction from various patterns."""
        # Test regular function
        result = self.processor._extract_function_name('function myFunction() {}')
        self.assertEqual(result, 'myFunction')
        
        # Test arrow function with assignment
        result = self.processor._extract_function_name('const myArrow = () => {}')
        self.assertEqual(result, 'myArrow')
        
        # Test async function
        result = self.processor._extract_function_name('async function fetchData() {}')
        self.assertEqual(result, 'fetchData')
        
        # Test async arrow function
        result = self.processor._extract_function_name('const asyncFn = async () => {}')
        self.assertEqual(result, 'asyncFn')
        
        # Test method definition
        result = self.processor._extract_function_name('methodName() {}')
        self.assertEqual(result, 'methodName')
        
    def test_extract_class_name(self):
        """Test class name extraction."""
        # Test regular class
        result = self.processor._extract_class_name('class MyClass {}')
        self.assertEqual(result, 'MyClass')
        
        # Test class with inheritance
        result = self.processor._extract_class_name('class MyComponent extends React.Component {}')
        self.assertEqual(result, 'MyComponent')
        
        # Test default export class
        result = self.processor._extract_class_name('export default class DefaultClass {}')
        self.assertEqual(result, 'DefaultClass')
        
        # Test no match
        result = self.processor._extract_class_name('not a class definition')
        self.assertEqual(result, '')
        
    def test_extract_enhanced_imports_es6(self):
        """Test ES6 import extraction."""
        mock_node = Mock()
        mock_node.type = 'import_statement'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        source_code = b'import React from "react"'
        
        with patch.object(self.processor, 'get_node_text', return_value='import React from "react"'):
            imports = self.processor.extract_enhanced_imports(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertIsInstance(import_stmt, ImportStatement)
        self.assertEqual(import_stmt.name, 'React')
        self.assertEqual(import_stmt.module, 'react')
        
    def test_extract_enhanced_imports_commonjs(self):
        """Test CommonJS require extraction."""
        mock_node = Mock()
        mock_node.type = 'variable_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 25)
        mock_node.start_byte = 0
        mock_node.end_byte = 25
        mock_node.children = []
        
        source_code = b'const fs = require("fs")'
        
        with patch.object(self.processor, 'get_node_text', return_value='const fs = require("fs")'):
            imports = self.processor.extract_enhanced_imports(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertIsInstance(import_stmt, ImportStatement)
        self.assertEqual(import_stmt.name, 'fs')
        self.assertEqual(import_stmt.module, 'fs')
        
    def test_extract_enhanced_imports_destructured(self):
        """Test destructured import extraction."""
        mock_node = Mock()
        mock_node.type = 'variable_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 35)
        mock_node.start_byte = 0
        mock_node.end_byte = 35
        mock_node.children = []
        
        source_code = b'const { readFile } = require("fs")'
        
        with patch.object(self.processor, 'get_node_text', return_value='const { readFile } = require("fs")'):
            imports = self.processor.extract_enhanced_imports(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertIsInstance(import_stmt, ImportStatement)
        self.assertEqual(import_stmt.name, 'readFile')
        self.assertEqual(import_stmt.module, 'fs')
        
    def test_extract_enhanced_functions_regular(self):
        """Test regular function extraction."""
        mock_node = Mock()
        mock_node.type = 'function_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 50
        mock_node.children = []
        
        source_code = b'function greet(name) {\n  return `Hello, ${name}!`;\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='function greet(name)'):
            functions = self.processor.extract_enhanced_functions(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(functions), 1)
        function_def = functions[0]
        self.assertIsInstance(function_def, FunctionDefinition)
        self.assertEqual(function_def.name, 'greet')
        
    def test_extract_enhanced_functions_arrow(self):
        """Test arrow function extraction."""
        mock_node = Mock()
        mock_node.type = 'variable_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 30)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = []
        
        source_code = b'const add = (a, b) => a + b'
        
        with patch.object(self.processor, 'get_node_text', return_value='const add = (a, b) => a + b'):
            functions = self.processor.extract_enhanced_functions(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(functions), 1)
        function_def = functions[0]
        self.assertIsInstance(function_def, FunctionDefinition)
        self.assertEqual(function_def.name, 'add')
        
    def test_extract_enhanced_functions_method(self):
        """Test method extraction."""
        mock_node = Mock()
        mock_node.type = 'method_definition'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 50
        mock_node.children = []
        
        source_code = b'methodName() {\n  return this.value;\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='methodName()'):
            functions = self.processor.extract_enhanced_functions(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(functions), 1)
        function_def = functions[0]
        self.assertIsInstance(function_def, FunctionDefinition)
        self.assertEqual(function_def.name, 'methodName')
        
    def test_extract_enhanced_classes_es6(self):
        """Test ES6 class extraction."""
        mock_node = Mock()
        mock_node.type = 'class_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (5, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        mock_node.children = []
        
        source_code = b'class MyClass {\n  constructor() {\n    this.value = 0;\n  }\n  getValue() {\n    return this.value;\n  }\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='class MyClass'):
            classes = self.processor.extract_enhanced_classes(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(classes), 1)
        class_def = classes[0]
        self.assertIsInstance(class_def, ClassDefinition)
        self.assertEqual(class_def.name, 'MyClass')
        
    def test_extract_enhanced_variables_const(self):
        """Test const variable extraction."""
        mock_node = Mock()
        mock_node.type = 'variable_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = []
        
        source_code = b'const PI = 3.14159'
        
        with patch.object(self.processor, 'get_node_text', return_value='const PI = 3.14159'):
            variables = self.processor.extract_enhanced_variables(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(variables), 1)
        variable_def = variables[0]
        self.assertIsInstance(variable_def, ClassDefinition)  # Using ClassDefinition for variables
        self.assertEqual(variable_def.name, 'const_PI')
        
    def test_extract_enhanced_variables_let(self):
        """Test let variable extraction."""
        mock_node = Mock()
        mock_node.type = 'variable_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 15)
        mock_node.start_byte = 0
        mock_node.end_byte = 15
        mock_node.children = []
        
        source_code = b'let counter = 0'
        
        with patch.object(self.processor, 'get_node_text', return_value='let counter = 0'):
            variables = self.processor.extract_enhanced_variables(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(variables), 1)
        variable_def = variables[0]
        self.assertIsInstance(variable_def, ClassDefinition)
        self.assertEqual(variable_def.name, 'let_counter')
        
    def test_extract_enhanced_decorators(self):
        """Test decorator extraction."""
        mock_node = Mock()
        mock_node.type = 'decorator'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 15)
        mock_node.start_byte = 0
        mock_node.end_byte = 15
        mock_node.children = []
        
        source_code = b'@logged'
        
        with patch.object(self.processor, 'get_node_text', return_value='@logged'):
            decorators = self.processor.extract_enhanced_decorators(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(decorators), 1)
        decorator_def = decorators[0]
        self.assertIsInstance(decorator_def, ImportStatement)  # Using ImportStatement for decorators
        self.assertEqual(decorator_def.name, '@logged')
        self.assertEqual(decorator_def.module, 'decorator')
        
    def test_extract_enhanced_interfaces_jsdoc(self):
        """Test JSDoc interface extraction."""
        mock_node = Mock()
        mock_node.type = 'comment'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (5, 0)
        mock_node.start_byte = 0
        mock_node.end_byte = 100
        mock_node.children = []
        
        source_code = b'/**\n * @interface\n * @typedef {Object} User\n */'
        
        with patch.object(self.processor, 'get_node_text', return_value='/**\n * @interface\n * @typedef {Object} User\n */'):
            interfaces = self.processor.extract_enhanced_interfaces(mock_node, 'test.js', source_code)
            
        self.assertEqual(len(interfaces), 1)
        interface_def = interfaces[0]
        self.assertIsInstance(interface_def, ClassDefinition)
        self.assertEqual(interface_def.name, 'interface_User')


class TestJavascriptProcessorIntegration(unittest.TestCase):
    """Integration tests for JavascriptProcessor with real JavaScript files."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = JavascriptProcessor()
        
        # Use utility function for cross-platform compatible path resolution
        try:
            test_fixtures_dir = get_fixture_path('javascript')
        except FileNotFoundError as e:
            print(f"Warning: {e}")
            test_fixtures_dir = Path(__file__).resolve().parent.parent.parent / 'cognee' / 'tests' / 'fixtures' / 'javascript'
        
        self.test_files = {
            'basic': test_fixtures_dir / 'sample_basic.js',
            'es6': test_fixtures_dir / 'sample_es6.js',
            'imports': test_fixtures_dir / 'sample_imports.js',
            'classes': test_fixtures_dir / 'sample_classes.js',
            'functions': test_fixtures_dir / 'sample_functions.js',
            'enhanced': test_fixtures_dir / 'sample_enhanced.js',
            'jsx': test_fixtures_dir / 'sample_jsx.jsx'
        }
        
        # Check if test files exist, skip if not
        self.available_files = {}
        for name, path in self.test_files.items():
            if path.exists():
                self.available_files[name] = str(path)  # Convert Path to string for compatibility
                
    def test_file_existence(self):
        """Test that fixture files exist."""
        self.assertGreater(len(self.available_files), 0, "No JavaScript fixture files found")
        
    def test_with_sample_javascript_files(self):
        """Test JavascriptProcessor with actual JavaScript files."""
        try:
            from tree_sitter_language_pack import get_language, get_parser
            
            javascript_language = get_language("javascript")
            parser = get_parser("javascript")
            
            for file_type, file_path in self.available_files.items():
                with self.subTest(file_type=file_type):
                    # Read the file
                    with open(file_path, 'rb') as f:
                        source_code = f.read()
                    
                    # Parse the file
                    tree = parser.parse(source_code)
                    
                    # Test enhanced extraction methods
                    imports = self.processor.extract_enhanced_imports(
                        tree.root_node, file_path, source_code
                    )
                    functions = self.processor.extract_enhanced_functions(
                        tree.root_node, file_path, source_code
                    )
                    classes = self.processor.extract_enhanced_classes(
                        tree.root_node, file_path, source_code
                    )
                    variables = self.processor.extract_enhanced_variables(
                        tree.root_node, file_path, source_code
                    )
                    decorators = self.processor.extract_enhanced_decorators(
                        tree.root_node, file_path, source_code
                    )
                    
                    # Validate results
                    self.assertIsInstance(imports, list)
                    self.assertIsInstance(functions, list)
                    self.assertIsInstance(classes, list)
                    self.assertIsInstance(variables, list)
                    self.assertIsInstance(decorators, list)
                    
                    print(f"✅ {file_type}: {len(imports)} imports, {len(functions)} functions, {len(classes)} classes, {len(variables)} variables, {len(decorators)} decorators")
                    
                    # Verify all extracted entities have required attributes
                    for import_stmt in imports:
                        self.assertIsInstance(import_stmt, ImportStatement)
                        self.assertIsNotNone(import_stmt.name)
                        
                    for function_def in functions:
                        self.assertIsInstance(function_def, FunctionDefinition)
                        self.assertIsNotNone(function_def.name)
                        
                    for class_def in classes:
                        self.assertIsInstance(class_def, ClassDefinition)
                        self.assertIsNotNone(class_def.name)
                        
                    for variable_def in variables:
                        self.assertIsInstance(variable_def, ClassDefinition)  # Variables use ClassDefinition
                        self.assertIsNotNone(variable_def.name)
                        
                    for decorator_def in decorators:
                        self.assertIsInstance(decorator_def, ImportStatement)  # Decorators use ImportStatement
                        self.assertIsNotNone(decorator_def.name)
                        
        except ImportError:
            self.skipTest("tree-sitter-language-pack not available for integration testing")
        except Exception as e:
            self.fail(f"Integration test failed: {e}")


class TestJavascriptProcessorMCPCompatibility(unittest.TestCase):
    """Test JavascriptProcessor compatibility with MCP server requirements."""
    
    def setUp(self):
        """Set up MCP compatibility tests."""
        self.processor = JavascriptProcessor()
        
    def test_processor_in_registry(self):
        """Test that JavascriptProcessor is properly registered for MCP use."""
        # Test direct language lookup
        js_processor = LanguageProcessorRegistry.get_processor('javascript')
        self.assertIsInstance(js_processor, JavascriptProcessor)
        
        # Test alias lookup
        js_alias_processor = LanguageProcessorRegistry.get_processor('js')
        self.assertIsInstance(js_alias_processor, JavascriptProcessor)
        self.assertIs(js_processor, js_alias_processor)
        
        # Test in supported languages
        supported = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn('javascript', supported)
        self.assertIn('js', supported)
        
    def test_with_real_javascript_file_integration(self):
        """Test full integration with real JavaScript file through get_language_specific_dependencies."""
        import tempfile
        from cognee.tasks.repo_processor.get_local_dependencies import get_language_specific_dependencies
        
        # Create a temporary JavaScript file
        test_js_code = """
import React, { useState } from 'react';
const axios = require('axios');

class User {
    constructor(name, email) {
        this.name = name;
        this.email = email;
    }
    
    getName() {
        return this.name;
    }
}

function greetUser(name) {
    return `Hello, ${name}!`;
}

const multiply = (a, b) => a * b;

export { User, greetUser };
export default multiply;
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(test_js_code)
            temp_path = f.name
            
        try:
            # Test the integration function that uses JavascriptProcessor
            import asyncio
            result = asyncio.run(get_language_specific_dependencies(
                temp_path, temp_path, 'javascript', detailed_extraction=True
            ))
            
            # Verify MCP compatibility
            self.assertIsNotNone(result)
            self.assertEqual(result.language, 'javascript')
            self.assertIsNotNone(result.id)
            self.assertIsNotNone(result.name)
            self.assertIsNotNone(result.source_code)
            self.assertIsNotNone(result.file_path)
            
            # Check extracted entities
            self.assertIsInstance(result.depends_on, list)
            self.assertIsInstance(result.provides_function_definition, list)
            self.assertIsInstance(result.provides_class_definition, list)
            
            # Should have found at least some entities
            print("✅ MCP Integration Test:")
            print(f"  - Language: {result.language}")
            print(f"  - Dependencies: {len(result.depends_on)}")
            print(f"  - Functions: {len(result.provides_function_definition)}")
            print(f"  - Types: {len(result.provides_class_definition)}")
            
        finally:
            os.unlink(temp_path)


if __name__ == '__main__':
    # Run unit tests
    unittest.main(verbosity=2)
