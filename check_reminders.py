#!/usr/bin/env python3
from datetime import datetime, timedelta, timezone
import os
import requests

GITHUB_REPOSITORY = os.environ["GITHUB_REPOSITORY"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]

KNOWN_LABELS = {
    "due:1d": timedelta(days=1),
    "due:2d": timedelta(days=2),
    "due:7d": timedelta(days=7),
    "due:14d": timedelta(days=14),
    "due:30d": timedelta(days=30),
}


def post_comment(issue_number: int, body: str):
    requests.post(
        f"https://api.github.com/repos/{GITHUB_REPOSITORY}/issues/{issue_number}/comments",
        headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
        json={"body": body},
    )


def list_labels(issue_number: int):
    data = requests.get(
        f"https://api.github.com/repos/{GITHUB_REPOSITORY}/issues/{issue_number}/timeline",
        headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
    ).json()

    issue_labels = {}

    for x in data:
        event = x["event"]

        if event == "labeled":
            issue_labels[x["label"]["name"]] = datetime.fromisoformat(x["created_at"])
        elif event == "unlabeled":
            del issue_labels[x["label"]["name"]]

    return issue_labels


def remove_label(issue_number: int, name: str):
    requests.delete(
        f"https://api.github.com/repos/{GITHUB_REPOSITORY}/issues/{issue_number}/labels/{name}",
        headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
    )


def open_issue_numbers():
    return [
        x["number"]
        for x in requests.get(
            f"https://api.github.com/repos/{GITHUB_REPOSITORY}/issues",
            headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
            data={"state": "open", "per_page": 100},
        ).json()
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
