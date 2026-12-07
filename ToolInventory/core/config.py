"""User-local add-in configuration."""
import json
import os

_ADDIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LEGACY_PATH = os.path.join(_ADDIN_DIR, 'config.json')

DEFAULTS = {
    'library_name': '',
    'inventory_path': '',
    'default_min_stock': 1,
}


def _config_dir():
    appdata = os.environ.get('APPDATA')  # Windows
    base = appdata or os.path.join(
        os.path.expanduser('~'), 'Library', 'Application Support')  # macOS
    return os.path.join(base, 'Autodesk', 'ToolInventory')


CONFIG_PATH = os.path.join(_config_dir(), 'config.json')


def load():
    cfg = dict(DEFAULTS)
    path = CONFIG_PATH if os.path.exists(CONFIG_PATH) else _LEGACY_PATH
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            return dict(DEFAULTS)
    try:
        ms = cfg.get('default_min_stock', 1)
        if isinstance(ms, bool) or int(ms) < 0:
            cfg['default_min_stock'] = DEFAULTS['default_min_stock']
        else:
            cfg['default_min_stock'] = int(ms)
    except (TypeError, ValueError):
        cfg['default_min_stock'] = DEFAULTS['default_min_stock']
    return cfg


def save(cfg):
    os.makedirs(_config_dir(), exist_ok=True)
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
