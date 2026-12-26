# Change impact map

Describe a code change in plain words and see which files you would end up touching, how serious each one is and why. Like a metro map: files are stations, and your change is a route through them.

**[Try it in your browser](https://change-impact-map.saakura.dev/)** with a map made from the history of Flask, a popular Python web framework.

![The route for "load config from a toml file"](docs/preview.png)

There is no AI model and no server. The map is one JSON file, the page reads it in your browser, and your code never leaves your computer.

## How it works

Every repository already knows which of its files move together. `analyze.py` reads it from three places and writes one JSON file; `docs/impact.js` turns a sentence into a route.

```mermaid
flowchart LR
  Repo[(Your Git repository)] --> H[History<br/>files that changed together]
  Repo --> I[Imports<br/>which file uses which]
  Repo --> W[Words<br/>commit messages, function and class names]
  H & I & W --> Map[(map.json)]
  You([Your sentence]) --> Impact[impact.js]
  Map --> Impact
  Impact --> Route[Route: files ranked High, Medium, Low,<br/>each with a reason you can check]
```

| Line | What it reads | An example from Flask |
|---|---|---|
| History | Which files changed in the same commit | `app.py` and `blueprints.py` changed together in 20 commits |
| Imports | Which file imports which, from the Python source | 52 files use `flask/__init__.py` |
| Words | Commit messages, function names and class names | "cookie" leads to `sessions.py` |

For "make session cookies expire sooner" the route starts at `sessions.py` (6 other files use it), then `test_basic.py` (changed in 2 of the 8 past commits to `sessions.py`) and `app.py` (uses a file that would change).

## Does it work?

I kept the newest 100 usable Flask commits out of the map and gave it only the first line of each message.

| | A file that really changed is named |
|---|---|
| First guess | 22 of 100 |
| In the first 5 guesses | 57 of 100 |
| In the first 10 guesses | 76 of 100 |
| No file matched the words at all | 4 of 100 |

The fair comparison is to always name the busiest files, because busy files do change a lot. That scores 46 in five guesses and 71 in ten. So the map earns its keep at the top of the list; by ten guesses the busy files nearly catch up.

Run it yourself: `node tests/evaluate.mjs docs/map.json new`.

## Why not search the code, or ask a chatbot?

- **Search** lists every file that says "cookie". It cannot tell you which files usually change along with `sessions.py`.
- **A chatbot** has to read your code, which means sending it somewhere, and it still cannot see your history.
- **The person who knows** has this map in their head. This writes it down from the history, for the new joiner and for the reviewer.

## Use it on your own project

Any Git repository of Python code. You need Python 3.9 or newer, Git, and Node 18 or newer for the terminal. Nothing to install.

```
git clone https://github.com/harshitrajchaurasia/change-impact-map
cd change-impact-map
python analyze.py ~/code/shop docs/map.json --name "Shop"
node docs/impact.js docs/map.json "add a discount field to orders"
python -m http.server -d docs
```

Then open http://localhost:8000. The page has a small builder that writes these commands for your own path and project name. Flask, with about 5,500 commits, takes under a second to read. Change the sentence about Flask and the example buttons in `docs/index.html`.

`--hold-out 100` leaves the newest 100 usable commits out of the map and saves them as test cases, so you can measure it on your own project too.

## What is inside

```
analyze.py            reads a repository (history, imports, words) and writes map.json; --hold-out for testing
docs/index.html       the page: the metro map (Cytoscape.js), the route, and the story below it
docs/impact.js        sentence -> ranked files with reasons; the same code runs in the browser and in Node
docs/map.json         the Flask map (83 files, 184 imports, 601 usable commits, 100 held out)
docs/style.css        the metro look
tests/                pytest for analyze.py, node:test for impact.js, evaluate.mjs for the score above
```

## Limits

- Python only: imports come from Python's own parser. History and words would work for any language; the import reader would not.
- Commits that touch more than 15 files are skipped, because big clean-ups say little about what depends on what.
- It follows no renames, so a file's history starts at its current name.

## Tests

```
pip install pytest
python -m pytest
node --test tests/impact.test.mjs
```

## Costs

Nothing to run: a static page on GitHub Pages, no AI model, no server.

MIT licensed. Flask is a project of Pallets, used here only as an example. The map holds its file names, function names and words from its commit messages.
