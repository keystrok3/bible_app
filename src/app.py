from pathlib import Path
import subprocess
import sys

import flet as ft

from src.bible_db import BibleDB
from src import projector as projector_module
from src.state import AppState
from src.ui.book_view import BookView
from src.ui.number_grid import NumberGrid
from src.ui.reader_view import ReaderView


def main(page: ft.Page) -> None:
    page.title = "Bible App - Phase 1"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(use_material3=True)
    page.padding = 0
    page.bgcolor = "#1E1E1E"

    state = AppState()
    db_path = get_db_path()
    if not db_path.exists():
        page.add(
            ft.Container(
                content=ft.Text(
                    "Missing bible.db. Run `python database_manager.py` first."
                ),
                alignment=ft.alignment.center,
                expand=True,
                padding=24,
            )
        )
        return
    db = BibleDB(db_path)
    last_chapter_key: tuple[str, str] | None = None
    last_verse_key: tuple[str, str, int] | None = None
    last_reader_key: tuple[str, str, int] | None = None

    header_title = ft.Text(value="Home", size=20, weight=ft.FontWeight.W_600)
    search_button = ft.IconButton(
        icon=ft.Icons.SEARCH,
        tooltip="Search",
        visible=False,
        on_click=lambda _: open_search_dialog(),
    )
    projector_button = ft.IconButton(
        icon=ft.Icons.PERSONAL_VIDEO,
        tooltip="Launch Projector",
        visible=False,
        on_click=lambda _: open_projector_dialog(),
    )
    back_button = ft.IconButton(
        icon=ft.Icons.ARROW_BACK,
        on_click=lambda _: exit_reader_mode(),
        visible=False,
        tooltip="Back",
    )
    header = ft.Container(
        content=ft.Row(
            controls=[
                back_button,
                header_title,
                ft.Container(expand=True),
                search_button,
                projector_button,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        ),
        padding=ft.padding.symmetric(horizontal=24, vertical=16),
        bgcolor="#1E1E1E",
    )

    tab_items: list[ft.Container] = []
    for label in ["Book", "Chapter", "Verse"]:
        tab_items.append(
            ft.Container(
                content=ft.Text(label, text_align=ft.TextAlign.CENTER),
                alignment=ft.alignment.center,
                padding=ft.padding.symmetric(vertical=10),
            )
        )

    bible_tabs = ft.Tabs(
        tabs=[
            ft.Tab(tab_content=tab_items[0]),
            ft.Tab(tab_content=tab_items[1]),
            ft.Tab(tab_content=tab_items[2]),
        ],
        on_change=lambda e: handle_tab_change(e),
        visible=False,
        expand=False,
    )
    tabs_container = ft.Container(
        content=bible_tabs,
        bgcolor="#1E1E1E",
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        padding=ft.padding.symmetric(horizontal=12, vertical=4),
    )

    content_frame = ft.Container(
        padding=ft.padding.symmetric(horizontal=24, vertical=16),
        alignment=ft.alignment.top_left,
        expand=True,
    )

    nav_bar = ft.NavigationBar(
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME, label="Home"),
            ft.NavigationBarDestination(icon=ft.Icons.FAVORITE, label="Favorites"),
            ft.NavigationBarDestination(icon=ft.Icons.BOOK, label="Bible"),
            ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Settings"),
        ],
        on_change=lambda e: handle_nav_change(e),
        selected_index=0,
        expand=True,
    )
    nav_container = ft.Container(
        content=nav_bar,
        alignment=ft.alignment.center,
        padding=ft.padding.symmetric(horizontal=16, vertical=8),
    )

    frame_column = ft.Column(
        controls=[
            header,
            tabs_container,
            content_frame,
            nav_container,
        ],
        expand=True,
        spacing=0,
    )
    frame_container = ft.Container(
        content=frame_column,
        bgcolor="#1E1E1E",
        expand=True,
    )
    root = ft.Container(content=frame_container, expand=True)

    book_view = BookView(on_search_change=lambda e: handle_book_search_change(e))
    chapter_grid = NumberGrid()
    verse_grid = NumberGrid()
    reader_ui = ReaderView(
        on_prev=lambda: go_previous_chapter(),
        on_next=lambda: go_next_chapter(),
        on_font_decrease=lambda: adjust_font_size(-1),
        on_font_increase=lambda: adjust_font_size(1),
        on_open_highlight_picker=lambda: open_highlight_picker(),
        on_color_pick=lambda c: apply_highlight_color(c),
    )
    reader_scroll_step = 120
    search_field = ft.TextField(
        hint_text="Search for words or phrases",
        autofocus=True,
        on_submit=lambda e: run_search(e.control.value or ""),
    )
    search_results = ft.ListView(spacing=0, padding=0, expand=True)
    search_status = ft.Text("Type to search.", size=12, color=ft.Colors.WHITE60)
    search_dialog = ft.AlertDialog(
        modal=True,
        content=ft.Container(
            width=640,
            content=ft.Column(
                controls=[
                    search_field,
                    search_status,
                    search_results,
                ],
                spacing=12,
                tight=True,
                expand=True,
            ),
        ),
        actions=[
            ft.TextButton("Close", on_click=lambda _: close_search_dialog()),
        ],
    )
    projector_verse_field = ft.TextField(
        label="Start verse",
        width=160,
        on_submit=lambda e: launch_projector(),
    )
    projector_label = ft.Text("", size=12, color=ft.Colors.WHITE60)
    projector_dialog = ft.AlertDialog(
        modal=True,
        content=ft.Container(
            width=420,
            content=ft.Column(
                controls=[
                    projector_label,
                    projector_verse_field,
                ],
                spacing=12,
                tight=True,
            ),
        ),
        actions=[
            ft.TextButton("Cancel", on_click=lambda _: close_projector_dialog()),
            ft.TextButton("Launch", on_click=lambda _: launch_projector()),
        ],
    )

    def update_header() -> None:
        back_button.visible = state.in_reader

        if state.in_reader:
            if state.selected_book and state.selected_chapter and state.selected_verse:
                header_title.value = (
                    f"{state.selected_book} "
                    f"{state.selected_chapter}:{state.selected_verse}"
                )
            else:
                header_title.value = "Reader"
            return

        if state.section == "home":
            header_title.value = "Home"
            return
        if state.section == "favorites":
            header_title.value = "Favorites"
            return
        if state.section == "settings":
            header_title.value = "Settings"
            return

        if state.bible_tab == "book":
            header_title.value = "Select Book"
        elif state.bible_tab == "chapter":
            book = state.selected_book or "Book"
            header_title.value = f"{book} - Select Chapter"
        else:
            book = state.selected_book or "Book"
            chapter = state.selected_chapter or 1
            header_title.value = f"{book} {chapter} - Select Verse"

    def update_tabs() -> None:
        bible_tabs.visible = state.section == "bible" and not state.in_reader
        if not bible_tabs.visible:
            return
        target_index = {"book": 0, "chapter": 1, "verse": 2}[state.bible_tab]
        if bible_tabs.selected_index != target_index:
            state.syncing_tabs = True
            bible_tabs.selected_index = target_index

    def update_nav_visibility() -> None:
        nav_container.visible = not state.in_reader

    def update_search_visibility() -> None:
        search_button.visible = state.section == "bible"
        projector_button.visible = state.in_reader

    def get_books(lang: str) -> list[str]:
        cached = state.books_cache.get(lang)
        if cached is not None:
            return cached
        books = db.get_books(lang)
        state.books_cache[lang] = books
        return books

    def get_chapters(book: str, lang: str) -> list[int]:
        key = (lang, book)
        cached = state.chapters_cache.get(key)
        if cached is not None:
            return cached
        chapters = db.get_chapters(book, lang)
        state.chapters_cache[key] = chapters
        return chapters

    def get_verses(book: str, chapter: int, lang: str) -> list[int]:
        key = (lang, book, chapter)
        cached = state.verses_cache.get(key)
        if cached is not None:
            return cached
        verses = db.get_verse_numbers(book, chapter, lang)
        state.verses_cache[key] = verses
        return verses

    def get_chapter_text(book: str, chapter: int, lang: str) -> list[tuple[int, str]]:
        key = (lang, book, chapter)
        cached = state.chapter_text_cache.get(key)
        if cached is not None:
            return cached
        verses = list(db.get_chapter_text(book, chapter, lang))
        state.chapter_text_cache[key] = verses
        return verses

    def get_highlights(book: str, chapter: int, lang: str) -> dict[int, str]:
        key = (lang, book, chapter)
        cached = state.highlights_cache.get(key)
        if cached is not None:
            return cached
        highlights = db.get_highlights_for_chapter(book, chapter, lang)
        state.highlights_cache[key] = highlights
        return highlights

    def ensure_defaults() -> None:
        books = get_books(state.current_language)
        if not books:
            return
        if state.selected_book not in books:
            state.selected_book = books[0]
        chapters = get_chapters(state.selected_book, state.current_language)
        if not chapters:
            return
        if state.selected_chapter not in chapters:
            state.selected_chapter = chapters[0]
        verses = get_verses(
            state.selected_book, state.selected_chapter, state.current_language
        )
        if not verses:
            return
        if state.selected_verse not in verses:
            state.selected_verse = verses[0]

    def build_home_view() -> ft.Control:
        return ft.Container(
            alignment=ft.alignment.center,
            content=ft.Column(
                controls=[
                    ft.ElevatedButton(
                        text="English Bible",
                        width=260,
                        height=60,
                        on_click=lambda _: set_language("English"),
                    ),
                    ft.ElevatedButton(
                        text="Swahili Bible",
                        width=260,
                        height=60,
                        on_click=lambda _: set_language("Swahili"),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=20,
            ),
        )

    def build_favorites_view() -> ft.Control:
        return ft.Container(
            alignment=ft.alignment.center,
            content=ft.Text("Favorites (mock)"),
        )

    def build_settings_view() -> ft.Control:
        return ft.Container(
            alignment=ft.alignment.center,
            content=ft.Text("Settings (mock)"),
        )

    def update_book_view() -> ft.Control:
        books = get_books(state.current_language)
        book_view.update(
            books=books,
            filter_text=state.book_filter_text,
            on_select=select_book,
            show_testament_headers=True,
        )
        return book_view.container

    def update_chapter_view() -> ft.Control:
        nonlocal last_chapter_key
        key = (state.current_language, state.selected_book or "")
        chapters = get_chapters(state.selected_book or "", state.current_language)
        if key != last_chapter_key:
            chapter_grid.update(chapters, state.selected_chapter, select_chapter)
            last_chapter_key = key
        else:
            chapter_grid.update_selection(state.selected_chapter)
        return chapter_grid.grid

    def update_verse_view() -> ft.Control:
        nonlocal last_verse_key
        key = (
            state.current_language,
            state.selected_book or "",
            state.selected_chapter or 1,
        )
        verses = get_verses(
            state.selected_book or "",
            state.selected_chapter or 1,
            state.current_language,
        )
        if key != last_verse_key:
            verse_grid.update(verses, state.selected_verse, select_verse)
            last_verse_key = key
        else:
            verse_grid.update_selection(state.selected_verse)
        return verse_grid.grid

    def update_reader_view() -> ft.Control:
        nonlocal last_reader_key
        key = (
            state.current_language,
            state.selected_book or "",
            state.selected_chapter or 1,
        )
        if key != last_reader_key:
            title = "Reader"
            if state.selected_book and state.selected_chapter and state.selected_verse:
                title = (
                    f"{state.selected_book} "
                    f"{state.selected_chapter}:{state.selected_verse}"
                )
            reader_ui.update_title(title)
            verses = get_chapter_text(
                state.selected_book or "",
                state.selected_chapter or 1,
                state.current_language,
            )
            highlights = get_highlights(
                state.selected_book or "",
                state.selected_chapter or 1,
                state.current_language,
            )
            reader_ui.update_verses(
                verses=verses,
                highlights=highlights,
                font_size=state.reader_font_size,
                on_click=toggle_highlight,
                on_tap_down=handle_verse_tap_down,
                width=reader_ui.view.width,
            )
            last_reader_key = key
        apply_reader_font_size()
        reader_ui.set_footer_state(
            can_prev=can_go_previous_chapter(),
            can_next=can_go_next_chapter(),
            font_size=state.reader_font_size,
            highlight_enabled=state.last_clicked_verse is not None,
        )
        reader_ui.set_highlight_target(state.highlight_target_verse)
        return reader_ui.container

    def update_content() -> None:
        if state.in_reader:
            content_frame.alignment = ft.alignment.top_center
            content_frame.content = update_reader_view()
            return
        content_frame.alignment = ft.alignment.top_left
        if state.section == "home":
            content_frame.content = build_home_view()
            return
        if state.section == "favorites":
            content_frame.content = build_favorites_view()
            return
        if state.section == "settings":
            content_frame.content = build_settings_view()
            return

        if state.bible_tab == "book":
            content_frame.content = update_book_view()
        elif state.bible_tab == "chapter":
            content_frame.content = update_chapter_view()
        else:
            content_frame.content = update_verse_view()

    def refresh() -> None:
        ensure_defaults()
        update_header()
        update_tabs()
        update_nav_visibility()
        update_search_visibility()
        update_content()
        page.update()

    def handle_nav_change(e: ft.ControlEvent) -> None:
        destinations = ["home", "favorites", "bible", "settings"]
        state.section = destinations[e.control.selected_index]
        if state.section != "bible":
            state.in_reader = False
        refresh()

    def select_tab(tab: str) -> None:
        if state.in_reader:
            state.in_reader = False
        state.section = "bible"
        if state.bible_tab != tab:
            state.bible_tab = tab
        target_index = {"book": 0, "chapter": 1, "verse": 2}[tab]
        if bible_tabs.selected_index != target_index:
            state.syncing_tabs = True
            bible_tabs.selected_index = target_index
        refresh()

    def handle_tab_change(e: ft.ControlEvent) -> None:
        if state.in_reader or state.section != "bible":
            return
        if state.syncing_tabs:
            state.syncing_tabs = False
            return
        index = e.control.selected_index
        next_tab = ["book", "chapter", "verse"][index]
        if state.bible_tab == next_tab:
            return
        select_tab(next_tab)

    tab_items[0].on_click = lambda _: select_tab("book")
    tab_items[1].on_click = lambda _: select_tab("chapter")
    tab_items[2].on_click = lambda _: select_tab("verse")

    def set_language(language: str) -> None:
        state.current_language = language
        state.book_filter_text = ""
        book_view.set_search_value("")
        selection = state.last_selection_by_lang.get(state.current_language)
        if selection:
            state.selected_book, state.selected_chapter, state.selected_verse = selection
        else:
            books = get_books(state.current_language)
            if books:
                state.selected_book = books[0]
                chapters = get_chapters(state.selected_book, state.current_language)
                if chapters:
                    state.selected_chapter = chapters[0]
                    verses = get_verses(
                        state.selected_book, state.selected_chapter, state.current_language
                    )
                    if verses:
                        state.selected_verse = verses[0]
        select_tab("book")

    def select_book(book: str) -> None:
        state.selected_book = book
        state.book_filter_text = ""
        book_view.set_search_value("")
        chapters = get_chapters(state.selected_book, state.current_language)
        state.selected_chapter = chapters[0] if chapters else 1
        verses = get_verses(
            state.selected_book, state.selected_chapter, state.current_language
        )
        state.selected_verse = verses[0] if verses else 1
        state.last_selection_by_lang[state.current_language] = (
            state.selected_book,
            state.selected_chapter,
            state.selected_verse,
        )
        nonlocal last_chapter_key, last_verse_key, last_reader_key
        last_chapter_key = None
        last_verse_key = None
        last_reader_key = None
        select_tab("chapter")

    def select_chapter(chapter: int) -> None:
        state.selected_chapter = chapter
        verses = get_verses(
            state.selected_book or "", state.selected_chapter, state.current_language
        )
        state.selected_verse = verses[0] if verses else 1
        if state.selected_book:
            state.last_selection_by_lang[state.current_language] = (
                state.selected_book,
                state.selected_chapter,
                state.selected_verse,
            )
        nonlocal last_verse_key, last_reader_key
        last_verse_key = None
        last_reader_key = None
        state.highlights_cache.pop(
            (
                state.current_language,
                state.selected_book or "",
                state.selected_chapter,
            ),
            None,
        )
        select_tab("verse")

    def select_verse(verse: int) -> None:
        state.selected_verse = verse
        state.last_clicked_verse = verse
        if state.selected_book:
            state.last_selection_by_lang[state.current_language] = (
                state.selected_book,
                state.selected_chapter or 1,
                state.selected_verse,
            )
        state.in_reader = True
        state.section = "bible"
        nonlocal last_reader_key
        last_reader_key = None
        refresh()

    def toggle_highlight(verse: int) -> None:
        if not state.selected_book or not state.selected_chapter:
            return
        state.last_clicked_verse = verse
        is_now_highlighted = db.toggle_highlight(
            state.selected_book,
            state.selected_chapter,
            verse,
            state.current_language,
            state.highlight_color,
        )
        key = (
            state.current_language,
            state.selected_book,
            state.selected_chapter,
        )
        highlights = state.highlights_cache.get(key) or {}
        if is_now_highlighted:
            highlights[verse] = state.highlight_color
            reader_ui.update_highlight(verse, state.highlight_color)
        else:
            highlights.pop(verse, None)
            reader_ui.update_highlight(verse, None)
        state.highlights_cache[key] = highlights
        if state.in_reader:
            reader_ui.set_footer_state(
                can_prev=can_go_previous_chapter(),
                can_next=can_go_next_chapter(),
                font_size=state.reader_font_size,
                highlight_enabled=state.last_clicked_verse is not None,
            )
            page.update()
        else:
            nonlocal last_reader_key
            last_reader_key = None
            refresh()

    def handle_verse_tap_down(e: ft.ContainerTapEvent, verse: int) -> None:
        if not e.data:
            return
        data = e.data.lower()
        if "secondary" in data or "right" in data:
            state.last_clicked_verse = verse
            state.highlight_target_verse = verse
            refresh()

    def apply_reader_font_size() -> None:
        reader_ui.apply_font_size(state.reader_font_size)

    def handle_book_search_change(e: ft.ControlEvent) -> None:
        state.book_filter_text = e.control.value or ""
        update_book_view()
        page.update()

    def can_go_previous_chapter() -> bool:
        books = get_books(state.current_language)
        if not state.selected_book or not books:
            return False
        book_index = books.index(state.selected_book)
        chapters = get_chapters(state.selected_book, state.current_language)
        if state.selected_chapter in chapters:
            chapter_index = chapters.index(state.selected_chapter)
        else:
            chapter_index = 0
        if chapter_index > 0:
            return True
        return book_index > 0

    def can_go_next_chapter() -> bool:
        books = get_books(state.current_language)
        if not state.selected_book or not books:
            return False
        book_index = books.index(state.selected_book)
        chapters = get_chapters(state.selected_book, state.current_language)
        if state.selected_chapter in chapters:
            chapter_index = chapters.index(state.selected_chapter)
        else:
            chapter_index = 0
        if chapter_index < len(chapters) - 1:
            return True
        return book_index < len(books) - 1

    def go_previous_chapter() -> None:
        if not can_go_previous_chapter():
            return
        books = get_books(state.current_language)
        book_index = books.index(state.selected_book or books[0])
        chapters = get_chapters(state.selected_book or books[0], state.current_language)
        chapter_index = (
            chapters.index(state.selected_chapter)
            if state.selected_chapter in chapters
            else 0
        )
        if chapter_index > 0:
            state.selected_chapter = chapters[chapter_index - 1]
        else:
            prev_book = books[book_index - 1]
            state.selected_book = prev_book
            prev_chapters = get_chapters(prev_book, state.current_language)
            state.selected_chapter = prev_chapters[-1]
        state.selected_verse = 1
        nonlocal last_verse_key, last_reader_key
        last_verse_key = None
        last_reader_key = None
        refresh()

    def go_next_chapter() -> None:
        if not can_go_next_chapter():
            return
        books = get_books(state.current_language)
        book_index = books.index(state.selected_book or books[0])
        chapters = get_chapters(state.selected_book or books[0], state.current_language)
        chapter_index = (
            chapters.index(state.selected_chapter)
            if state.selected_chapter in chapters
            else 0
        )
        if chapter_index < len(chapters) - 1:
            state.selected_chapter = chapters[chapter_index + 1]
        else:
            next_book = books[book_index + 1]
            state.selected_book = next_book
            next_chapters = get_chapters(next_book, state.current_language)
            state.selected_chapter = next_chapters[0]
        state.selected_verse = 1
        nonlocal last_verse_key, last_reader_key
        last_verse_key = None
        last_reader_key = None
        refresh()

    def adjust_font_size(delta: int) -> None:
        new_size = max(12, min(28, state.reader_font_size + delta))
        if new_size == state.reader_font_size:
            return
        state.reader_font_size = new_size
        apply_reader_font_size()
        refresh()

    def open_highlight_picker() -> None:
        if state.last_clicked_verse is None:
            return
        state.highlight_target_verse = state.last_clicked_verse
        refresh()

    def apply_highlight_color(color: str) -> None:
        if state.highlight_target_verse is None:
            return
        if not state.selected_book or not state.selected_chapter:
            return
        db.set_highlight(
            state.selected_book,
            state.selected_chapter,
            state.highlight_target_verse,
            state.current_language,
            color,
        )
        key = (
            state.current_language,
            state.selected_book,
            state.selected_chapter,
        )
        highlights = state.highlights_cache.get(key) or {}
        highlights[state.highlight_target_verse] = color
        state.highlights_cache[key] = highlights
        reader_ui.update_highlight(state.highlight_target_verse, color)
        state.highlight_target_verse = None
        if state.in_reader:
            reader_ui.set_highlight_target(None)
            page.update()
        else:
            nonlocal last_reader_key
            last_reader_key = None
            refresh()

    def exit_reader_mode() -> None:
        state.in_reader = False
        select_tab("verse")

    def handle_close(e: ft.ControlEvent) -> None:
        db.close()

    def handle_keyboard(e: ft.KeyboardEvent) -> None:
        if not state.in_reader:
            return
        if e.key in ("ArrowDown", "ArrowUp"):
            current = reader_ui.view.scroll_offset or 0
            delta = reader_scroll_step if e.key == "ArrowDown" else -reader_scroll_step
            reader_ui.view.scroll_to(offset=max(0, current + delta), duration=0)
            return
        if e.key == "ArrowLeft":
            go_previous_chapter()
            return
        if e.key == "ArrowRight":
            go_next_chapter()
            return
        if e.key in ("+", "="):
            adjust_font_size(1)
            return
        if e.key in ("-", "_"):
            adjust_font_size(-1)
            return
        if e.key in ("h", "H"):
            if state.last_clicked_verse is not None:
                toggle_highlight(state.last_clicked_verse)
            return

    def open_search_dialog() -> None:
        search_field.value = ""
        search_results.controls.clear()
        search_status.value = "Type to search."
        page.open(search_dialog)

    def close_search_dialog() -> None:
        search_dialog.open = False
        page.update()

    def run_search(query: str) -> None:
        search_results.controls.clear()
        query = query.strip()
        if not query:
            search_status.value = "Type to search."
            page.update()
            return
        results = db.search_verses(query, state.current_language, limit=100)
        search_status.value = f"{len(results)} result(s) for \"{query}\""
        for book, chapter, verse, text in results:
            title = f"{book} {chapter}:{verse}"
            item = ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(title, size=14, weight=ft.FontWeight.W_600),
                        ft.Text(text, size=13, color=ft.Colors.WHITE70),
                    ],
                    spacing=4,
                ),
                padding=ft.padding.symmetric(horizontal=12, vertical=10),
                border=ft.border.only(bottom=ft.BorderSide(0.5, ft.Colors.WHITE10)),
                on_click=lambda e, b=book, c=chapter, v=verse: open_search_result(
                    b, c, v
                ),
            )
            search_results.controls.append(item)
        page.update()

    def open_search_result(book: str, chapter: int, verse: int) -> None:
        close_search_dialog()
        state.selected_book = book
        state.selected_chapter = chapter
        state.selected_verse = verse
        state.section = "bible"
        state.in_reader = True
        state.last_clicked_verse = verse
        state.last_selection_by_lang[state.current_language] = (
            state.selected_book,
            state.selected_chapter,
            state.selected_verse,
        )
        nonlocal last_chapter_key, last_verse_key, last_reader_key
        last_chapter_key = None
        last_verse_key = None
        last_reader_key = None
        refresh()

    def open_projector_dialog() -> None:
        book = state.selected_book or "Book"
        chapter = state.selected_chapter or 1
        verse = state.selected_verse or 1
        projector_label.value = f"Projecting {book} {chapter} (chapter fixed)"
        projector_verse_field.value = str(verse)
        page.open(projector_dialog)

    def close_projector_dialog() -> None:
        projector_dialog.open = False
        page.update()

    def launch_projector() -> None:
        if not state.selected_book or not state.selected_chapter:
            return
        verse_numbers = get_verses(
            state.selected_book, state.selected_chapter, state.current_language
        )
        max_verse = verse_numbers[-1] if verse_numbers else 1
        try:
            verse_value = int((projector_verse_field.value or "1").strip())
        except ValueError:
            verse_value = 1
        verse_value = max(1, min(max_verse, verse_value))
        projector_verse_field.value = str(verse_value)
        close_projector_dialog()
        if getattr(sys, "frozen", False):
            subprocess.Popen(
                [
                    sys.executable,
                    "--projector",
                    "--db",
                    str(db_path),
                    "--lang",
                    state.current_language,
                    "--book",
                    state.selected_book,
                    "--chapter",
                    str(state.selected_chapter),
                    "--verse",
                    str(verse_value),
                ]
            )
        else:
            project_root = Path(__file__).resolve().parent.parent
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "src.projector",
                    "--db",
                    str(db_path),
                    "--lang",
                    state.current_language,
                    "--book",
                    state.selected_book,
                    "--chapter",
                    str(state.selected_chapter),
                    "--verse",
                    str(verse_value),
                ],
                cwd=str(project_root),
            )

    def handle_resize(e: ft.ControlEvent) -> None:
        if e.page.width:
            frame_width = e.page.width
            frame_container.width = frame_width
            nav_container.width = frame_width
            content_frame.width = frame_width
            bible_tabs.width = frame_width
            tabs_container.width = frame_width
            tab_width = frame_width / 3
            for tab_item in tab_items:
                tab_item.width = tab_width
            reader_width = min(frame_width - 96, 860)
            reader_ui.set_width(reader_width)
        if e.page.height:
            frame_container.height = e.page.height
            page.update()

    page.on_resize = handle_resize
    page.on_close = handle_close
    page.on_keyboard_event = handle_keyboard
    if page.width:
        frame_width = page.width
        frame_container.width = frame_width
        nav_container.width = frame_width
        content_frame.width = frame_width
        bible_tabs.width = frame_width
        tabs_container.width = frame_width
        tab_width = frame_width / 3
        for tab_item in tab_items:
            tab_item.width = tab_width
        reader_width = min(frame_width - 96, 860)
        reader_ui.set_width(reader_width)
    if page.height:
        frame_container.height = page.height

    page.add(root)
    refresh()


def get_db_path() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "bible.db"
    return Path(__file__).resolve().parent.parent / "bible.db"


def run_projector_from_args() -> None:
    argv = [arg for arg in sys.argv[1:] if arg != "--projector"]
    projector_module.run_cli(argv)


if __name__ == "__main__":
    if "--projector" in sys.argv:
        run_projector_from_args()
    else:
        ft.app(target=main)
