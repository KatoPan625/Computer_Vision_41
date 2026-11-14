"""Reject new tracked .pt paths anywhere in a pull request's commit history.

Existing paths in the merge-base tree are grandfathered. This is a path policy;
checkpoint integrity is verified separately by the locked checkpoint record.
Only committed Git trees are read; this command never changes the checkout.
"""

import argparse
import os
from pathlib import Path
import subprocess


def git(repo, *args):
    return subprocess.run(
        ['git', '-C', str(repo), *args],
        check=True, capture_output=True,
    ).stdout


def commit_sha(repo, revision):
    # Resolve user input to a commit before using it in any other Git command.
    return git(repo, 'rev-parse', '--verify', '--end-of-options',
               f'{revision}^{{commit}}').decode('ascii').strip()


def weight_paths(repo, commit):
    paths = git(repo, 'ls-tree', '-r', '--name-only', '-z', commit, '--')
    return {path for path in paths.split(b'\0') if path.lower().endswith(b'.pt')}


def new_weight_paths(repo, base, head):
    base_sha = commit_sha(repo, base)
    head_sha = commit_sha(repo, head)
    baseline = git(repo, 'merge-base', base_sha, head_sha).decode('ascii').strip()
    allowed = weight_paths(repo, baseline)
    commits = git(repo, 'rev-list', f'{baseline}..{head_sha}').decode('ascii').split()
    added = set()
    for commit in commits:
        # Inspect every tree, including merge commits and transient additions.
        # Comparing path sets also catches copies and renames without heuristics.
        added.update(weight_paths(repo, commit) - allowed)
    return sorted(added)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--base', required=True, help='Pull request target commit/ref')
    parser.add_argument('--head', default='HEAD', help='Pull request source commit/ref')
    args = parser.parse_args()
    try:
        added = new_weight_paths(args.repo, args.base, args.head)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'Weight policy could not inspect Git history: {ascii(str(exc))}')
        return 2
    if added:
        print('Rejected new tracked .pt paths in pull request history:')
        for path in added:
            # Escape control characters and non-ASCII names safely for CI logs.
            print(f'  {ascii(os.fsdecode(path))}')
        return 1
    print('Weight policy passed: no new tracked .pt paths in pull request history.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
