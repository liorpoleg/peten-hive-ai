import json


def main():
    with open("/mnt/autocheck/input.json", "r") as f:
        response = json.load(f)
    data = {"contents": [{"content": f"Will do! {response['file']}",
                          "field": response["form_fields"][1]["id"]}], "type": "AutoCheck", "segel_only": True}
    print("Done, saving")
    with open("/mnt/autocheck/output.json", "w") as f:
        json.dump(data, f)


if __name__ == "__main__":
    main()
