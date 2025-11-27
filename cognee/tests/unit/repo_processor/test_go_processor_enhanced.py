"""
Test GoProcessor Enhanced Features.

This module tests the enhancements to the GoProcessor that provide
comprehensive Go code analysis capabilities:
1. Package declaration extraction
2. Constants extraction
3. Variables extraction
4. Struct tag extraction
5. Enhanced import analysis

All tests use the existing MCP models without requiring changes.
"""

import unittest
from unittest.mock import Mock
from cognee.tasks.repo_processor.language_processors import GoProcessor
from tree_sitter import Node

# Import utility functions for cross-platform path resolution
from cognee.tests.unit.repo_processor.utils import get_fixture_path, get_fixture_file


class TestGoProcessorEnhancements(unittest.TestCase):
    """Test GoProcessor enhanced feature methods."""

    def setUp(self):
        """Set up test fixtures."""
        self.go_processor = GoProcessor()
        self.file_path = "/test/sample.go"
        self.source_code = b'package main\n\nimport "fmt"\n\nconst PI = 3.14159\n\nvar global int = 42\n\ntype User struct {\n    ID int `json:"id"`\n    Name string `json:"name"`\n}'

        # Override get_node_text method to handle mock nodes properly
        def mock_get_node_text(node, source_code):
            if hasattr(node, "_mock_text"):
                return node._mock_text
            # Default fallback
            if hasattr(node, "type") and hasattr(node, "start_byte") and hasattr(node, "end_byte"):
                return source_code[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")
            return ""

        self.go_processor.get_node_text = mock_get_node_text

    def create_mock_node(
        self, node_type: str, text: str, start_byte: int = 0, end_byte: int = 10
    ) -> Mock:
        """Create a mock tree-sitter node for testing."""
        mock_node = Mock(spec=Node)
        mock_node.type = node_type
        mock_node.start_byte = start_byte
        mock_node.end_byte = end_byte
        mock_node.start_point = (0, start_byte)
        mock_node.end_point = (0, end_byte)
        mock_node.children = []
        mock_node._mock_text = text  # Store the text for the mock
        return mock_node

    def create_mock_node_with_children(
        self,
        node_type: str,
        text: str,
        children: list = None,
        start_byte: int = 0,
        end_byte: int = 10,
    ) -> Mock:
        """Create a mock tree-sitter node with children for testing."""
        mock_node = Mock(spec=Node)
        mock_node.type = node_type
        mock_node.start_byte = start_byte
        mock_node.end_byte = end_byte
        mock_node.start_point = (0, start_byte)
        mock_node.end_point = (0, end_byte)
        mock_node.children = children or []
        mock_node._mock_text = text
        return mock_node

    def test_extract_packages_package_clause(self):
        """Test extraction of package declarations."""
        # Create mock package clause node
        package_name_node = self.create_mock_node("package_identifier", "main", 8, 12)
        package_node = self.create_mock_node_with_children(
            "package_clause", "package main", [package_name_node], 0, 12
        )

        # Extract packages
        packages = self.go_processor.extract_packages(
            package_node, self.file_path, self.source_code
        )

        # Verify package extraction
        self.assertEqual(len(packages), 1)
        package = packages[0]
        self.assertEqual(package.name, "package_main")
        self.assertEqual(package.file_path, self.file_path)

    def test_extract_constants_const_declaration(self):
        """Test extraction of const declarations."""
        # Create mock const declaration node
        const_name_node = self.create_mock_node("identifier", "PI", 10, 12)
        const_spec_node = self.create_mock_node_with_children(
            "const_spec", "PI = 3.14159", [const_name_node], 6, 18
        )
        const_node = self.create_mock_node_with_children(
            "const_declaration", "const PI = 3.14159", [const_spec_node], 0, 18
        )

        # Extract constants
        constants = self.go_processor.extract_constants(
            const_node, self.file_path, self.source_code
        )

        # Verify constant extraction
        self.assertEqual(len(constants), 1)
        constant = constants[0]
        self.assertEqual(constant.name, "const_PI")
        self.assertEqual(constant.file_path, self.file_path)

    def test_extract_constants_const_spec(self):
        """Test extraction of const specifications (for const blocks)."""
        # Create mock const spec node
        const_name_node = self.create_mock_node("identifier", "MAX_SIZE", 0, 8)
        const_spec_node = self.create_mock_node_with_children(
            "const_spec", "MAX_SIZE = 100", [const_name_node], 0, 15
        )

        # Extract constants
        constants = self.go_processor.extract_constants(
            const_spec_node, self.file_path, self.source_code
        )

        # Verify constant extraction
        self.assertEqual(len(constants), 1)
        constant = constants[0]
        self.assertEqual(constant.name, "const_MAX_SIZE")
        self.assertEqual(constant.file_path, self.file_path)

    def test_extract_variables_var_declaration(self):
        """Test extraction of var declarations."""
        # Create mock var declaration node
        var_name_node = self.create_mock_node("identifier", "global", 4, 10)
        var_name_list = self.create_mock_node_with_children(
            "var_name_list", "global", [var_name_node], 4, 10
        )
        var_spec_node = self.create_mock_node_with_children(
            "var_spec", "global int = 42", [var_name_list], 4, 17
        )

        # Extract variables directly from var_spec (not var_declaration)
        variables = self.go_processor.extract_variables(
            var_spec_node, self.file_path, self.source_code
        )

        # Verify variable extraction
        self.assertEqual(len(variables), 1)
        variable = variables[0]
        self.assertEqual(variable.name, "var_global")
        self.assertEqual(variable.file_path, self.file_path)

    def test_extract_variables_var_spec(self):
        """Test extraction of var specifications (for var blocks)."""
        # Create mock var spec node
        var_name_node = self.create_mock_node("identifier", "counter", 0, 7)
        var_name_list = self.create_mock_node_with_children(
            "var_name_list", "counter", [var_name_node], 0, 7
        )
        var_spec_node = self.create_mock_node_with_children(
            "var_spec", "counter int", [var_name_list], 0, 12
        )

        # Extract variables
        variables = self.go_processor.extract_variables(
            var_spec_node, self.file_path, self.source_code
        )

        # Verify variable extraction
        self.assertEqual(len(variables), 1)
        variable = variables[0]
        self.assertEqual(variable.name, "var_counter")
        self.assertEqual(variable.file_path, self.file_path)

    def test_extract_variables_multiple_vars(self):
        """Test extraction of multiple variables from var declaration."""
        # Create mock var declaration with multiple variables
        var_name1 = self.create_mock_node("identifier", "x", 0, 1)
        var_name2 = self.create_mock_node("identifier", "y", 2, 3)
        var_name_list = self.create_mock_node_with_children(
            "var_name_list", "x, y", [var_name1, var_name2], 0, 4
        )
        var_spec_node = self.create_mock_node_with_children(
            "var_spec", "x, y int", [var_name_list], 0, 9
        )

        # Extract variables (directly from var_spec, not var_declaration)
        variables = self.go_processor.extract_variables(
            var_spec_node, self.file_path, self.source_code
        )

        # Verify multiple variable extraction
        self.assertEqual(len(variables), 2)
        var_names = [var.name for var in variables]
        self.assertIn("var_x", var_names)
        self.assertIn("var_y", var_names)

    def test_extract_struct_tags_field_declaration(self):
        """Test extraction of struct field tags."""
        # Create mock field declaration with tag
        field_name_node = self.create_mock_node("identifier", "ID", 0, 2)
        field_name_list = self.create_mock_node_with_children(
            "field_name_list", "ID", [field_name_node], 0, 2
        )
        tag_node = self.create_mock_node("raw_string_literal", '`json:"id"`', 8, 19)
        field_node = self.create_mock_node_with_children(
            "field_declaration", 'ID int `json:"id"`', [field_name_list, tag_node], 0, 19
        )

        # Extract struct tags
        tags = self.go_processor.extract_struct_tags(field_node, self.file_path, self.source_code)

        # Verify tag extraction
        self.assertEqual(len(tags), 1)
        tag = tags[0]
        self.assertEqual(tag.name, "tag_ID")
        self.assertEqual(tag.module, 'struct_tag:`json:"id"`')
        self.assertEqual(tag.file_path, self.file_path)

    def test_extract_struct_tags_multiple_tags(self):
        """Test extraction of multiple struct field tags."""
        # Create multiple field declarations with tags
        # First field
        field1_name = self.create_mock_node("identifier", "Name", 0, 4)
        field1_name_list = self.create_mock_node_with_children(
            "field_name_list", "Name", [field1_name], 0, 4
        )
        tag1_node = self.create_mock_node("raw_string_literal", '`json:"name"`', 12, 25)
        field1_node = self.create_mock_node_with_children(
            "field_declaration", 'Name string `json:"name"`', [field1_name_list, tag1_node], 0, 25
        )

        # Second field
        field2_name = self.create_mock_node("identifier", "Email", 0, 5)
        field2_name_list = self.create_mock_node_with_children(
            "field_name_list", "Email", [field2_name], 0, 5
        )
        tag2_node = self.create_mock_node(
            "raw_string_literal", '`json:"email" validate:"required"`', 15, 48
        )
        field2_node = self.create_mock_node_with_children(
            "field_declaration",
            'Email string `json:"email" validate:"required"`',
            [field2_name_list, tag2_node],
            0,
            48,
        )

        # Extract struct tags from both fields
        tags1 = self.go_processor.extract_struct_tags(field1_node, self.file_path, self.source_code)
        tags2 = self.go_processor.extract_struct_tags(field2_node, self.file_path, self.source_code)
        all_tags = tags1 + tags2

        # Verify multiple tag extraction
        self.assertEqual(len(all_tags), 2)
        tag_names = [tag.name for tag in all_tags]
        self.assertIn("tag_Name", tag_names)
        self.assertIn("tag_Email", tag_names)

        # Check tag modules
        email_tag = next(tag for tag in all_tags if tag.name == "tag_Email")
        self.assertIn('json:"email"', email_tag.module)
        self.assertIn('validate:"required"', email_tag.module)

    def test_extract_enhanced_imports_import_declaration_simple(self):
        """Test extraction of simple enhanced import declarations."""
        # Create mock import declaration node with proper quotes
        import_node = self.create_mock_node("import_declaration", 'import "fmt"', 0, 13)

        # Extract enhanced imports
        imports = self.go_processor.extract_enhanced_imports(
            import_node, self.file_path, self.source_code
        )

        # Verify import extraction
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertEqual(import_stmt.name, "fmt")
        self.assertEqual(import_stmt.module, "fmt")
        self.assertEqual(import_stmt.file_path, self.file_path)

    def test_extract_enhanced_imports_import_spec_dot(self):
        """Test extraction of dot import specifications."""
        # Create mock import spec node for dot import
        import_node = self.create_mock_node("import_spec", '. "fmt"', 0, 8)

        # Extract enhanced imports
        imports = self.go_processor.extract_enhanced_imports(
            import_node, self.file_path, self.source_code
        )

        # Verify dot import extraction
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertEqual(import_stmt.name, "dot_fmt")
        self.assertEqual(import_stmt.module, "fmt")
        self.assertEqual(import_stmt.file_path, self.file_path)

    def test_extract_enhanced_imports_import_spec_blank(self):
        """Test extraction of blank import specifications."""
        # Create mock import spec node for blank import
        import_node = self.create_mock_node("import_spec", '_ "database/sql"', 0, 17)

        # Extract enhanced imports
        imports = self.go_processor.extract_enhanced_imports(
            import_node, self.file_path, self.source_code
        )

        # Verify blank import extraction
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertEqual(import_stmt.name, "blank_sql")
        self.assertEqual(import_stmt.module, "database/sql")
        self.assertEqual(import_stmt.file_path, self.file_path)

    def test_extract_enhanced_imports_import_spec_aliased(self):
        """Test extraction of aliased import specifications."""
        # Create mock import spec node for aliased import
        import_node = self.create_mock_node("import_spec", 'mypkg "github.com/user/repo"', 0, 31)

        # Extract enhanced imports
        imports = self.go_processor.extract_enhanced_imports(
            import_node, self.file_path, self.source_code
        )

        # Verify aliased import extraction
        self.assertEqual(len(imports), 1)
        import_stmt = imports[0]
        self.assertEqual(import_stmt.name, "mypkg")
        self.assertEqual(import_stmt.module, "github.com/user/repo")
        self.assertEqual(import_stmt.file_path, self.file_path)

    def test_extract_import_path_enhanced_simple(self):
        """Test enhanced import path extraction from simple import."""
        import_text = '"fmt"'
        result = self.go_processor._extract_import_path_enhanced(import_text)
        self.assertEqual(result, "fmt")

    def test_extract_import_path_enhanced_complex(self):
        """Test enhanced import path extraction from complex import."""
        import_text = 'mypkg "github.com/user/repo"'
        result = self.go_processor._extract_import_path_enhanced(import_text)
        self.assertEqual(result, "github.com/user/repo")

    def test_extract_import_path_enhanced_with_comments(self):
        """Test enhanced import path extraction with comments."""
        import_text = '// comment\n"fmt" // another comment'
        result = self.go_processor._extract_import_path_enhanced(import_text)
        self.assertEqual(result, "fmt")

    def test_extract_import_alias_enhanced_dot(self):
        """Test enhanced import alias extraction for dot imports."""
        import_text = '. "fmt"'
        result = self.go_processor._extract_import_alias_enhanced(import_text)
        self.assertEqual(result, ".")

    def test_extract_import_alias_enhanced_blank(self):
        """Test enhanced import alias extraction for blank imports."""
        import_text = '_ "database/sql"'
        result = self.go_processor._extract_import_alias_enhanced(import_text)
        self.assertEqual(result, "_")

    def test_extract_import_alias_enhanced_aliased(self):
        """Test enhanced import alias extraction for aliased imports."""
        import_text = 'mypkg "github.com/user/repo"'
        result = self.go_processor._extract_import_alias_enhanced(import_text)
        self.assertEqual(result, "mypkg")

    def test_extract_import_alias_enhanced_none(self):
        """Test enhanced import alias extraction for regular imports."""
        import_text = '"fmt"'
        result = self.go_processor._extract_import_alias_enhanced(import_text)
        self.assertEqual(result, "")

    def test_generate_import_name_regular(self):
        """Test import name generation for regular imports."""
        result = self.go_processor._generate_import_name("fmt", "")
        self.assertEqual(result, "fmt")

    def test_generate_import_name_dot(self):
        """Test import name generation for dot imports."""
        result = self.go_processor._generate_import_name("fmt", ".")
        self.assertEqual(result, "dot_fmt")

    def test_generate_import_name_blank(self):
        """Test import name generation for blank imports."""
        result = self.go_processor._generate_import_name("database/sql", "_")
        self.assertEqual(result, "blank_sql")

    def test_generate_import_name_aliased(self):
        """Test import name generation for aliased imports."""
        result = self.go_processor._generate_import_name("github.com/user/repo", "mypkg")
        self.assertEqual(result, "mypkg")

    def test_backwards_compatibility(self):
        """Test that enhanced features don't break existing functionality."""
        # Test that existing methods still work
        # Create mock nodes for existing functionality
        import_node = self.create_mock_node("import_declaration", 'import "fmt"', 0, 12)
        func_node = self.create_mock_node("function_declaration", "func main() {}", 0, 13)
        class_node = self.create_mock_node("type_declaration", "type User struct {}", 0, 18)

        # Test existing methods still work
        imports = self.go_processor.extract_imports(import_node, self.file_path, self.source_code)
        functions = self.go_processor.extract_functions(func_node, self.file_path, self.source_code)
        classes = self.go_processor.extract_classes(class_node, self.file_path, self.source_code)

        # Verify they return empty lists (since we're using minimal mocks)
        # but don't crash
        self.assertIsInstance(imports, list)
        self.assertIsInstance(functions, list)
        self.assertIsInstance(classes, list)

    def test_error_handling_in_extractions(self):
        """Test error handling in enhanced feature methods."""
        # Create mock nodes that will cause exceptions
        broken_node = Mock(spec=Node)
        broken_node.type = "package_clause"
        broken_node.children = []  # Empty list, not a failing mock

        # Mock the get_node_text to raise exception
        def mock_get_node_text(node, source_code):
            raise Exception("Test exception")

        # Replace the get_node_text method temporarily
        original_get_node_text = self.go_processor.get_node_text
        self.go_processor.get_node_text = mock_get_node_text

        try:
            # Test that methods handle exceptions gracefully
            packages = self.go_processor.extract_packages(
                broken_node, self.file_path, self.source_code
            )
            constants = self.go_processor.extract_constants(
                broken_node, self.file_path, self.source_code
            )
            variables = self.go_processor.extract_variables(
                broken_node, self.file_path, self.source_code
            )
            tags = self.go_processor.extract_struct_tags(
                broken_node, self.file_path, self.source_code
            )
            imports = self.go_processor.extract_enhanced_imports(
                broken_node, self.file_path, self.source_code
            )

            # All should return empty lists on error
            self.assertEqual(len(packages), 0)
            self.assertEqual(len(constants), 0)
            self.assertEqual(len(variables), 0)
            self.assertEqual(len(tags), 0)
            self.assertEqual(len(imports), 0)
        finally:
            # Restore original method
            self.go_processor.get_node_text = original_get_node_text

    def test_extract_packages_no_package_identifier(self):
        """Test package extraction when package identifier is missing."""
        # Create mock package clause without identifier
        package_node = self.create_mock_node_with_children("package_clause", "package", [], 0, 7)

        # Extract packages
        packages = self.go_processor.extract_packages(
            package_node, self.file_path, self.source_code
        )

        # Should still create package with "anonymous" name
        self.assertEqual(len(packages), 1)
        package = packages[0]
        self.assertEqual(package.name, "package_anonymous")

    def test_extract_constants_no_identifier(self):
        """Test constant extraction when identifier is missing."""
        # Create mock const declaration without identifier
        const_node = self.create_mock_node_with_children(
            "const_declaration", "const = 42", [], 0, 11
        )

        # Extract constants
        constants = self.go_processor.extract_constants(
            const_node, self.file_path, self.source_code
        )

        # Should return empty list when no identifier found
        self.assertEqual(len(constants), 0)

    def test_extract_variables_no_identifier(self):
        """Test variable extraction when identifier is missing."""
        # Create mock var declaration without identifier
        var_node = self.create_mock_node_with_children("var_declaration", "var int = 42", [], 0, 13)

        # Extract variables
        variables = self.go_processor.extract_variables(var_node, self.file_path, self.source_code)

        # Should return empty list when no identifier found
        self.assertEqual(len(variables), 0)

    def test_extract_struct_tags_no_field_name(self):
        """Test struct tag extraction when field name is missing."""
        # Create mock field declaration with tag but no field name
        tag_node = self.create_mock_node("raw_string_literal", '`json:"id"`', 0, 10)
        field_node = self.create_mock_node_with_children(
            "field_declaration", 'int `json:"id"`', [tag_node], 0, 15
        )

        # Extract struct tags
        tags = self.go_processor.extract_struct_tags(field_node, self.file_path, self.source_code)

        # Should still create tag with "unknown" field name
        self.assertEqual(len(tags), 1)
        tag = tags[0]
        self.assertEqual(tag.name, "tag_unknown")

    def test_extract_struct_tags_no_tag(self):
        """Test struct tag extraction when tag is missing."""
        # Create mock field declaration without tag
        field_name_node = self.create_mock_node("identifier", "ID", 0, 2)
        field_name_list = self.create_mock_node_with_children(
            "field_name_list", "ID", [field_name_node], 0, 2
        )
        field_node = self.create_mock_node_with_children(
            "field_declaration", "ID int", [field_name_list], 0, 6
        )

        # Extract struct tags
        tags = self.go_processor.extract_struct_tags(field_node, self.file_path, self.source_code)

        # Should return empty list when no tag found
        self.assertEqual(len(tags), 0)

    def test_extract_enhanced_imports_no_quotes(self):
        """Test enhanced import extraction when no quotes are found."""
        # Create mock import declaration without quotes
        import_node = self.create_mock_node("import_declaration", "import fmt", 0, 10)

        # Extract enhanced imports
        imports = self.go_processor.extract_enhanced_imports(
            import_node, self.file_path, self.source_code
        )

        # Should return empty list when no import path found
        self.assertEqual(len(imports), 0)


if __name__ == "__main__":
    unittest.main()
