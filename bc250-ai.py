#!/usr/bin/env python3
import json
import os
import secrets
import subprocess
import time
import urllib.request
import webbrowser
from pathlib import Path
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

HOME = Path.home()
SERVER = HOME / 'Projects/llama.cpp/build/bin/llama-server'
URL = 'http://127.0.0.1:8080'
STATE = HOME / '.local/state/bc250-ai'
CONFIG = HOME / '.config/bc250-ai'
MODELS = [
    ('Qwen3-Coder-30B', 'Qwen3-Coder-30B-A3B-Instruct-UD-IQ2_M.gguf', (8,16),16,10328,51.375,0),
    ('Qwen3.6-35B', 'Qwen3.6-35B-A3B-UD-IQ2_M.gguf', (8,16,32,64),32,10977,10.625,65),
    ('Qwen3.5-9B', 'Qwen3.5-9B-Q4_K_M.gguf', (8,16,32,64,128),32,5406,17,52),
]

def api_key():
    CONFIG.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = CONFIG / 'api-key'
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(secrets.token_urlsafe(32))
    path.chmod(0o600)
    return path.read_text().strip()

class Launcher(Gtk.Window):
    def __init__(self):
        super().__init__(title='BC-250 Local AI')
        self.set_default_size(490, 350)
        self.set_border_width(18)
        self.process = None
        self.phase = 'stopped'
        self.closing = False
        self.key = api_key()
        self.connect('delete-event', self.close_requested)
        self.connect('destroy', Gtk.main_quit)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(layout)
        layout.pack_start(Gtk.Label(label='Native llama.cpp · Vulkan · BC-250'), False, False, 0)
        self.model = Gtk.ComboBoxText()
        for model in MODELS:
            self.model.append_text(model[0])
        self.context = Gtk.ComboBoxText()
        self.thinking = Gtk.CheckButton(label='Enable thinking')
        self.browser = Gtk.CheckButton(label='Open browser when ready')
        self.browser.set_active(True)
        for label, widget in [('Model', self.model), ('Context capacity', self.context)]:
            layout.pack_start(Gtk.Label(label=label, xalign=0), False, False, 0)
            layout.pack_start(widget, False, False, 0)
        for widget in (self.thinking, self.browser):
            layout.pack_start(widget, False, False, 0)
        self.estimate = Gtk.Label(xalign=0)
        self.estimate.set_line_wrap(True)
        layout.pack_start(self.estimate, False, False, 0)
        self.status = Gtk.Label(label='Server stopped', xalign=0)
        self.status.set_line_wrap(True)
        layout.pack_start(self.status, False, False, 0)
        buttons = Gtk.Box(spacing=6)
        layout.pack_start(buttons, False, False, 0)
        self.start = self.button(buttons, 'Start', self.start_server)
        self.stop = self.button(buttons, 'Stop', self.stop_server)
        self.open = self.button(buttons, 'Open chat', lambda *_: webbrowser.open(URL))
        self.button(buttons, 'Copy API key', self.copy_key)
        self.button(buttons, 'Log', self.open_log)
        self.model.connect('changed', self.model_changed)
        self.context.connect('changed', self.update_estimate)
        self.model.set_active(1)
        self.update_controls()
        GLib.timeout_add(500, self.poll)

    def button(self, box, label, callback):
        button = Gtk.Button(label=label)
        button.connect('clicked', callback)
        box.pack_start(button, True, True, 0)
        return button

    def model_changed(self, *_):
        index = self.model.get_active()
        model = MODELS[index]
        self.context.remove_all()
        for capacity in model[2]:
            self.context.append(str(capacity), f'{capacity}K tokens')
        self.context.set_active_id(str(model[3]))
        self.thinking.set_active(False)
        self.update_controls()
        self.update_estimate()

    def update_estimate(self, *_):
        capacity = self.context.get_active_id()
        if capacity is None:
            return
        model = MODELS[self.model.get_active()]
        gib = (model[4] + model[5]*int(capacity) + model[6])/1024
        self.estimate.set_text(f'Estimated weights + context: {gib:.2f} GiB\nExcludes compute buffers and other system usage.')

    def update_controls(self):
        idle = self.phase == 'stopped'
        for widget in (self.model, self.context, self.browser, self.start):
            widget.set_sensitive(idle)
        self.thinking.set_sensitive(idle and self.model.get_active() != 0)
        self.stop.set_sensitive(self.phase in ('starting', 'running'))
        self.open.set_sensitive(self.phase == 'running')

    def command(self):
        index = self.model.get_active()
        model = HOME / 'Models' / MODELS[index][1]
        if not SERVER.is_file() or not os.access(SERVER, os.X_OK):
            raise RuntimeError(f'Server executable missing: {SERVER}')
        if not model.is_file():
            raise RuntimeError(f'Model missing: {model}')
        args = [str(SERVER), '-m', str(model), '-ngl', '99', '-c', str(int(self.context.get_active_id())*1024), '-fa', 'on', '--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0', '--parallel', '1', '--host', '127.0.0.1', '--port', '8080', '--api-key-file', str(CONFIG / 'api-key')]
        if index != 0:
            args += ['--chat-template-kwargs', json.dumps({'enable_thinking': self.thinking.get_active()})]
        return args

    def start_server(self, *_):
        import socket
        try:
            args = self.command()
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 8080))
            STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
            with (STATE / 'server.log').open('w') as log:
                self.process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        except (OSError, RuntimeError) as exc:
            self.status.set_text(f'Cannot start: {exc}')
            return
        self.phase = 'starting'
        self.deadline = time.monotonic() + 180
        self.status.set_text('Loading model…')
        self.update_controls()

    def stop_server(self, *_):
        if self.process is not None:
            self.process.terminate()
            self.phase = 'stopping'
            self.deadline = time.monotonic() + 10
            self.status.set_text('Stopping server…')
            self.update_controls()

    def poll(self):
        if self.process is None:
            return True
        code = self.process.poll()
        if code is not None:
            expected = self.phase == 'stopping'
            self.process = None
            self.phase = 'stopped'
            self.status.set_text('Server stopped' if expected else f'Server exited ({code}). Check Log.')
            self.update_controls()
            if self.closing:
                self.destroy()
                return False
        elif self.phase == 'starting':
            if time.monotonic() > self.deadline:
                self.stop_server()
            else:
                self.check_health()
        elif self.phase == 'stopping' and time.monotonic() > self.deadline:
            self.process.kill()
        return True

    def check_health(self):
        request = urllib.request.Request(URL + '/health', headers={'Authorization': 'Bearer ' + self.key})
        try:
            with urllib.request.urlopen(request, timeout=0.2) as response:
                if json.load(response).get('status') != 'ok':
                    return
        except (OSError, ValueError):
            return
        self.phase = 'running'
        self.status.set_text('Ready · ' + URL + ' · API: /v1')
        self.update_controls()
        if self.browser.get_active():
            webbrowser.open(URL)

    def copy_key(self, *_):
        from gi.repository import Gdk
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.key, -1)

    def open_log(self, *_):
        path = STATE / 'server.log'
        if path.exists():
            subprocess.Popen(['xdg-open', str(path)])
        else:
            self.status.set_text('No server log yet.')

    def close_requested(self, *_):
        if self.process is None:
            return False
        self.closing = True
        if self.phase != 'stopping':
            self.stop_server()
        return True

if __name__ == '__main__':
    launcher = Launcher()
    launcher.show_all()
    try:
        Gtk.main()
    finally:
        if launcher.process is not None and launcher.process.poll() is None:
            launcher.process.terminate()
            try:
                launcher.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                launcher.process.kill()
                launcher.process.wait()
