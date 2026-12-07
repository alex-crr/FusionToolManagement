"""Main inventory palette: dockable HTML table joining library + sidecar."""
import json
import os
import traceback

import adsk.core

from ..core import branch_info
from ..core import config as config_store
from ..core import csv_exporter, inventory_store, live_library
from . import EditCount

_ADDIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALETTE_ID = branch_info.scoped_id('toolInventoryPalette', _ADDIN_DIR)
PALETTE_TITLE = branch_info.label('Tool Inventory', _ADDIN_DIR)

_execute_handler = None
_html_handler = None


def _report_error():
    adsk.core.Application.get().userInterface.messageBox(
        'Tool Inventory error:\n' + traceback.format_exc())


def _palette_url():
    return os.path.join(_ADDIN_DIR, 'palette', 'inventory.html').replace('\\', '/')


def build_payload():
    """Joined view of library tools and inventory counts, as sent to the UI."""
    cfg = config_store.load()
    branch = branch_info.dev_branch(_ADDIN_DIR)
    if not cfg['library_name']:
        return {'error': 'No tool library selected - open Tool Inventory '
                         'Settings and choose a local library.',
                'branch': branch}
    try:
        tools, skipped = live_library.read_local_library(cfg['library_name'])
    except Exception as e:
        return {'error': 'Could not read tool library "%s": %s'
                         % (cfg['library_name'], e),
                'branch': branch}
    try:
        inv = inventory_store.read_inventory(cfg['inventory_path'])
    except (OSError, ValueError) as e:
        return {'error': 'Could not read inventory file: %s' % e,
                'branch': branch}
    return {
        'rows': csv_exporter.build_rows(tools, inv, cfg['default_min_stock']),
        'skipped': skipped,
        'library_name': cfg['library_name'],
        'last_updated': inv.get('last_updated'),
        'last_updated_by': inv.get('last_updated_by'),
        'branch': branch,
    }


class _HTMLEventHandler(adsk.core.HTMLEventHandler):
    def notify(self, args):
        try:
            html_args = adsk.core.HTMLEventArgs.cast(args)
            action = html_args.action
            palette = adsk.core.Application.get().userInterface.palettes.itemById(PALETTE_ID)
            if not palette:
                return
            if action in ('ready', 'refresh'):
                palette.sendInfoToHTML('render', json.dumps(build_payload()))
            elif action == 'save':
                data = json.loads(html_args.data)
                ok, message = EditCount.apply_edit(
                    config_store.load(), data.get('tool_id'),
                    data.get('on_hand'), data.get('min_stock'))
                palette.sendInfoToHTML(
                    'saveResult', json.dumps({'ok': ok, 'error': message}))
                if ok:
                    palette.sendInfoToHTML('render', json.dumps(build_payload()))
        except Exception:
            _report_error()


class CreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        global _execute_handler
        try:
            _execute_handler = _ShowExecuteHandler()
            args.command.execute.add(_execute_handler)
        except Exception:
            _report_error()


class _ShowExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            show(adsk.core.Application.get().userInterface)
        except Exception:
            _report_error()


def show(ui):
    global _html_handler
    palette = ui.palettes.itemById(PALETTE_ID)
    if palette:
        palette.deleteMe()
    palette = ui.palettes.add(
        PALETTE_ID, PALETTE_TITLE, _palette_url(),
        True, True, True, 900, 480)
    palette.dockingState = adsk.core.PaletteDockingStates.PaletteDockStateRight
    _html_handler = _HTMLEventHandler()
    palette.incomingFromHTML.add(_html_handler)
    palette.isVisible = True


def refresh_if_open(ui):
    """Push fresh data to the palette (used after Settings changes)."""
    palette = ui.palettes.itemById(PALETTE_ID)
    if palette:
        palette.sendInfoToHTML('render', json.dumps(build_payload()))


def stop(ui):
    global _execute_handler, _html_handler
    palette = ui.palettes.itemById(PALETTE_ID)
    if palette:
        palette.deleteMe()
    _execute_handler = None
    _html_handler = None
