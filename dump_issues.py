import requests
import os
import json
from pathlib import Path
from time import sleep

GITHUB_API_URL = "https://api.github.com/"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")

SESSION = requests.Session()
if GITHUB_TOKEN:
    SESSION.headers.update({"Authorization": f"Bearer {GITHUB_TOKEN}"})


def fetch_paginated(url):
    """Fetch paginated GitHub API results."""
    results = []
    page = 1

    while True:
        response = SESSION.get(url, params={"per_page": 100, "page": page})
        response.raise_for_status()
        data = response.json()

        if not data:
            break

        results.extend(data)
        page += 1

    return results


def fetch_issues_data_for_repo(repo_name: str):
    """
    Fetch all issues for a given repository.
    
    :param repo_name: Repository in "owner/repo" format
    :return: List of issues
    """
    url = f"https://api.github.com/repos/{repo_name}/issues"
    issues = fetch_paginated(url)
    return issues


def get_issue_comments(repo_name: str, issue_number: int):
    """
    Fetch all comments for a specific issue.
    
    :param repo_name: Repository in "owner/repo" format
    :param issue_number: Issue number
    :return: List of comments
    """
    url = f"https://api.github.com/repos/{repo_name}/issues/{issue_number}/comments"
    comments = fetch_paginated(url)
    return comments


def main():
    repo = os.environ.get("TARGET_REPO")
    if not repo:
        raise ValueError("TARGET_REPO env variable not set")

    # Directory to store JSON files for each issue
    output_dir = Path("issues_json")
    output_dir.mkdir(exist_ok=True)

    issues = fetch_issues_data_for_repo(repo)

    # Iterate through each issue
    for issue in issues:
        issue_number = issue["number"]
        print(f"Fetching comments for issue #{issue_number}...")
        
        # Prepare a minimal issue structure
        data = {
            "issue": {
                "title": issue["title"],
            }
        }
        
        # Start comments list with the issue body itself
        comments = [
            {
                "author": issue["user"]["login"],
                "content": issue["body"],
            }
        ]
        
        # Fetch all additional comments on the issue
        for c in get_issue_comments(repo, issue_number):
            comments.append(
                {
                    "author": c["user"]["login"],
                    "content": c["body"],
                }
            )
        data["comments"] = comments
        
        with open(
            output_dir / f"issue_{issue_number}.json", "w", encoding="utf-8"
        ) as f:
            json.dump(data, f, indent=2)
        
        # Pause briefly to respect GitHub API rate limits
        sleep(1)

    print(f"Saved {len(issues)} issue files into {output_dir}/")


if __name__ == "__main__":
    main()
