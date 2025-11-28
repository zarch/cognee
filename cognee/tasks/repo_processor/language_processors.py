"""
Language processors for extracting code entities from source files.

This module provides specialized processors for different programming languages:
- Go: Import statements, functions, structs, interfaces
- Rust: Use statements, functions, structs, enums, traits
- JavaScript: Import/export statements, functions, classes, variables, JSDoc types
- Generic: Fallback processor for unsupported languages

The processors integrate with the Cognee code analysis pipeline to provide semantic
understanding of code for knowledge graph generation.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

try:
    from tree_sitter_language_pack import Parser, Language
except ImportError:
    from tree_sitter import Parser, Language
from tree_sitter import Node
from cognee.shared.CodeGraphEntities import (
    ImportStatement,
    FunctionDefinition,
    ClassDefinition,
)
from cognee.shared.logging_utils import get_logger

logger = get_logger()


class LanguageProcessor(ABC):
    """Abstract base class for language-specific code processors."""

    def __init__(self, language: str) -> None:
        self.language = language

    @abstractmethod
    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract import/require statements from the AST."""
        pass

    @abstractmethod
    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract function definitions from the AST."""
        pass

    @abstractmethod
    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract class/interface/struct definitions from the AST."""
        pass

    def get_node_text(self, node: Node, source_code: bytes) -> str:
        """Get the text content of a node."""
        return source_code[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")

    def _find_child_by_type(self, node: Node, node_type: str) -> Optional[Node]:
        """Find the first child node of a specific type."""
        if not hasattr(node, "children"):
            return None

        for child in node.children:
            if hasattr(child, "type") and child.type == node_type:
                return child
        return None

    def _find_children_by_type(self, node: Node, node_type: str) -> List[Node]:
        """Find all child nodes of a specific type."""
        if not hasattr(node, "children"):
            return []

        return [
            child for child in node.children if hasattr(child, "type") and child.type == node_type
        ]


class GoProcessor(LanguageProcessor):
    """Processor for Go language code."""

    # Node types for Go based on tree-sitter-go grammar
    IMPORT_NODE_TYPES = ["import_declaration", "import_spec"]
    FUNCTION_NODE_TYPES = ["function_declaration", "method_declaration"]
    CLASS_NODE_TYPES = ["type_declaration", "struct_type", "interface_type", "type_spec"]
    PACKAGE_NODE_TYPES = ["package_clause"]
    VAR_NODE_TYPES = ["var_declaration", "var_spec", "const_declaration"]

    # Additional node types for enhanced Go parsing
    CONST_NODE_TYPES = ["const_declaration", "const_spec"]
    STRUCT_TAG_NODE_TYPES = ["field_tag", "raw_string_literal", "interpreted_string_literal"]

    def __init__(self) -> None:
        super().__init__("go")
        self._language_parser: Parser | None = None
        self._go_language: Language | None = None

    def _get_go_parser(self) -> Parser | None:
        """Lazy initialization of Go tree-sitter parser."""
        try:
            from tree_sitter_language_pack import get_language, get_parser

            if self._language_parser is None:
                self._go_language = get_language("go")
                self._language_parser = get_parser("go")
                # Set the language explicitly using property assignment
                self._language_parser.language = self._go_language

            return self._language_parser
        except ImportError:
            logger.debug(
                "Tree-sitter Go language pack not available, falling back to basic parsing"
            )
            return None

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract Go import statements."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                if node.type == "import_declaration":
                    # Handle import declarations: import "package" or import ( ... )
                    if '"' in node_text:
                        # Simple import: import "package"
                        import_path = self._extract_import_path(node_text)
                        if import_path:
                            import_stmt = ImportStatement(
                                name=import_path.split("/")[-1],  # Use last part of package path
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)
                elif node.type == "import_spec":
                    # Handle individual import specifications within import block
                    import_path = self._extract_import_path(node_text)
                    alias = self._extract_import_alias(node_text)

                    if import_path:
                        # Handle different import types
                        if alias == "_":
                            # Blank import
                            name = f"blank_{import_path.split('/')[-1]}"
                        elif alias == ".":
                            # Dot import
                            name = f"dot_{import_path.split('/')[-1]}"
                        elif alias:
                            # Aliased import
                            name = alias
                        else:
                            # Regular import
                            name = import_path.split("/")[-1]

                        import_stmt = ImportStatement(
                            name=name,
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing Go import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_imports(child, file_path, source_code))

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract Go function and method definitions."""
        functions = []

        if node.type in self.FUNCTION_NODE_TYPES:
            try:
                func_name = "anonymous"
                receiver_info = ""

                if node.type == "function_declaration":
                    # Extract function name
                    func_name_node = self._find_child_by_type(node, "identifier")
                    if func_name_node:
                        func_name = self.get_node_text(func_name_node, source_code)

                elif node.type == "method_declaration":
                    # Extract receiver information first
                    receiver_node = self._find_child_by_type(node, "parameter_list")
                    if receiver_node:
                        receiver_text = self.get_node_text(receiver_node, source_code)
                        receiver_info = receiver_text.strip()

                    # Extract method name
                    func_name_node = self._find_child_by_type(node, "field_identifier")
                    if func_name_node:
                        method_name = self.get_node_text(func_name_node, source_code)
                        func_name = (
                            f"{receiver_info}.{method_name}" if receiver_info else method_name
                        )

                function_def = FunctionDefinition(
                    name=func_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing Go function: {e}")

        # Recursively check children
        for child in node.children:
            functions.extend(self.extract_functions(child, file_path, source_code))

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Go struct and interface definitions."""
        classes = []

        if node.type in self.CLASS_NODE_TYPES:
            try:
                if node.type == "type_declaration":
                    # Handle type declarations: type Name struct { ... } or type Name interface { ... }
                    type_spec = self._find_child_by_type(node, "type_spec")
                    if type_spec:
                        type_name_node = self._find_child_by_type(type_spec, "type_identifier")
                        if type_name_node:
                            type_name = self.get_node_text(type_name_node, source_code)

                            # Check if it's a struct, interface, or other type
                            struct_type = self._find_child_by_type(type_spec, "struct_type")
                            interface_type = self._find_child_by_type(type_spec, "interface_type")

                            if struct_type or interface_type:
                                class_def = ClassDefinition(
                                    name=type_name,
                                    start_point=node.start_point,
                                    end_point=node.end_point,
                                    file_path=file_path,
                                    source_code=source_code[node.start_byte : node.end_byte],
                                )
                                classes.append(class_def)

                elif node.type == "type_spec":
                    # Direct type specification (for more granular parsing)
                    type_name_node = self._find_child_by_type(node, "type_identifier")
                    if type_name_node:
                        type_name = self.get_node_text(type_name_node, source_code)
                        class_def = ClassDefinition(
                            name=type_name,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing Go class/struct/interface: {e}")

        # Recursively check children
        for child in node.children:
            classes.extend(self.extract_classes(child, file_path, source_code))

        return classes

    def _extract_import_path(self, import_text: str) -> str:
        """Extract import path from import text."""
        import re

        match = re.search(r'"([^"]+)"', import_text)
        return match.group(1) if match else ""

    def _extract_import_alias(self, import_text: str) -> str:
        """Extract import alias from import text."""
        import_text = import_text.strip()

        # Handle different import formats
        if import_text.startswith("."):
            return "."
        elif import_text.startswith("_"):
            return "_"
        elif " " in import_text and not import_text.startswith('"'):
            # Aliased import: alias "package"
            parts = import_text.split()
            if len(parts) >= 2 and parts[0] != "import":
                return parts[0]

        return ""

    def _find_child_by_type(self, node: Node, node_type: str) -> Optional[Node]:
        """Find first child node of specified type."""
        for child in node.children:
            if child.type == node_type:
                return child
            # Recursively search
            found = self._find_child_by_type(child, node_type)
            if found:
                return found
        return None

    # Enhanced feature methods for GoProcessor

    def extract_packages(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Go package declarations using ClassDefinition model."""
        packages = []

        if node.type in self.PACKAGE_NODE_TYPES:
            try:
                package_name = "anonymous"

                # Extract package name
                package_name_node = self._find_child_by_type(node, "package_identifier")
                if package_name_node:
                    package_name = self.get_node_text(package_name_node, source_code)

                # Use ClassDefinition to represent packages (no MCP changes required)
                package_def = ClassDefinition(
                    name=f"package_{package_name}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                packages.append(package_def)

            except Exception as e:
                logger.debug(f"Error parsing Go package: {e}")

        # Recursively check children
        for child in node.children:
            packages.extend(self.extract_packages(child, file_path, source_code))

        return packages

    def extract_constants(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Go const declarations using ClassDefinition model."""
        constants = []

        if node.type in self.CONST_NODE_TYPES:
            try:
                if node.type == "const_declaration":
                    # Handle const declaration: const Name = value
                    # Extract from const_spec children, but don't recurse into them to avoid duplicates
                    const_spec = self._find_child_by_type(node, "const_spec")
                    if const_spec:
                        const_name_node = self._find_child_by_type(const_spec, "identifier")
                        if const_name_node:
                            const_name = self.get_node_text(const_name_node, source_code)

                            const_def = ClassDefinition(
                                name=f"const_{const_name}",
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            constants.append(const_def)

                    # Process children that are not const_spec to avoid duplicates
                    for child in node.children:
                        if child.type != "const_spec":
                            constants.extend(self.extract_constants(child, file_path, source_code))
                    return constants

                elif node.type == "const_spec":
                    # Direct const specification (for const blocks)
                    const_name_node = self._find_child_by_type(node, "identifier")
                    if const_name_node:
                        const_name = self.get_node_text(const_name_node, source_code)

                        const_def = ClassDefinition(
                            name=f"const_{const_name}",
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        constants.append(const_def)

            except Exception as e:
                logger.debug(f"Error parsing Go const: {e}")

        # Recursively check children (only if not already processed)
        for child in node.children:
            constants.extend(self.extract_constants(child, file_path, source_code))

        return constants

    def extract_variables(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Go var declarations using ClassDefinition model."""
        variables = []

        if node.type in self.VAR_NODE_TYPES:
            try:
                if node.type == "var_declaration":
                    # Handle var declaration: var Name Type = value
                    # Extract from var_spec children, but don't recurse into them to avoid duplicates
                    var_spec = self._find_child_by_type(node, "var_spec")
                    if var_spec:
                        var_name_list = self._find_child_by_type(var_spec, "var_name_list")
                        if var_name_list:
                            # Extract individual variable names
                            for child in var_name_list.children:
                                if child.type == "identifier":
                                    var_name = self.get_node_text(child, source_code)

                                    var_def = ClassDefinition(
                                        name=f"var_{var_name}",
                                        start_point=child.start_point,
                                        end_point=child.end_point,
                                        file_path=file_path,
                                        source_code=source_code[child.start_byte : child.end_byte],
                                    )
                                    variables.append(var_def)

                    # Process children that are not var_spec to avoid duplicates
                    for child in node.children:
                        if child.type != "var_spec":
                            variables.extend(self.extract_variables(child, file_path, source_code))
                    return variables

                elif node.type == "var_spec":
                    # Direct var specification (for var blocks)
                    var_name_list = self._find_child_by_type(node, "var_name_list")
                    if var_name_list:
                        # Extract individual variable names
                        for child in var_name_list.children:
                            if child.type == "identifier":
                                var_name = self.get_node_text(child, source_code)

                                var_def = ClassDefinition(
                                    name=f"var_{var_name}",
                                    start_point=child.start_point,
                                    end_point=child.end_point,
                                    file_path=file_path,
                                    source_code=source_code[child.start_byte : child.end_byte],
                                )
                                variables.append(var_def)

            except Exception as e:
                logger.debug(f"Error parsing Go var: {e}")

        # Recursively check children (only if not already processed)
        for child in node.children:
            variables.extend(self.extract_variables(child, file_path, source_code))

        return variables

    def extract_struct_tags(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract Go struct field tags using ImportStatement model."""
        tags = []

        if node.type == "field_declaration":
            try:
                # Look for struct field tags
                tag_node = None
                for child in node.children:
                    if child.type in self.STRUCT_TAG_NODE_TYPES:
                        tag_node = child
                        break

                if tag_node:
                    tag_text = self.get_node_text(tag_node, source_code)

                    # Get the field name for context
                    field_name = "unknown"
                    field_name_list = self._find_child_by_type(node, "field_name_list")
                    if field_name_list:
                        name_node = self._find_child_by_type(field_name_list, "identifier")
                        if name_node:
                            field_name = self.get_node_text(name_node, source_code)

                    # Use ImportStatement to represent struct tags (no MCP changes required)
                    tag_def = ImportStatement(
                        name=f"tag_{field_name}",
                        module=f"struct_tag:{tag_text}",
                        start_point=tag_node.start_point,
                        end_point=tag_node.end_point,
                        file_path=file_path,
                        source_code=source_code[tag_node.start_byte : tag_node.end_byte],
                    )
                    tags.append(tag_def)

            except Exception as e:
                logger.debug(f"Error parsing Go struct tag: {e}")

        # Recursively check children
        for child in node.children:
            tags.extend(self.extract_struct_tags(child, file_path, source_code))

        return tags

    def extract_enhanced_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Enhanced Go import analysis with support for complex patterns."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                if node.type == "import_declaration":
                    # Enhanced parsing for import blocks and complex imports
                    if '"' in node_text:
                        import_path = self._extract_import_path_enhanced(node_text)
                        alias = self._extract_import_alias_enhanced(node_text)

                        if import_path:
                            # Enhanced naming for different import types
                            name = self._generate_import_name(import_path, alias)

                            import_stmt = ImportStatement(
                                name=name,
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

                elif node.type == "import_spec":
                    # Enhanced parsing for individual import specifications
                    import_path = self._extract_import_path_enhanced(node_text)
                    alias = self._extract_import_alias_enhanced(node_text)

                    if import_path:
                        name = self._generate_import_name(import_path, alias)

                        import_stmt = ImportStatement(
                            name=name,
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing enhanced Go import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_enhanced_imports(child, file_path, source_code))

        return imports

    def _extract_import_path_enhanced(self, import_text: str) -> str:
        """Enhanced import path extraction with better validation."""
        import re

        # Remove comments and clean up
        import_text = re.sub(r"//.*", "", import_text)
        import_text = import_text.strip()

        # Extract path between quotes
        match = re.search(r'"([^"]+)"', import_text)
        if match:
            return match.group(1)

        return ""

    def _extract_import_alias_enhanced(self, import_text: str) -> str:
        """Enhanced import alias extraction."""
        import_text = import_text.strip()

        # Handle different import formats with better detection
        if import_text.startswith("."):
            return "."
        elif import_text.startswith("_"):
            return "_"
        elif " " in import_text and not import_text.startswith('"'):
            # Aliased import: alias "package"
            parts = import_text.split()
            if len(parts) >= 2 and parts[0] != "import":
                return parts[0]

        return ""

    def _generate_import_name(self, import_path: str, alias: str) -> str:
        """Generate appropriate name for Go imports."""
        if alias == ".":
            return f"dot_{import_path.split('/')[-1]}"
        elif alias == "_":
            return f"blank_{import_path.split('/')[-1]}"
        elif alias:
            return alias
        else:
            return import_path.split("/")[-1]


class RustProcessor(LanguageProcessor):
    """Processor for Rust language code."""

    # Node types for Rust based on tree-sitter-rust grammar (Phase 1 Enhanced)
    IMPORT_NODE_TYPES = ["use_declaration", "use_as_clause", "use_list", "use_wildcard"]
    FUNCTION_NODE_TYPES = ["function_item", "method_item", "assoc_item"]
    CLASS_NODE_TYPES = ["struct_item", "enum_item", "trait_item", "type_item"]
    MODULE_NODE_TYPES = ["mod_item", "mod_declaration"]
    IMPL_NODE_TYPES = ["impl_item", "impl_block"]

    # Phase 1: Additional node types
    CONST_NODE_TYPES = ["const_item"]
    STATIC_NODE_TYPES = ["static_item"]
    ATTRIBUTE_NODE_TYPES = ["attribute_item", "inner_attribute_item", "meta_item"]

    def __init__(self) -> None:
        super().__init__("rust")
        self._language_parser: Parser | None = None
        self._rust_language: Language | None = None

    def _get_rust_parser(self) -> Parser | None:
        """Lazy initialization of Rust tree-sitter parser."""
        try:
            from tree_sitter_language_pack import get_language, get_parser

            if self._language_parser is None:
                self._rust_language = get_language("rust")
                self._language_parser = get_parser("rust")
                # Set the language explicitly using property assignment
                self._language_parser.language = self._rust_language

            return self._language_parser
        except ImportError:
            logger.debug(
                "Tree-sitter Rust language pack not available, falling back to basic parsing"
            )
            return None

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract Rust use statements."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                if node.type == "use_declaration":
                    # Handle use declarations: use std::collections::HashMap;
                    import_path = self._extract_use_path(node_text)
                    alias = self._extract_use_alias(node_text)

                    if import_path:
                        # Handle different use types
                        if alias == "*":
                            # Wildcard import: use std::io::*;
                            name = f"wildcard_{import_path.split('::')[-1]}"
                        elif alias:
                            # Aliased import: use std::io::Result as IoResult;
                            name = alias
                        elif import_path.endswith("::*"):
                            # Wildcard path
                            base_name = import_path.replace("::*", "")
                            name = f"wildcard_{base_name.split('::')[-1]}"
                        else:
                            # Regular import
                            name = import_path.split("::")[-1]

                        import_stmt = ImportStatement(
                            name=name,
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                elif node.type in ["use_as_clause", "use_list", "use_wildcard"]:
                    # Handle individual use specifications
                    import_path = self._extract_use_path(node_text)
                    alias = self._extract_use_alias(node_text)

                    if import_path:
                        name = alias if alias else import_path.split("::")[-1]
                        import_stmt = ImportStatement(
                            name=name,
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing Rust use statement: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_imports(child, file_path, source_code))

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract Rust function and method definitions."""
        functions = []

        if node.type in self.FUNCTION_NODE_TYPES:
            try:
                func_name = "anonymous"

                if node.type == "function_item":
                    # Extract function name
                    func_name_node = self._find_child_by_type(node, "identifier")
                    if func_name_node:
                        func_name = self.get_node_text(func_name_node, source_code)

                elif node.type == "method_item" or node.type == "assoc_item":
                    # Extract method name from implementation blocks
                    func_name_node = self._find_child_by_type(node, "identifier")
                    if func_name_node:
                        method_name = self.get_node_text(func_name_node, source_code)
                        func_name = method_name

                function_def = FunctionDefinition(
                    name=func_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust function: {e}")

        # Recursively check children
        for child in node.children:
            functions.extend(self.extract_functions(child, file_path, source_code))

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Rust struct, enum, and trait definitions."""
        classes = []

        if node.type in self.CLASS_NODE_TYPES:
            try:
                type_name = "anonymous"

                # Extract type name
                type_name_node = self._find_child_by_type(node, "type_identifier")
                if not type_name_node:
                    type_name_node = self._find_child_by_type(node, "identifier")

                if type_name_node:
                    type_name = self.get_node_text(type_name_node, source_code)

                    class_def = ClassDefinition(
                        name=type_name,
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust struct/enum/trait: {e}")

        # Recursively check children
        for child in node.children:
            classes.extend(self.extract_classes(child, file_path, source_code))

        return classes

    # Phase 1 Enhancement Methods

    def extract_modules(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Phase 1: Extract Rust module definitions using ClassDefinition model."""
        modules = []

        if node.type in self.MODULE_NODE_TYPES:
            try:
                module_name = "anonymous"

                # Extract module name
                module_name_node = self._find_child_by_type(node, "identifier")
                if module_name_node:
                    module_name = self.get_node_text(module_name_node, source_code)

                # Use ClassDefinition to represent modules (Phase 1 - no MCP changes)
                module_def = ClassDefinition(
                    name=f"module_{module_name}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                modules.append(module_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust module: {e}")

        # Recursively check children
        for child in node.children:
            modules.extend(self.extract_modules(child, file_path, source_code))

        return modules

    def extract_constants(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Phase 1: Extract Rust const items using ClassDefinition model."""
        constants = []

        if node.type in self.CONST_NODE_TYPES:
            try:
                const_name = "anonymous"

                # Extract const name
                const_name_node = self._find_child_by_type(node, "identifier")
                if const_name_node:
                    const_name = self.get_node_text(const_name_node, source_code)

                # Use ClassDefinition to represent constants (Phase 1 - no MCP changes)
                const_def = ClassDefinition(
                    name=f"const_{const_name}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                constants.append(const_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust const: {e}")

        # Recursively check children
        for child in node.children:
            constants.extend(self.extract_constants(child, file_path, source_code))

        return constants

    def extract_statics(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Phase 1: Extract Rust static items using ClassDefinition model."""
        statics = []

        if node.type in self.STATIC_NODE_TYPES:
            try:
                static_name = "anonymous"

                # Extract static name
                static_name_node = self._find_child_by_type(node, "identifier")
                if static_name_node:
                    static_name = self.get_node_text(static_name_node, source_code)

                # Use ClassDefinition to represent static variables (Phase 1 - no MCP changes)
                static_def = ClassDefinition(
                    name=f"static_{static_name}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                statics.append(static_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust static: {e}")

        # Recursively check children
        for child in node.children:
            statics.extend(self.extract_statics(child, file_path, source_code))

        return statics

    def extract_attributes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Phase 1: Extract Rust attributes using ImportStatement model."""
        attributes = []

        if node.type in self.ATTRIBUTE_NODE_TYPES:
            try:
                attr_text = self.get_node_text(node, source_code)

                # Clean up attribute text to extract the content between brackets
                attr_name = attr_text.strip()
                # Find content between brackets
                if "[" in attr_name and "]" in attr_name:
                    start_idx = attr_name.find("[") + 1
                    end_idx = attr_name.rfind("]")
                    attr_name = attr_name[start_idx:end_idx].strip()

                # For inner attributes, keep the ! prefix
                if attr_text.startswith("#!["):
                    attr_name = "!" + attr_name

                # Use ImportStatement to represent attributes (Phase 1 - no MCP changes)
                attr_def = ImportStatement(
                    name=f"attr_{attr_name}",
                    module="attribute",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                attributes.append(attr_def)

            except Exception as e:
                logger.debug(f"Error parsing Rust attribute: {e}")

        # Recursively check children
        for child in node.children:
            attributes.extend(self.extract_attributes(child, file_path, source_code))

        return attributes

    def extract_enhanced_use_statements(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Phase 1: Enhanced use statement analysis with support for complex patterns."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                if node.type == "use_declaration":
                    # Enhanced parsing for various use statement patterns
                    import_path = self._extract_use_path_enhanced(node_text)
                    alias = self._extract_use_alias_enhanced(node_text)

                    if import_path:
                        # Handle different use types with better naming
                        name = self._generate_use_name(import_path, alias)

                        # For wildcard imports, the module should be the base path without the wildcard
                        module_path = import_path
                        if import_path.endswith("::*"):
                            module_path = import_path[:-3]  # Remove the ::* part
                        elif import_path.endswith("*"):
                            module_path = import_path[:-1]  # Remove the * part

                        import_stmt = ImportStatement(
                            name=name,
                            module=module_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                elif node.type in ["use_as_clause", "use_list", "use_wildcard"]:
                    # Handle complex use specifications
                    for use_spec in self._parse_use_list(node_text):
                        import_path = self._extract_use_path_enhanced(use_spec)
                        alias = self._extract_use_alias_enhanced(use_spec)

                        if import_path:
                            name = self._generate_use_name(import_path, alias)
                            import_stmt = ImportStatement(
                                name=name,
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing enhanced Rust use statement: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_enhanced_use_statements(child, file_path, source_code))

        return imports

    def _extract_use_path_enhanced(self, use_text: str) -> str:
        """Phase 1: Enhanced use path extraction with support for self/super/crate."""
        import re

        # Remove comments and clean up
        use_text = re.sub(r"//.*", "", use_text)
        use_text = use_text.strip()

        # Extract path (excluding 'use' keyword and alias)
        if use_text.startswith("use "):
            use_text = use_text[4:].strip()

        # Handle 'as' clauses
        if " as " in use_text:
            use_text = use_text.split(" as ")[0].strip()

        # Handle use list with braces
        if use_text.startswith("{") and use_text.endswith("}"):
            # Extract individual paths from the list
            use_text = use_text[1:-1].strip()

        # Clean up whitespace and semicolons
        use_text = use_text.rstrip(";").strip()

        return use_text

    def _extract_use_alias_enhanced(self, use_text: str) -> str:
        """Phase 1: Enhanced alias extraction."""
        import re

        # Check for alias pattern
        if " as " in use_text:
            alias_part = use_text.split(" as ")[1].strip()
            # Remove semicolon if present
            alias = alias_part.rstrip(";").strip()
            return alias

        # Check for wildcard
        if use_text.endswith("*") or use_text.endswith("::*"):
            return "*"

        return ""

    def _generate_use_name(self, import_path: str, alias: str) -> str:
        """Phase 1: Generate appropriate name for use statements."""
        if alias == "*":
            return f"wildcard_{import_path.split('::')[-1]}"
        elif alias:
            return alias
        elif import_path.endswith("*") or import_path.endswith("::*"):
            base_name = import_path.rstrip("*").rstrip(":")
            return f"wildcard_{base_name.split('::')[-1]}"
        else:
            return import_path.split("::")[-1]

    def _parse_use_list(self, use_list_text: str) -> List[str]:
        """Phase 1: Parse use list statements into individual use specifications."""
        import re

        # Handle use lists like: use std::{io, fs, path};
        if "{" in use_list_text:
            # Extract content inside braces
            match = re.search(r"\{([^}]+)\}", use_list_text)
            if match:
                list_content = match.group(1).strip()

                # Split by commas and clean up
                items = []
                for item in list_content.split(","):
                    item = item.strip()
                    if item:
                        items.append(item)

                return items

        # Handle self/crate patterns
        if "self::" in use_list_text or "super::" in use_list_text or "crate::" in use_list_text:
            return [use_list_text]

        # Single item
        return [use_list_text]

    def _extract_use_path(self, use_text: str) -> str:
        """Extract use path from use statement text."""
        import re

        # Remove comments and clean up
        use_text = re.sub(r"//.*", "", use_text)
        use_text = use_text.strip()

        # Extract path (excluding 'use' keyword and alias)
        if use_text.startswith("use "):
            use_text = use_text[4:].strip()

        # Handle 'as' clauses
        if " as " in use_text:
            use_text = use_text.split(" as ")[0].strip()

        # Clean up whitespace and semicolons
        use_text = use_text.rstrip(";").strip()

        return use_text

    def _extract_use_alias(self, use_text: str) -> str:
        """Extract alias from use statement text."""
        import re

        # Check for alias pattern
        if " as " in use_text:
            alias_part = use_text.split(" as ")[1].strip()
            # Remove semicolon if present
            alias = alias_part.rstrip(";").strip()
            return alias

        # Check for wildcard (both ::* and *)
        if "::*" in use_text or (use_text.endswith(";*") or use_text.endswith("*")):
            return "*"

        return ""

    def _find_child_by_type(self, node: Node, node_type: str) -> Optional[Node]:
        """Find first child node of specified type."""
        for child in node.children:
            if child.type == node_type:
                return child
            # Recursively search
            found = self._find_child_by_type(child, node_type)
            if found:
                return found
        return None


class JavascriptProcessor(LanguageProcessor):
    """Processor for JavaScript language code with ES6+ and CommonJS support."""

    # Node types for JavaScript based on tree-sitter-javascript grammar
    IMPORT_NODE_TYPES = [
        "import_statement",
        "export_statement",
        "import_declaration",
        "require",
        "call_expression",
        "variable_declaration",  # Include variable_declaration for CommonJS require
    ]
    FUNCTION_NODE_TYPES = [
        "function_declaration",
        "function_expression",
        "arrow_function",
        "method_definition",
        "generator_function",
        "async_function",
    ]
    CLASS_NODE_TYPES = ["class_declaration", "class_expression", "export_statement"]

    # Enhanced features (Phase 1 - no MCP changes)
    VARIABLE_NODE_TYPES = ["variable_declaration", "lexical_declaration"]
    INTERFACE_NODE_TYPES = []  # JSDoc interfaces in .js files
    ENUM_NODE_TYPES = []  # JSDoc enums in .js files
    TYPE_NODE_TYPES = []  # JSDoc types in .js files
    DECORATOR_NODE_TYPES = ["decorator", "identifier"]  # ES decorators

    def __init__(self) -> None:
        super().__init__("javascript")
        self._language_parser: Parser | None = None
        self._javascript_language: Language | None = None

    def _get_javascript_parser(self) -> Parser | None:
        """Lazy initialization of JavaScript tree-sitter parser."""
        try:
            from tree_sitter_language_pack import get_language, get_parser

            if self._language_parser is None:
                self._javascript_language = get_language("javascript")
                self._language_parser = get_parser("javascript")
                # Note: The parser from get_parser is already configured

            return self._language_parser
        except ImportError:
            logger.debug(
                "Tree-sitter JavaScript language pack not available, falling back to basic parsing"
            )
            return None

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract JavaScript import statements (ES6, CommonJS, dynamic)."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                if node.type == "import_statement":
                    # Handle ES6 imports using tree-sitter structure
                    # Extract import specifier and source
                    import_specifier = self._find_child_by_type(node, "import_specifier")
                    string_literal = self._find_child_by_type(node, "string")

                    import_name = "import"
                    import_path = ""

                    if string_literal:
                        import_path = self.get_node_text(string_literal, source_code).strip("\"'")

                    if import_specifier:
                        import_name = self.get_node_text(import_specifier, source_code)

                    if import_path:
                        import_stmt = ImportStatement(
                            name=import_name,
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                elif node.type == "export_statement":
                    # Handle ES6 exports
                    string_literal = self._find_child_by_type(node, "string")
                    if string_literal:
                        import_path = self.get_node_text(string_literal, source_code).strip("\"'")
                        import_name = "export"

                        import_stmt = ImportStatement(
                            name=f"export_{import_name}",
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                elif node.type == "call_expression":
                    # Handle CommonJS require using tree-sitter
                    function_node = self._find_child_by_type(node, "identifier")
                    if (
                        function_node
                        and self.get_node_text(function_node, source_code) == "require"
                    ):
                        # Find the argument (module path)
                        arguments = self._find_child_by_type(node, "arguments")
                        if arguments:
                            string_literal = self._find_child_by_type(arguments, "string")
                            if string_literal:
                                import_path = self.get_node_text(string_literal, source_code).strip(
                                    "\"'"
                                )
                                import_name = "required_module"

                                if import_path:
                                    import_stmt = ImportStatement(
                                        name=f"require_{import_name}",
                                        module=import_path,
                                        start_point=node.start_point,
                                        end_point=node.end_point,
                                        file_path=file_path,
                                        source_code=source_code[node.start_byte : node.end_byte],
                                    )
                                    imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_imports(child, file_path, source_code))

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract JavaScript function definitions."""
        functions = []

        if node.type in self.FUNCTION_NODE_TYPES:
            try:
                func_name = "anonymous"

                if node.type in ["function_declaration", "function_expression"]:
                    # Extract function name using tree-sitter
                    func_name_node = self._find_child_by_type(node, "identifier")
                    if func_name_node:
                        func_name = self.get_node_text(func_name_node, source_code)

                elif node.type == "method_definition":
                    # Extract method name using tree-sitter
                    method_name_node = self._find_child_by_type(node, "property_identifier")
                    if method_name_node:
                        func_name = self.get_node_text(method_name_node, source_code)

                elif node.type == "arrow_function":
                    # Arrow functions are usually anonymous
                    func_name = "arrow_function"

                function_def = FunctionDefinition(
                    name=func_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript function: {e}")

        # Recursively check children
        for child in node.children:
            functions.extend(self.extract_functions(child, file_path, source_code))

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract JavaScript class definitions."""
        classes = []

        if node.type in self.CLASS_NODE_TYPES:
            try:
                class_name = "anonymous"

                if node.type in ["class_declaration", "class_expression"]:
                    # Extract class name using tree-sitter
                    class_name_node = self._find_child_by_type(node, "identifier")
                    if class_name_node:
                        class_name = self.get_node_text(class_name_node, source_code)

                elif node.type == "export_statement":
                    # Check if this is an exported class using tree-sitter
                    class_node = self._find_child_by_type(node, "class_declaration")
                    if class_node:
                        class_name_node = self._find_child_by_type(class_node, "identifier")
                        if class_name_node:
                            class_name = self.get_node_text(class_name_node, source_code)

                if class_name != "anonymous":
                    class_def = ClassDefinition(
                        name=class_name,
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript class: {e}")

        # Recursively check children
        for child in node.children:
            classes.extend(self.extract_classes(child, file_path, source_code))

        return classes

    # Enhanced feature methods (Phase 1)

    def extract_variables(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract JavaScript variable declarations using ClassDefinition model."""
        variables = []

        if node.type in self.VARIABLE_NODE_TYPES:
            try:
                # Extract variable names from declarators
                declarators = self._find_children_by_type(node, "variable_declarator")
                for declarator in declarators:
                    var_name_node = self._find_child_by_type(declarator, "identifier")
                    if var_name_node:
                        var_name = self.get_node_text(var_name_node, source_code)

                        # Determine variable type (const, let, var)
                        var_kind = "var"
                        if node.type == "lexical_declaration":
                            # Check if it's const or let
                            kind_node = self._find_child_by_type(node, "const")
                            if kind_node:
                                var_kind = "const"
                            else:
                                var_kind = "let"

                        var_def = ClassDefinition(
                            name=f"{var_kind}_{var_name}",
                            start_point=declarator.start_point,
                            end_point=declarator.end_point,
                            file_path=file_path,
                            source_code=source_code[declarator.start_byte : declarator.end_byte],
                        )
                        variables.append(var_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript variable: {e}")

        # Recursively check children
        for child in node.children:
            variables.extend(self.extract_variables(child, file_path, source_code))

        return variables

    def extract_interfaces(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract JSDoc interface-like structures from JavaScript."""
        interfaces = []

        # Look for JSDoc comments that define interfaces
        if node.type == "comment":
            try:
                comment_text = self.get_node_text(node, source_code)
                if "@interface" in comment_text:
                    # Extract interface name from JSDoc
                    interface_name = self._extract_jsdoc_interface_name(comment_text)
                    if interface_name:
                        interface_def = ClassDefinition(
                            name=f"interface_{interface_name}",
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        interfaces.append(interface_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript interface: {e}")

        # Recursively check children
        for child in node.children:
            interfaces.extend(self.extract_interfaces(child, file_path, source_code))

        return interfaces

    def extract_enums(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract JSDoc enum-like structures from JavaScript."""
        enums = []

        # Look for JSDoc comments that define enums
        if node.type == "comment":
            try:
                comment_text = self.get_node_text(node, source_code)
                if "@enum" in comment_text:
                    # Extract enum name from JSDoc
                    enum_name = self._extract_jsdoc_enum_name(comment_text)
                    if enum_name:
                        enum_def = ClassDefinition(
                            name=f"enum_{enum_name}",
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        enums.append(enum_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript enum: {e}")

        # Recursively check children
        for child in node.children:
            enums.extend(self.extract_enums(child, file_path, source_code))

        return enums

    def extract_types(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract JSDoc type definitions from JavaScript."""
        types = []

        # Look for JSDoc type definitions
        if node.type == "comment":
            try:
                comment_text = self.get_node_text(node, source_code)
                if "@typedef" in comment_text:
                    # Extract type name from JSDoc
                    type_name = self._extract_jsdoc_typedef_name(comment_text)
                    if type_name:
                        type_def = ClassDefinition(
                            name=f"type_{type_name}",
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        types.append(type_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript type: {e}")

        # Recursively check children
        for child in node.children:
            types.extend(self.extract_types(child, file_path, source_code))

        return types

    def extract_decorators(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract ES decorators from JavaScript."""
        decorators = []

        if (
            node.type in self.DECORATOR_NODE_TYPES
            and hasattr(node, "text")
            and node.text
            and node.text.startswith(b"@")
        ):
            try:
                decorator_text = self.get_node_text(node, source_code)

                # Extract decorator name
                decorator_name = decorator_text.lstrip("@").strip()

                # Use ImportStatement to represent decorators (Phase 1)
                decorator_def = ImportStatement(
                    name=f"decorator_{decorator_name}",
                    module="decorator",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                decorators.append(decorator_def)

            except Exception as e:
                logger.debug(f"Error parsing JavaScript decorator: {e}")

        # Recursively check children
        for child in node.children:
            decorators.extend(self.extract_decorators(child, file_path, source_code))

        return decorators

    def extract_enhanced_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Enhanced JavaScript import analysis with complex pattern support."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                if node.type == "import_statement":
                    # Enhanced ES6 import parsing using text extraction
                    import_path = self._extract_import_path(node_text)
                    import_names = [self._extract_import_alias(node_text)]

                    # For default imports
                    if import_names == ["import"]:
                        # Extract actual default import name
                        if node_text.startswith("import "):
                            parts = node_text.split(" from ")
                            if len(parts) >= 2:
                                import_part = parts[0].replace("import ", "").strip()
                                if (
                                    import_part
                                    and import_part != "{"
                                    and not import_part.startswith("{")
                                ):
                                    import_names = [import_part]

                    for import_name in import_names:
                        if import_name and import_path:
                            import_stmt = ImportStatement(
                                name=import_name,
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

                elif (
                    node.type in ["variable_declaration", "call_expression"]
                    or "require" in node_text
                ):
                    # Enhanced CommonJS parsing using text extraction
                    if "require" in node_text:
                        import_path = self._extract_import_path(node_text)
                        import_name = self._extract_import_alias(node_text)

                        if import_name and import_path:
                            import_stmt = ImportStatement(
                                name=import_name,
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_enhanced_imports(child, file_path, source_code))

        return imports

    # Enhanced methods that tests expect

    def extract_enhanced_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Enhanced JavaScript function extraction."""
        functions = []

        if node.type in self.FUNCTION_NODE_TYPES:
            try:
                # Use text extraction for function names
                node_text = self.get_node_text(node, source_code)
                func_name = self._extract_function_name(node_text)

                function_def = FunctionDefinition(
                    name=func_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript function: {e}")

        # Also handle variable declarations that contain arrow functions
        elif node.type in self.VARIABLE_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)
                if "=>" in node_text or "function" in node_text:
                    func_name = self._extract_function_name(node_text)
                    if func_name:
                        function_def = FunctionDefinition(
                            name=func_name,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript arrow function: {e}")

        # Recursively check children
        for child in node.children:
            functions.extend(self.extract_enhanced_functions(child, file_path, source_code))

        return functions

    def extract_enhanced_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Enhanced JavaScript class extraction."""
        classes = []

        if node.type in self.CLASS_NODE_TYPES:
            try:
                # Use text extraction for class names
                node_text = self.get_node_text(node, source_code)
                class_name = self._extract_class_name(node_text)

                if class_name:
                    class_def = ClassDefinition(
                        name=class_name,
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript class: {e}")

        # Recursively check children
        for child in node.children:
            classes.extend(self.extract_enhanced_classes(child, file_path, source_code))

        return classes

    def extract_enhanced_variables(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Enhanced JavaScript variable extraction."""
        variables = []

        if node.type in self.VARIABLE_NODE_TYPES:
            try:
                # Extract variable names from text
                node_text = self.get_node_text(node, source_code)

                # Determine variable type (const, let, var)
                var_kind = "var"
                if node_text.startswith("const "):
                    var_kind = "const"
                elif node_text.startswith("let "):
                    var_kind = "let"
                elif node_text.startswith("var "):
                    var_kind = "var"

                # Extract variable name (simple regex for testing)
                import re

                match = re.search(r"(?:const|let|var)\s+(\w+)", node_text)
                if match:
                    var_name = match.group(1)

                    var_def = ClassDefinition(
                        name=f"{var_kind}_{var_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    variables.append(var_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript variable: {e}")

        # Recursively check children
        for child in node.children:
            variables.extend(self.extract_enhanced_variables(child, file_path, source_code))

        return variables

    def extract_enhanced_interfaces(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Enhanced JavaScript interface extraction."""
        interfaces = []

        # Look for JSDoc comments that define interfaces
        if node.type == "comment":
            try:
                node_text = self.get_node_text(node, source_code)
                if "@interface" in node_text or "@typedef" in node_text:
                    # Extract interface name from JSDoc
                    import re

                    if "@typedef" in node_text:
                        match = re.search(r"@typedef\s+{[^}]*}\s*(\w+)", node_text)
                    else:
                        match = re.search(r"@interface\s+(\w+)", node_text)

                    if match:
                        interface_name = match.group(1)
                        interface_def = ClassDefinition(
                            name=f"interface_{interface_name}",
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        interfaces.append(interface_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript interface: {e}")

        # Recursively check children
        for child in node.children:
            interfaces.extend(self.extract_enhanced_interfaces(child, file_path, source_code))

        return interfaces

    def extract_enhanced_decorators(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Enhanced JavaScript decorator extraction."""
        decorators = []

        if node.type in self.DECORATOR_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                # Check if it's actually a decorator (starts with @)
                if node_text.startswith("@"):
                    # Extract decorator name
                    decorator_name = node_text.lstrip("@").strip()

                    # Clean up decorator name (remove parameters if any)
                    if "(" in decorator_name:
                        decorator_name = decorator_name.split("(")[0].strip()

                    decorator_def = ImportStatement(
                        name=f"@{decorator_name}",
                        module="decorator",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    decorators.append(decorator_def)

            except Exception as e:
                logger.debug(f"Error parsing enhanced JavaScript decorator: {e}")

        # Recursively check children
        for child in node.children:
            decorators.extend(self.extract_enhanced_decorators(child, file_path, source_code))

        return decorators

    # Helper methods for tests

    def _extract_import_path(self, import_text: str) -> str:
        """Extract import path for testing."""
        import re

        match = re.search(r'"([^"]+)"', import_text)
        return match.group(1) if match else ""

    def _extract_import_alias(self, import_text: str) -> str:
        """Extract import alias for testing."""
        import re

        import_text = import_text.strip()

        # ES6 default import
        if import_text.startswith("import ") and " from " in import_text:
            match = re.search(r"import\s+(\w+)\s+from", import_text)
            if match:
                return match.group(1)

        # ES6 namespace import
        if "* as " in import_text:
            match = re.search(r"\* as\s+(\w+)", import_text)
            if match:
                return match.group(1)

        # ES6 aliased import
        if " as " in import_text:
            match = re.search(r"(\w+)\s+as\s+(\w+)", import_text)
            if match:
                return match.group(2)

        # CommonJS require
        if "require(" in import_text:
            # Handle destructured requires: const { readFile } = require("fs")
            if "const {" in import_text:
                match = re.search(r"const\s*\{\s*(\w+)", import_text)
                if match:
                    return match.group(1)
            # Handle simple requires: const fs = require("fs")
            elif "const " in import_text:
                match = re.search(r"const\s+(\w+)", import_text)
                if match:
                    return match.group(1)
            # Handle let and var
            elif "let {" in import_text:
                match = re.search(r"let\s*\{\s*(\w+)", import_text)
                if match:
                    return match.group(1)
            elif "let " in import_text:
                match = re.search(r"let\s+(\w+)", import_text)
                if match:
                    return match.group(1)
            elif "var {" in import_text:
                match = re.search(r"var\s*\{\s*(\w+)", import_text)
                if match:
                    return match.group(1)
            elif "var " in import_text:
                match = re.search(r"var\s+(\w+)", import_text)
                if match:
                    return match.group(1)

        return "import"

    def _extract_function_name(self, function_text: str) -> str:
        """Extract function name for testing."""
        import re

        # Regular function
        if function_text.startswith("function "):
            match = re.search(r"function\s+(\w+)", function_text)
            if match:
                return match.group(1)

        # Async function
        if function_text.startswith("async function "):
            match = re.search(r"async function\s+(\w+)", function_text)
            if match:
                return match.group(1)

        # Arrow function assignment
        if "const " in function_text and " => " in function_text:
            match = re.search(r"const\s+(\w+)\s*=", function_text)
            if match:
                return match.group(1)

        # Method in class or standalone method definition
        if "(" in function_text:
            # Extract method name (improved heuristic)
            lines = function_text.strip().split("\n")
            if lines:
                first_line = lines[0].strip()
                if "(" in first_line:
                    method_part = first_line.split("(")[0].strip()
                    if method_part:
                        # Handle both "methodName()" and "methodName" patterns
                        method_part = method_part.rstrip("()")
                        return method_part

        return ""

    def _extract_class_name(self, class_text: str) -> str:
        """Extract class name for testing."""
        import re

        if class_text.startswith("class "):
            match = re.search(r"class\s+(\w+)", class_text)
            if match:
                return match.group(1)

        if "export default class " in class_text:
            match = re.search(r"export default class\s+(\w+)", class_text)
            if match:
                return match.group(1)

        return ""

    # Helper methods

    def _extract_es6_import_path(self, import_text: str) -> str:
        """Extract module path from ES6 import statement."""
        # This method should use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_es6_import_name(self, import_text: str) -> str:
        """Extract name from ES6 import statement."""
        # This method should use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_es6_import_path_enhanced(self, import_text: str) -> str:
        """Enhanced ES6 import path extraction."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_es6_import_names_enhanced(self, import_text: str) -> List[str]:
        """Enhanced ES6 import name extraction for multiple imports."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return []

    def _extract_require_path(self, require_text: str) -> str:
        """Extract module path from CommonJS require statement."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_require_name(self, require_text: str) -> str:
        """Extract variable name from CommonJS require statement."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return "required_module"

    def _extract_require_path_enhanced(self, require_text: str) -> str:
        """Enhanced CommonJS require path extraction."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_require_name_enhanced(self, require_text: str) -> str:
        """Enhanced CommonJS require name extraction."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return "required_module"

    def _extract_export_name(self, export_text: str) -> str:
        """Extract name from ES6 export statement."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return "export_name"

    def _extract_jsdoc_interface_name(self, comment_text: str) -> str:
        """Extract interface name from JSDoc comment."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_jsdoc_enum_name(self, comment_text: str) -> str:
        """Extract enum name from JSDoc comment."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _extract_jsdoc_typedef_name(self, comment_text: str) -> str:
        """Extract typedef name from JSDoc comment."""
        # Use tree-sitter parsing instead of regex
        # For now, keep basic extraction - will be improved with tree-sitter usage
        return ""

    def _find_child_by_type(self, node: Node, node_type: str) -> Optional[Node]:
        """Find first child node of specified type."""
        for child in node.children:
            if child.type == node_type:
                return child
            # Recursively search
            found = self._find_child_by_type(child, node_type)
            if found:
                return found
        return None

    def _find_children_by_type(self, node: Node, node_type: str) -> List[Node]:
        """Find all child nodes of specified type."""
        children = []
        for child in node.children:
            if child.type == node_type:
                children.append(child)
            # Recursively search
            children.extend(self._find_children_by_type(child, node_type))
        return children


class TypeScriptProcessor(JavascriptProcessor):
    """Processor for TypeScript language code with type-aware analysis."""

    # Override language
    def __init__(self) -> None:
        super().__init__()
        self.language = "typescript"
        self._language_parser: Parser | None = None
        self._typescript_language: Language | None = None

    # TypeScript-specific node types based on tree-sitter-typescript grammar
    IMPORT_NODE_TYPES = [
        "import_statement",
        "export_statement",
        "import_declaration",
        "require",
        "call_expression",
        "variable_declaration",
        "import_alias_specifier",
        "namespace_import",
        "named_imports",
        "type_import",
        "default_type_import",  # TypeScript-specific type imports
    ]
    FUNCTION_NODE_TYPES = [
        "function_declaration",
        "function_expression",
        "arrow_function",
        "method_definition",
        "generator_function",
        "async_function",
        "method_signature",
        "call_signature",
        "construct_signature",
    ]
    CLASS_NODE_TYPES = [
        "class_declaration",
        "class_expression",
        "export_statement",
        "interface_declaration",
        "type_alias_declaration",
        "enum_declaration",
    ]

    # TypeScript-specific node types
    INTERFACE_NODE_TYPES = [
        "interface_declaration",
        "interface_body",
        "property_signature",
        "method_signature",
        "index_signature",
        "call_signature",
        "construct_signature",
        "type_parameter",
        "type_predicate",
    ]
    ENUM_NODE_TYPES = ["enum_declaration", "enum_body", "enum_member"]
    TYPE_NODE_TYPES = [
        "type_alias_declaration",
        "type_annotation",
        "type_identifier",
        "type_argument",
        "type_parameters",
        "type_parameter_list",
        "union_type",
        "intersection_type",
        "tuple_type",
        "array_type",
        "generic_type",
        "mapped_type",
        "conditional_type",
        "infer_type",
    ]
    NAMESPACE_NODE_TYPES = [
        "namespace_declaration",
        "module_declaration",
        "ambient_declaration",
        "global_declaration",
        "internal_module",
        "external_module",
    ]
    DECORATOR_NODE_TYPES = [
        "decorator",
        "decorator_list",
        "call_expression",  # Enhanced for TypeScript decorators
    ]

    # Additional TypeScript constructs
    ABSTRACT_NODE_TYPES = ["abstract_class_declaration", "abstract_method_signature"]
    GENERIC_NODE_TYPES = ["type_parameters", "type_argument_list", "type_constraint"]

    def _get_typescript_parser(self) -> Parser | None:
        """Lazy initialization of TypeScript tree-sitter parser."""
        try:
            from tree_sitter_language_pack import get_language, get_parser

            if self._language_parser is None:
                # Try to get TypeScript parser, fallback to JavaScript if needed
                try:
                    self._typescript_language = get_language("typescript")
                    self._language_parser = get_parser("typescript")
                except ImportError:
                    # Fallback to JavaScript parser for TypeScript
                    self._typescript_language = get_language("javascript")
                    self._language_parser = get_parser("javascript")

                # Set the language explicitly using property assignment
                self._language_parser.language = self._typescript_language

            return self._language_parser
        except ImportError:
            logger.debug(
                "Tree-sitter TypeScript language pack not available, falling back to JavaScript parsing"
            )
            return self._get_javascript_parser()

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract TypeScript import statements (including type imports)."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                # Handle TypeScript-specific type imports
                if "import type" in node_text:
                    import_path = self._extract_import_path(node_text)
                    import_names = self._extract_type_import_names(node_text)

                    # For basic method, just take the first type name
                    if import_names and import_path:
                        import_name = import_names[0]
                        import_stmt = ImportStatement(
                            name=f"type_{import_name}",
                            module=import_path,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                # Handle regular TypeScript imports (inherit from JavaScript)
                elif any(keyword in node_text for keyword in ["import", "require", "export"]):
                    # Use parent class method for regular imports
                    imports.extend(super().extract_imports(node, file_path, source_code))

            except Exception as e:
                logger.debug(f"Error parsing TypeScript import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_imports(child, file_path, source_code))

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract TypeScript function definitions with type annotations."""
        functions = []

        if node.type in self.FUNCTION_NODE_TYPES:
            try:
                # Use parent class method as base
                functions.extend(super().extract_functions(node, file_path, source_code))

                # Add TypeScript-specific function signatures
                if node.type in ["method_signature", "call_signature", "construct_signature"]:
                    func_name = self._extract_function_signature_name(node, source_code)

                    function_def = FunctionDefinition(
                        name=func_name,
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript function: {e}")

        # Recursively check children
        for child in node.children:
            functions.extend(self.extract_functions(child, file_path, source_code))

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract TypeScript classes, interfaces, and type declarations."""
        classes = []

        if node.type in self.CLASS_NODE_TYPES:
            try:
                # Use parent class method for regular classes
                if node.type in ["class_declaration", "class_expression"]:
                    classes.extend(super().extract_classes(node, file_path, source_code))

                # Handle TypeScript-specific constructs
                elif node.type == "interface_declaration":
                    interface_name = self._extract_interface_name(node, source_code)

                    class_def = ClassDefinition(
                        name=f"interface_{interface_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

                elif node.type == "type_alias_declaration":
                    type_name = self._extract_type_alias_name(node, source_code)

                    class_def = ClassDefinition(
                        name=f"type_{type_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

                elif node.type == "enum_declaration":
                    enum_name = self._extract_enum_name(node, source_code)

                    class_def = ClassDefinition(
                        name=f"enum_{enum_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript class/type: {e}")

        # Recursively check children
        for child in node.children:
            classes.extend(self.extract_classes(child, file_path, source_code))

        return classes

    # TypeScript-specific extraction methods

    def extract_interfaces(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract TypeScript interface declarations."""
        interfaces = []

        if node.type in self.INTERFACE_NODE_TYPES:
            try:
                if node.type == "interface_declaration":
                    interface_name = self._extract_interface_name(node, source_code)

                    interface_def = ClassDefinition(
                        name=f"interface_{interface_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    interfaces.append(interface_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript interface: {e}")

        # Recursively check children
        for child in node.children:
            interfaces.extend(self.extract_interfaces(child, file_path, source_code))

        return interfaces

    def extract_enums(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract TypeScript enum declarations."""
        enums = []

        if node.type in self.ENUM_NODE_TYPES:
            try:
                if node.type == "enum_declaration":
                    enum_name = self._extract_enum_name(node, source_code)

                    enum_def = ClassDefinition(
                        name=f"enum_{enum_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    enums.append(enum_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript enum: {e}")

        # Recursively check children
        for child in node.children:
            enums.extend(self.extract_enums(child, file_path, source_code))

        return enums

    def extract_type_aliases(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract TypeScript type alias declarations."""
        type_aliases = []

        if node.type in self.TYPE_NODE_TYPES:
            try:
                if node.type == "type_alias_declaration":
                    type_name = self._extract_type_alias_name(node, source_code)

                    type_def = ClassDefinition(
                        name=f"type_{type_name}",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    type_aliases.append(type_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript type alias: {e}")

        # Recursively check children
        for child in node.children:
            type_aliases.extend(self.extract_type_aliases(child, file_path, source_code))

        return type_aliases

    def extract_namespaces(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract TypeScript namespace/module declarations."""
        namespaces = []

        if node.type in self.NAMESPACE_NODE_TYPES:
            try:
                namespace_name = self._extract_namespace_name(node, source_code)

                namespace_def = ClassDefinition(
                    name=f"namespace_{namespace_name}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                namespaces.append(namespace_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript namespace: {e}")

        # Recursively check children
        for child in node.children:
            namespaces.extend(self.extract_namespaces(child, file_path, source_code))

        return namespaces

    def extract_generics(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract TypeScript generic type parameters."""
        generics = []

        if node.type in self.GENERIC_NODE_TYPES:
            try:
                generic_names = self._extract_generic_type_names(node, source_code)

                for generic_name in generic_names:
                    generic_def = ImportStatement(
                        name=f"generic_{generic_name}",
                        module="type_parameter",
                        start_point=node.start_point,
                        end_point=node.end_point,
                        file_path=file_path,
                        source_code=source_code[node.start_byte : node.end_byte],
                    )
                    generics.append(generic_def)

            except Exception as e:
                logger.debug(f"Error parsing TypeScript generic: {e}")

        # Recursively check children
        for child in node.children:
            generics.extend(self.extract_generics(child, file_path, source_code))

        return generics

    def extract_decorators(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract TypeScript decorators with type context."""
        decorators = []

        if node.type in self.DECORATOR_NODE_TYPES:
            try:
                # Use parent class method for basic decorator extraction
                decorators.extend(super().extract_decorators(node, file_path, source_code))

            except Exception as e:
                logger.debug(f"Error parsing TypeScript decorator: {e}")

        # Recursively check children
        for child in node.children:
            decorators.extend(self.extract_decorators(child, file_path, source_code))

        return decorators

    # Enhanced methods using parent class functionality

    def extract_enhanced_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Enhanced TypeScript import analysis with type imports."""
        imports = []

        if node.type in self.IMPORT_NODE_TYPES:
            try:
                node_text = self.get_node_text(node, source_code)

                # Handle type imports
                if "import type" in node_text:
                    import_path = self._extract_import_path(node_text)
                    import_names = self._extract_type_import_names(node_text)

                    for import_name in import_names:
                        if import_name and import_path:
                            import_stmt = ImportStatement(
                                name=f"type_{import_name}",
                                module=import_path,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

                # Use parent class for regular imports
                else:
                    imports.extend(super().extract_enhanced_imports(node, file_path, source_code))

            except Exception as e:
                logger.debug(f"Error parsing enhanced TypeScript import: {e}")

        # Recursively check children
        for child in node.children:
            imports.extend(self.extract_enhanced_imports(child, file_path, source_code))

        return imports

    # Helper methods for TypeScript-specific extraction

    def _extract_type_import_name(self, import_text: str) -> str:
        """Extract name from 'import type' statement."""
        import re

        # Match: import type { Name } from 'module'
        match = re.search(r'import\s+type\s*\{[^}]*\}\s+from\s+[\'"]([^\'"]+)[\'"]', import_text)
        if match:
            module_path = match.group(1)
            return module_path.split("/")[-1].split(".")[0]

        # Match: import type Name from 'module'
        match = re.search(r'import\s+type\s+(\w+)\s+from\s+[\'"]([^\'"]+)[\'"]', import_text)
        if match:
            return match.group(1)

        return "type_import"

    def _extract_type_import_names(self, import_text: str) -> List[str]:
        """Extract multiple names from 'import type' statement."""
        import re

        # Match: import type { Name1, Name2, Name3 } from 'module'
        match = re.search(r"import\s+type\s*\{([^}]+)\}", import_text)
        if match:
            imports_text = match.group(1)
            # Split by comma and clean up
            names = [name.strip() for name in imports_text.split(",")]
            return [name for name in names if name]

        # Match: import type Name from 'module'
        match = re.search(r"import\s+type\s+(\w+)\s+from", import_text)
        if match:
            return [match.group(1)]

        return []

    def _extract_interface_name(self, node: Node, source_code: bytes) -> str:
        """Extract interface name from node."""
        # Look for type_identifier child
        for child in node.children:
            if child.type == "type_identifier":
                return self.get_node_text(child, source_code)
        return "interface"

    def _extract_type_alias_name(self, node: Node, source_code: bytes) -> str:
        """Extract type alias name from node."""
        # Look for type_identifier child
        for child in node.children:
            if child.type == "type_identifier":
                return self.get_node_text(child, source_code)
        return "type_alias"

    def _extract_enum_name(self, node: Node, source_code: bytes) -> str:
        """Extract enum name from node."""
        # Look for identifier child
        for child in node.children:
            if child.type == "identifier":
                return self.get_node_text(child, source_code)
        return "enum"

    def _extract_namespace_name(self, node: Node, source_code: bytes) -> str:
        """Extract namespace name from node."""
        # Look for identifier child
        for child in node.children:
            if child.type == "identifier":
                return self.get_node_text(child, source_code)
        return "namespace"

    def _extract_function_signature_name(self, node: Node, source_code: bytes) -> str:
        """Extract function signature name from node."""
        # Look for property_identifier child
        for child in node.children:
            if child.type == "property_identifier":
                return self.get_node_text(child, source_code)
        return "function_signature"

    def _extract_generic_type_names(self, node: Node, source_code: bytes) -> List[str]:
        """Extract generic type parameter names from node."""
        names = []

        for child in node.children:
            if child.type == "type_identifier":
                names.append(self.get_node_text(child, source_code))

        return names

    # Override parent methods to use TypeScript parser
    def _get_javascript_parser(self) -> Parser:
        """Override to use TypeScript parser."""
        parser = self._get_typescript_parser()
        if parser is None:
            raise RuntimeError("Failed to get TypeScript parser")
        return parser


class PythonProcessor(LanguageProcessor):
    """Processor for Python language code with modern feature support."""

    # Python-specific node types based on tree-sitter-python grammar
    IMPORT_NODE_TYPES = [
        "import_statement",
        "import_from_statement",
        "future_import_statement",
        "aliased_import",
        "dotted_name",
        "relative_import",
    ]
    FUNCTION_NODE_TYPES = [
        "function_definition",
        "async_function_definition",
        "decorated_definition",
        "lambda",
        "generator_function",
        "async_generator_function",
    ]
    CLASS_NODE_TYPES = ["class_definition", "decorated_definition"]

    # Python-specific node types for modern features
    TYPE_ALIAS_NODE_TYPES = [
        "type_alias"  # Python 3.12+
    ]
    NEWTYPE_NODE_TYPES = [
        "assignment_statement"  # For NewType detection
    ]
    DECORATOR_NODE_TYPES = ["decorator", "decorated_definition"]
    ASYNC_NODE_TYPES = ["async_function_definition", "async_statement", "await_expression"]
    GENERATOR_NODE_TYPES = ["generator_function", "yield_expression", "yield_statement"]
    DATACLASS_NODE_TYPES = [
        "class_definition",
        "decorated_definition",  # Detected via @dataclass decorator
    ]
    ENUM_NODE_TYPES = [
        "class_definition"  # Detected via enum inheritance
    ]
    PROTOCOL_NODE_TYPES = [
        "class_definition"  # Detected via Protocol inheritance
    ]

    def __init__(self) -> None:
        super().__init__("python")
        self._language_parser: Parser | None = None
        self._python_language: Language | None = None

    def _get_python_parser(self) -> Parser | None:
        """
        Lazy initialization of Python tree-sitter parser.

        Note: This handles tree-sitter API version differences to fix pyrefly error:
        ERROR Object of class `Parser` has no attribute `set_language` [missing-attribute]

        Different tree-sitter versions have different APIs:
        - Older versions: parser.set_language(language)
        - Newer versions: Parser(language) constructor
        """
        try:
            from tree_sitter_language_pack import get_language, get_parser

            if self._language_parser is None:
                self._python_language = get_language("python")
                self._language_parser = get_parser("python")

                # Use the correct tree-sitter API (property assignment)
                # This is the idiomatic approach for tree-sitter >= 0.24.0
                self._language_parser.language = self._python_language

            return self._language_parser
        except ImportError:
            logger.debug(
                "Tree-sitter Python language pack not available, falling back to basic parsing"
            )
            return None

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Extract Python import statements with enhanced pattern support."""
        imports = []

        # Always recursively check children first (safe iteration)
        if hasattr(node, "children") and hasattr(node.children, "__iter__"):
            try:
                for child in node.children:
                    imports.extend(self.extract_imports(child, file_path, source_code))
            except (TypeError, AttributeError):
                # Skip if children is not iterable
                pass

        # Check if current node is an import node and extract from it
        if node is not None and hasattr(node, "type") and node.type in self.IMPORT_NODE_TYPES:
            try:
                # Real extraction logic for import nodes
                if hasattr(node, "text") and node.text:
                    # Use node.text directly (it's already bytes)
                    node_text = node.text.decode("utf-8", errors="ignore")
                else:
                    # Fallback to get_node_text
                    node_text = self.get_node_text(node, source_code)

                if node.type == "import_statement":
                    # Handle "import module" or "import module as alias"
                    parts = node_text.strip().split()
                    if len(parts) >= 2:
                        module_name = parts[1].split(" as ")[0]  # Remove alias if present
                        import_stmt = ImportStatement(
                            name=module_name,
                            module=module_name,
                            start_point=node.start_point,
                            end_point=node.end_point,
                            file_path=file_path,
                            source_code=node.text
                            if hasattr(node, "text")
                            else source_code[node.start_byte : node.end_byte],
                        )
                        imports.append(import_stmt)

                elif node.type == "import_from_statement":
                    # Handle "from module import name" or "from module import name as alias"
                    if "from " in node_text and " import " in node_text:
                        # Extract module name
                        module_part = node_text.split("from ")[1].split(" import ")[0].strip()

                        # Extract imported names
                        import_part = node_text.split("import ")[1].strip()
                        imported_names = [
                            name.strip().split(" as ")[0] for name in import_part.split(",")
                        ]

                        for imported_name in imported_names:
                            import_stmt = ImportStatement(
                                name=imported_name,
                                module=module_part,
                                start_point=node.start_point,
                                end_point=node.end_point,
                                file_path=file_path,
                                source_code=node.text
                                if hasattr(node, "text")
                                else source_code[node.start_byte : node.end_byte],
                            )
                            imports.append(import_stmt)

            except Exception as e:
                logger.debug(f"Error parsing Python import: {e}")

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Extract Python function definitions with async and decorator support."""
        functions = []

        # Always recursively check children first (safe iteration)
        if hasattr(node, "children") and hasattr(node.children, "__iter__"):
            try:
                for child in node.children:
                    functions.extend(self.extract_functions(child, file_path, source_code))
            except (TypeError, AttributeError):
                # Skip if children is not iterable
                pass

        # Check if current node is a function node and extract from it
        if node is not None and hasattr(node, "type") and node.type in self.FUNCTION_NODE_TYPES:
            try:
                # Extract function name from identifier node
                name_node = self._find_child_by_type(node, "identifier")
                if name_node:
                    if hasattr(name_node, "text") and name_node.text:
                        function_name = name_node.text.decode("utf-8", errors="ignore")
                    else:
                        function_name = self.get_node_text(name_node, source_code)
                else:
                    # Fallback: try to extract from function_definition node
                    function_name = f"function_{node.start_point[0]}_{node.start_point[1]}"

                function_def = FunctionDefinition(
                    name=function_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=node.text
                    if hasattr(node, "text")
                    else source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)

            except Exception as e:
                logger.debug(f"Error parsing Python function: {e}")

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Extract Python class definitions with inheritance and decorator support."""
        classes = []

        # Always recursively check children first (safe iteration)
        if hasattr(node, "children") and hasattr(node.children, "__iter__"):
            try:
                for child in node.children:
                    classes.extend(self.extract_classes(child, file_path, source_code))
            except (TypeError, AttributeError):
                # Skip if children is not iterable
                pass

        # Check if current node is a class node and extract from it
        if node is not None and hasattr(node, "type") and node.type in self.CLASS_NODE_TYPES:
            try:
                # Extract class name from identifier node
                name_node = self._find_child_by_type(node, "identifier")
                if name_node:
                    if hasattr(name_node, "text") and name_node.text:
                        class_name = name_node.text.decode("utf-8", errors="ignore")
                    else:
                        class_name = self.get_node_text(name_node, source_code)
                else:
                    # Fallback: try to extract from class_definition node
                    class_name = f"class_{node.start_point[0]}_{node.start_point[1]}"

                class_def = ClassDefinition(
                    name=class_name,
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=node.text
                    if hasattr(node, "text")
                    else source_code[node.start_byte : node.end_byte],
                )
                classes.append(class_def)

            except Exception as e:
                logger.debug(f"Error parsing Python class: {e}")

        return classes


class GenericProcessor(LanguageProcessor):
    """Fallback processor for languages that don't have specific processors yet."""

    def __init__(self, language: str) -> None:
        super().__init__(language)

    def extract_imports(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ImportStatement]:
        """Generic import extraction - looks for common import patterns."""
        imports = []

        # Generic patterns that might indicate imports
        import_keywords = ["import", "require", "include", "using", "from"]
        node_text = self.get_node_text(node, source_code)

        if any(keyword in node_text.lower() for keyword in import_keywords):
            try:
                import_stmt = ImportStatement(
                    name=f"import_{self.language}",
                    module=f"module_{self.language}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                imports.append(import_stmt)
            except Exception as e:
                logger.debug(f"Error parsing generic import: {e}")

        return imports

    def extract_functions(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[FunctionDefinition]:
        """Generic function extraction - looks for common function patterns."""
        functions = []

        # Look for common function keywords
        function_keywords = ["function", "def", "func", "fn", "method"]
        node_text = self.get_node_text(node, source_code)

        if any(keyword in node_text.lower() for keyword in function_keywords):
            try:
                function_def = FunctionDefinition(
                    name=f"function_{self.language}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                functions.append(function_def)
            except Exception as e:
                logger.debug(f"Error parsing generic function: {e}")

        return functions

    def extract_classes(
        self, node: Node, file_path: str, source_code: bytes
    ) -> List[ClassDefinition]:
        """Generic class extraction - looks for common class patterns."""
        classes = []

        # Look for common class keywords
        class_keywords = ["class", "struct", "interface", "type", "enum"]
        node_text = self.get_node_text(node, source_code)

        if any(keyword in node_text.lower() for keyword in class_keywords):
            try:
                class_def = ClassDefinition(
                    name=f"class_{self.language}",
                    start_point=node.start_point,
                    end_point=node.end_point,
                    file_path=file_path,
                    source_code=source_code[node.start_byte : node.end_byte],
                )
                classes.append(class_def)
            except Exception as e:
                logger.debug(f"Error parsing generic class: {e}")

        return classes


class LanguageProcessorRegistry:
    """Registry for language-specific processors."""

    # Map language names to processor instances
    processors = {}

    @classmethod
    def get_processor(cls, language: str) -> LanguageProcessor:
        """Get the appropriate processor for a language."""
        if language in cls.processors:
            return cls.processors[language]

        # Create processor based on language using match statement
        match language:
            case "go":
                processor = GoProcessor()
                cls.processors[language] = processor
                return processor
            case "rust":
                processor = RustProcessor()
                cls.processors[language] = processor
                return processor
            case "javascript" | "js":
                # For JS, always use the same instance regardless of alias
                processor = JavascriptProcessor()
                cls.processors["javascript"] = processor
                cls.processors["js"] = processor
                return processor
            case "typescript" | "ts":
                # For TS, always use the same instance regardless of alias
                processor = TypeScriptProcessor()
                cls.processors["typescript"] = processor
                cls.processors["ts"] = processor
                return processor
            case "python" | "py":
                # For Python, always use the same instance regardless of alias
                processor = PythonProcessor()
                cls.processors["python"] = processor
                cls.processors["py"] = processor
                return processor
            case _:
                # Fallback to generic processor for unsupported languages
                processor = GenericProcessor(language)
                cls.processors[language] = processor
                return processor

    @classmethod
    def register_processor(cls, language: str, processor: LanguageProcessor) -> None:
        """Register a custom processor for a language."""
        cls.processors[language] = processor

    @classmethod
    def get_supported_languages(cls) -> List[str]:
        """Get list of languages with specific processors."""
        return ["go", "rust", "javascript", "js", "typescript", "ts", "python", "py"]


if __name__ == "__main__":
    # Test the language processors
    print("Multi-Language Processor Test")

    # Test getting Go processor
    go_processor = LanguageProcessorRegistry.get_processor("go")
    print(f"Go: {type(go_processor).__name__}")

    # Test getting Rust processor
    rust_processor = LanguageProcessorRegistry.get_processor("rust")
    print(f"Rust: {type(rust_processor).__name__}")

    # Test getting JavaScript processor
    js_processor = LanguageProcessorRegistry.get_processor("javascript")
    print(f"JavaScript: {type(js_processor).__name__}")

    # Test getting Python processor (should return PythonProcessor)
    python_processor = LanguageProcessorRegistry.get_processor("python")
    print(f"Python: {type(python_processor).__name__}")

    print(
        f"Supported languages with processors: {LanguageProcessorRegistry.get_supported_languages()}"
    )
