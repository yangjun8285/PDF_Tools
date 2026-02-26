"""File selection and list-management helpers for the GUI."""

from pathlib import Path
from input_formats import SUPPORTED_INPUT_EXTENSIONS


def add_unique_files(existing_files, new_files):
    """Append non-duplicate files and return (updated_list, added_count)."""
    updated = list(existing_files)
    added_count = 0

    for file_path in new_files:
        if file_path not in updated:
            updated.append(file_path)
            added_count += 1

    return updated, added_count


def get_supported_input_files_from_folder(folder):
    """Return supported input files from a folder as string paths."""
    folder_path = Path(folder)
    files = []
    for path in folder_path.iterdir():
        if path.is_file() and path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS:
            files.append(str(path))
    return files


def remove_indices(file_list, indices):
    """Remove items by indices and return updated list."""
    updated = list(file_list)
    for index in sorted(indices, reverse=True):
        del updated[index]
    return updated
