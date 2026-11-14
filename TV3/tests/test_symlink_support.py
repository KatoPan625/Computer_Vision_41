"""Capability failures may skip link fixtures; setup mistakes must still fail."""

import errno
from pathlib import Path

import pytest


@pytest.mark.parametrize('failure', [
    NotImplementedError('symlinks unavailable'),
    OSError(errno.ENOSYS, 'symlinks unavailable'),
    OSError(errno.ENOTSUP, 'filesystem has no symlinks'),
    OSError(errno.EACCES, 'symlink permission denied'),
    OSError(errno.EPERM, 'symlink privilege missing'),
])
def test_missing_symlink_capability_skips_only_affected_case(symlink_or_skip, monkeypatch, tmp_path, failure):

    def unavailable(*args, **kwargs):
        raise failure

    monkeypatch.setattr(Path, 'symlink_to', unavailable)
    with pytest.raises(pytest.skip.Exception, match='Symlink unavailable'):
        symlink_or_skip(tmp_path / 'link', tmp_path / 'target')


def test_windows_missing_symlink_privilege_skips_case(symlink_or_skip, monkeypatch, tmp_path):
    failure = OSError(errno.EINVAL, 'A required privilege is not held by the client')
    failure.winerror = 1314

    def unavailable(*args, **kwargs):
        raise failure

    monkeypatch.setattr(Path, 'symlink_to', unavailable)
    with pytest.raises(pytest.skip.Exception, match='Symlink unavailable'):
        symlink_or_skip(tmp_path / 'link', tmp_path / 'target', target_is_directory=True)


@pytest.mark.parametrize('code', [errno.EIO, errno.EEXIST, errno.ENOENT, errno.ENOSPC, errno.EINVAL])
def test_unrelated_symlink_setup_errors_propagate(symlink_or_skip, monkeypatch, tmp_path, code):
    failure = OSError(code, 'unrelated setup error')

    def broken_setup(*args, **kwargs):
        raise failure

    monkeypatch.setattr(Path, 'symlink_to', broken_setup)
    with pytest.raises(OSError) as raised:
        symlink_or_skip(tmp_path / 'link', tmp_path / 'target')
    assert raised.value is failure


@pytest.mark.parametrize('directory', [False, True])
def test_available_symlinks_preserve_target_kind(symlink_or_skip, tmp_path, directory):
    target, link = tmp_path / 'target', tmp_path / 'link'
    if directory:
        target.mkdir()
        (target / 'content.txt').write_text('fixture', encoding='utf-8')
    else:
        target.write_text('fixture', encoding='utf-8')
    symlink_or_skip(link, target, target_is_directory=directory)
    assert link.is_symlink()
    content = link / 'content.txt' if directory else link
    assert content.read_text(encoding='utf-8') == 'fixture'
