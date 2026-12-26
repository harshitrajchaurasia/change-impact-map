# Change impact map

Describe a code change in plain words and see which files you would end up touching, how serious each one is and why.

**[Try it in your browser](https://harshitrajchaurasia.github.io/change-impact-map/)** with a map made from the past commits of Flask.

![The map for a change to config loading](docs/preview.png)

## How it works

Every repository already knows a lot about itself. `analyze.py` reads three things and writes one JSON file:

1. **History.** Which files changed together in past commits.
2. **Imports.** Which files use which.
3. **Words.** Commit messages, function names and class names, so "session cookies" leads to the right file.

`docs/impact.js` finds the files closest to your description, follows the first two from there, and gives every result a reason you can check. There is no AI model and no server, so your code never leaves your computer.

## Does it work?

I kept the newest 100 usable Flask commits out of the map and gave it only the first line of each message.

| | A file that really changed is named |
|---|---|
| In the first 5 guesses | 57 of 100 |
| In the first 10 guesses | 76 of 100 |

Always naming the busiest files would score 46 and 71. Run it yourself with `node tests/evaluate.mjs docs/map.json new`.

## Use it on your own Python project

You need Python 3.9 or newer, Git, and Node 18 or newer for the command line. There is nothing to install.

```
python analyze.py path/to/your/repo docs/map.json --name "My project"
node docs/impact.js docs/map.json "add a discount field to orders"
python -m http.server -d docs
```

Then open http://localhost:8000. The sentence about Flask and the example buttons are in `docs/index.html`.

## Tests

```
pip install pytest
python -m pytest
node --test tests/impact.test.mjs
```

MIT licensed. Flask is a project of Pallets, used here only as an example. The map holds its file names, function names and words from its commit messages.
