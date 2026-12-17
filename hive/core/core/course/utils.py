import os


def list_children(paths: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Lists all subdirs of a folder, with type

    Args:
        path (list[tuple[str, str]]): The folders, and their type

    Returns:
        list[tuple[str, str]]: List of subdir names, and their type
    """
    listed = []
    for path, name in paths:
        folders = list_subdirectories(path)
        listed += [(folder, name) for folder in folders]
    return listed


def list_subdirectories(path: str) -> list[str]:
    """Lists all subdirs of a folder

    Args:
        path (str): The folder

    Returns:
        list[str]: List of subdir names
    """
    return [f.name for f in os.scandir(path) if f.is_dir()]


def split(string: str, separator: str) -> tuple[str, str]:
    """Splits a string around a separator.

    Args:
        string (str): The string to split
        separator (str): The separator to split on

    Returns:
        tuple[str, str]: The first value will be everything before the first separator,
                         or an empty string if no separator. The second will be everything after the first separator.
    """
    if separator in string:
        prefix, _, name = string.partition(separator)
    else:
        prefix = ""
        name = string
    return prefix, name


def combine(prefix: str, separator: str, string: str) -> str:
    """Combines a string with its prefix

    Args:
        prefix (str): The prefix
        separator (str): The separator
        string (str): The string

    Returns:
        str: if there's a prefix, the string, with prefix and separator prepended. If no prefix, just the string.
    """
    if prefix:
        return prefix + separator + string
    return string
