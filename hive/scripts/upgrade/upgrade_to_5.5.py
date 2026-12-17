import argparse
import json
from pathlib import Path


def recursive_update_field_jsons(dir_path: Path):
    for file in dir_path.rglob("*fields.json"):
        print(file)
        fields = json.loads(file.read_text())
        for field in fields:
            hanich_responses = False
            staff_responses = False
            if any(
                response in field["for_response_type"]
                for response in ["AutoCheck", "Redo", "Done"]
            ):
                staff_responses = True
            if any(
                response in field["for_response_type"]
                for response in ["Submission", "Work In Progress"]
            ):
                hanich_responses = True
            del field["for_response_type"]
            field["staff_responses"] = staff_responses
            field["hanich_responses"] = hanich_responses
        file.write_text(json.dumps(fields, indent=4))


def recursive_update_metadata_jsons(dir_path: Path):
    for file in dir_path.rglob("*metadata.json"):
        print(file)
        metadata = json.loads(file.read_text())
        if "preview" in metadata:
            metadata["preview"] = "PDF" if metadata["preview"] else "Disabled"
            print(metadata["preview"])
            file.write_text(json.dumps(metadata, indent=4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--directory", required=True)
    args = parser.parse_args()
    dir_path = Path(args.directory)
    assert dir_path.exists(), f'"directory {args.directory}" does not exist'
    assert dir_path.is_dir(), f'"{args.directory}" is not a directory'

    recursive_update_field_jsons(dir_path)
    recursive_update_metadata_jsons(dir_path)
