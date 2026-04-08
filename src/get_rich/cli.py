"""Simple demo entrypoint for manual testing."""

from __future__ import annotations

import inspect

from rich import print
from rich.align import Align

from .chooser_control import Chooser
from . import chooser_demos
from . import input_demos


def _select_from_list(choices: list[str], title_text: str) -> tuple[str | None, int | None]:
    return Chooser(
        choices=choices,
        title_text=title_text,
    ).run()


def _run_demo_collection(
    collection_name: str,
    grouped_demos: dict[str, list],
) -> None:
    while True:
        group_names = list(grouped_demos.keys())
        group_value, group_index = _select_from_list(
            group_names,
            title_text=f"Select a {collection_name} group:",
        )
        if group_value is None or group_index is None:
            return

        demos = grouped_demos[group_names[group_index]]
        demo_labels = [func.__name__.replace("_", " ").title() for func in demos]
        _, demo_index = _select_from_list(
            demo_labels,
            title_text=f"Select a demo for {group_names[group_index]}:",
        )
        if demo_index is None:
            continue

        demo_fn = demos[demo_index]
        demo_fn()
        print(Align.center("Source Code", style="bold bright_white on blue"))
        print(inspect.getsource(demo_fn))


def main() -> None:
    root_demos = {
        "Chooser Demos": chooser_demos.chooser_demos,
        "Input Demos": input_demos.input_demos,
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
