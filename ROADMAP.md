# Roadmap

Ideas for future releases. Nothing here is promised; suggestions and
discussion are welcome in the issues.

## Dialogs

- **Read-only fields and dialogs:** `add_control(..., read_only=True)` to show
  a value that can't be edited, and `Dialog(read_only=True)` with a single
  Close button for showing a summary.
- **Scrolling dialogs**, for forms taller than the terminal.

## Under consideration

- **Formatters:** format a value as it's typed, such as currency or phone
  numbers. There are a lot of edge cases: keeping the cursor in place while
  the text changes, backspacing over inserted punctuation, paste, multi-line
  `TextArea`, and locales. A simpler first step would be formatting only on
  confirm (`1234.5` becomes `$1,234.50`).
- **Multi-column layouts:** controls side by side in a `Dialog` (such as
  City, State and Zip on one row), and choices in several columns in a
  chooser, filled automatically up to a maximum number of columns.
- **Table rows in choosers:** choices shown as rows with column headers,
  possibly using [craftable](https://github.com/ptyork/craftable).
