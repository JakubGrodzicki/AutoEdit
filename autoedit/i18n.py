"""Język interfejsu: polski albo angielski.

GUI zapisuje wybór w QSettings i przed startem okna ustawia AUTOEDIT_LANG, więc proces przetwarzania (autoedit.cli)
pisze log w tym samym języku. Bez zmiennej obowiązuje język wyświetlania Windows (polski -> pl, każdy inny -> en).
Powody w project.json i raport.xlsx zostają po polsku, tłumaczymy tylko interfejs i komunikaty."""
from __future__ import annotations

import locale
import os

ENV = "AUTOEDIT_LANG"
LANGS = {"pl": "Polski", "en": "English"}


def system_lang() -> str:
    """Język wyświetlania Windows: 'pl' dla polskiego, inaczej 'en'."""
    if os.name == "nt":
        try:
            import ctypes
            return "pl" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x15 else "en"
        except Exception:
            pass
    name = (locale.getlocale()[0] or "").casefold()
    return "pl" if name.startswith(("pl", "polish")) else "en"


def lang() -> str:
    code = os.environ.get(ENV, "").strip().lower()
    return code if code in LANGS else system_lang()


def set_lang(code: str) -> None:
    """Język bieżącego procesu i procesów potomnych (przetwarzanie uruchamiane z GUI)."""
    os.environ[ENV] = code if code in LANGS else "pl"


def tr(key: str, lang_code: str | None = None, **kw) -> str:
    table = STRINGS.get(lang_code or lang(), PL)
    text = table.get(key, PL[key])
    return text.format(**kw) if kw else text


