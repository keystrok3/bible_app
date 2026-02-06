class AppState:
    def __init__(self) -> None:
        self.current_language = "English"
        self.selected_book: str | None = "Genesis"
        self.selected_chapter: int | None = 1
        self.selected_verse: int | None = 1
        self.section = "home"  # home, favorites, bible, settings
        self.bible_tab = "book"  # book, chapter, verse
        self.in_reader = False
        self.reader_font_size = 16
        self.highlight_color = "#F7C948"
        self.highlight_target_verse: int | None = None
        self.last_clicked_verse: int | None = None
        self.last_selection_by_lang: dict[str, tuple[str, int, int]] = {}
        self.book_filter_text = ""
        self.books_cache: dict[str, list[str]] = {}
        self.chapters_cache: dict[tuple[str, str], list[int]] = {}
        self.verses_cache: dict[tuple[str, str, int], list[int]] = {}
        self.chapter_text_cache: dict[tuple[str, str, int], list[tuple[int, str]]] = {}
        self.highlights_cache: dict[tuple[str, str, int], dict[int, str]] = {}
        self.syncing_tabs = False

    def reset_bible_selection(self) -> None:
        self.selected_book = "Genesis"
        self.selected_chapter = 1
        self.selected_verse = 1
        self.bible_tab = "book"
        self.in_reader = False
