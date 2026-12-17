import argparse
import json
import os

"""
Hive 7.0.0 renamed event_colors.json to event_categories.json and added new fields.
Old format: [{"name": "...", "color": "#..."}]
New format adds: students_see_subject (bool), visible_to_students (bool), has_lesson (bool)
This script migrates the old file to the new format. All new fields default to false.
"""


def migrate_event_colors(global_fs_location: str) -> None:
    old_file = os.path.join(global_fs_location, "event_colors.json")
    new_file = os.path.join(global_fs_location, "event_categories.json")

    if not os.path.isfile(old_file):
        print(
            f"No event_colors.json found in {global_fs_location}, nothing to migrate."
        )
        return

    if os.path.isfile(new_file):
        print(f"event_categories.json already exists in {global_fs_location}.")
        print("Removing old event_colors.json.")
        os.remove(old_file)
        return

    with open(old_file) as f:
        categories = json.load(f)

    for category in categories:
        category.setdefault("students_see_subject", False)
        category.setdefault("visible_to_students", True)
        category.setdefault("has_lesson", False)

    with open(new_file, "w") as f:
        json.dump(categories, f, ensure_ascii=False, indent=4)

    os.remove(old_file)
    print(f"Migrated {len(categories)} categories from {old_file} -> {new_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Migrate event_colors.json to event_categories.json for Hive 7.0.0."
    )
    parser.add_argument(
        "-d",
        "--directory",
        required=True,
        help="The GLOBAL_FS_LOCATION directory (e.g. /mnt/hive).",
    )

    args = parser.parse_args()
    migrate_event_colors(args.directory)
