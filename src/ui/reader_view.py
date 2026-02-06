import flet as ft


class ReaderView:
    def __init__(
        self,
        on_prev,
        on_next,
        on_font_decrease,
        on_font_increase,
        on_open_highlight_picker,
        on_color_pick,
    ) -> None:
        self.title = ft.Text("", size=20, weight=ft.FontWeight.W_600)
        self.title_divider = ft.Divider()
        self.view = ft.ListView(controls=[], spacing=10, expand=True)
        self._verse_controls: dict[int, ft.Container] = {}

        self.prev_button = ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            tooltip="Previous chapter",
            on_click=lambda _: on_prev(),
        )
        self.next_button = ft.IconButton(
            icon=ft.Icons.ARROW_FORWARD,
            tooltip="Next chapter",
            on_click=lambda _: on_next(),
        )
        self.font_decrease_button = ft.IconButton(
            icon=ft.Icons.REMOVE,
            tooltip="Decrease font size",
            on_click=lambda _: on_font_decrease(),
        )
        self.font_increase_button = ft.IconButton(
            icon=ft.Icons.ADD,
            tooltip="Increase font size",
            on_click=lambda _: on_font_increase(),
        )
        self.font_size_label = ft.Text("16", size=12)
        self.highlight_button = ft.IconButton(
            icon=ft.Icons.BRUSH,
            tooltip="Highlight",
            on_click=lambda _: on_open_highlight_picker(),
        )
        self.highlight_target_label = ft.Text("", size=12)
        self.highlight_colors = ["#F7C948", "#7BDFF2", "#B8F2A6", "#F2B5D4"]
        self.highlight_color_buttons: list[ft.Container] = []
        for color in self.highlight_colors:
            self.highlight_color_buttons.append(
                ft.Container(
                    width=18,
                    height=18,
                    border_radius=9,
                    bgcolor=color,
                    on_click=lambda e, c=color: on_color_pick(c),
                    tooltip=f"Highlight {color}",
                )
            )
        self.highlight_picker_row = ft.Row(
            controls=[self.highlight_target_label] + self.highlight_color_buttons,
            spacing=8,
            visible=False,
            alignment=ft.MainAxisAlignment.CENTER,
        )

        self.footer = ft.Container(
            content=ft.Row(
                controls=[
                    self.prev_button,
                    self.font_decrease_button,
                    self.font_size_label,
                    self.font_increase_button,
                    self.highlight_button,
                    self.next_button,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            padding=ft.padding.symmetric(horizontal=8, vertical=6),
            bgcolor=ft.Colors.WHITE10,
            border_radius=8,
            alignment=ft.alignment.center,
        )

        self.container = ft.Container(
            content=ft.Column(
                controls=[
                    self.title,
                    self.title_divider,
                    self.view,
                    self.highlight_picker_row,
                    self.footer,
                ],
                spacing=8,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            alignment=ft.alignment.top_center,
            padding=ft.padding.symmetric(horizontal=24, vertical=8),
            expand=True,
        )

    def set_width(self, width: int) -> None:
        self.view.width = width
        self.footer.width = width
        self.title.width = width
        self.title_divider.width = width

    def update_title(self, text: str) -> None:
        self.title.value = text

    def update_verses(
        self,
        verses: list[tuple[int, str]],
        highlights: dict[int, str],
        font_size: int,
        on_click,
        on_tap_down,
        width: int | None,
    ) -> None:
        self.view.controls.clear()
        self._verse_controls.clear()
        for verse_num, text in verses:
            is_highlighted = verse_num in highlights
            bg = highlights.get(verse_num, ft.Colors.TRANSPARENT)
            verse_container = ft.Container(
                content=ft.Text(
                    f"{verse_num} {text}".strip(),
                    size=font_size,
                    style=ft.TextStyle(height=1.6),
                    selectable=True,
                ),
                padding=ft.padding.symmetric(horizontal=8, vertical=6),
                bgcolor=bg if is_highlighted else ft.Colors.TRANSPARENT,
                border_radius=6,
                on_click=lambda e, v=verse_num: on_click(v),
                on_tap_down=lambda e, v=verse_num: on_tap_down(e, v),
                width=width,
            )
            self._verse_controls[verse_num] = verse_container
            self.view.controls.append(verse_container)

    def apply_font_size(self, font_size: int) -> None:
        for control in self._verse_controls.values():
            if isinstance(control.content, ft.Text):
                control.content.size = font_size
                control.content.style = ft.TextStyle(height=1.6)

    def set_footer_state(
        self,
        can_prev: bool,
        can_next: bool,
        font_size: int,
        highlight_enabled: bool,
    ) -> None:
        self.prev_button.disabled = not can_prev
        self.next_button.disabled = not can_next
        self.font_size_label.value = str(font_size)
        self.highlight_button.disabled = not highlight_enabled

    def set_highlight_target(self, verse: int | None) -> None:
        self.highlight_picker_row.visible = verse is not None
        if verse is not None:
            self.highlight_target_label.value = f"Highlight {verse}"

    def update_highlight(self, verse: int, color: str | None) -> None:
        container = self._verse_controls.get(verse)
        if not container:
            return
        container.bgcolor = color or ft.Colors.TRANSPARENT
