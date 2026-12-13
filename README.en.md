[Polski](README.md)

# AutoEdit

Automatic cutting of long dubbing recording sessions into single line files.

The actor reads lines from a sheet (xlsx/csv) and one long recording is made. The game engine accepts only separate files named after the script lines in the sheet. AutoEdit transcribes the session, matches the transcript to the texts in the sheet, finds all takes of each line, and lets you choose the right one in a simple playback window.

> **Note: speech recognition currently supports Polish recordings only.** Support for other recording languages is planned for the future.

The program runs fully locally (offline, on GPU). Recordings and game scripts are usually confidential, so nothing is sent to any service. Only `scripts/download_models.py` downloads models.

## How it works

> **Polish recordings only for now:** the Whisper language, the alignment model and text normalization are all Polish.

1. **Sheets:** one or more xlsx/csv files. Columns are recognized by keywords in the header row (case-insensitive, matched as part of the header text):
   - script: `script`, `skrypt`
   - character: `character`, `role`, `postać`
   - is MC: `main`, `MC`, `protagonist`, `bohater`
   - text: `text`, `dialog`, `tekst`

   Values that mean "is MC = yes" are `TAK`, `yes`, `y`, `true`, `1`, `x`, `main`, `t` (and `główny`). If the header row does not contain both a script and a text column, the columns are read by position: script | character | is MC | text.

   The sheet contains NPC lines and main character lines, and different actors record them. When you create a new project, you choose whose recording it is ("Actor recorded" in the GUI, `--who npc|main` in the CLI). Only lines from that group take part in the matching.
2. **Transcription:** `faster-whisper` (large-v3, Polish) with word timestamps. The recording is split into chunks cut at silence. VAD removes long pauses, and we rebuild the word times ourselves. A chunk ends at the end of a word, because cutting in the middle of a word (the library default) gave the first word after a pause a start time earlier by the whole removed silence. Places with speech but no saved words are transcribed a second time, separately. The result is cached.
3. **Matching:** character similarity (rapidfuzz), so distorted proper names still match. A global path along the timeline (dynamic programming) handles repeated lines, lines out of order, and conversations. The gain of a candidate grows with the length of the line, so short words do not push out the whole lines they appear in.
4. **Audio verification:** forced alignment (wav2vec2 CTC, our own Viterbi) gives exact boundaries. It also gives an assessment, independent of Whisper, of whether the audio says the text, separately for the end of the line. Frames before and after the line are free, but silence between phonemes costs, so phonemes do not drift to a similar sound in the neighbouring line. Candidates on the path and visible in review get their boundaries from the same alignment.
5. **Statuses:** `auto` only for one clear, complete take. Lines with several takes, short lines, uncertain lines, and non-verbal sounds go to review (status `przegląd`). So do ranges with foreign text, another take, or a long pause in the middle. Choosing the take is always up to a human.
6. **GUI (PySide6):** a list of lines, a review window with playback, red markers on the waveform that you can drag with the mouse, and approval.
7. **Export:** "⬇ Export approved" writes the WAV files directly to the project's output folder. Each cut is made from the original file (same sample rate, bit depth and channels). It has 150 ms of padding from the real audio, which is shortened when another utterance starts in the margin after the silence, and short fades. The file name is the script name.

## Requirements

- Windows 10/11 64-bit (x64) with `winget` (included in Windows 11 and current Windows 10). Without `winget`, install Python 3.12 and `ffmpeg` by hand. The script does the rest. Free space: about 12 GB (PyTorch about 3 GB, models about 4.5 GB).
- Graphics card (optional, but it speeds things up a lot):
  - **NVIDIA GTX 16xx / RTX 20xx or newer, at least 6 GB of memory:** everything on GPU (tested: RTX 3080 Ti 12 GB);
  - **less than 6 GB of memory:** transcription in the lighter int8 mode, and below 3 GB alignment runs on CPU;
  - **older NVIDIA (e.g. GTX 10xx):** transcription on GPU, alignment on CPU (PyTorch has no kernels for these cards);
  - **no NVIDIA card (AMD, Intel, laptop without GPU):** everything on CPU, much slower (an hour-long recording can take several hours).

  The program selects the device itself and shows a warning when something runs on CPU. If CUDA fails during work (e.g. out of memory), it switches to CPU instead of stopping. To force CPU, set the variable `AUTOEDIT_DEVICE=cpu`. The script installs the CUDA libraries (cuBLAS, cuDNN) and the Visual C++ Redistributable, so you do not need the CUDA Toolkit. An up-to-date NVIDIA driver (at least 528) is enough.

## Installation

One script does everything. It installs (via winget) Python 3.12, ffmpeg and the Visual C++ Redistributable if they are missing, creates `.venv`, installs PyTorch with CUDA 12.8 and the other packages, downloads the models to the Hugging Face cache (`%USERPROFILE%\.cache\huggingface\hub`), and at the end checks whether Whisper and wav2vec2 work together on GPU (or, if there is no GPU, on CPU, with a warning).

