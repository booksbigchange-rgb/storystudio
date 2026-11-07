"""Crash recovery end to end: a real studio process crashes with unsaved edits; the next start recovers them."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'engine'))
sys.path.insert(0, str(ROOT/'integrations/lemo-lite'))
from PIL import Image

folder = ROOT/'exports'/('recovery-gui-'+uuid.uuid4().hex)
journals = folder/'recovery'
folder.mkdir(parents=True)
os.environ.update(STORYSTUDIO_RECOVERY=str(journals), STORYSTUDIO_AUTOSAVE_SECONDS='0.3', STORYSTUDIO_RECOVERY_STALE='1')
Image.new('RGB', (1280, 720), '#556677').save(folder/'a.png')
(folder/'documentary.json').write_text(json.dumps(dict(version=5, format='widescreen', scenes=[dict(image='a.png', duration=1)])), encoding='utf-8')
(folder/'character.json').write_text(json.dumps(dict(version=2, name='Crash fox', format='Landscape 16:9', quality='Standard · 720p / 24 fps', audio=None,
    scenes=[dict(title='Original caption', duration=1, character='fox', expression='happy', action='wave', background='meadow', x=.4, size=1, speed=1)])), encoding='utf-8')
hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.json')}
child = [sys.executable, str(ROOT/'tests'/'recovery_crash_child.py'), str(folder)]
checks = []

# 1. A normal close leaves nothing to recover.
clean = subprocess.run([*child, 'clean'], capture_output=True, text=True, timeout=180, env=os.environ)
assert clean.returncode == 0, clean.stderr[-1500:]
written, after = [json.loads(line) for line in clean.stdout.strip().splitlines()[-2:]]
assert len(written) == 3 and after == [], (written, after)
checks.append('auto-save journals the three unsaved tabs; a normal close removes them')

# 2. A crash leaves the journals; the project files are untouched.
crash = subprocess.run([*child, 'crash'], capture_output=True, text=True, timeout=180, env=os.environ)
assert crash.returncode == 3, (crash.returncode, crash.stderr[-1500:])
assert len(json.loads(crash.stdout.strip().splitlines()[-1])) == 3
assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.json')} == hashes
(journals/'garbage.json').write_text('{half written')
time.sleep(1.5)                                                        # older than the stale limit: nobody is refreshing them
checks.append('a crash leaves the journals; project files unchanged')

# 3. The next start offers them; recover two, discard nothing yet.
from studio_shell import StudioShell
root = tk.Tk()
shell = StudioShell(root)
deadline = time.monotonic()+10
while shell.recovery is None and time.monotonic() < deadline:
    root.update(); time.sleep(.05)
dialog = shell.recovery
assert dialog and dialog.items.size() == 3, 'recovery was not offered'
labels = [dialog.items.get(i) for i in range(3)]
assert any('Shared timeline · unsaved new project' in l for l in labels) and any('Character · character.json' in l for l in labels) and any('Documentary · documentary.json' in l for l in labels), labels
dialog.items.selection_clear(0, 'end')
dialog.items.selection_set(*[i for i, l in enumerate(labels) if 'Documentary' not in l])
dialog.buttons['Recover selected'].invoke(); root.update()
assert dialog.items.size() == 1 and len(shell.hosts) == 2
mixed = next(h for h in shell.hosts if type(h.app).__name__ == 'MixedEditor')
character = next(h for h in shell.hosts if h.app is h)
assert len(mixed.app.doc['sections']) == 1 and mixed.app.path is None and mixed.app.dirty
assert character.document['scenes'][0]['title'] == 'Recovered caption' and character.dirty and character.project_path == folder/'character.json'
assert 'Recovered unsaved work' in character.status.get()
assert '⟲' in shell.notebook.tab(character, 'text')
checks.append('recovered timeline and character open as unsaved tabs with the edits')
# Recover the documentary one too.
dialog.items.selection_set(0)
dialog.buttons['Recover selected'].invoke(); root.update()
documentary = next(h for h in shell.hosts if type(h.app).__name__ == 'EditorApp')
assert documentary.app.scenes[0]['duration'] == 3.0 and documentary.app.dirty and documentary.app.project_path == folder/'documentary.json'
assert shell.recovery is None, 'dialog should close when nothing is left'
assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.json')} == hashes, 'recovery changed a project file'
checks.append('recovered documentary keeps its edit and its project path; nothing on disk changed')
# The recovered tabs journal themselves again (they are unsaved); the old journals are gone; garbage is ignored.
deadline = time.monotonic()+5
while len(list(journals.glob('*-*.json'))) < 3 and time.monotonic() < deadline:
    root.update(); time.sleep(.05)
assert len(list(journals.glob('*-*.json'))) == 3 and (journals/'garbage.json').exists()
import recovery
os.environ['STORYSTUDIO_RECOVERY_STALE'] = '60'
assert recovery.pending() == [], 'journals of a running studio must not be offered'
checks.append('running tabs keep journalling; their journals are not offered to another start; a corrupt file is ignored')

# 4. Saving clears the journal; closing everything clears the rest.
target = folder/'recovered-character.json'
with patch('studio_ui.filedialog.asksaveasfilename', return_value=str(target)):
    character.save_project(save_as=True)
deadline = time.monotonic()+3
while character.autosave.journal.path.exists() and time.monotonic() < deadline:
    root.update(); time.sleep(.05)
assert not character.autosave.journal.path.exists() and json.loads(target.read_text())['scenes'][0]['title'] == 'Recovered caption'
for host in list(shell.hosts):
    host.app.dirty = False
with patch('studio_ui.messagebox.askyesno', return_value=True):
    shell.close_all()
    try:
        deadline = time.monotonic()+30
        while time.monotonic() < deadline:
            root.update(); time.sleep(.05); root.winfo_exists()
    except tk.TclError:
        pass
assert list(journals.glob('*-*.json')) == [], list(journals.glob('*'))
checks.append('save clears the journal; closing clears the rest')

# 5. Discard: crash again, then discard from the dialog.
os.environ['STORYSTUDIO_RECOVERY_STALE'] = '1'
crash = subprocess.run([*child, 'crash'], capture_output=True, text=True, timeout=180, env=os.environ)
assert crash.returncode == 3
time.sleep(1.5)
root = tk.Tk()
shell = StudioShell(root)
deadline = time.monotonic()+10
while shell.recovery is None and time.monotonic() < deadline:
    root.update(); time.sleep(.05)
with patch('studio_shell.messagebox.askyesno', return_value=True):
    shell.recovery.items.selection_set(0, 'end')
    shell.recovery.buttons['Discard selected'].invoke()
assert shell.recovery is None and list(journals.glob('*-*.json')) == [] and shell.hosts == []
root.destroy()
checks.append('discard deletes the kept copies and opens nothing')
(folder/'results.json').write_text(json.dumps(dict(status='passed', checks=checks), indent=2))
print('ACCEPTANCE:', folder)
