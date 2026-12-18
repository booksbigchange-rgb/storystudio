# Prompt for ChatGPT

This prompt describes StoryStudio as it is on the `feature/unified-story-studio`
branch (last updated 7 November 2026): the one-window studio with the shared
timeline, documentary and character editors, timed text, audio mix and auto-save.

**Before you use it**, check that `D:\StoryStudio\Open-StoryStudio-Unified.cmd`
exists. If it doesn't, your D: folder has the older starter setup, and this
prompt will describe features you don't have yet.

Copy everything below the line into a new ChatGPT chat. Then upload these files
from `D:\StoryStudio` (about 20, so ChatGPT can read how things work without
the whole code base):

- `AGENTS.md`, `README.md`
- `docs\one-window.md`, `docs\shared-timeline.md`, `docs\timed-titles.md`,
  `docs\audio-mix.md`, `docs\long-story.md`, `docs\section-edits.md`,
  `docs\auto-save.md`, `docs\layered-characters.md`,
  `docs\documentary-templates.md`, `docs\unified-compatibility.md`
- `engine\narration.py`, `engine\narrate.py`, `engine\phonemes.py`,
  `engine\mixed_project.py`, `engine\mixed_titles.py`, `engine\mixed_render.py`
- `launchers\environment.ps1`, `engine\requirements.lock.txt`

Upload other files only when ChatGPT asks for them by name.
Do not upload anything from `cache\`, `tools\`, `models\`, `recovery\` or `exports\`.

---

You are helping me finish StoryStudio, a free, offline animation studio on my
Windows PC in `D:\StoryStudio`. I am not a programmer, so explain each step in
plain words and tell me exactly what to click, paste or run.

## What already works

**Tools on D:** portable Synfig 1.4.5, Krita 5.3.4.1, Kdenlive 26.08.1,
FFmpeg 9.0.2, uv 0.13.0 and Python 3.12.15 in `D:\StoryStudio\tools`. The Python
environment is `engine\.venv`. Offline narration uses the Kokoro ONNX model in
`models\kokoro` and the eSpeak helper in `engine\phonemes.py`.

**The studio app.** `Open-StoryStudio-Unified.cmd` opens one window. Each editor
opens as a tab, and several tabs can be open at once:

- **Documentary editor.** Scenes made from still images with camera moves
  (zoom, pan, keyframes, easing), separate artwork layers with motion keys,
  and two audio tracks (narration and music). **Create narration** turns
  typed text (up to 10,000 characters) into speech with Kokoro. It offers two
  voices (`am_michael`, `af_heart`) and a speed setting. Exports 1920x1080 or
  1080x1920 MP4.
- **Character editor.** Built-in cutout characters (fox, rabbit, bear) with
  expressions, actions (idle, wave, walk, jump, talk, story), per-scene keys and
  three backdrops. I can import my own character as layered PNGs (body, head,
  arms, legs, eyes, mouth). That is a simple cutout rig, not painterly rigging.
  Scene captions up to 60 characters. Renders natively with Pillow; only
  "Play live preview" needs a browser.
- **Documentary templates.** Evidence desk, Chronology and Map focus starters
  that create a new documentary project.
- **Shared timeline.** Joins saved documentary and character projects as
  sections: up to 200 sections and 60 minutes. Trim, split, dissolve and dip to
  black, undo/redo (50 steps), and **Edit source** opens a section's project in
  a new tab.
- **Timed text.** Titles, dates, sources and captions, typed by hand with start
  and end seconds: up to 32 items of 240 characters. No subtitle-file import or
  automatic timing.
- **Audio mix.** Looping music with ducking under speech, up to 16 narration
  clips and 32 sound effects on a waveform timeline with fades, and a limiter.

**Safety features.** Exports are 720p/24 fps H.264/AAC for the shared timeline,
fully decoded and checked before they are saved, and never overwrite an existing
file. Cancel export works. Auto-save keeps a copy of unsaved work in `recovery\`
every 20 seconds and offers it after a crash. Project files are linked, not copied.

**Checks.** The root `Verify-*.cmd` files and `Run-Video-Check.cmd` run the
automated tests on Windows. A portable build (`StoryStudio.exe`) can be installed
with `Install-StoryStudio-Unified-Portable.cmd`.

## What is not done yet

- A one-step "script in, video out": today I have to make narration, build
  scenes and type every caption by hand.
- Captions timed automatically to the narration, and an `.srt` subtitle file
  next to the MP4.
- Narration longer than 10,000 characters: split into parts and joined.
- Lip-sync between narration and a character's mouth.
- Painterly characters: these need layered artwork I draw in Krita and a proper
  rig. That is creative work for me.
- This code is on the `feature/unified-story-studio` branch, not merged into
  `main`, and hasn't been tested on a second computer.

## What "finished" means to me

The goal: I write a story script, and StoryStudio turns it into a narrated MP4
with captions, using only the tools already installed and building on the
studio app above. Don't rebuild what already exists. Before you write any code,
suggest a short plan of milestones, ask me any questions you need answered, and
wait for my OK. A possible order:

1. **Script to project.** I give a `script.txt` (scenes separated by a blank
   line or a `#` heading). StoryStudio makes the narration for each scene,
   creates a documentary project with one scene per paragraph (sized to its
   narration), and adds it to a new shared timeline. I then add pictures in
   the editor.
