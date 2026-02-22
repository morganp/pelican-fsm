from __future__ import annotations
import hashlib, logging, os, re, subprocess, tempfile
from markdown import Extension
from markdown.preprocessors import Preprocessor
from pelican.plugins.fsm_renderer import _settings

logger = logging.getLogger(__name__)

# Matches outer fences of 4+ backticks or tildes (used to show code examples).
# Content inside these is passed through unchanged so nested ```mermaid/dot
# blocks used as display examples are not rendered.
OUTER_FENCE_RE = re.compile(
    r'^(?P<fence>`{4,}|~{4,})[^\n]*\n.*?^(?P=fence)[ \t]*$',
    re.MULTILINE | re.DOTALL
)

MERMAID_FENCE_RE = re.compile(
    r'^(?P<fence>`{3,}|~{3,})[ \t]*mermaid[ \t]*\n'
    r'(?P<code>.*?)'
    r'^(?P=fence)[ \t]*$',
    re.MULTILINE | re.DOTALL
)

DOT_FENCE_RE = re.compile(
    r'^(?P<fence>`{3,}|~{3,})[ \t]*dot[ \t]*\n'
    r'(?P<code>.*?)'
    r'^(?P=fence)[ \t]*$',
    re.MULTILINE | re.DOTALL
)

def _apply_outside_fences(text, func):
    """Apply func only to segments outside 4+ backtick/tilde outer fences."""
    result = []
    last = 0
    for m in OUTER_FENCE_RE.finditer(text):
        result.append(func(text[last:m.start()]))
        result.append(m.group())
        last = m.end()
    result.append(func(text[last:]))
    return ''.join(result)

class FsmPreprocessor(Preprocessor):
    def run(self, lines):
        text = '\n'.join(lines)
        text = _apply_outside_fences(text, lambda t: MERMAID_FENCE_RE.sub(self._replace_mermaid, t))
        text = _apply_outside_fences(text, lambda t: DOT_FENCE_RE.sub(self._replace_dot, t))
        return text.split('\n')

    def _replace_mermaid(self, match):
        code = match.group('code').strip()
        return _render_or_cached(
            code,
            suffix='.mmd',
            cli_fn=lambda tmp, svg: [
                _settings.get('FSM_MERMAID_CLI', 'mmdc'),
                '-i', tmp, '-o', svg
            ],
            tool_name='mmdc',
            install_hint='npm install -g @mermaid-js/mermaid-cli',
        )

    def _replace_dot(self, match):
        code = match.group('code').strip()
        return _render_or_cached(
            code,
            suffix='.dot',
            cli_fn=lambda tmp, svg: [
                _settings.get('FSM_DOT_CLI', 'dot'),
                '-Tsvg', tmp, '-o', svg
            ],
            tool_name='dot',
            install_hint='brew install graphviz',
        )

class FsmExtension(Extension):
    def extendMarkdown(self, md):
        md.preprocessors.register(FsmPreprocessor(md), 'fsm_block', 27)

def makeExtension(**kwargs):
    return FsmExtension(**kwargs)

def _render_or_cached(code, suffix, cli_fn, tool_name, install_hint):
    content_path = _settings.get('CONTENT_PATH', 'content')
    h = hashlib.md5(code.encode()).hexdigest()
    filename = f'fsm_{h}.svg'
    svg_path = os.path.join(content_path, 'images', 'fsm', filename)

    if os.path.exists(svg_path):
        logger.info('fsm: cache hit %s', filename)
        return _img_ref(filename)

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False) as f:
            f.write(code)
            tmp_path = f.name
        r = subprocess.run(
            cli_fn(tmp_path, svg_path),
            capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            logger.warning('fsm: %s failed: %s', tool_name, r.stderr.strip())
            return _fallback(code)
        logger.info('fsm: rendered %s', filename)
        return _img_ref(filename)
    except FileNotFoundError:
        logger.warning('fsm: %s not found. Install with: %s', tool_name, install_hint)
        return _fallback(code)
    except subprocess.TimeoutExpired:
        logger.warning('fsm: %s timed out', tool_name)
        return _fallback(code)
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def _img_ref(filename):
    return f'![FSM diagram]({{static}}/images/fsm/{filename})'

def _fallback(code):
    return f'```text\n{code}\n```'
