# Recipes

## A main menu

```python
from get_rich import ShortcutChooser


def main_menu() -> None:
    while True:
        action, _ = ShortcutChooser(
            title_text="Inventory",
            choices=["Add an item", "List items", "Quit"],
            shortcut_keys=["a", "l", "q"],
            no_confirm=True,
        ).run()
        if action in (None, "Quit"):
            break
        if action == "Add an item":
            add_item()
        else:
            list_items()
```

## Prompt for missing arguments

```python
import argparse
import sys

from get_rich import Chooser

parser = argparse.ArgumentParser()
parser.add_argument("--env", choices=["dev", "staging", "production"])
args = parser.parse_args()

env = args.env
if env is None:
    env, _ = Chooser(title_text="Deploy to", choices=["dev", "staging", "production"]).run()
    if env is None:
        sys.exit("Cancelled")
```

## Type the name to confirm

```python
from get_rich import NOTE_DANGER, Input, Note

project = "website"
Note(f"This deletes {project} and everything in it.", styles=NOTE_DANGER).run()
typed = Input(
    prompt=f'Type "{project}" to confirm',
    cancellable=True,
    validators=lambda value: value == project or f'Type "{project}" exactly',
).run()
if typed is None:
    raise SystemExit("Nothing deleted")
```

## A wizard with Esc for back

```python
from get_rich import Chooser, MultiChooser

steps = [
    ("size", lambda: Chooser(title_text="Size", choices=["Small", "Medium", "Large"]).run()[0]),
    ("crust", lambda: Chooser(title_text="Crust", choices=["Thin", "Deep pan"]).run()[0]),
    ("toppings", lambda: MultiChooser(title_text="Toppings", choices=["Cheese", "Olive", "Pepper"]).run()[0]),
]

answers = {}
step = 0
while 0 <= step < len(steps):
    name, ask = steps[step]
    answer = ask()
    if answer is None:
        step -= 1
    else:
        answers[name] = answer
        step += 1

if step == len(steps):
    print(answers)
```

## Edit settings in a form

```python
import json
from pathlib import Path

from get_rich import Chooser, Confirm, Dialog, Input, Number, Required

path = Path("settings.json")
settings = json.loads(path.read_text()) if path.exists() else {}

server = Input(default_value=settings.get("server", ""), validators=Required())
port = Input(
    default_value=str(settings.get("port", 8080)),
    validators=Number(minimum=1, maximum=65535, integer=True),
)
log_level = Chooser(
    choices=["DEBUG", "INFO", "WARNING"],
    selected_value=settings.get("log_level", "INFO"),
)
telemetry = Confirm(choices=["On", "Off"], default_index=0 if settings.get("telemetry") else 1)

dialog = Dialog(title_text="Settings")
dialog.add_control("server", "Server", server)
dialog.add_control("port", "Port", port)
dialog.add_control("log_level", "Log level", log_level)
dialog.add_control("telemetry", "Telemetry", telemetry)

values = dialog.run()
if values is not None:
    settings = {
        "server": values["server"],
        "port": int(values["port"]),
        "log_level": values["log_level"][0],
        "telemetry": values["telemetry"][0] == "On",
    }
    path.write_text(json.dumps(settings, indent=2))
```

## Let users pick a theme

```python
from get_rich import THEMES, Chooser, Input

name, _ = Chooser(title_text="Theme", choices=list(THEMES), enable_filtering=True).run()
styles = THEMES[name] if name else {}

city = Input(prompt="City", styles=styles).run()
```

## Keep a transcript

```python
from get_rich import Confirm, Input

host = Input(prompt="Host", default_value="localhost", transient=False).run()
port = Input(prompt="Port", default_value="5432", transient=False).run()
answer, _ = Confirm(prompt="Connect?", choices=["Yes", "No"], transient=False).run()
```

```
Host> db.example.com
Port> 5432
Connect? ( Yes )  No
```
