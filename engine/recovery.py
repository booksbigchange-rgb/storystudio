"""Auto-save and crash recovery for every editor.

While an editor has unsaved changes, its in-memory document is written every few seconds to a journal
file in the studio's ``recovery`` folder. Project files are never written by this module. A journal is
deleted when its editor closes normally (whether the user saved or chose to discard), so a journal that
is still there, and has stopped being refreshed, was left by a crash or power cut. The one-window studio
offers those on its next start.
"""
import copy
import json
import os
from pathlib import Path
import time
import uuid

import runtime

KINDS = ('mixed', 'documentary', 'cartoon')
MAX_BYTES = 5*1024*1024


def interval():
    """Seconds between auto-saves (STORYSTUDIO_AUTOSAVE_SECONDS for tests; default 20)."""
    try:
        return max(.1, float(os.environ.get('STORYSTUDIO_AUTOSAVE_SECONDS', '20')))
    except ValueError:
        return 20.0


def stale_after():
    """A journal not refreshed for this long belongs to an editor that is no longer running."""
    try:
        return float(os.environ['STORYSTUDIO_RECOVERY_STALE'])
    except (KeyError, ValueError):
        return max(60.0, 4*interval())


def folder():
    configured = os.environ.get('STORYSTUDIO_RECOVERY')
    return Path(configured) if configured else runtime.app_root(__file__)/'recovery'


class Journal:
    """One editor's recovery file. ``write`` is cheap when nothing changed (it only refreshes the time)."""
    def __init__(self, kind):
        if kind not in KINDS:
            raise ValueError('Unknown editor kind')
        self.kind = kind
        self.id = uuid.uuid4().hex
        self.path = folder()/f'{kind}-{self.id}.json'
        self._last = None

    def write(self, document, project=None, title=''):
        payload = json.dumps(dict(kind=self.kind, version=1, id=self.id, project=str(project) if project else None,
                                  title=str(title)[:120], saved=time.time(), document=document), allow_nan=False)
        if len(payload) > MAX_BYTES:
            raise ValueError('Document too large to journal')
        content = json.dumps([str(project) if project else None, str(title)[:120], document], allow_nan=False)
        if content == self._last and self.path.exists():
            os.utime(self.path)                                   # heartbeat: this editor is still running
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name('.'+self.path.name+'.tmp')
        temporary.write_text(payload, encoding='utf-8')
        os.replace(temporary, self.path)                          # never a half-written journal
        self._last = content
        return True

    def heartbeat(self):
        if self.path.exists():
            os.utime(self.path)

    def clear(self):
        self._last = None
        self.path.unlink(missing_ok=True)


class Autosaver:
    """Runs a Journal on a Tk widget's event loop. ``state()`` returns (document, project, dirty, title).

    Errors never interrupt editing; the last one is kept in ``error`` for the status line and tests.
    """
    def __init__(self, widget, kind, state, bind=None):
        self.widget, self.state = widget, state
        self.journal = Journal(kind)
        self.error = None
        self._job = None
        self._closed = False
        if bind is None:
            # Plain Misc.bind: the one-window studio's tab host reroutes key bindings, not this one.
            import tkinter
            bind = tkinter.Misc.bind
        bind(widget, '<Destroy>', self._destroyed, add='+')
        self._schedule()

    def _schedule(self):
        if not self._closed:
            self._job = self.widget.after(int(interval()*1000), self.tick)

    def tick(self):
        try:
            document, project, dirty, title = self.state()
            if dirty:
                self.journal.write(copy.deepcopy(document), project, title)
            else:
                self.journal.clear()                              # saved or unchanged: nothing to recover
            self.error = None
        except Exception as exc:                                  # an auto-save problem must never stop editing
            self.error = str(exc)
        self._schedule()

    def close(self):
        """Normal close: the user saved or chose to discard, so remove the journal."""
        self._closed = True
        if self._job:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
        self.journal.clear()

    def _destroyed(self, event):
        if event.widget is self.widget:
            self.close()


def pending():
    """Journals left by editors that are no longer running, newest first. Unreadable files are skipped."""
    found = []
    base = folder()
    if not base.is_dir():
        return found
    now = time.time()
    for path in base.glob('*.json'):
        try:
            stat = path.stat()
            if now-stat.st_mtime < stale_after() or stat.st_size > MAX_BYTES:
                continue
            data = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data, dict) or data.get('version') != 1 or data.get('kind') not in KINDS or not isinstance(data.get('document'), dict):
                continue
            project = data.get('project')
            if project is not None and not isinstance(project, str):
                continue
            found.append(dict(path=path, kind=data['kind'], project=project, title=str(data.get('title') or ''),
                              saved=float(data.get('saved') or stat.st_mtime), document=data['document']))
        except (OSError, ValueError, TypeError):
            continue
    return sorted(found, key=lambda e: e['saved'], reverse=True)


def discard(entry):
    Path(entry['path']).unlink(missing_ok=True)


def describe(entry):
    when = time.strftime('%Y-%m-%d %H:%M', time.localtime(entry['saved']))
    name = Path(entry['project']).name if entry['project'] else 'unsaved new project'
    label = {'mixed': 'Shared timeline', 'documentary': 'Documentary', 'cartoon': 'Character'}[entry['kind']]
    return f'{when} · {label} · {name}'
