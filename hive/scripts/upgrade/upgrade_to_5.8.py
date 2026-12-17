import argparse
import os

"""
NOTE: Hive5.8 removed support for program and subject queues.
This script **DOES NOT** migrate these, they will simply be ignored by Hive5.8 and later
To migrate subject and program queues, either manually copy the files to new modules,
while correcting the internal references, or launch an instance of Hive5.7.1, and then upgrade
to Hive5.8 or later using the built-in `./manage_hive.py --env prod update` command.
"""


def rename_files_in_directories(parent_directory: str) -> None:
    try:
        # List all items in the parent directory
        items = os.listdir(parent_directory)

        for item in items:
            item_path = os.path.join(parent_directory, item)

            # Check if the item is a directory
            if os.path.isdir(item_path):
                levels_json_path = os.path.join(item_path, "levels.json")
                student_groups_json_path = os.path.join(
                    item_path, "student_groups.json"
                )

                # Check if levels.json exists in the directory
                if os.path.exists(levels_json_path):
                    os.rename(levels_json_path, student_groups_json_path)
                    print(f"Renamed {levels_json_path} to {student_groups_json_path}")
                else:
                    print(f"No levels.json found in {item_path}")
    except Exception as e:
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Rename levels.json to student_groups.json in direct child folders."
    )
    parser.add_argument(
        "-d",
        "--directory",
        required=True,
        help="The parent directory containing child folders.",
    )

    args = parser.parse_args()
    parent_directory: str = args.directory

    rename_files_in_directories(parent_directory)
