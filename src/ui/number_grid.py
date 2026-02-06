import flet as ft


class NumberGrid:
    def __init__(self) -> None:
        self.grid = ft.GridView(
            expand=True,
            max_extent=120,
            child_aspect_ratio=1.6,
            spacing=8,
            run_spacing=8,
        )

    def update(self, numbers: list[int], selected_number: int | None, on_click) -> None:
        self.grid.controls.clear()
        for number in numbers:
            def base_color(n=number) -> str:
                return (
                    ft.Colors.BLUE_400
                    if n == selected_number
                    else ft.Colors.TRANSPARENT
                )

            def border_color(n=number) -> str:
                return ft.Colors.BLUE_200 if n == selected_number else ft.Colors.OUTLINE

            cell = ft.Container(
                content=ft.Text(str(number), weight=ft.FontWeight.W_500),
                alignment=ft.alignment.center,
                border=ft.border.all(1, border_color()),
                border_radius=8,
                on_click=lambda e, n=number: on_click(n),
                bgcolor=base_color(),
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            )
            cell.data = number

            def handle_hover(e: ft.ControlEvent, c=cell, n=number) -> None:
                is_selected = n == selected_number
                c.bgcolor = (
                    ft.Colors.WHITE10
                    if e.data == "true"
                    else (ft.Colors.BLUE_400 if is_selected else ft.Colors.TRANSPARENT)
                )
                c.update()

            cell.on_hover = handle_hover
            self.grid.controls.append(cell)

    def update_selection(self, selected_number: int | None) -> None:
        for cell in self.grid.controls:
            number = cell.data
            cell.bgcolor = (
                ft.Colors.BLUE_400
                if number == selected_number
                else ft.Colors.TRANSPARENT
            )
            cell.border = ft.border.all(
                1,
                ft.Colors.BLUE_200 if number == selected_number else ft.Colors.OUTLINE,
            )
