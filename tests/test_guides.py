"""Verify the public guide and numerical coverage without private test logs."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.parse import unquote

import i18n
from profiles import CATALOG
from tools.train_catalog import train_id


ROOT=Path(__file__).resolve().parents[1]


def anchors(text):
    names=set(re.findall(r'<a (?:id|name)="([^"]+)"',text))
    for raw in re.findall(r'^#{1,6}\s+(.*)',text,re.M):
        title=re.sub(r'\[([^]]*)\]\([^)]*\)',r'\1',raw).lower()
        names.add(''.join(c for c in title if c.isalnum() or c in '-_ ').replace(' ','-'))
    return names


class Guides(TestCase):
    def test_installed_guides_link_to_local_help_and_the_exact_release(self):
        from installer.build import VERSION, copy_guides
        prefix = 'https://github.com/smokkelaar/RailDeck/'
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            copy_guides(root)
            self.assertIn(f'{prefix}tree/v{VERSION}/src)', (root/'README.md').read_text('utf8'))
            dev = (root/'docs'/'DEVELOPMENT.md').read_text('utf8')
            self.assertIn(f'{prefix}blob/v{VERSION}/src/app.py)', dev)
            for guide in root.rglob('*.md'):
                for url in re.findall(r'\]\(([^)]+)\)',guide.read_text('utf8')):
                    if '://' in url:
                        continue
                    name = unquote(url.partition('#')[0])
                    target = (guide.parent/name).resolve() if name else guide
                    self.assertTrue(target.is_relative_to(root) and target.exists(), (guide,url))

    def test_links_and_images(self):
        for path in [ROOT/'README.md',*(ROOT/'docs').rglob('*.md'),ROOT/'installer'/'README.md']:
            for url in re.findall(r'\]\(([^)]+)\)',path.read_text('utf8')):
                if '://' in url:continue
                with self.subTest(page=path.name,url=url):
                    name,_,fragment=unquote(url).partition('#')
                    target=(path.parent/name).resolve() if name else path
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.exists())
                    if fragment:
                        self.assertIn(fragment,anchors(target.read_text('utf8')))

    def test_live_results_cover_every_profile_and_add_up(self):
        self.addCleanup(i18n.set_language,i18n.get_language())
        i18n.set_language('en')
        text=(ROOT/'docs'/'TESTING.md').read_text('utf8')
        rows=re.findall(r'^\| \[.+?\]\(TRAINS.md#([^)]+)\) \| (\d+) / (\d+) \| (Recorded|Pending|Partial) \| ([\d.]+|—) \|$',text,re.M)
        self.assertCountEqual([row[0] for row in rows],[train_id(p) for p in CATALOG])
        for _,passed,total,stage,speed in rows:
            self.assertLessEqual(int(passed),int(total))
            self.assertEqual(stage=='Pending',speed=='—')
            if speed!='—':self.assertGreaterEqual(float(speed),.3)
        seen=sum(int(row[1]) for row in rows)
        total=sum(int(row[2]) for row in rows)
        complete=sum(row[3]=='Recorded' for row in rows)
        self.assertIn(f'{seen} of {total} direct control mappings confirmed',text)
        self.assertIn(f'recorded for **{complete} profiles**',text)
