import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / 'ops'))
import indexnow

ROOT = Path(__file__).parents[2]
KEY = 'a' * 32
SITEMAP = '<urlset><url><loc>https://mctop.org/</loc></url><url><loc>https://mctop.org/docs/</loc></url></urlset>'


def test_every_page_in_the_sitemap_is_sent(tmp_path):
    (tmp_path / f'{KEY}.txt').write_text(KEY)
    (tmp_path / 'llms.txt').write_text('# mctop')
    (tmp_path / 'sitemap.xml').write_text(SITEMAP)
    assert indexnow.payload(tmp_path) == {
        'host': 'mctop.org',
        'key': KEY,
        'urlList': ['https://mctop.org/', 'https://mctop.org/docs/'],
    }


@pytest.mark.parametrize('held', ['', 'b' * 32, KEY + '\n'])
def test_a_key_file_that_does_not_hold_its_name_is_refused(tmp_path, held):
    (tmp_path / f'{KEY}.txt').write_text(held)
    (tmp_path / 'sitemap.xml').write_text(SITEMAP)
    with pytest.raises(SystemExit):
        indexnow.payload(tmp_path)


def test_the_site_ships_one_valid_key():
    assert indexnow.payload(ROOT / 'public')['host'] == 'mctop.org'
