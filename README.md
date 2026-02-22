# pelican-fsm

A [Pelican](https://getpelican.com/) plugin that renders [Mermaid](https://mermaid.js.org/) and [Graphviz DOT](https://graphviz.org/) state machine diagrams in blog posts. Write a fenced `mermaid` or `dot` code block in your markdown; the plugin converts it to an SVG during `make html` so the generated site shows an actual diagram.

## How it works

1. The plugin intercepts ` ```mermaid ``` ` and ` ```dot ``` ` fenced blocks before Pelican's standard markdown processing.
2. It calls `mmdc` (Mermaid) or `dot` (Graphviz) to render the diagram to an SVG file, cached by content hash in `content/images/fsm/`.
3. The block is replaced with a standard image reference pointing to the SVG.
4. Pelican copies the SVG to `output/images/fsm/` as a static asset.

SVGs are cached — rebuilds only re-render diagrams whose source has changed.

---

## Requirements

- Pelican 4.5+
- Python 3.9+
- [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli) for `mermaid` blocks:

```bash
npm install -g @mermaid-js/mermaid-cli
```

- [Graphviz](https://graphviz.org/) for `dot` blocks:

```bash
brew install graphviz      # macOS
sudo apt install graphviz  # Debian/Ubuntu
```

Both tools are optional — if one is missing, blocks for that type fall back gracefully to a fenced `text` block without failing the build.

---

## Installation

Clone this repo alongside your Pelican project and install it into your Pelican virtualenv in editable mode:

```bash
git clone https://github.com/morganp/pelican-fsm ../pelican-fsm
source venv/bin/activate
pip install -e ../pelican-fsm --config-settings editable_mode=compat
```

> **Note:** The `editable_mode=compat` flag is required. Without it, modern setuptools editable installs use a path hook mechanism that prevents Pelican's namespace plugin auto-discovery from finding the plugin.

Pelican 4.5+ auto-discovers namespace plugins — **no changes to `pelicanconf.py` are needed**.

### Optional config

Override the CLI paths in `pelicanconf.py` if the tools are not on your `PATH`:

```python
FSM_MERMAID_CLI = '/opt/homebrew/bin/mmdc'
FSM_DOT_CLI = '/opt/homebrew/bin/dot'
```

---

## Usage

### Mermaid state diagrams

````markdown
```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Running : start
  Running --> Idle : stop
  Running --> Error : fault
  Error --> Idle : reset
```
````

### Graphviz DOT diagrams

DOT is a better fit for hardware and RTL documentation where the compact box-and-arrow style is conventional:

````markdown
```dot
digraph FSM {
    rankdir=LR
    node [shape=circle fontname="monospace"]
    edge [fontname="monospace" fontsize=10]

    __start [shape=point width=0.2]
    __start -> IDLE

    IDLE [shape=doublecircle]
    IDLE   -> FETCH   [label="start"]
    FETCH  -> DECODE  [label="mem_ready"]
    DECODE -> EXECUTE [label="decoded"]
    EXECUTE -> IDLE   [label="done"]
    EXECUTE -> FETCH  [label="!done / pc++"]
}
```
````

Both blocks are replaced at build time with `<img>` tags referencing the generated SVGs. The SVGs are proper static assets served from `images/fsm/` in your site output.

---

## Fallback behaviour

If a CLI tool is not found or rendering fails, the block falls back to a fenced `text` code block so the post still builds — you just see the raw source instead of a diagram. Build failure is never caused by a missing tool.

---

## Project structure

```
pelican-fsm/
├── pyproject.toml
├── pelican/                        # namespace package — no __init__.py
│   └── plugins/                    # namespace package — no __init__.py
│       └── fsm_renderer/
│           ├── __init__.py         # plugin entry point, signal registration
│           └── preprocessor.py     # Markdown extension + preprocessor
```

The `pelican/` and `pelican/plugins/` directories intentionally have no `__init__.py` — they are PEP 420 namespace packages that merge with Pelican's own namespace.