```bash
install.bat
```

or directly:

```bash
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

If you downloaded the code from GitHub as a ZIP file, right-click the file before extracting it and choose **Properties → Unblock**.
If the "Windows protected your PC" window appears when you run `install.bat`, choose **More info → Run anyway**.

You can run the script many times. It skips what is already there, and the model download resumes. Parameters:
`-CheckOnly` (only checks the requirements), `-SkipModels`, `-SkipTest`, `-Recreate` (builds `.venv` from scratch), `-DesktopShortcut` (creates a desktop shortcut) and `-LauncherOnly` (only builds `AutoEdit.exe`, installs nothing else).
It needs about 12 GB of free space and an internet connection. After installation the program works offline.

At the end, the script creates **`AutoEdit.exe`** in the program folder. It is a small launcher (about 24 KB, compiled with the C# compiler built into Windows, source in `launcher/AutoEdit.cs`), so nothing else needs to be installed. The file is not part of the repository, because it is created during installation.

<details>
<summary>Manual installation</summary>

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe scripts/download_models.py
.venv/Scripts/python.exe scripts/smoke_gpu.py
```

</details>

## Usage

GUI: double-click **`AutoEdit.exe`**. No terminal window appears. Program messages go to `logs/autoedit.log`. If the program crashes or is not installed yet, the launcher shows a readable message instead of closing silently.

From the terminal (same thing):

```bash
.venv/Scripts/python.exe -m autoedit.gui
```

From the command line (processing without export, then review in the GUI):

```bash
.venv/Scripts/python.exe -m autoedit.cli session.wav lines.xlsx -o output/project --no-export --who npc
.venv/Scripts/python.exe -m autoedit.gui output/project
```

Without `--no-export`, the engine cuts the lines with status `auto` into the output folder right away. `--who npc` takes only lines with MC = NO, and `--who main` takes only lines with MC = YES. Without the flag, all rows of the sheet are matched.

The output folder shows only WAV files. Working files (`project.json`, `meta.json`, `decisions.json`, `raport.xlsx`) are in the hidden subfolder `.autoedit`. `raport.xlsx` shows the status, the reasons and the list of candidates for each line. "Load project…" in the GUI points to the output folder. Older projects with files placed directly in the folder also load. When they are processed again, their files move to `.autoedit`. Processing again invalidates saved decisions (their copy is `decisions.old.json`).

Main GUI buttons:
- main window: "＋ New project…", "Load project…", "📂 Open output folder", "⬇ Export approved", "Review next →"
- New project window: "Session recording", "Sheets (xlsx/csv)", "Output folder", "Actor recorded", with the options "NPC (MC column = NO)" and "Main character (MC column = YES)", then "Start processing". The ✕ button next to the sheets field splits a workbook with one sheet per character into separate files.
- review window: "▶ Play (Space)", "✓ Approve (Enter)", "✗ Reject (Del)", "← Back to list (Esc)"

## Interface language

The GUI is available in English and Polish. On first start, the language follows the Windows display language (Polish for Polish, English for anything else). To change it, use the **Język / Language** menu in the main window. The change applies after you restart AutoEdit. The processing log and the messages in the "New project" window follow the same setting.

For the command line, set the environment variable `AUTOEDIT_LANG=en` (or `pl`). Without it, the CLI uses the Windows display language.

## Tests

```bash
.venv/Scripts/python.exe -m pytest tests
```

Unit tests do not measure quality on a real recording. For that, use `build_truth.py` and `evaluate.py` (comparison with manually cut edits) and `scripts/audit_bounds.py <output folder>` (Whisper on each excerpt and a check of the cut edges, without a reference pattern). `scripts/e2e_smoke.py` runs a full pass on a synthetic session (Windows pl-PL voice).

## Status and limitations

- **Speech recognition currently supports Polish recordings only.** Whisper runs with the language fixed to Polish, the forced-alignment model is a Polish wav2vec2 model, and text normalization (numbers spelled out, letters) is Polish. Support for other recording languages is planned for the future.
- The audio verification thresholds (`max_gap`, `max_tail_gap`, `max_span_gap`, `max_pause` in `MatchConfig`) are preliminary and need tuning on real sessions.
- Quality was measured with a reference pattern on one session (one character, Polish), and without a pattern, using `audit_bounds.py`, on several shorter sessions.
- Non-verbal lines (laughs, growls) get only suggestions from the gaps between neighbouring lines, for manual listening.
- Whisper sometimes merges several takes into one. Alignment then usually picks the full take. When foreign text remains in the range, the line goes to review. There is no automatic splitting of takes.
- The split between MC and NPC lines relies only on the "is MC" column. A sheet without that column treats all lines as NPC.
- For now, the reasons shown in the review window and in the `raport.xlsx` report (its column headers and reasons) are in Polish. Status values stored in project files stay `auto` / `przegląd` (review) / `brak` (not found).
- No license has been chosen yet.
