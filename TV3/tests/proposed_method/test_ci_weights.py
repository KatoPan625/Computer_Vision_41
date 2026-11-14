"""Exercise the CI weight policy against real, temporary Git histories."""

import os
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[2] / 'scripts/check_new_weights.py'
GIT_ENV = {
    **os.environ,
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 'TV3 test',
    'GIT_AUTHOR_EMAIL': 'tv3@example.invalid',
    'GIT_COMMITTER_NAME': 'TV3 test',
    'GIT_COMMITTER_EMAIL': 'tv3@example.invalid',
}


def git(repo, *args):
    return subprocess.run(
        ['git', '-c', 'commit.gpgsign=false', '-C', str(repo), *args],
        env=GIT_ENV, check=True, capture_output=True,
    ).stdout.decode('utf-8').strip()


def commit(repo, message):
    git(repo, 'add', '--all', '--force')
    git(repo, 'commit', '-qm', message)
    return git(repo, 'rev-parse', 'HEAD')


@pytest.fixture
def history(tmp_path):
    git(tmp_path, 'init', '-q')
    (tmp_path / '.gitignore').write_text('*.pt\n', encoding='utf-8')
    (tmp_path / 'best.pt').write_bytes(b'locked historical checkpoint')
    baseline = commit(tmp_path, 'historical checkpoint')
    return tmp_path, baseline


def check(repo, base, head='HEAD'):
    return subprocess.run(
        [sys.executable, '-B', str(SCRIPT), '--repo', str(repo),
         '--base', base, '--head', head],
        env=GIT_ENV, capture_output=True, text=True, encoding='utf-8',
    )


def test_allows_historical_weight_and_ordinary_changes(history):
    repo, base = history
    (repo / 'best.pt').write_bytes(b'weight content is outside this path policy')
    (repo / 'notes.txt').write_text('ordinary change', encoding='utf-8')
    commit(repo, 'ordinary changes')
    assert check(repo, base).returncode == 0


@pytest.mark.parametrize('name', ['forced.pt', 'UPPER.PT', 'space ; $(echo injected).pt'])
def test_rejects_force_added_weights_regardless_of_case_or_shell_characters(history, name):
    repo, base = history
    (repo / name).write_bytes(b'new weight')
    commit(repo, 'forced addition despite ignore')
    result = check(repo, base)
    assert result.returncode == 1
    assert name in result.stdout


@pytest.mark.parametrize('operation', ['rename', 'copy'])
def test_rejects_new_weight_path_from_rename_or_copy(history, operation):
    repo, base = history
    if operation == 'rename':
        (repo / 'best.pt').rename(repo / 'renamed.pt')
        name = 'renamed.pt'
    else:
        (repo / 'copied.pt').write_bytes((repo / 'best.pt').read_bytes())
        name = 'copied.pt'
    commit(repo, operation)
    result = check(repo, base)
    assert result.returncode == 1
    assert name in result.stdout


def test_rejects_weight_added_then_deleted_in_pr_history(history):
    repo, base = history
    (repo / 'transient.pt').write_bytes(b'new weight')
    commit(repo, 'add weight')
    (repo / 'transient.pt').unlink()
    commit(repo, 'remove weight')
    result = check(repo, base)
    assert result.returncode == 1
    assert 'transient.pt' in result.stdout


def test_allows_readding_a_baseline_weight(history):
    repo, base = history
    (repo / 'best.pt').unlink()
    commit(repo, 'remove historical weight')
    (repo / 'best.pt').write_bytes(b'restored historical path')
    commit(repo, 'restore historical path')
    assert check(repo, base).returncode == 0


def test_uses_merge_base_when_target_branch_has_advanced(history):
    repo, base = history
    git(repo, 'checkout', '-qb', 'topic')
    (repo / 'notes.txt').write_text('PR change', encoding='utf-8')
    head = commit(repo, 'topic work')
    git(repo, 'checkout', '-qb', 'target', base)
    (repo / 'target_only.pt').write_bytes(b'base branch change outside this PR')
    target = commit(repo, 'target advances')
    assert check(repo, target, head).returncode == 0


def test_invalid_revision_fails_closed(history):
    repo, _ = history
    result = check(repo, 'missing-revision')
    assert result.returncode != 0
