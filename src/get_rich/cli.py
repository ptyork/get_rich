"""Simple demo entrypoint for manual testing."""

from __future__ import annotations

import inspect
from typing import Callable

from rich.console import Console
from rich.align import Align

from .chooser.chooser_control import Chooser
from .chooser import chooser_demos
from .dialog import dialog_demos
from .confirm import confirm_demos
from .input import input_demos
from .text_area import text_area_demos

console = Console()

def _select_from_list(choices: list[str], title_text: str) -> tuple[str | None, int | None]:
    return Chooser(
        choices=choices,
        title_text=title_text,
    ).run()


def _run_demo_collection(
    collection_name: str,
    demo_groups: dict[str, list[Callable[[], None]]],
) -> None:
    if not demo_groups:
        return
    stop = False
    while not stop:
        group_names = list(demo_groups.keys())
        sel_group: str | None
        if len(demo_groups) == 1:
            # Skip selection if only one group
            sel_group = group_names[0]
        else:
            sel_group, _ = _select_from_list(
                group_names,
                title_text=f"Select a {collection_name} group:",
            )
            if sel_group is None:
                return

        demos = demo_groups[sel_group]
        demo_labels = [func.__name__.replace("_", " ").title() for func in demos]

        while True:
            _, demo_index = _select_from_list(
                demo_labels,
                title_text=f"Select a demo for {sel_group}:",
            )
            if demo_index is None:
                if len(demo_groups) == 1:
                    # back home if only one group
                    stop = True
                break

            console.print(Align.center(demo_labels[demo_index], style="bold bright_white on blue"))
            demo_fn = demos[demo_index]
            demo_fn()
            console.print(Align.center("Source Code", style="bold bright_white on blue"))
            console.print()
            print(inspect.getsource(demo_fn))  # need raw output if has BBCode
            console.print(Align.center(" ", style="bold bright_white on blue"))
            console.print()
        


def main() -> None:
    root_demos = {
        "Input Demos": input_demos.input_demos,
        "TextArea Demos": text_area_demos.text_area_demos,
        "Chooser Demos": chooser_demos.chooser_demos,
        "Confirm Demos": confirm_demos.confirm_demos,
        "Dialog Demos": dialog_demos.dialog_demos,
    }

    while True:
        root_choices = list(root_demos.keys())
        root_value, root_index = _select_from_list(
            root_choices,
            title_text="Select a demo category:",
        )
        if root_value is None or root_index is None:
            break

        selected_category = root_choices[root_index]
        _run_demo_collection(selected_category, root_demos[selected_category])


if __name__ == "__main__":
    main()
