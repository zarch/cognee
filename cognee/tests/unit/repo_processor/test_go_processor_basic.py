"""
Unit tests for GoProcessor
"""

import unittest
from unittest.mock import Mock, patch
import os
import sys
from pathlib import Path

# Add the parent directory to the path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from cognee.tasks.repo_processor.language_processors import GoProcessor, LanguageProcessorRegistry
from cognee.shared.CodeGraphEntities import ImportStatement, FunctionDefinition, ClassDefinition

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file

class TestGoProcessor(unittest.TestCase):
    """Test cases for GoProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = GoProcessor()
        
    def test_processor_initialization(self):
        """Test that GoProcessor initializes correctly."""
        self.assertEqual(self.processor.language, 'go')
        self.assertIsNone(self.processor._language_parser)
        self.assertIsNone(self.processor._go_language)
        
    def test_go_processor_registration(self):
        """Test that GoProcessor is properly registered."""
        processor = LanguageProcessorRegistry.get_processor('go')
        self.assertIsInstance(processor, GoProcessor)
        
        # Test that it's in the supported languages list
        supported_languages = LanguageProcessorRegistry.get_supported_languages()
        self.assertIn('go', supported_languages)
        
    def test_get_go_parser_unavailable(self):
        """Test Go parser initialization when tree-sitter is not available."""
        with patch('tree_sitter_language_pack.get_language', side_effect=ImportError), \
             patch('tree_sitter_language_pack.get_parser', side_effect=ImportError):
            parser = self.processor._get_go_parser()
            self.assertIsNone(parser)
            
    def test_get_go_parser_available(self):
        """Test Go parser initialization when tree-sitter is available."""
        mock_parser = Mock()
        mock_language = Mock()
        
        with patch('tree_sitter_language_pack.get_language', return_value=mock_language), \
             patch('tree_sitter_language_pack.get_parser', return_value=mock_parser):
            parser = self.processor._get_go_parser()
            self.assertEqual(parser, mock_parser)
            mock_parser.set_language.assert_called_once_with(mock_language)
            
    def test_extract_import_path(self):
        """Test import path extraction from import text."""
        # Test simple import
        result = self.processor._extract_import_path('import "fmt"')
        self.assertEqual(result, 'fmt')
        
        # Test nested import
        result = self.processor._extract_import_path('import "github.com/user/repo/package"')
        self.assertEqual(result, 'github.com/user/repo/package')
        
        # Test no quotes
        result = self.processor._extract_import_path('invalid import')
        self.assertEqual(result, '')
        
    def test_extract_import_alias(self):
        """Test import alias extraction."""
        # Test dot import
        result = self.processor._extract_import_alias('. "math"')
        self.assertEqual(result, '.')
        
        # Test blank import
        result = self.processor._extract_import_alias('_ "database/sql"')
        self.assertEqual(result, '_')
        
        # Test aliased import
        result = self.processor._extract_import_alias('alias "strings"')
        self.assertEqual(result, 'alias')
        
        # Test regular import (no alias)
        result = self.processor._extract_import_alias('"fmt"')
        self.assertEqual(result, '')
        
        # Test import statement (should return empty)
        result = self.processor._extract_import_alias('import "fmt"')
        self.assertEqual(result, '')
        
    def test_find_child_by_type(self):
        """Test finding child nodes by type."""
        # Create mock nodes
        target_node = Mock()
        target_node.type = 'target'
        target_node.children = []
        
        non_target_node = Mock()
        non_target_node.type = 'other'
        non_target_node.children = []
        
        parent_node = Mock()
        parent_node.children = [non_target_node, target_node]
        
        # Test direct child
        result = self.processor._find_child_by_type(parent_node, 'target')
        self.assertEqual(result, target_node)
        
        # Test recursive search
        child_parent = Mock()
        child_parent.children = [target_node]
        parent_node.children = [child_parent]
        
        result = self.processor._find_child_by_type(parent_node, 'target')
        self.assertEqual(result, target_node)
        
        # Test not found
        result = self.processor._find_child_by_type(parent_node, 'not_found')
        self.assertIsNone(result)
        
    def test_extract_imports_basic(self):
        """Test basic import extraction."""
        # Mock node and source code
        mock_node = Mock()
        mock_node.type = 'import_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 15)
        mock_node.start_byte = 0
        mock_node.end_byte = 15
        mock_node.children = []
        
        source_code = b'import "fmt"'
        
        with patch.object(self.processor, 'get_node_text', return_value='import "fmt"'):
            imports = self.processor.extract_imports(mock_node, 'test.go', source_code)
            
        self.assertEqual(len(imports), 1)
        self.assertEqual(imports[0].name, 'fmt')
        self.assertEqual(imports[0].module, 'fmt')
        
    def test_extract_imports_with_alias(self):
        """Test import extraction with aliases."""
        # Mock node and source code
        mock_node = Mock()
        mock_node.type = 'import_spec'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = []
        
        source_code = b'alias "strings"'
        
        with patch.object(self.processor, 'get_node_text', return_value='alias "strings"'):
            imports = self.processor.extract_imports(mock_node, 'test.go', source_code)
            
        self.assertEqual(len(imports), 1)
        self.assertEqual(imports[0].name, 'alias')
        self.assertEqual(imports[0].module, 'strings')
        
    def test_extract_imports_blank_import(self):
        """Test blank import extraction."""
        # Mock node and source code
        mock_node = Mock()
        mock_node.type = 'import_spec'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = []
        
        source_code = b'_ "database/sql"'
        
        with patch.object(self.processor, 'get_node_text', return_value='_ "database/sql"'):
            imports = self.processor.extract_imports(mock_node, 'test.go', source_code)
            
        self.assertEqual(len(imports), 1)
        self.assertEqual(imports[0].name, 'blank_sql')
        self.assertEqual(imports[0].module, 'database/sql')
        
    def test_extract_functions_basic(self):
        """Test basic function extraction."""
        # Mock node and source code
        func_name_node = Mock()
        func_name_node.type = 'identifier'
        func_name_node.children = []
        
        mock_node = Mock()
        mock_node.type = 'function_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = [func_name_node]
        
        source_code = b'func main() {\n\tfmt.Println("Hello")\n}'
        
        with patch.object(self.processor, '_find_child_by_type', return_value=func_name_node), \
             patch.object(self.processor, 'get_node_text', return_value='main'):
            functions = self.processor.extract_functions(mock_node, 'test.go', source_code)
            
        self.assertEqual(len(functions), 1)
        self.assertEqual(functions[0].name, 'main')
        
    def test_extract_functions_method(self):
        """Test method extraction with receiver."""
        # Mock nodes
        receiver_node = Mock()
        receiver_node.type = 'parameter_list'
        receiver_node.children = []
        
        func_name_node = Mock()
        func_name_node.type = 'field_identifier'
        func_name_node.children = []
        
        mock_node = Mock()
        mock_node.type = 'method_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 50
        mock_node.children = [receiver_node, func_name_node]
        
        source_code = b'func (u *User) GetName() string { return u.Name }'
        
        with patch.object(self.processor, '_find_child_by_type') as mock_find_child:
            # Simulate finding receiver then function name
            mock_find_child.side_effect = [receiver_node, func_name_node]
            with patch.object(self.processor, 'get_node_text') as mock_get_text:
                # Simulate receiver text then function name
                mock_get_text.side_effect = ['*User', 'GetName']
                functions = self.processor.extract_functions(mock_node, 'test.go', source_code)
                
        self.assertEqual(len(functions), 1)
        self.assertEqual(functions[0].name, '*User.GetName')
        
    def test_extract_classes_struct(self):
        """Test struct extraction."""
        # Mock nodes with proper hierarchy
        type_name_node = Mock()
        type_name_node.type = 'type_identifier'
        type_name_node.children = []
        
        struct_type_node = Mock()
        struct_type_node.type = 'struct_type'
        struct_type_node.children = []
        
        type_spec_node = Mock()
        type_spec_node.type = 'type_spec'
        type_spec_node.children = [type_name_node, struct_type_node]
        
        mock_node = Mock()
        mock_node.type = 'type_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (3, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 40
        mock_node.children = [type_spec_node]
        
        source_code = b'type User struct {\n\tName string\n\tAge  int\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='User'):
            classes = self.processor.extract_classes(mock_node, 'test.go', source_code)
                
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, 'User')
        
    def test_extract_classes_interface(self):
        """Test interface extraction."""
        # Mock nodes with proper hierarchy
        type_name_node = Mock()
        type_name_node.type = 'type_identifier'
        type_name_node.children = []
        
        interface_type_node = Mock()
        interface_type_node.type = 'interface_type'
        interface_type_node.children = []
        
        type_spec_node = Mock()
        type_spec_node.type = 'type_spec'
        type_spec_node.children = [type_name_node, interface_type_node]
        
        mock_node = Mock()
        mock_node.type = 'type_declaration'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (2, 1)
        mock_node.start_byte = 0
        mock_node.end_byte = 30
        mock_node.children = [type_spec_node]
        
        source_code = b'type Reader interface {\n\tRead([]byte) (int, error)\n}'
        
        with patch.object(self.processor, 'get_node_text', return_value='Reader'):
            classes = self.processor.extract_classes(mock_node, 'test.go', source_code)
                
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, 'Reader')
        
    def test_extract_classes_type_spec(self):
        """Test direct type specification extraction."""
        # Mock nodes
        type_name_node = Mock()
        type_name_node.type = 'type_identifier'
        type_name_node.children = []
        
        mock_node = Mock()
        mock_node.type = 'type_spec'
        mock_node.start_point = (0, 0)
        mock_node.end_point = (0, 20)
        mock_node.start_byte = 0
        mock_node.end_byte = 20
        mock_node.children = [type_name_node]
        
        source_code = b'MyInt int'
        
        with patch.object(self.processor, '_find_child_by_type', return_value=type_name_node), \
             patch.object(self.processor, 'get_node_text', return_value='MyInt'):
            classes = self.processor.extract_classes(mock_node, 'test.go', source_code)
            
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, 'MyInt')


class TestGoProcessorIntegration(unittest.TestCase):
    """Integration tests for GoProcessor with real Go code."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = GoProcessor()
        
    def test_with_sample_go_files(self):
        """Test GoProcessor with actual Go sample files."""
        # Use utility function for cross-platform compatible path resolution
        try:
            go_fixtures_dir = get_fixture_path('go')
        except FileNotFoundError as e:
            print(f"Warning: {e}")
            # Fallback to original approach
            test_fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures', 'go')
            go_fixtures_dir = Path(test_fixtures_dir)
        
        for filename in ['sample_basic.go', 'sample_imports.go', 'sample_methods.go', 'sample_interfaces.go']:
            filepath = go_fixtures_dir / filename
            if filepath.exists():
                with open(filepath, 'rb') as f:
                    source_code = f.read()
                    
                # This would require tree-sitter parsing to test fully
                # For now, just verify files can be read
                self.assertIsInstance(source_code, bytes)
                self.assertGreater(len(source_code), 0)


if __name__ == '__main__':
    unittest.main()
