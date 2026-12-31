from unittest.mock import Mock, patch

from utils.lister import Lister


def test_folder_summary(tmp_path, capsys):
    album = tmp_path / 'Album'
    album.mkdir()
    for name in ('01.mp3', '02.MP3', 'cover.jpg'):
        (album / name).touch()
    (tmp_path / 'Empty').mkdir()
    tracks = [Mock(info=Mock(length=3600.7)), Mock(info=Mock(length=280.6))]
    with patch('utils.lister.MP3', side_effect=tracks) as read:
        Lister(to_disable_effects=True).list(str(tmp_path))
    assert read.call_count == 2
    assert capsys.readouterr().out.splitlines() == [
        'Album (2, 64:41)', '  01.mp3', '  02.MP3', '  cover.jpg', 'Empty']


def test_folder_summary_reuses_tag_reads(tmp_path, capsys):
    album = tmp_path / 'Album'
    album.mkdir()
    (album / 'track.mp3').touch()
    with patch('utils.lister.MP3') as read:
        read.return_value.info.length = 65
        Lister(to_disable_effects=True, to_print_tags=True).list(str(tmp_path))
    assert read.call_count == 1
    assert capsys.readouterr().out.startswith('Album (1, 1:05)\n')


def test_folder_summary_depth_and_unreadable_mp3(tmp_path, capsys):
    folder = tmp_path / 'Album'
    folder.mkdir()
    (folder / 'broken.mp3').touch()
    lister = Lister(to_disable_effects=True)
    with patch('utils.lister.MP3') as read:
        lister.list(str(tmp_path), depth=1)
        read.assert_not_called()
    assert capsys.readouterr().out == 'Album\n'
    lister.list(str(tmp_path))
    assert capsys.readouterr().out == 'Album\n  broken.mp3\n'