PL: dict[str, str] = {
    # --- stany kwestii (tylko wyświetlanie; zapisane statusy auto/przegląd/brak się nie zmieniają)
    "state.accepted": "✓ zatwierdzona",
    "state.rejected": "✗ odrzucona",
    "state.pending": "? do przeglądu",
    "state.none": "— nie znaleziono",
    # --- wspólne
    "common.browse": "Wybierz…",
    "common.close": "Zamknij",
    "common.start": "Start",
    "common.end": "Koniec",
    # --- nowy projekt
    "new.title": "Nowy projekt",
    "new.audio": "Nagranie sesji",
    "new.tables": "Tabele (xlsx/csv)",
    "new.out": "Folder wynikowy",
    "new.split_tip": "Rozbij arkusz",
    "new.who": "Nagranie aktora",
    "new.who_npc": "NPC (Czy MC = NIE)",
    "new.who_main": "Głównego bohatera (Czy MC = TAK)",
    "new.run": "Uruchom przetwarzanie",
    "new.audio_filter": "Audio",
    "new.tables_title": "Tabele z kwestiami",
    "new.tables_filter": "Tabele",
    "new.split_src": "Skoroszyt do rozbicia",
    "new.split_filter": "Skoroszyt Excela",
    "new.split_dst": "Folder na rozbite arkusze",
    "new.split_suffix": "_arkusze",
    "new.split_fail": "Nie udało się rozbić arkusza",
    "new.split_done_title": "Rozbito arkusz",
    "new.split_done": "Utworzono {n} plik(ów) w folderze:\n{folder}\n\n"
                      "Wstawiono je jako tabele projektu - usuń z listy te, których nie potrzebujesz.",
    "new.missing_title": "Brakuje danych",
    "new.missing": "Wskaż nagranie, co najmniej jedną tabelę i folder wynikowy.",
    "new.exists_title": "W tym folderze jest już projekt",
    "new.exists": "Przetworzenie od nowa zastąpi wyniki, a zapisane decyzje (zatwierdzenia i ręczne granice) przestaną "
                  "obowiązywać. Ich kopia zostanie w decisions.old.json.\n\nWyeksportowane wcześniej pliki WAV zostaną "
                  "w folderze, dopóki eksport ich nie nadpisze.\n\nKontynuować?",
    "new.log_start": "Start…",
    "new.log_failed": "Proces zakończył się błędem (kod {code}).",
    # --- okno przeglądu
    "review.title": "Wybór kandydata",
    "review.col_score": "Podobieństwo",
    "review.col_len": "Dł. (s)",
    "review.col_audio": "Audio / kompletność",
    "review.hint": "Czerwone znaczniki na fali można przeciągać myszą.",
    "review.play": "▶ Odsłuchaj  (Spacja)",
    "review.ok": "✓ Zatwierdź  (Enter)",
    "review.no": "✗ Odrzuć  (Del)",
    "review.back": "← Wróć do listy  (Esc)",
    "review.counter": "   do przeglądu: {n}",
    "review.gap": "propozycja z luki",
    "review.audio_gap": "luka {a:.1f} / {b:.1f}, ",
    "review.complete": "kompletna",
    "review.incomplete": "niedokończona",
    "review.no_audio": "Brak urządzenia audio lub nieobsługiwany format.",
    "review.all_done": "Nie ma już kwestii do przeglądu.",
    # --- okno główne
    "main.col_script": "Skrypt",
    "main.col_character": "Postać",
    "main.col_state": "Stan",
    "main.col_takes": "Podejść",
    "main.col_best": "Najlepsze",
    "main.col_text": "Treść",
    "main.f_all": "Wszystkie",
    "main.f_pending": "Do przeglądu",
    "main.f_accepted": "Zatwierdzone",
    "main.f_rejected": "Odrzucone",
    "main.f_none": "Nie znaleziono",
    "main.who_npc": "Tylko NPC (Czy MC = NIE)",
    "main.who_main": "Tylko MC",
    "main.review_next": "Przeglądaj kolejne do przeglądu →",
    "main.new": "＋ Nowy projekt…",
    "main.open": "📂 Otwórz wyniki",
    "main.load": "Wczytaj projekt…",
    "main.export": "⬇ Eksportuj zatwierdzone",
    "main.state_label": "Stan:",
    "main.who_label": "Kwestie:",
    "main.hint": "Dwuklik lub Enter na kwestii otwiera wybór kandydata. Zatwierdzone automatycznie i nie znalezione też "
                 "można otworzyć i sprawdzić.",
    "main.welcome": "Zacznij od „Nowy projekt” albo „Wczytaj projekt”.",
    "main.load_title": "Wczytaj projekt - wskaż folder wynikowy",
    "main.not_project_title": "To nie jest wynik AutoEdit",
    "main.not_project": "W folderze:\n{folder}\n\nnie ma projektu AutoEdit.\n\n"
                        "Wskaż folder wynikowy podany przy tworzeniu projektu.",
    "main.load_fail": "Nie można wczytać",
    "main.loaded": "Wczytano {n} kwestii.",
    "main.summary": "{role}: zatwierdzone {accepted} · do przeglądu {pending} · odrzucone {rejected} · "
                    "nie znaleziono {none}   ",
    "main.none_in_view": "Nie ma kwestii do przeglądu w bieżącym widoku.",
    # --- eksport
    "export.title": "Eksport",
    "export.nothing": "Brak zatwierdzonych kwestii.",
    "export.exists_title": "Pliki już istnieją",
    "export.exists": "{n} plików o tych nazwach już jest w folderze. Nadpisać?\nNie = pominąć istniejące.",
    "export.done": "Zapisano {ok} z {n} plików do:\n{folder}",
    "export.skipped": "Pominięto:",
    "export.note_ok": "ok",
    "export.note_renamed": "zmieniono znaki niedozwolone w nazwie",
    "export.note_exists": "plik istnieje, pominięto",
    "export.note_bad_name": "pusta lub zduplikowana nazwa, pominięto",
    # --- język
    "lang.menu": "Język / Language",
    "lang.restart_title": "Język",
    "lang.restart": "Język zmieni się po ponownym uruchomieniu programu.",
    # --- urządzenie (GPU/CPU)
    "dev.warning": "UWAGA: {msg}",
    "dev.no_cuda": "nie wykryto karty NVIDIA z działającym sterownikiem CUDA",
    "dev.torch_cuda": "PyTorch z CUDA niedostępny ({e})",
    "dev.ct2_no_gpu": "CTranslate2 nie widzi karty NVIDIA",
    "dev.ct2_no_cuda": "CTranslate2 nie widzi CUDA ({e})",
    "dev.missing_dll": "brak biblioteki {dll} (uruchom ponownie install.bat)",
    "dev.forced_cpu": "wymuszono CPU (AUTOEDIT_DEVICE=cpu)",
    "dev.slow": "Przetwarzanie na CPU będzie znacznie wolniejsze (nagranie godzinne to nawet kilka godzin).",
    "dev.no_props": "nie udało się odczytać parametrów karty, wyrównanie na CPU (wolniej).",
    "dev.too_old": "karta {name} (sm_{cc}) jest za stara dla PyTorch (wymaga sm_{lo} lub nowszej). "
                   "Transkrypcja zostaje na GPU, wyrównanie idzie na CPU (wolniej).",
    "dev.low_vram": "karta {name} ma tylko {vram} MB pamięci. Wyrównanie idzie na CPU (wolniej).",
    "dev.cuda_error": "błąd CUDA w trakcie pracy ({reason}). Przełączam {what} na CPU, będzie znacznie wolniej.",
    "dev.what_whisper": "transkrypcję",
    "dev.what_torch": "wyrównanie",
    "dev.and": " i ",
    # --- przetwarzanie (log)
    "pipe.error": "BŁĄD: {e}",
    "pipe.no_mc": "Arkusz nie oznacza kwestii MC, biorę wszystkie kwestie.",
    "pipe.role": "Nagranie aktora {role}: pominięto {n} kwestii {other}",
    "pipe.lines": "Kwestie: {n} ({nv} niewerbalnych/głosowych)",
    "pipe.duplicate": "UWAGA: nazwa skryptu '{name}' powtarza się w wierszach {idxs}",
    "pipe.transcribe": "Transkrypcja (cache jeśli już była)...",
    "pipe.words": "Słów: {n}",
    "pipe.match": "Dopasowanie...",
    "pipe.align": "Forced alignment kandydatów...",
    "pipe.done": "Gotowe: auto {auto}, do przeglądu {review}, nie znaleziono {missing}",
    # --- arkusze
    "tables.format": "Format {ext} nie jest obsługiwany ({name}). Zapisz arkusz jako .xlsx albo .csv.",
    "tables.no_main": "Arkusz nie ma kwestii oznaczonych jako MC (kolumna Czy MC = TAK).",
    "tables.all_main": "Wszystkie kwestie arkusza są oznaczone jako MC (kolumna Czy MC = TAK).",
    # --- linia poleceń
    "cli.description": "Automatyczne cięcie sesji dubbingowych",
    "cli.audio": "plik sesji (oryginał)",
    "cli.tables": "xlsx/csv z kwestiami (można kilka)",
    "cli.hint": "podpowiedź nazw własnych z Excela dla Whispera",
    "cli.no_align": "pomiń forced alignment (bez weryfikacji audio)",
    "cli.no_export": "tylko raport, bez cięcia",
    "cli.pad": "padding w sekundach",
    "cli.who": "czyje kwestie są w nagraniu: npc (Czy MC = NIE) albo main (Czy MC = TAK); domyślnie wszystkie",
}

