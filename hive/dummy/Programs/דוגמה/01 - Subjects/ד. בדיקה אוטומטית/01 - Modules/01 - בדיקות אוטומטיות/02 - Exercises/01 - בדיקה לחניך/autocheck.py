import json


def main():
    with open("/mnt/autocheck/input.json", "r") as f:
        response = json.load(f)
    data = {
        "contents": [
            {
                "content": f"Will do! אבג ״ \" ' \ / \n \r \b{response['contents']}, {response['file_name']} {response['user_gender']} {response['assignment_id']}",
                "field": response["form_fields"][1]["id"],
            }
        ],
        "type": "AutoCheck",
        "segel_only": False,
        "hide_checker_name": False,
    }
    print("Done, saving")
    with open("/mnt/autocheck/output.json", "w") as f:
        json.dump(data, f)


if __name__ == "__main__":
    main()
