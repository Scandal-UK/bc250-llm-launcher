#!/usr/bin/env python3
"""GTK3 front end for the BC-250 service and workload managers."""
from __future__ import annotations

import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent
INSTALL_ROOT = Path.home() / ".local/lib/bc250-ai"
sys.path.insert(0, str(REPOSITORY if (REPOSITORY / "bc250_ai").is_dir() else INSTALL_ROOT))

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from bc250_ai.model_config import ModelConfigError, load_model_presets
from bc250_ai.service_manager import Service, ServiceError, ServiceManager
from bc250_ai.workload_manager import RouterClient, WorkloadManager

HOME = Path.home()
STATE = HOME / ".local/state/bc250-ai"
CONFIG = HOME / ".config/bc250-ai"
PRESETS = HOME / "bc250-models.ini"
METADATA = CONFIG / "models.json"
IMAGING_URL = "http://127.0.0.1:1234"


class Launcher(Gtk.Window):
    def __init__(self):
        super().__init__(title="BC-250 Local AI")
        self.set_default_size(560, 470)
        self.set_border_width(18)
        self.services = ServiceManager(state_dir=STATE)
        self.router = RouterClient()
        self.workloads = WorkloadManager(self.services, self.router)
        self.presets = load_model_presets(PRESETS, METADATA)
        self.busy = False
        self.operation_error = None
        self.connect("delete-event", self.close_requested)
        self.connect("destroy", Gtk.main_quit)

        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(layout)
        layout.pack_start(Gtk.Label(
            label="Native Vulkan services · BC-250", xalign=0
        ), False, False, 0)

        self.model = Gtk.ComboBoxText()
        for preset in self.presets:
            suffix = " ★" if preset.recommended else ""
            self.model.append(preset.preset_id, preset.display_name + suffix)
        default_id = next(
            (preset.preset_id for preset in self.presets if preset.preset_id == "minicpm5"),
            self.presets[0].preset_id,
        )
        self.model.set_active_id(default_id)
        self.model.connect("changed", self.model_changed)
        self.role = Gtk.Label(xalign=0)
        self.role.set_line_wrap(True)
        layout.pack_start(Gtk.Label(label="Model preset", xalign=0), False, False, 0)
        layout.pack_start(self.model, False, False, 0)
        layout.pack_start(self.role, False, False, 0)

        self.status = Gtk.Label(label="Services stopped", xalign=0)
        self.status.set_line_wrap(True)
        layout.pack_start(self.status, False, False, 0)

        service_buttons = Gtk.Box(spacing=6)
        layout.pack_start(service_buttons, False, False, 0)
        self.router_start = self.button(service_buttons, "Start LLM", self.start_router)
        self.router_stop = self.button(service_buttons, "Stop LLM", self.stop_router)
        self.image_start = self.button(service_buttons, "Start imaging", self.start_imaging)
        self.image_stop = self.button(service_buttons, "Stop imaging", self.stop_imaging)

        workload_buttons = Gtk.Box(spacing=6)
        layout.pack_start(workload_buttons, False, False, 0)
        self.load = self.button(workload_buttons, "Load selected model", self.load_model)
        self.unload = self.button(workload_buttons, "Unload model", self.unload_model)
        self.chat = self.button(workload_buttons, "Open chat", self.open_chat)
        self.imaging = self.button(workload_buttons, "Open imaging UI", lambda *_: webbrowser.open(IMAGING_URL))

        utility_buttons = Gtk.Box(spacing=6)
        layout.pack_start(utility_buttons, False, False, 0)
        self.button(utility_buttons, "LLM log", lambda *_: self.open_latest_log("llama-router"))
        self.button(utility_buttons, "Imaging log", lambda *_: self.open_latest_log("imaging-server"))
        self.button(utility_buttons, "Watchdog logs", self.open_watchdog_logs)

        self.update_model_description()
        self.update_controls()
        GLib.timeout_add(500, self.poll)

    def button(self, box, label, callback):
        widget = Gtk.Button(label=label)
        widget.connect("clicked", callback)
        box.pack_start(widget, True, True, 0)
        return widget

    def selected_preset(self):
        preset_id = self.model.get_active_id()
        return next(preset for preset in self.presets if preset.preset_id == preset_id)

    def model_changed(self, *_):
        self.update_model_description()
        if self.busy or Service.LLM_ROUTER not in self.services.running_services:
            self.update_controls()
            return

        preset = self.selected_preset()
        if self.workloads.active_model == preset.preset_id:
            self.update_controls()
            return

        self.run_operation(
            f"Switching model to {preset.display_name}…",
            lambda: self.workloads.load_model(preset),
        )

    def update_model_description(self):
        preset = self.selected_preset()
        self.role.set_text(
            f"{preset.role} · {preset.context_size:,}-token preset context"
        )

    def open_chat(self, *_):
        self.run_operation(
            "Opening Hermes Webapp…",
            lambda: subprocess.run(["hermes", "webapp"], check=True),
        )

    def run_operation(self, description, operation):
        if self.busy:
            return
        self.busy = True
        self.operation_error = None
        self.status.set_text(description)
        self.update_controls()

        def execute():
            try:
                operation()
            except Exception as error:
                self.operation_error = str(error)
            finally:
                GLib.idle_add(self.operation_finished)

        threading.Thread(target=execute, daemon=True).start()

    def operation_finished(self):
        self.busy = False
        if self.operation_error:
            self.status.set_text("Operation failed: " + self.operation_error)
        else:
            self.status.set_text("Operation completed.")
        self.update_controls()
        return GLib.SOURCE_REMOVE

    def start_router(self, *_):
        preset = self.selected_preset()

        def start():
            self.services.start(Service.LLM_ROUTER)
            self._wait_for_listener(Service.LLM_ROUTER)
            self.workloads.load_model(preset)

        self.run_operation(
            f"Starting LLM and loading {preset.display_name}…",
            start,
        )

    def stop_router(self, *_):
        def stop():
            self.workloads.unload_model()
            self.services.stop(Service.LLM_ROUTER)
        self.run_operation("Unloading model and stopping LLM…", stop)

    def start_imaging(self, *_):
        def start():
            self.workloads.prepare_imaging()
            self.services.start(Service.IMAGING)
            self._wait_for_listener(Service.IMAGING)
        self.run_operation("Clearing language model and starting imaging…", start)

    def stop_imaging(self, *_):
        if not self.confirm(
            "Stop imaging now? Any image-generation job still running will be interrupted."
        ):
            return
        self.run_operation(
            "Stopping imaging server…",
            lambda: self.services.stop(Service.IMAGING),
        )

    def load_model(self, *_):
        preset = self.selected_preset()
        self.run_operation(
            f"Loading {preset.display_name}…",
            lambda: self.workloads.load_model(preset),
        )

    def unload_model(self, *_):
        self.run_operation("Unloading language model…", self.workloads.unload_model)

    def _wait_for_listener(self, service):
        profile = self.services.profiles[service]
        if not self.services.wait_until_listening(service, 180):
            self.services.reap_exited_services()
            event = self.services.take_exit_event(service)
            if event is not None:
                raise ServiceError(self._watchdog_message(service, event))
            raise ServiceError(f"{service.value} did not listen on port {profile.port}")

    @staticmethod
    def _watchdog_message(service, event):
        reasons = ", ".join(event.get("reasons", [])) or "unknown pressure"
        sample = event.get("sample", {})
        available = sample.get("available_mib")
        if available is not None:
            return (
                f"{service.value} stopped by memory watchdog ({reasons}); "
                f"{available:.0f} MiB RAM available. See Watchdog logs."
            )
        return f"{service.value} stopped by memory watchdog ({reasons}). See Watchdog logs."

    def poll(self):
        if not self.busy:
            try:
                self.services.reap_exited_services()
                for service in (Service.IMAGING, Service.LLM_ROUTER):
                    event = self.services.take_exit_event(service)
                    if event is not None:
                        self.status.set_text(self._watchdog_message(service, event))
            except ServiceError as error:
                self.status.set_text("Service recovery error: " + str(error))
        if not self.busy and Service.LLM_ROUTER in self.services.running_services:
            try:
                self.services.sync_llm_worker()
            except ServiceError as error:
                self.status.set_text(f"Watchdog error: {error}")
        if not self.busy:
            self.update_controls()
        return GLib.SOURCE_CONTINUE

    def update_controls(self):
        if not hasattr(self, "router_start"):
            return
        running = self.services.running_services
        router_running = Service.LLM_ROUTER in running
        imaging_running = Service.IMAGING in running
        idle = not self.busy
        self.model.set_sensitive(idle and not (router_running and imaging_running))
        self.router_start.set_sensitive(idle and not router_running)
        self.router_stop.set_sensitive(idle and router_running)
        self.image_start.set_sensitive(idle and not imaging_running)
        self.image_stop.set_sensitive(idle and imaging_running)
        self.load.set_sensitive(idle and router_running)
        self.unload.set_sensitive(idle and router_running)
        self.chat.set_sensitive(idle)
        self.imaging.set_sensitive(idle and imaging_running)

    def open_latest_log(self, prefix):
        logs = sorted(STATE.glob(prefix + ".*"))
        if logs:
            subprocess.Popen(["xdg-open", str(logs[-1])])
        else:
            self.status.set_text("No matching log exists yet.")

    def open_watchdog_logs(self, *_):
        directory = STATE / "watchdogs"
        if directory.exists():
            subprocess.Popen(["xdg-open", str(directory)])
        else:
            self.status.set_text("No watchdog logs exist yet.")

    def confirm(self, message):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO,
            text=message,
        )
        response = dialog.run()
        dialog.destroy()
        return response == Gtk.ResponseType.YES

    def close_requested(self, *_):
        if self.busy:
            self.status.set_text("Wait for the current operation before closing.")
            return True
        if (
            Service.IMAGING in self.services.running_services
            and not self.confirm(
                "The imaging server is running. Closing the launcher will stop it and may interrupt an active generation. Close anyway?"
            )
        ):
            return True
        try:
            self.services.shutdown()
        except ServiceError as error:
            self.status.set_text(f"Shutdown error: {error}")
            return True
        return False


if __name__ == "__main__":
    try:
        launcher = Launcher()
    except (ModelConfigError, OSError) as error:
        dialog = Gtk.MessageDialog(
            transient_for=None,
            flags=0,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE,
            text="BC-250 configuration error",
        )
        dialog.format_secondary_text(str(error))
        dialog.run()
        dialog.destroy()
        raise SystemExit(1)
    launcher.show_all()
    Gtk.main()
