# Auto-save and crash recovery

Every editor (shared timeline, documentary, character), in the one-window studio and in the classic windows,
keeps a **copy of its unsaved work** while you edit:

- Every 20 seconds, if the tab has unsaved changes, its current project is written to the studio's `recovery\`
  folder (`D:\StoryStudio\recovery` from source, `recovery\` inside the portable folder). Writes are atomic: a
  journal is never half-written. **Your project files are never written by auto-save** — only Save does that.
- Saving, or closing the tab normally (whether you saved or chose to discard), removes that copy.
- After a crash or power cut the copies stay. The next time the one-window studio starts it shows
  **Recover unsaved work** with each copy (time, workspace, project name):
  - **Recover selected** opens it in a tab marked ⟲ and unsaved. It still points at its original project file, so
    Save writes there; until you save, the file on disk is unchanged.
  - **Discard selected** deletes the kept copy (asks first). **Decide later** keeps them for next time.
- Copies that are still being refreshed belong to a studio that is running and are not offered, so two open
  studios do not take each other's work. Damaged copies are ignored, never opened.

Notes: copies of new, never-saved projects are kept too (shown as "unsaved new project"). Linked media
(images, audio, character packs) are referenced, not copied, so keep them where they are. The classic per-editor
windows auto-save as well; their copies are offered by the one-window studio.

Verification: `tests/test_recovery.py` (atomic writes, heartbeat, staleness, corrupt files, size limit, autosave
errors never interrupt editing) and `tests/recovery_gui_integration.py` (a real studio process with three unsaved
tabs is killed; the next start recovers the timeline, character and documentary edits as unsaved tabs, project files
unchanged; save and close remove copies; discard works). Run `Verify-Recovery.cmd` on Windows.