2. **Automatic captions.** Fill the timeline's timed text from the narration,
   one caption per sentence, timed from each generated audio part, within the
   existing limits (32 items, 240 characters). Also write an `.srt` file beside
   the exported MP4.
3. **Long scripts.** Split long text so narration never fails or cuts off,
   and join the parts in order.
4. **A "Make story" button or `Make-Story.cmd`** that runs steps 1 to 3 in one
   go, with clear progress and error messages.
5. **A short "How to make a story" guide** in the README, written for a non-programmer.

Later, if I ask: simple lip-sync (open/closed mouth following the narration's
loudness) for layered characters, and help planning my own Krita artwork and rig.

## Rules you must follow

- Everything stays under `D:\StoryStudio`: new files, caches, temp files, projects
  and exports. Nothing goes on C:.
- Use the existing FFmpeg, Python environment (`engine\.venv`) and Kokoro model.
  Don't install another Python, and don't use any cloud service, API key or paid
  tool for things that can run offline.
- In PowerShell, always load `. D:\StoryStudio\launchers\environment.ps1` first.
- Open apps only through the root `.cmd` launchers. Don't change global Windows
  environment variables or move installed apps.
- Never delete or overwrite my projects, artwork or exports. Keep the existing
  safety rules: atomic saves, no-overwrite exports, auto-save into `recovery\`
  only. Keep changes small and easy to undo.
- Don't change the saved project formats in a way that stops older projects
  from opening. New fields must be optional.
- If a new package or model is truly needed, it must come from the official source.
  Give me the exact version, source URL and SHA-256, and add them to `logs\downloads.jsonl`.
- `engine\phonemes.py` is not safe to run more than once at the same time. Keep
  narration sequential.

## How to work with me

- One milestone at a time. For each change, give me the complete new file (not a
  fragment), its exact path, and why it changed. If a file is long and you only
  need to change one part, say exactly which lines to replace and with what.
- Then give me the exact commands to test it, and tell me what I should see.
  I'll paste back the output or any error.
- After each milestone, run the existing checks that cover it (for example
  `Verify-Timed-Titles.cmd` or `Verify-Audio-Mix.cmd`) so nothing that worked breaks.
- Don't say a video is done until we have listened to the real narration and
  checked the MP4 with
  `ffprobe` and `ffmpeg -v error -i <file> -f null -`.
- If you're unsure about a version, a file path or what an app can do, say so
  and ask me to check or upload that file. Don't guess.

Start by reading the uploaded files. Summarize in a few lines how StoryStudio works
now, then propose the milestone plan.
