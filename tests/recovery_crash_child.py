"""Helper for recovery_gui_integration: open the studio, make unsaved edits, let auto-save run, then crash.

usage: recovery_crash_child.py <fixture folder> crash|clean
"""
import json
import os
from pathlib import Path
import sys
import time
import tkinter as tk
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'engine'))
sys.path.insert(0, str(ROOT/'integrations/lemo-lite'))
from studio_shell import StudioShell

folder, mode = Path(sys.argv[1]), sys.argv[2]
root = tk.Tk()
shell = StudioShell(root)
mixed = shell.open('mixed')
mixed.app.add_path(folder/'documentary.json')                         # new, unsaved timeline with one section
character = shell.open('cartoon', str(folder/'character.json'))
character.document['scenes'][0]['title'] = 'Recovered caption'
character.dirty = True
documentary = shell.open('documentary', str(folder/'documentary.json'))
documentary.app.scenes[0]['duration'] = 3.0
documentary.app.dirty = True
deadline = time.monotonic()+float(os.environ.get('CHILD_SECONDS', '3'))
while time.monotonic() < deadline:
    root.update(); time.sleep(.05)
written = sorted(p.name for p in Path(os.environ['STORYSTUDIO_RECOVERY']).glob('*.json'))
print(json.dumps(written), flush=True)
if mode == 'crash':
    os._exit(3)                                                        # no cleanup at all, like a crash or power cut
for host in list(shell.hosts):
    host.app.dirty = False                                             # the user chose to discard or had saved
with patch('studio_ui.messagebox.askyesno', return_value=True):
    shell.close_all()
    deadline = time.monotonic()+30
    try:
        while time.monotonic() < deadline:
            root.update(); time.sleep(.05); root.winfo_exists()
    except tk.TclError:
        pass
print(json.dumps(sorted(p.name for p in Path(os.environ['STORYSTUDIO_RECOVERY']).glob('*.json'))), flush=True)
