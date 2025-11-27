"""
Utility functions for processor tests.

This module provides common utilities used across all language processor tests,
including cross-platform compatible path resolution for test fixtures.
"""

from pathlib import Path
import os


def get_fixture_path(language: str) -> Path:
    """
    Get the absolute path to test fixtures for a specific language.

    This function provides cross-platform compatible path resolution that works
    regardless of the current working directory or platform (Windows/Linux/macOS).

    Parameters
    ----------
    language : str
        The programming language for which to get fixture paths.
        Supported values: 'go', 'javascript', 'python', 'rust', 'typescript'

    Returns
    -------
    Path
        Absolute path to the language-specific fixtures directory.

    Examples
    --------
    >>> go_fixtures = get_fixture_path('go')
    >>> js_fixtures = get_fixture_path('javascript')
    >>> rust_fixtures = get_fixture_path('rust')

    Notes
    -----
    The fixture directory structure is:
    cognee/tests/fixtures/
    ├── go/
    ├── javascript/
    ├── python/
    ├── rust/
    └── typescript/

    This function calculates the path from the utils.py file location:
    utils.py -> repo_processor/ -> unit/ -> tests/ -> fixtures/
    """
    # Get the directory where this utils.py file is located
    utils_dir = Path(__file__).resolve().parent

    # Navigate up to the tests directory: utils.py -> repo_processor/ -> unit/ -> tests/
    tests_dir = utils_dir.parent.parent

    # Navigate to the fixtures directory: tests/ -> fixtures/
    fixtures_dir = tests_dir / "fixtures"

    # Return the language-specific fixtures directory
    language_fixtures = fixtures_dir / language.lower()

    if not language_fixtures.exists():
        raise FileNotFoundError(f"Fixture directory not found: {language_fixtures}")

    return language_fixtures


def get_fixture_file(language: str, filename: str) -> Path:
    """
    Get the absolute path to a specific fixture file.

    Parameters
    ----------
    language : str
        The programming language for the fixture ('go', 'javascript', 'python', 'rust', 'typescript')
    filename : str
        The name of the fixture file

    Returns
    -------
    Path
        Absolute path to the fixture file

    Raises
    ------
    FileNotFoundError
        If the fixture directory or file doesn't exist
    """
    fixture_dir = get_fixture_path(language)
    fixture_file = fixture_dir / filename

    if not fixture_file.exists():
        raise FileNotFoundError(f"Fixture file not found: {fixture_file}")

    return fixture_file


def get_all_fixture_files(language: str) -> dict:
    """
    Get all fixture files for a language as a dictionary.

    Parameters
    ----------
    language : str
        The programming language ('go', 'javascript', 'python', 'rust', 'typescript')

    Returns
    -------
    dict
        Dictionary mapping filenames to their absolute paths
    """
    fixture_dir = get_fixture_path(language)
    fixture_files = {}

    if fixture_dir.exists():
        for file_path in fixture_dir.iterdir():
            if file_path.is_file():
                fixture_files[file_path.name] = str(file_path)

    return fixture_files
