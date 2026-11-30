# Issue codes

Codes are stable: once released, a code keeps its meaning. New checks get new codes.

## CSV

| Code | Severity | Meaning |
|---|---|---|
| CSV001 | error | File is not valid in the chosen encoding (default UTF-8, BOM allowed) |
| CSV002 | error | File is empty |
| CSV003 | error | File could not be parsed (for example an unclosed quote) |
| CSV010 | error | Empty header name |
| CSV011 | error | Duplicate header name (case-insensitive) |
| CSV012 | warning | Header has surrounding whitespace |
| CSV020 | warning | Blank row |
| CSV021 | error | Row has a different number of fields from the header |
| CSV022 | info | Value has leading or trailing whitespace |
| CSV023 | warning | Row duplicates an earlier row (ignoring surrounding whitespace) |

## JSON

| Code | Severity | Meaning |
|---|---|---|
| JSON000 | error | File is not valid UTF-8 |
| JSON001 | error | Input is empty |
| JSON002 | error | Syntax error (with line, column, snippet and hint) |
| JSON003 | error | Document is nested too deeply to parse |
| JSON010 | warning | Duplicate key inside an object |

## .env

| Code | Severity | Meaning |
|---|---|---|
| ENV001 | error | Line is not in `KEY=VALUE` form |
| ENV002 | warning | Whitespace around `=` |
| ENV003 | error | Invalid key name |
| ENV004 | info | Key is not UPPER_CASE |
| ENV005 | error | Quoting problem in the value (unterminated, stray quote, text after the closing quote) |
| ENV010 | error | Duplicate key |
| ENV011 | warning | Empty value |
| ENV020 | error | Key required by the template is missing |
| ENV021 | warning | Key is not declared in the template |

## Markdown

| Code | Severity | Meaning |
|---|---|---|
| MD000 | error | Path given on the command line does not exist |
| MD001 | error | Link has an empty target, e.g. `[text]()` |
| MD002 | error | Link points to a local file that does not exist |
| MD003 | error | `#anchor` matches no heading or anchor in the target file |
| MD004 | warning | Link has no visible text |