EN: dict[str, str] = {
    "state.accepted": "✓ approved",
    "state.rejected": "✗ rejected",
    "state.pending": "? to review",
    "state.none": "— not found",
    "common.browse": "Browse…",
    "common.close": "Close",
    "common.start": "Start",
    "common.end": "End",
    "new.title": "New project",
    "new.audio": "Session recording",
    "new.tables": "Sheets (xlsx/csv)",
    "new.out": "Output folder",
    "new.split_tip": "Split a workbook into one file per sheet",
    "new.who": "Actor recorded",
    "new.who_npc": "NPC (MC column = NO)",
    "new.who_main": "Main character (MC column = YES)",
    "new.run": "Start processing",
    "new.audio_filter": "Audio",
    "new.tables_title": "Dialogue sheets",
    "new.tables_filter": "Sheets",
    "new.split_src": "Workbook to split",
    "new.split_filter": "Excel workbook",
    "new.split_dst": "Folder for the split sheets",
    "new.split_suffix": "_sheets",
    "new.split_fail": "Could not split the workbook",
    "new.split_done_title": "Workbook split",
    "new.split_done": "Created {n} file(s) in:\n{folder}\n\n"
                      "They were added as the project's sheets. Remove the ones you don't need from the list.",
    "new.missing_title": "Missing input",
    "new.missing": "Choose the recording, at least one sheet and the output folder.",
    "new.exists_title": "This folder already contains a project",
    "new.exists": "Processing again will replace the results, and your saved decisions (approvals and manual "
                  "boundaries) will no longer apply. A copy stays in decisions.old.json.\n\nWAV files exported earlier "
                  "stay in the folder until an export overwrites them.\n\nContinue?",
    "new.log_start": "Starting…",
    "new.log_failed": "Processing failed (exit code {code}).",
    "review.title": "Choose a take",
    "review.col_score": "Similarity",
    "review.col_len": "Length (s)",
    "review.col_audio": "Audio / completeness",
    "review.hint": "Drag the red markers on the waveform with the mouse.",
    "review.play": "▶ Play  (Space)",
    "review.ok": "✓ Approve  (Enter)",
    "review.no": "✗ Reject  (Del)",
    "review.back": "← Back to list  (Esc)",
    "review.counter": "   to review: {n}",
    "review.gap": "suggestion from a gap",
    "review.audio_gap": "gap {a:.1f} / {b:.1f}, ",
    "review.complete": "complete",
    "review.incomplete": "incomplete",
    "review.no_audio": "No audio device, or the format is not supported.",
    "review.all_done": "No more lines to review.",
    "main.col_script": "Script",
    "main.col_character": "Character",
    "main.col_state": "State",
    "main.col_takes": "Takes",
    "main.col_best": "Best",
    "main.col_text": "Text",
    "main.f_all": "All",
    "main.f_pending": "To review",
    "main.f_accepted": "Approved",
    "main.f_rejected": "Rejected",
    "main.f_none": "Not found",
    "main.who_npc": "NPC only (MC column = NO)",
    "main.who_main": "MC only",
    "main.review_next": "Review next →",
    "main.new": "＋ New project…",
    "main.open": "📂 Open output folder",
    "main.load": "Load project…",
    "main.export": "⬇ Export approved",
    "main.state_label": "State:",
    "main.who_label": "Lines:",
    "main.hint": "Double-click a line or press Enter to choose its take. Lines approved automatically and lines "
                 "not found can be opened and checked too.",
    "main.welcome": "Start with “New project” or “Load project”.",
    "main.load_title": "Load project - choose the output folder",
    "main.not_project_title": "Not an AutoEdit result",
    "main.not_project": "The folder:\n{folder}\n\ndoes not contain an AutoEdit project.\n\n"
                        "Choose the output folder you set when you created the project.",
    "main.load_fail": "Cannot load the project",
    "main.loaded": "Loaded {n} lines.",
    "main.summary": "{role}: approved {accepted} · to review {pending} · rejected {rejected} · not found {none}   ",
    "main.none_in_view": "No lines to review in the current view.",
    "export.title": "Export",
    "export.nothing": "No approved lines.",
    "export.exists_title": "Files already exist",
    "export.exists": "{n} files with these names are already in the folder. Overwrite them?\nNo = skip existing files.",
    "export.done": "Saved {ok} of {n} files to:\n{folder}",
    "export.skipped": "Skipped:",
    "export.note_ok": "ok",
    "export.note_renamed": "characters not allowed in file names were replaced",
    "export.note_exists": "file exists, skipped",
    "export.note_bad_name": "empty or duplicate name, skipped",
    "lang.menu": "Język / Language",
    "lang.restart_title": "Language",
    "lang.restart": "The language will change after you restart AutoEdit.",
    "dev.warning": "WARNING: {msg}",
    "dev.no_cuda": "no NVIDIA card with a working CUDA driver was found",
    "dev.torch_cuda": "PyTorch with CUDA is not available ({e})",
    "dev.ct2_no_gpu": "CTranslate2 does not see an NVIDIA card",
    "dev.ct2_no_cuda": "CTranslate2 does not see CUDA ({e})",
    "dev.missing_dll": "library {dll} is missing (run install.bat again)",
    "dev.forced_cpu": "CPU forced (AUTOEDIT_DEVICE=cpu)",
    "dev.slow": "Processing on the CPU will be much slower (a one-hour recording can take several hours).",
    "dev.no_props": "could not read the graphics card's properties, alignment runs on the CPU (slower).",
    "dev.too_old": "the {name} card (sm_{cc}) is too old for PyTorch (it needs sm_{lo} or newer). "
                   "Transcription stays on the GPU, alignment runs on the CPU (slower).",
    "dev.low_vram": "the {name} card has only {vram} MB of memory. Alignment runs on the CPU (slower).",
    "dev.cuda_error": "CUDA error during processing ({reason}). Switching {what} to the CPU, it will be much slower.",
    "dev.what_whisper": "transcription",
    "dev.what_torch": "alignment",
    "dev.and": " and ",
    "pipe.error": "ERROR: {e}",
    "pipe.no_mc": "The sheet does not mark MC lines, using all lines.",
    "pipe.role": "Recording of the {role} actor: skipped {n} {other} lines",
    "pipe.lines": "Lines: {n} ({nv} non-verbal/vocal)",
    "pipe.duplicate": "WARNING: script name '{name}' is repeated in rows {idxs}",
    "pipe.transcribe": "Transcribing (uses the cache if this was done before)...",
    "pipe.words": "Words: {n}",
    "pipe.match": "Matching...",
    "pipe.align": "Forced alignment of candidates...",
    "pipe.done": "Done: auto {auto}, to review {review}, not found {missing}",
    "tables.format": "The {ext} format is not supported ({name}). Save the sheet as .xlsx or .csv.",
    "tables.no_main": "The sheet has no lines marked as MC (MC column = YES).",
    "tables.all_main": "All lines in the sheet are marked as MC (MC column = YES).",
    "cli.description": "Automatic cutting of dubbing recording sessions",
    "cli.audio": "session file (original)",
    "cli.tables": "xlsx/csv files with the lines (one or more)",
    "cli.hint": "pass proper names from the sheet to Whisper as a hint",
    "cli.no_align": "skip forced alignment (no audio verification)",
    "cli.no_export": "report only, do not cut",
    "cli.pad": "padding in seconds",
    "cli.who": "whose lines are in the recording: npc (MC column = NO) or main (MC column = YES); default: all",
}

STRINGS = {"pl": PL, "en": EN}
