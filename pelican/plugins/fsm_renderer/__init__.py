import logging
import os
from pelican.plugins import signals

logger = logging.getLogger(__name__)
_settings = {}

def _initialized(pelican):
    _settings['CONTENT_PATH'] = pelican.settings.get('PATH', 'content')
    _settings['FSM_MERMAID_CLI'] = pelican.settings.get('FSM_MERMAID_CLI', 'mmdc')
    _settings['FSM_DOT_CLI'] = pelican.settings.get('FSM_DOT_CLI', 'dot')

    img_dir = os.path.join(_settings['CONTENT_PATH'], 'images', 'fsm')
    os.makedirs(img_dir, exist_ok=True)

    # Inject Markdown extension — fires before MarkdownReader is constructed
    md = pelican.settings.setdefault('MARKDOWN', {})
    md.setdefault('extensions', [])
    ext = 'pelican.plugins.fsm_renderer.preprocessor'
    if ext not in md['extensions']:
        md['extensions'].append(ext)

def register():
    signals.initialized.connect(_initialized)
