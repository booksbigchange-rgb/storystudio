"""Auto-save journals: atomic writes, heartbeats, staleness, corrupt files, clean close (no Tk needed)."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'engine'))
import recovery


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)/'recovery'
        patcher = patch.dict(os.environ, {'STORYSTUDIO_RECOVERY': str(self.folder), 'STORYSTUDIO_RECOVERY_STALE': '30'})
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self.temp.cleanup()

    def age(self, path, seconds):
        old = time.time()-seconds
        os.utime(path, (old, old))


class Journals(Base):
    def test_write_is_atomic_and_never_touches_the_project(self):
        project = Path(self.temp.name)/'story.json'
        project.write_text('ORIGINAL')
        journal = recovery.Journal('mixed')
        self.assertTrue(journal.write({'sections': [1, 2]}, project, 'Story'))
        self.assertEqual(project.read_text(), 'ORIGINAL')
        data = json.loads(journal.path.read_text())
        self.assertEqual((data['kind'], data['project'], data['document']), ('mixed', str(project), {'sections': [1, 2]}))
        self.assertEqual([p.name for p in self.folder.iterdir()], [journal.path.name])     # no temp file left

    def test_unchanged_document_only_refreshes_the_time(self):
        journal = recovery.Journal('cartoon')
        journal.write({'a': 1})
        self.age(journal.path, 100)
        self.assertFalse(journal.write({'a': 1}))
        self.assertLess(time.time()-journal.path.stat().st_mtime, 5)
        self.assertTrue(journal.write({'a': 2}))

    def test_only_stale_journals_are_offered(self):
        live, crashed = recovery.Journal('mixed'), recovery.Journal('documentary')
        live.write({'live': True}, None, 'Live')
        crashed.write({'crashed': True}, '/x/story.json', 'Crashed')
        self.age(crashed.path, 120)
        entries = recovery.pending()
        self.assertEqual([e['document'] for e in entries], [{'crashed': True}])
        self.assertIn('Documentary · story.json', recovery.describe(entries[0]))
        recovery.discard(entries[0])
        self.assertFalse(crashed.path.exists())
        self.assertTrue(live.path.exists())

    def test_clear_and_bad_files(self):
        journal = recovery.Journal('mixed')
        journal.write({'x': 1})
        journal.clear()
        self.assertFalse(journal.path.exists())
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, text in [('broken.json', '{not json'), ('other.json', '{"kind": "virus", "version": 1, "document": {}}'),
                           ('list.json', '[1, 2]'), ('nodoc.json', '{"kind": "mixed", "version": 1, "document": 5}'),
                           ('project.json', '{"kind": "mixed", "version": 1, "document": {}, "project": 7}')]:
            (self.folder/name).write_text(text)
            self.age(self.folder/name, 120)
        self.assertEqual(recovery.pending(), [])
        with self.assertRaises(ValueError):
            recovery.Journal('unknown')

    def test_size_limit_and_nan(self):
        journal = recovery.Journal('mixed')
        with patch.object(recovery, 'MAX_BYTES', 100):
            with self.assertRaises(ValueError):
                journal.write({'text': 'x'*500})
        with self.assertRaises(ValueError):
            journal.write({'bad': float('nan')})
        self.assertFalse(journal.path.exists())

    def test_settings(self):
        with patch.dict(os.environ, {'STORYSTUDIO_AUTOSAVE_SECONDS': '0.5'}):
            self.assertEqual(recovery.interval(), .5)
        with patch.dict(os.environ, {'STORYSTUDIO_AUTOSAVE_SECONDS': 'soon'}):
            self.assertEqual(recovery.interval(), 20)
        os.environ.pop('STORYSTUDIO_RECOVERY_STALE')
        with patch.dict(os.environ, {'STORYSTUDIO_AUTOSAVE_SECONDS': '20'}):
            self.assertEqual(recovery.stale_after(), 80)


class FakeWidget:
    """Enough of a Tk widget for the Autosaver: after/after_cancel, run by hand."""
    def __init__(self):
        self.jobs, self.bound = [], []

    def after(self, ms, fn):
        self.jobs.append(fn)
        return len(self.jobs)

    def after_cancel(self, job):
        self.jobs[job-1] = None

    def _bind(self, sequence, func):
        self.bound.append((sequence, func))


class AutosaverLogic(Base):
    def make(self, state):
        widget = FakeWidget()
        saver = recovery.Autosaver(widget, 'mixed', state, bind=lambda w, seq, func, add=None: w._bind(seq, func))
        return widget, saver

    def run_next(self, widget):
        job = widget.jobs[-1]
        job()

    def test_dirty_writes_clean_clears_destroy_removes(self):
        state = {'doc': {'n': 1}, 'dirty': True}
        widget, saver = self.make(lambda: (state['doc'], None, state['dirty'], 'T'))
        self.run_next(widget)
        self.assertTrue(saver.journal.path.exists())
        state['dirty'] = False                     # the user saved
        self.run_next(widget)
        self.assertFalse(saver.journal.path.exists())
        state['dirty'] = True
        self.run_next(widget)
        self.assertTrue(saver.journal.path.exists())
        destroy = next(f for s, f in widget.bound if s == '<Destroy>')
        destroy(type('E', (), {'widget': widget})())
        self.assertFalse(saver.journal.path.exists())
        self.assertIsNone(widget.jobs[-1])         # timer cancelled

    def test_errors_never_stop_auto_save(self):
        calls = {'n': 0}

        def state():
            calls['n'] += 1
            if calls['n'] == 1:
                raise RuntimeError('editor busy')
            return ({'ok': True}, None, True, 'T')
        widget, saver = self.make(state)
        self.run_next(widget)
        self.assertEqual(saver.error, 'editor busy')
        self.run_next(widget)
        self.assertIsNone(saver.error)
        self.assertTrue(saver.journal.path.exists())


if __name__ == '__main__':
    unittest.main()
