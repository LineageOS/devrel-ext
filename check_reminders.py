#!/usr/bin/env python3
from datetime import datetime, timedelta, timezone
import json
import os
import urllib.parse
import urllib.request

GITHUB_REPOSITORY = os.environ["GITHUB_REPOSITORY"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]

KNOWN_LABELS = {
    "due:1d": timedelta(days=1),
    "due:2d": timedelta(days=2),
    "due:7d": timedelta(days=7),
    "due:14d": timedelta(days=14),
    "due:30d": timedelta(days=30),
}


def api_request(method: str, endpoint: str, data: dict = {}):
    url = f"https://api.github.com/{endpoint}"

    if method == "GET":
        url += f"?{urllib.parse.urlencode(data)}"
        data = bytes()
    else:
        data = json.dumps(data).encode()

    with urllib.request.urlopen(
        urllib.request.Request(
            url,
            data,
            headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
            method=method,
        )
    ) as f:
        return json.loads(f.read())


def post_comment(issue_number: int, body: str):
    api_request(
        "POST",
        f"repos/{GITHUB_REPOSITORY}/issues/{issue_number}/comments",
        {"body": body},
    )


def list_labels(issue_number: int):
    issue_labels = {}

    for x in api_request(
        "GET",
        f"repos/{GITHUB_REPOSITORY}/issues/{issue_number}/timeline",
    ):
        event = x["event"]

        if event == "labeled":
            issue_labels[x["label"]["name"]] = datetime.fromisoformat(x["created_at"])
        elif event == "unlabeled":
            del issue_labels[x["label"]["name"]]

    return issue_labels


def remove_label(issue_number: int, name: str):
    api_request(
        "DELETE",
        f"repos/{GITHUB_REPOSITORY}/issues/{issue_number}/labels/{name}",
    )


def open_issue_numbers():
    return [
        x["number"]
        for x in api_request(
            "GET",
            f"repos/{GITHUB_REPOSITORY}/issues",
            {"state": "open", "per_page": 100},
        )
    ]


if __name__ == "__main__":
    for issue_number in open_issue_numbers():
        issue_labels = list_labels(issue_number)

        for label, created_at in issue_labels.items():
            if (
                label in KNOWN_LABELS
                and datetime.now(timezone.utc) - created_at > KNOWN_LABELS[label]
            ):
                post_comment(issue_number, f"Label {label} is due.")
                remove_label(issue_number, label)
