import argparse
from pathlib import Path

import flet as ft

from src.bible_db import BibleDB


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bible Projector Mode")
    parser.add_argument("--db", required=True)
    parser.add_argument("--lang", required=True)
    parser.add_argument("--book", required=True)
    parser.add_argument("--chapter", type=int, required=True)
    parser.add_argument("--verse", type=int, required=True)
    return parser.parse_args(argv)


def main(page: ft.Page, argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    db = BibleDB(Path(args.db))

    page.title = "Projector Mode"
    page.bgcolor = "#000000"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.full_screen = True

    verses = list(db.get_chapter_text(args.book, args.chapter, args.lang))
    verse_numbers = [v for v, _ in verses]
    verse_texts = {v: t for v, t in verses}
    if args.verse in verse_numbers:
        index = verse_numbers.index(args.verse)
    else:
        index = 0

    ref_text = ft.Text(
        "",
        size=36,
        weight=ft.FontWeight.W_600,
        color="#FFFFFF",
        text_align=ft.TextAlign.CENTER,
        max_lines=None,
        no_wrap=False,
        overflow=ft.TextOverflow.VISIBLE,
    )
    verse_text = ft.Text(
        "",
        size=64,
        weight=ft.FontWeight.W_500,
        color="#FFFFFF",
        text_align=ft.TextAlign.CENTER,
        max_lines=None,
        no_wrap=False,
        overflow=ft.TextOverflow.VISIBLE,
        expand=True,
    )
    content = ft.Container(
        content=ft.Column(
            controls=[ref_text, verse_text],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=24,
        ),
        alignment=ft.alignment.center,
        expand=True,
    )
    page.add(content)

    def sync_width() -> None:
        if page.width:
            ref_text.width = page.width * 0.85
            verse_text.width = page.width * 0.85

    def compute_font_size(text: str) -> int:
        length = len(text)
        if length <= 180:
            return 64
        if length <= 260:
            return 60
        if length <= 340:
            return 54
        if length <= 440:
            return 48
        return 42

    def update_display() -> None:
        if not verse_numbers:
            ref_text.value = f"{args.book} {args.chapter}"
            verse_text.value = "No verses found."
        else:
            current_verse = verse_numbers[index]
            ref_text.value = f"{args.book} {args.chapter}:{current_verse}"
            verse_text.value = verse_texts[current_verse]
            verse_text.size = compute_font_size(verse_text.value)
        page.update()

    def handle_resize(e: ft.ControlEvent) -> None:
        sync_width()
        page.update()

    def handle_keyboard(e: ft.KeyboardEvent) -> None:
        nonlocal index
        key = (e.key or "").lower()
        if key in ("arrowleft", "arrow left", "left"):
            if index > 0:
                index -= 1
                update_display()
        elif key in ("arrowright", "arrow right", "right"):
            if index < len(verse_numbers) - 1:
                index += 1
                update_display()
        elif key in ("escape", "esc"):
            page.window.close()

    page.on_resize = handle_resize
    sync_width()
    page.on_keyboard_event = handle_keyboard
    update_display()


def run_cli(argv: list[str] | None = None) -> None:
    ft.app(target=lambda page: main(page, argv))


if __name__ == "__main__":
    run_cli()
