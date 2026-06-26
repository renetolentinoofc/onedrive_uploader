import requests
from auth import get_token


def list_children(folder_id=None, prefix=""):
    token = get_token()

    headers = {"Authorization": f"Bearer {token}"}

    if folder_id:
        url = f"https://graph.microsoft.com/v1.0/me/drive/items/{folder_id}/children"
    else:
        url = "https://graph.microsoft.com/v1.0/me/drive/root/children"

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    items = response.json().get("value", [])

    for item in items:
        name = item.get("name")
        item_id = item.get("id")

        if "folder" in item:
            print(f"{prefix}[PASTA] {name}")
            print(f"{prefix}ID: {item_id}")
            print()


if __name__ == "__main__":
    list_children()
