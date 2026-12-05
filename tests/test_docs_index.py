"""Generated documentation catalogue: coverage, staleness, local links, versions and search."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.research import docs_index as D


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


class DocsIndexTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.docs = self.root / 'docs'
        write(self.docs / 'alpha.md', '# Alpha\n\n**2026-01-02. First document.**\n\nBody about cotton freight.\n')
        write(self.docs / 'strategy' / 'beta_v001.md', '# Beta\n\n2026-02-03\n\nOlder beta.\n')
        write(self.docs / 'strategy' / 'beta_v002.md', '# Beta\n\n2026-03-04\n\nCurrent beta about cotton.\n')
        write(self.docs / 'strategy' / 'gamma.md', '# Gamma\n\nNo date here. See [beta](beta_v002.md).\n')

    def test_catalogue_extracts_title_date_summary_and_version(self):
        write(self.docs / 'owner_plan_2026-10-12.md',
              'You are continuing Research OS.\n\nOWNER DECISION\n\nBody.\n')
        write(self.docs / 'long.md', '# Long\n\n' + 'A long opening paragraph. ' * 20 + '\n')
        docs = {doc.path: doc for doc in D.catalogue(self.root)}
        self.assertEqual(set(docs), {'alpha.md', 'strategy/beta_v001.md', 'strategy/beta_v002.md',
                                     'strategy/gamma.md', 'owner_plan_2026-10-12.md', 'long.md'})
        self.assertEqual((docs['alpha.md'].title, docs['alpha.md'].date), ('Alpha', '2026-01-02'))
        self.assertIn('First document', docs['alpha.md'].summary)
        self.assertEqual((docs['strategy/beta_v001.md'].version, docs['strategy/beta_v002.md'].version), (1, 2))
        self.assertEqual(docs['strategy/gamma.md'].date, '—')
        self.assertEqual(docs['strategy/gamma.md'].area, 'strategy')
        self.assertEqual(docs['owner_plan_2026-10-12.md'].title, 'Owner plan')
        self.assertEqual(docs['owner_plan_2026-10-12.md'].date, '2026-10-12')
        self.assertEqual(docs['owner_plan_2026-10-12.md'].summary, 'OWNER DECISION')
        self.assertIn('long opening paragraph', docs['long.md'].summary)
        self.assertEqual(D._date('', Path('foo_20261012.md')), '2026-10-12')

    def test_render_lists_every_document_once_and_groups_older_versions(self):
        text = D.render(D.catalogue(self.root))
        for path in ('alpha.md', 'strategy/beta_v001.md', 'strategy/gamma.md'):
            self.assertEqual(text.count(f']({D._link(path)})'), 1, path)
        self.assertEqual(text.count('](strategy/beta_v002.md)'), 2)  # its own row and the supersession link
        self.assertIn('**Earlier versions:**', text)
        older, current = text.split('**Earlier versions:**', 1)
        self.assertNotIn('beta_v001.md', older)  # the superseded revision is not in the current table
        self.assertIn('beta_v001.md', current)
        self.assertIn('superseded by [Beta](strategy/beta_v002.md)', current)

    def test_check_accepts_a_current_index_and_rejects_staleness(self):
        D.build(self.root)
        self.assertEqual(D.check(self.root, entry_points=False), [])
        write(self.docs / 'alpha.md', '# Alpha\n\n**2026-01-02. Changed opening.**\n')
        self.assertIn('stale', ' '.join(D.check(self.root, entry_points=False)))
        write(self.docs / 'strategy' / 'delta.md', '# Delta\n\n2026-04-05\n\nNew.\n')
        problems = ' '.join(D.check(self.root, entry_points=False))
        self.assertIn('stale', problems)

    def test_check_reports_a_broken_local_link(self):
        write(self.docs / 'alpha.md', '# Alpha\n\nSee [missing](missing.md).\n')
        write(self.docs / 'café.md', '# Café\n\nExists.\n')
        write(self.docs / 'unicode.md', '# Unicode\n\n[bad](café-2.md).\n')
        D.build(self.root)
        problems = ' '.join(D.check(self.root, entry_points=False))
        self.assertIn("broken relative link 'missing.md'", problems)
        self.assertIn("broken relative link 'café-2.md'", problems)

    def test_search_ranks_title_matches_and_finds_body_text(self):
        write(self.docs / 'alpha.md', '# Alpha cotton\n\nA note.\n')
        write(self.docs / 'body.md', '# Notes\n\nCotton appears only in the body.\n')
        write(self.docs / 'strategy' / 'beta_v002.md', '# Beta\n\nNo match.\n')
        rows = D.search(['cotton'], root=self.root)
        self.assertEqual(rows[0]['path'], 'docs/alpha.md')
        self.assertEqual({row['path'] for row in rows}, {'docs/alpha.md', 'docs/body.md'})
        self.assertTrue(all('cotton' in row['snippet'].casefold() for row in rows))
        self.assertEqual(D.search(['cotton', 'absent'], root=self.root), [])
        for number in range(25):
            write(self.docs / f'bulk_{number:02d}.md', f'# Bulk {number}\n\nCotton.\n')
        self.assertEqual(len(D.search(['cotton'], root=self.root)), 27)  # no page truncation in the API
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(D.main(['find', 'cotton', '--json', '--limit', '1'], root=self.root), 0)
        payload = json.loads(output.getvalue())
        self.assertEqual((payload['total'], payload['shown']), (27, 1))
        self.assertEqual(len(payload['rows']), 1)

    def test_repository_index_is_current_and_complete(self):
        problems = D.check(D.ROOT)
        self.assertEqual(problems, [])
        docs = D.catalogue(D.ROOT)
        self.assertGreater(len(docs), 200)
        self.assertEqual(len({doc.path for doc in docs}), len(docs))
        self.assertNotIn('INDEX.md', {doc.path for doc in docs})


if __name__ == '__main__':
    unittest.main()
