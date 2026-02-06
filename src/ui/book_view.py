import flet as ft


class BookView:
    def __init__(self, on_search_change) -> None:
        self.list_view = ft.ListView(spacing=0, padding=0, expand=True)
        self.search_field = ft.TextField(
            hint_text="Search books",
            height=40,
            border_radius=8,
            text_size=14,
            on_change=on_search_change,
        )
        self.container = ft.Column(
            controls=[self.search_field, self.list_view],
            spacing=12,
            expand=True,
        )

    def set_search_value(self, value: str) -> None:
        self.search_field.value = value

    def update(
        self,
        books: list[str],
        filter_text: str,
        on_select,
        show_testament_headers: bool,
    ) -> None:
        self.list_view.controls.clear()
        filtered = books
        if filter_text:
            query = filter_text.lower()
            filtered = [b for b in books if query in b.lower()]

        if show_testament_headers and len(filtered) >= 66:
            self.list_view.controls.append(
                ft.Container(
                    content=ft.Text("Old Testament", size=12, weight=ft.FontWeight.W_600),
                    padding=ft.padding.symmetric(horizontal=16, vertical=10),
                    bgcolor=ft.Colors.WHITE10,
                )
            )

        for index, book in enumerate(filtered):
            if show_testament_headers and len(filtered) >= 66 and index == 39:
                self.list_view.controls.append(
                    ft.Container(
                        content=ft.Text(
                            "New Testament", size=12, weight=ft.FontWeight.W_600
                        ),
                        padding=ft.padding.symmetric(horizontal=16, vertical=10),
                        bgcolor=ft.Colors.WHITE10,
                    )
                )
            row_container = ft.Container(
                content=ft.Text(book),
                padding=ft.padding.symmetric(horizontal=16, vertical=14),
                border=ft.border.only(bottom=ft.BorderSide(0.5, ft.Colors.WHITE10)),
                on_click=lambda e, b=book: on_select(b),
                bgcolor=ft.Colors.TRANSPARENT,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            )

            def handle_hover(e: ft.ControlEvent, c=row_container) -> None:
                c.bgcolor = (
                    ft.Colors.WHITE10
                    if e.data == "true"
                    else ft.Colors.TRANSPARENT
                )
                c.update()

            row_container.on_hover = handle_hover
            self.list_view.controls.append(row_container)
