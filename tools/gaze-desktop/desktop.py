#!/usr/bin/env python3
"""GTK4 / layer-shell companion for Niri and KDE Wayland.

Uses system Python/PyGObject; inference runs in its isolated Python 3.11 process.
Overlay geometry is monitor-relative and never depends on browser coordinates.
"""
from __future__ import annotations

import argparse
import base64
import ctypes
import ctypes.util
import json
import io
from lingua_gaze.generic import DeviceSettings,display_geometry,measured_geometry,MODE_LABELS
import math
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from lingua_gaze.common import STALE_SECONDS, finite_point

HERE = Path(__file__).resolve().parent


def dependencies(backend="gazefollower"):
    problems = []
    if os.environ.get("XDG_SESSION_TYPE") != "wayland":
        problems.append("Se necesita una sesión Wayland (Niri o KDE).")
    try:
        library = ctypes.util.find_library("gtk4-layer-shell")
        local = HERE / ".runtime/platform/usr/lib/libgtk4-layer-shell.so.0"
        if not library and local.exists():
            library = str(local)
        if not library:
            raise ImportError("gtk4-layer-shell no instalado")
        ctypes.CDLL(library, mode=ctypes.RTLD_GLOBAL)
        import gi
        gi.require_version("Gtk", "4.0")
        gi.require_version("Gtk4LayerShell", "1.0")
        from gi.repository import Gtk, Gtk4LayerShell
        import cairo  # noqa: F401
    except (ImportError, ValueError, OSError) as exc:
        problems.append(str(exc))
    if not (HERE / (".venv-reference/bin/python" if backend=="gazefollower" else ".venv/bin/python")).exists():
        problems.append("Falta el motor aislado: ejecuta bash tools/gaze-desktop/setup.sh")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        print("Arch/CachyOS: sudo pacman -S --needed gtk4-layer-shell python-gobject python-cairo\n"
              "Ubuntu/Debian: instalar GTK4, PyGObject, Cairo y gtk4-layer-shell >=1.0 "
              "con su typelib (el nombre del paquete depende de la versión).", file=sys.stderr)
        return False
    return True


def run(args):
    import cairo
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Gtk4LayerShell as Layer

    css = """
    window.control { background: #f3f7f6; color: #18352f; }
    .page { padding: 24px; }
    .title { font-size: 26px; font-weight: 750; }
    .subtitle { color: #405f57; font-size: 14px; }
    .card { background: white; border: 1px solid #ccdcd7; border-radius: 16px; padding: 16px; }
    .control stackswitcher button:checked { background: #0f766e; color: white; border-color: #0f766e; font-weight: 700; }
    .section { font-size: 16px; font-weight: 700; }
    .control label, .control entry, .control dropdown { color: #18352f; }
    .control dropdown, .control entry { background: #f6f9f8; border: 1px solid #9ab6ab; border-radius: 8px; }
    .control button { color: #18352f; background: #e6f0eb; border: 1px solid #a8c4b8; }
    .control button label { color: #18352f; }
    .control stackswitcher button:checked label { color: white; }
    .control button.primary label { color: white; }
    .control button:disabled, .control dropdown:disabled, .control entry:disabled { opacity: 0.5; }
    .control .subtitle { color: #405f57; }
    .control .error { color: #842c2a; }
    .status { background: #deede8; padding: 12px; border-radius: 10px; color: #16463b; }
    .error { background: #fbe9e8; color: #842c2a; }
    .metric { font-family: monospace; font-size: 13px; }
    button { min-height: 34px; border-radius: 9px; padding: 3px 12px; }
    button.primary { background: #11695c; color: white; font-weight: 700; }
    entry, dropdown { min-height: 36px; }
    window.gaze-layer { background: transparent; box-shadow: none; }
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode())

    def label(text, cls=None):
        widget = Gtk.Label(label=text, xalign=0)
        widget.set_wrap(True)
        if cls:
            widget.add_css_class(cls)
        return widget

    def column(spacing=10):
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)

    class LayerWindow(Gtk.Window):
        def __init__(self, app):
            super().__init__(application=app)
            self.add_css_class("gaze-layer")
            self.set_decorated(False)
            self.set_focusable(False)
            Layer.init_for_window(self)
            Layer.set_namespace(self, "lingua-gaze")
            Layer.set_layer(self, Layer.Layer.OVERLAY)
            for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
                Layer.set_anchor(self, edge, True)
            Layer.set_exclusive_zone(self, -1)
            Layer.set_keyboard_mode(self, Layer.KeyboardMode.NONE)
            self.target, self.fitting, self.message = None, None, ""
            self.point, self.stamp = None, 0.0
            self.trail = deque(maxlen=180)
            self.show_marker, self.show_trail, self.hidden_by_user = True, True, False
            self.calibrating = False
            self.unverified = False
            self.heat_surface=None;self.show_heat=False;self.heat_caption="";self.record_caption=""
            self.mode_caption=""
            self.area = Gtk.DrawingArea()
            self.area.set_hexpand(True)
            self.area.set_vexpand(True)
            self.area.set_draw_func(self.draw)
            container = Gtk.Overlay()
            container.set_child(self.area)
            self.cancel = Gtk.Button(label="Cancelar · Esc")
            self.cancel.set_halign(Gtk.Align.END)
            self.cancel.set_valign(Gtk.Align.END)
            self.cancel.set_margin_end(20)
            self.cancel.set_margin_bottom(16)
            self.cancel.connect("clicked", lambda _: app.cancel_routine())
            self.cancel.set_visible(False)
            container.add_overlay(self.cancel)
            self.set_child(container)
            keys = Gtk.EventControllerKey()
            keys.connect("key-pressed", lambda _, key, *rest: app.cancel_routine() if key == Gdk.KEY_Escape and self.calibrating else False)
            self.add_controller(keys)
            self.connect("realize", lambda _: self.set_input())
            self.connect("map", lambda _: GLib.idle_add(self.set_input))
            self.area.connect("resize", lambda *unused: GLib.idle_add(self.set_input))
            self.area.add_tick_callback(self.tick)

        def set_input(self):
            surface = self.get_surface()
            if surface:
                surface.set_input_region(None if self.calibrating else cairo.Region())

        def select_monitor(self, monitor):
            Layer.set_monitor(self, monitor)
            self.clear()

        def clear(self):
            self.point = None
            self.trail.clear()
            self.area.queue_draw()

        def set_calibration(self, enabled):
            self.calibrating = enabled
            self.clear()
            self.target = None
            self.fitting = None
            self.cancel.set_visible(enabled)
            self.set_focusable(enabled)
            Layer.set_keyboard_mode(self, Layer.KeyboardMode.EXCLUSIVE if enabled else Layer.KeyboardMode.NONE)
            self.set_input()
            if enabled:
                self.present()
                self.cancel.grab_focus()
            else:
                self.area.queue_draw()

        def tick(self, area, clock):
            if time.monotonic() - self.stamp > STALE_SECONDS and self.point is not None:
                self.clear()
            if self.trail or self.calibrating:
                self.area.queue_draw()
            return True

        def draw_text(self, cr, text, x, y, size=16, center=True):
            cr.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(size)
            if center:
                ext = cr.text_extents(text)
                x -= ext.width / 2 + ext.x_bearing
            cr.move_to(x, y)
            cr.show_text(text)

        def draw(self, area, cr, width, height):
            cr.set_operator(cairo.OPERATOR_SOURCE)
            cr.set_source_rgba(0, 0, 0, 0)
            cr.paint()
            cr.set_operator(cairo.OPERATOR_OVER)
            if self.calibrating:
                cr.set_source_rgb(0.96, 0.98, 0.97)
                cr.paint()
                cr.set_source_rgb(0.1, 0.25, 0.21)
                self.draw_text(cr, self.message, width / 2, 28, 16)
                self.draw_text(cr, "Mira el centro del círculo con una postura natural. No hagas clic.", width / 2, height - 22, 14)
                if self.target:
                    x, y = self.target[0] * width, self.target[1] * height
                    cr.set_source_rgba(0.05, 0.46, 0.39, 0.16)
                    cr.arc(x, y, 26, 0, math.tau)
                    cr.fill()
                    cr.set_source_rgb(0.04, 0.36, 0.30)
                    cr.arc(x, y, 14, 0, math.tau)
                    cr.fill()
                    cr.set_source_rgb(1, 1, 1)
                    cr.arc(x, y, 3, 0, math.tau)
                    cr.fill()
                else:
                    self.draw_text(cr, self.fitting or "Preparando…", width / 2, height / 2, 24)
                return
            if self.hidden_by_user:
                return
            if self.show_heat and self.heat_surface is not None:
                cr.save()
                cr.scale(width/self.heat_surface.get_width(),height/self.heat_surface.get_height())
                cr.set_source_surface(self.heat_surface,0,0);cr.paint();cr.restore()
                cr.set_source_rgba(.08,.15,.13,.92);cr.rectangle(16,16,min(width-32,900),48);cr.fill()
                cr.set_source_rgb(1,1,1)
                self.draw_text(cr,self.heat_caption,28,36,13,center=False)
                self.draw_text(cr,"Densidad estimada · escala relativa · no detecta fijaciones",28,55,12,center=False)
            if self.record_caption:
                cr.set_source_rgba(.08,.15,.13,.94);cr.rectangle(16,76,500,34);cr.fill()
                cr.set_source_rgb(1,1,1);self.draw_text(cr,self.record_caption,28,98,14,center=False)
            if self.unverified:
                cr.set_source_rgba(.12, .20, .17, .96)
                cr.rectangle(16, height - 56, 280, 38)
                cr.fill()
                cr.set_source_rgb(1, .88, .54)
                self.draw_text(cr, "SIN VERIFICAR · diagnóstico", 30, height - 31, 15, center=False)
            elif self.mode_caption:
                cr.set_source_rgba(.12,.20,.17,.96);cr.rectangle(16,height-56,420,38);cr.fill()
                cr.set_source_rgb(1,1,1);self.draw_text(cr,self.mode_caption,30,height-31,14,center=False)
            now = time.monotonic()
            while self.trail and now - self.trail[0][2] > 1.2:
                self.trail.popleft()
            if self.show_trail:
                points = list(self.trail)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                for a, b in zip(points, points[1:]):
                    alpha = max(0, 1 - (now - b[2]) / 1.2)
                    cr.set_source_rgba(0.04, 0.55, 0.46, alpha * 0.60)
                    cr.set_line_width(1.0 + alpha * 3.0)
                    cr.move_to(a[0] * width, a[1] * height)
                    cr.line_to(b[0] * width, b[1] * height)
                    cr.stroke()
            if self.point and self.show_marker:
                x, y = self.point[0] * width, self.point[1] * height
                gradient = cairo.RadialGradient(x, y, 6, x, y, 30)
                gradient.add_color_stop_rgba(0, 0.0, 0.5, 0.4, 0.35)
                gradient.add_color_stop_rgba(1, 0.0, 0.5, 0.4, 0)
                cr.set_source(gradient)
                cr.arc(x, y, 30, 0, math.tau)
                cr.fill()
                cr.set_line_width(5)
                cr.set_source_rgba(1, 1, 1, 0.95)
                cr.arc(x, y, 10, 0, math.tau)
                cr.stroke()
                cr.set_line_width(2.5)
                cr.set_source_rgb(0.02, 0.4, 0.32)
                cr.arc(x, y, 10, 0, math.tau)
                cr.stroke()
                cr.set_source_rgba(0.02, 0.45, 0.36, 0.65)
                cr.arc(x, y, 3, 0, math.tau)
                cr.fill()

    class Application(Gtk.Application):
        def __init__(self):
            app_id = "pe.edu.ihc.LinguaGaze.Test" if args.self_check_ui else "pe.edu.ihc.LinguaGaze"
            super().__init__(application_id=app_id, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
            self.worker, self.messages = None, queue.Queue()
            self.engine_name="GazeFollower v1.0.1 · CPU" if args.backend=="gazefollower" else "ETH-XGaze ResNet18 · CPU"
            self.devices, self.profiles = [], []
            self.active, self.camera_ready, self.routine = False, False, False
            self.starting = False
            self.visual_paused = False
            self.has_diagnostic, self.preview_allowed, self.syncing_preview = False, False, False
            self.importing = False
            self.import_previous_allowed = False
            self.latest_sample, self.latest_preview = None, None
            self.lock = threading.Lock()
            self.stopping = False
            self.sample_times = deque(maxlen=30)
            self.interview_state=dict(recording=False,verified=False,samples=0,scenes=[],participant_id="P001",scene_id="S001")
            self.heat_ids=[];self.syncing_heat=False
            self.heat_labels=[]
            self.tracking_mode="pending"
            self.tracking_epoch=0
            self.device_settings=DeviceSettings()
            self.loading_geometry=False;self.loaded_geometry=None

        def do_activate(self):
            if hasattr(self, "window"):
                self.window.present()
                return
            if not Layer.is_supported():
                print("El compositor no ofrece layer-shell. Usa Niri o KDE/Wayland.", file=sys.stderr)
                self.quit()
                return
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            # App-local theme prevents dark desktop theme text disappearing on light cards.
            settings = Gtk.Settings.get_default()
            settings.set_property("gtk-theme-name", "Adwaita")
            settings.set_property("gtk-application-prefer-dark-theme", False)
            self.window = Gtk.ApplicationWindow(application=self, title="Lingua IA · Mirada")
            self.window.add_css_class("control")
            self.window.set_default_size(630, 900)
            self.window.connect("close-request", self.close)
            root=column(12);root.add_css_class("page")
            self.window.set_child(root)
            root.append(label("Seguimiento de mirada","title"))
            self.status=label("Preparando motor CPU…","status");self.status.set_selectable(True);root.append(self.status)
            self.mode_status=label("Cámara apagada","metric");root.append(self.mode_status)
            self.interview_status=label("P001 · Registro detenido · 0 muestras · 00:00","metric");root.append(self.interview_status)
            global_controls=Gtk.Box(spacing=10);root.append(global_controls)
            self.stack=Gtk.Stack();self.stack.set_vexpand(True)
            switcher=Gtk.StackSwitcher();switcher.set_stack(self.stack);switcher.set_halign(Gtk.Align.CENTER)
            root.append(switcher);root.append(self.stack)
            self.pages={}
            for name,title in (("tracking","Seguimiento"),("interview","Entrevista"),("diagnostic","Diagnóstico")):
                scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
                content=column(16);scroll.set_child(content);self.pages[name]=content
                self.stack.add_titled(scroll,name,title)
            self.stack.set_visible_child_name("tracking")
            page=self.pages["tracking"]
            configuration = self.card(page, "Cámara y pantalla")
            self.camera_select = Gtk.DropDown.new_from_strings(["Buscando cámaras…"])
            configuration.append(self.camera_select)
            row = Gtk.Box(spacing=10)
            self.resolution = Gtk.DropDown.new_from_strings(["720p · 1280 × 720", "1080p · 1920 × 1080"])
            row.append(self.resolution)
            self.monitors = Gdk.Display.get_default().get_monitors()
            def monitor_label(m):
                geo = m.get_geometry()
                return f"{m.get_connector() or m.get_model() or 'Pantalla'} · {geo.width} × {geo.height}"
            self.monitor_select = Gtk.DropDown.new_from_strings([monitor_label(self.monitors.get_item(i)) for i in range(self.monitors.get_n_items())])
            self.monitor_select.set_selected(next((i for i in range(self.monitors.get_n_items())
                if (self.monitors.get_item(i).get_connector() or "").startswith(("eDP","LVDS","DSI"))),0))
            self.monitor_select.set_hexpand(True)
            row.append(self.monitor_select)
            configuration.append(row)
            controls = Gtk.Box(spacing=10)
            self.start_btn = self.button("Activar cámara", self.start, "primary")
            self.refresh_btn = self.button("Actualizar", lambda _: self.send("list"))
            global_controls.append(self.start_btn)
            controls.append(self.refresh_btn)
            configuration.append(controls)
            self.geometry_expander=Gtk.Expander(label="Geometría del equipo · modo sin calibrar")
            geometry=column();self.geometry_expander.set_child(geometry);configuration.append(self.geometry_expander)
            self.geometry_source=Gtk.DropDown.new_from_strings(["Detectar tamaño físico","Pantalla de 14 pulgadas","Pantalla de 15,6 pulgadas","Diagonal personalizada","Ancho y alto medidos (cm)"])
            geometry.append(self.geometry_source)
            self.diagonal=Gtk.SpinButton.new_with_range(5,100,.1);self.diagonal.set_digits(3);self.diagonal.set_value(15.6)
            self.measured_width=Gtk.SpinButton.new_with_range(1,250,.1);self.measured_width.set_digits(3);self.measured_width.set_value(34.5)
            self.measured_height=Gtk.SpinButton.new_with_range(1,150,.1);self.measured_height.set_digits(3);self.measured_height.set_value(19.4)
            self.camera_offset=Gtk.SpinButton.new_with_range(-100,100,.1);self.camera_offset.set_digits(2)
            self.camera_above=Gtk.SpinButton.new_with_range(-100,100,.1);self.camera_above.set_digits(2);self.camera_above.set_value(.68)
            self.geometry_rows={}
            for title,widget in (("Diagonal personalizada (pulgadas)",self.diagonal),("Ancho visible de la pantalla (cm, sin marco)",self.measured_width),("Alto visible de la pantalla (cm, sin marco)",self.measured_height),("Cámara desde el centro (cm): + derecha, − izquierda",self.camera_offset),("Cámara sobre el borde superior (cm): + arriba, − debajo",self.camera_above)):
                row=column(4);row.append(label(title,"subtitle"));row.append(widget);geometry.append(row)
                self.geometry_rows[widget]=row
                widget.connect("value-changed",self.geometry_inputs_changed)
            self.geometry_source.connect("notify::selected",self.geometry_inputs_changed)
            geometry.append(label("Mide desde el área visible de la pantalla hasta el centro de la lente. Estos valores describen el equipo: no los ajustes mirando dónde cae el marcador.","subtitle"))
            self.geometry_note=label("Se detectará el tamaño físico del monitor.","subtitle");geometry.append(self.geometry_note)
            self.geometry_apply=self.button("Aplicar geometría",self.apply_geometry);geometry.append(self.geometry_apply)
            self.generic_btn=self.button("Usar sin calibrar",self.use_generic);page.append(self.generic_btn)
            self.geometry_expander.set_visible(args.backend=="gazefollower");self.generic_btn.set_visible(args.backend=="gazefollower")
            preview_details=self.expander(configuration,"Vista previa y calidad")
            self.preview_box = column(8)
            preview_details.append(self.preview_box)
            self.face_picture = Gtk.Picture()
            self.face_picture.set_size_request(480, 180)
            self.face_picture.set_can_shrink(True)
            self.preview_box.append(self.face_picture)
            self.eye_picture = Gtk.Picture()
            self.eye_picture.set_size_request(480, 100)
            self.eye_picture.set_can_shrink(True)
            self.preview_box.append(self.eye_picture)
            self.preview_box.append(label("Recortes de ambos ojos ampliados para inspección. No añaden detalle a la captura.", "subtitle"))
            self.preview_box.set_visible(False)
            self.quality = label("Resolución recibida: — · Detalle de los ojos: —", "metric")
            self.quality.set_selectable(True)
            preview_details.append(self.quality)
            self.learning = self.expander(page, "Calibración y perfiles personales")
            self.alias = Gtk.Entry(placeholder_text="Nombre corto o alias del participante")
            self.alias.set_max_length(80)
            self.learning.append(self.alias)
            self.calibrate_btn = self.button("Calibrar · 16 puntos + 9 de comprobación", self.calibrate, "primary")
            self.learning.append(self.calibrate_btn)
            self.profile_select = Gtk.DropDown.new_from_strings(["Sin perfiles guardados"])
            self.learning.append(self.profile_select)
            self.verify_btn = self.button("Verificar perfil guardado · 5 puntos", self.verify)
            self.learning.append(self.verify_btn)
            self.learning.append(label("El ajuste personal se activa al superar la comprobación. El modo sin calibrar utiliza únicamente la geometría del equipo.", "subtitle"))
            visual = self.expander(page, "Visualización")
            self.pause_btn = self.button("Pausar seguimiento", self.pause)
            global_controls.append(self.pause_btn)
            visual.append(label("Pausar seguimiento detiene marcador y registro; la cámara permanece activa. Ocultar la visualización permite seguir registrando.","subtitle"))
            switches = Gtk.Box(spacing=16)
            self.marker_check = Gtk.CheckButton(label="Punto")
            self.marker_check.set_active(True)
            self.trail_check = Gtk.CheckButton(label="Estela")
            self.trail_check.set_active(not args.reduced_motion)
            self.hide_check = Gtk.CheckButton(label="Ocultar overlay")
            for widget in (self.marker_check, self.trail_check, self.hide_check):
                switches.append(widget)
                widget.connect("toggled", self.visual_options)
            visual.append(switches)
            interview=self.card(self.pages["interview"],"Participante y escena de registro")
            self.active_scene=label("Escena activa: Escena 1","metric");interview.append(self.active_scene)
            interview.append(label("Cada escena corresponde a una pantalla estable. Al hacer scroll o cambiar de tarea, crea otra escena.","subtitle"))
            self.scene_name=Gtk.Entry(placeholder_text="Nombre de la próxima escena")
            interview.append(self.scene_name)
            self.scene_btn=self.button("Crear escena",lambda _:self.send("interview_scene",name=self.scene_name.get_text()))
            self.person_btn=self.button("Cambiar participante",self.change_participant)
            row=Gtk.Box(spacing=8);row.append(self.scene_btn);row.append(self.person_btn);interview.append(row)
            self.record_btn=self.button("Iniciar / continuar registro",lambda _:self.send("record_start"),"primary")
            self.pause_record_btn=self.button("Pausar registro",lambda _:self.send("record_pause"))
            self.end_record_btn=self.button("Terminar registro",lambda _:self.send("record_end"))
            interview.append(self.record_btn)
            row=Gtk.Box(spacing=8);row.append(self.pause_record_btn);row.append(self.end_record_btn);interview.append(row)
            interview=self.card(self.pages["interview"],"Mapa de calor y exportación")
            interview.append(label("Consultar otro mapa no cambia la escena que recibe muestras.","subtitle"))
            self.heat_select=Gtk.DropDown.new_from_strings(["Sin escenas registradas"])
            self.heat_select.connect("notify::selected",self.select_heat)
            interview.append(self.heat_select)
            self.heat_check=Gtk.CheckButton(label="Mostrar mapa de calor de la escena seleccionada")
            self.heat_check.connect("toggled",self.toggle_heat);interview.append(self.heat_check)
            self.heat_note=label("Selecciona una escena para revisar su mapa.","subtitle");interview.append(self.heat_note)
            interview.append(label("Mapa de señal válida antes del filtro visual, ponderado por tiempo. No sigue elementos de la web ni captura el contenido de pantalla.","subtitle"))
            self.csv_btn=self.button("Exportar registro CSV…",lambda _:self.send("interview_csv"))
            self.png_btn=self.button("Exportar mapa PNG transparente…",self.export_heat)
            interview.append(self.csv_btn);interview.append(self.png_btn)
            self.clear_record_btn=self.button("Limpiar registros…",self.clear_records);interview.append(self.clear_record_btn)
            self.posture_status=label("Postura: pendiente de calibración.","subtitle");interview.append(self.posture_status)
            interview.append(label("Los datos permanecen en memoria hasta exportarlos. Máximo 60 000 muestras. Avisos de postura orientativos; no corrigen la mirada.","subtitle"))
            self.report_box = self.card(self.pages["diagnostic"], "Resultado de la comprobación")
            self.check_generic_btn=self.button("Comprobar modo sin calibrar · 9 puntos",lambda _:self.send("check_generic"))
            self.check_generic_btn.set_visible(args.backend=="gazefollower");self.report_box.append(self.check_generic_btn)
            self.report_box.append(label("Esta comprobación mide error sin entrenar el modelo ni modificar la geometría.","subtitle"))
            self.report = label("Todavía no hay una comprobación en esta sesión.", "metric")
            self.report.set_selectable(True)
            self.report_box.append(self.report)
            self.model_info = label("", "metric")
            self.model_info.set_selectable(True)
            self.report_box.append(self.model_info)
            self.diagnostic_check = Gtk.CheckButton(label="Vista previa sin verificar")
            self.diagnostic_check.set_tooltip_text("Permite observar un ajuste fallido. El marcador se rotula Sin verificar y no guarda un perfil aprobado.")
            self.diagnostic_check.connect("toggled", self.toggle_diagnostic)
            self.report_box.append(self.diagnostic_check)
            self.import_btn = self.button("Recuperar diagnóstico para vista previa…", self.load_diagnostic)
            self.import_btn.set_tooltip_text("Reutiliza el JSON de la misma persona y configuración con el filtro vigente. No repite calibración ni aprueba el resultado.")
            self.report_box.append(self.import_btn)
            self.import_status = label("Usa el JSON completo de la misma persona, cámara y pantalla.", "subtitle")
            self.report_box.append(self.import_status)
            self.export_btn = self.button("Exportar diagnóstico numérico…", lambda _: self.send("get_diagnostic"))
            self.report_box.append(self.export_btn)
            self.report_box.append(label("El JSON incluye rasgos numéricos del rostro y ojos para comparar modelos localmente. No incluye imágenes ni vídeo.", "subtitle"))
            self.pages["diagnostic"].append(label("La cámara se abre solo con «Activar cámara». No se graba vídeo ni se envían imágenes. Los registros no exportados se pierden al cerrar.", "subtitle"))
            self.layer = LayerWindow(self)
            self.layer.select_monitor(self.monitors.get_item(self.monitor_select.get_selected()))
            self.layer.show_trail = not args.reduced_motion
            self.monitors.connect("items-changed", self.monitor_changed)
            self.monitor_select.connect("notify::selected", self.monitor_changed)
            self.camera_select.connect("notify::selected",self.load_geometry)
            self.monitor_handlers = []
            for i in range(self.monitors.get_n_items()):
                monitor = self.monitors.get_item(i)
                for prop in ("geometry", "scale-factor", "scale"):
                    self.monitor_handlers.append(monitor.connect(f"notify::{prop}", self.monitor_changed))
            self.window.present()
            self.launch_worker()
            self.set_controls()
            GLib.timeout_add(16, self.pump)
            if args.smoke_seconds:
                GLib.timeout_add(int(args.smoke_seconds * 1000), self.smoke_end)
            if args.self_check_ui:
                GLib.timeout_add(1500, self.check_ui)

        @staticmethod
        def card(parent, title):
            box = column()
            box.add_css_class("card")
            box.append(label(title, "section"))
            parent.append(box)
            return box

        @staticmethod
        def expander(parent,title):
            widget=Gtk.Expander(label=title);widget.add_css_class("card")
            content=column();widget.set_child(content);parent.append(widget)
            return content

        @staticmethod
        def button(text, callback, cls=None):
            button = Gtk.Button(label=text)
            if cls:
                button.add_css_class(cls)
            button.connect("clicked", callback)
            return button

        def current_geometry(self):
            if self.loaded_geometry:return self.loaded_geometry.copy()
            monitor=self.monitors.get_item(self.monitor_select.get_selected())
            if not monitor:raise ValueError("Selecciona una pantalla disponible.")
            ctx=self.monitor_context();choice=self.geometry_source.get_selected()
            if choice==4:
                return measured_geometry(self.measured_width.get_value(),self.measured_height.get_value(),
                    (ctx["monitor_width"],ctx["monitor_height"]),offset_x=self.camera_offset.get_value(),above_top=self.camera_above.get_value())
            diagonal={1:14.,2:15.6,3:self.diagonal.get_value()}.get(choice)
            return display_geometry(monitor.get_width_mm(),monitor.get_height_mm(),
                (ctx["monitor_width"],ctx["monitor_height"]),diagonal=diagonal,
                offset_x=self.camera_offset.get_value(),above_top=self.camera_above.get_value())

        def geometry_inputs_changed(self,*unused):
            if self.loading_geometry:return
            self.loaded_geometry=None
            self.geometry_dimensions()
            try:
                g=self.current_geometry()
                ctx=self.monitor_context()
                self.geometry_note.set_text(f"Pantalla: {g['width_cm']:.2f} × {g['height_cm']:.2f} cm. Lente: {g['camera_x_cm']-g['width_cm']/2:+.2f} cm desde el centro y {-g['camera_y_cm']:+.2f} cm sobre el borde.\n"+
                    f"Un error de 1 cm en la posición de la lente desplaza la conversión aproximadamente {ctx['monitor_width']/g['width_cm']:.0f} px en horizontal o {ctx['monitor_height']/g['height_cm']:.0f} px en vertical.\n"+
                    ("Cambios pendientes: pulsa Aplicar geometría." if self.active else "Se utilizará esta geometría al activar la cámara."))
            except ValueError as exc:self.geometry_note.set_text(str(exc))

        def load_geometry(self,*unused):
            if not hasattr(self,"geometry_source") or self.loading_geometry:return
            index=self.camera_select.get_selected()
            monitor=self.monitors.get_item(self.monitor_select.get_selected())
            saved=self.device_settings.load(self.devices[index]["id"],self.monitor_context()["monitor_id"]) if index<len(self.devices) and monitor else None
            self.loading_geometry=True
            self.loaded_geometry=saved
            self.geometry_source.set_selected(4 if saved else 0)
            self.diagonal.set_value(math.hypot(saved["width_cm"],saved["height_cm"])/2.54 if saved else 15.6)
            self.measured_width.set_value(saved["width_cm"] if saved else 34.5)
            self.measured_height.set_value(saved["height_cm"] if saved else 19.4)
            self.camera_offset.set_value(saved["camera_x_cm"]-saved["width_cm"]/2 if saved else 0)
            self.camera_above.set_value(-saved["camera_y_cm"] if saved else .68)
            self.loading_geometry=False
            self.geometry_dimensions()
            try:
                g=self.current_geometry()
                self.geometry_note.set_text(f"{'Guardada para esta cámara y pantalla' if saved else 'Tamaño físico detectado'}: {g['width_cm']:.2f} × {g['height_cm']:.2f} cm. Posición de cámara editable.")
            except ValueError as exc:self.geometry_note.set_text(str(exc))

        def geometry_dimensions(self):
            busy=self.routine or self.importing;choice=self.geometry_source.get_selected()
            for widget,method in ((self.diagonal,3),(self.measured_width,4),(self.measured_height,4)):
                visible=choice==method
                self.geometry_rows[widget].set_visible(visible);widget.set_sensitive(visible and not busy)

        def apply_geometry(self,*unused,command="geometry"):
            try:
                index=self.camera_select.get_selected()
                if index>=len(self.devices):raise ValueError("Selecciona una cámara disponible.")
                geometry=self.current_geometry()
                self.device_settings.save(self.devices[index]["id"],self.monitor_context()["monitor_id"],geometry)
                self.send(command,geometry=geometry)
                self.geometry_note.set_text(f"Geometría guardada: {geometry['width_cm']:.2f} × {geometry['height_cm']:.2f} cm. El registro queda detenido al aplicarla.")
                self.layer.clear()
            except (OSError,ValueError) as exc:
                self.geometry_note.set_text(str(exc));self.geometry_expander.set_expanded(True);self.status_text(str(exc),True)

        def use_generic(self,*unused):self.apply_geometry(command="generic")

        def show_mode(self,mode):
            self.tracking_mode=mode
            self.mode_status.set_text(MODE_LABELS.get(mode,"Pendiente de ajuste"))
            self.layer.mode_caption="SIN CALIBRAR · modelo genérico" if mode=="generic" else ""
            self.layer.area.queue_draw()

        def status_text(self, text, error=False):
            self.status.set_text(text)
            if error:
                self.status.add_css_class("error")
            else:
                self.status.remove_css_class("error")

        def set_controls(self):
            running = self.active or self.starting
            busy = self.routine or self.importing
            self.start_btn.set_label("Detener cámara" if running else "Activar cámara")
            self.start_btn.set_sensitive(bool(self.worker) and bool(self.devices) and self.monitors.get_n_items() > 0 and not busy)
            self.calibrate_btn.set_sensitive(self.camera_ready and not busy)
            self.verify_btn.set_sensitive(self.camera_ready and bool(self.profiles) and not busy)
            self.pause_btn.set_sensitive(self.camera_ready and not busy)
            self.camera_select.set_sensitive(not running)
            self.resolution.set_sensitive(not running)
            self.monitor_select.set_sensitive(not running)
            self.profile_select.set_sensitive(not busy)
            self.refresh_btn.set_sensitive(not running)
            self.export_btn.set_sensitive(self.has_diagnostic and not busy and self.worker is not None)
            self.import_btn.set_sensitive(self.camera_ready and not busy)
            self.diagnostic_check.set_sensitive(self.camera_ready and self.preview_allowed and not busy)
            if hasattr(self,"geometry_apply"):
                self.geometry_apply.set_sensitive(not busy and bool(self.devices) and self.worker is not None)
                for widget in (self.geometry_source,self.camera_offset,self.camera_above):widget.set_sensitive(not busy)
                self.geometry_dimensions()
                self.generic_btn.set_sensitive(self.camera_ready and not busy)
                self.check_generic_btn.set_sensitive(self.camera_ready and not busy and self.tracking_mode=="generic")
            if hasattr(self,"record_btn"):
                s=self.interview_state;recording=s.get("recording",False)
                self.record_btn.set_sensitive(self.camera_ready and s.get("recordable",s.get("verified",False)) and not busy and not recording and not self.visual_paused and s["samples"]<60000)
                self.pause_record_btn.set_sensitive(recording);self.end_record_btn.set_sensitive(recording)
                for button in (self.scene_btn,self.person_btn):button.set_sensitive(not busy and self.worker is not None)
                self.csv_btn.set_sensitive(bool(s["samples"]) and self.worker is not None)
                self.png_btn.set_sensitive(bool(self.heat_ids) and self.worker is not None)
                self.clear_record_btn.set_sensitive(bool(s["samples"]) and not recording and not busy)

        def select_heat(self,*unused):
            if self.syncing_heat:return
            index=self.heat_select.get_selected()
            if index<len(self.heat_ids):self.send("interview_view",scene_id=self.heat_ids[index])

        def toggle_heat(self,widget):
            self.layer.show_heat=widget.get_active()
            if widget.get_active():self.select_heat();self.layer.present()
            self.layer.area.queue_draw()

        def export_heat(self,*unused):
            index=self.heat_select.get_selected()
            if index<len(self.heat_ids):self.send("interview_heat",scene_id=self.heat_ids[index])

        def confirm_action(self,title,message,callback):
            dialog=Gtk.AlertDialog(message=title,detail=message,buttons=["Cancelar","Continuar"],cancel_button=0,default_button=0)
            def done(dialog,result):
                try:
                    if dialog.choose_finish(result)==1:callback()
                except GLib.Error:pass
            dialog.choose(self.window,None,done)

        def change_participant(self,*unused):
            self.confirm_action("Cambiar participante","Se detendrá el registro y se retirará el ajuste personal. Podrás continuar sin calibrar con la geometría del equipo, o verificar el perfil de la nueva persona. Los registros anteriores se conservan.",lambda:self.send("interview_participant"))

        def clear_records(self,*unused):
            self.confirm_action("Limpiar registros","Se eliminarán de memoria las muestras y los mapas. Exporta antes si quieres conservarlos. El perfil de mirada se mantiene.",lambda:self.send("interview_clear"))

        def show_interview(self,event):
            if event.get("tracking_epoch",self.tracking_epoch)<self.tracking_epoch:return
            self.tracking_epoch=event.get("tracking_epoch",self.tracking_epoch)
            self.interview_state=event
            if event.get("tracking_mode"):self.show_mode(event["tracking_mode"])
            seconds=event.get("duration_ms",0)//1000
            state="REGISTRANDO" if event.get("recording") else "Registro detenido"
            self.interview_status.set_text(f"{event['participant_id']} · {event['scene_id']} · {state}\n{event['samples']:,} muestras / 60 000 · {seconds//60:02d}:{seconds%60:02d}")
            self.layer.record_caption=f"{event['participant_id']} · {event['scene_id']} · {state}"
            self.active_scene.set_text(f"Registro: {event['participant_id']} · {event['scene_id']} · {event.get('scene','Escena')}")
            scenes=event.get("scenes",[]);ids=[s["id"] for s in scenes]
            labels=[f"{s['participant_id']} · {s['id']} · {s['name']} · {MODE_LABELS.get(s.get('context',{}).get('tracking_mode'),'')}" for s in scenes]
            if ids!=self.heat_ids or labels!=self.heat_labels:
                self.syncing_heat=True;self.heat_ids=ids
                self.heat_labels=labels
                self.heat_select.set_model(Gtk.StringList.new(labels or ["Sin escenas"]))
                if event.get("scene_id") in ids:self.heat_select.set_selected(ids.index(event["scene_id"]))
                self.syncing_heat=False
                self.layer.heat_surface=None
            if event.get("heat"):
                scene=next((s for s in scenes if s["id"]==event.get("heat_scene")),{})
                geometry=self.monitor_context()
                compatible=all(scene.get("context",{}).get(k)==geometry.get(k) for k in ("monitor_id","monitor_width","monitor_height","scale"))
                self.layer.heat_surface=cairo.ImageSurface.create_from_png(io.BytesIO(base64.b64decode(event["heat"]))) if compatible else None
                mode=MODE_LABELS.get(scene.get('context',{}).get('tracking_mode'),"Modo no especificado")
                self.layer.heat_caption=f"{scene.get('participant_id','')} · {scene.get('name','Escena')[:36]} · {mode} · {scene.get('valid_seconds',0):.1f} s válidos" if compatible else "Mapa de otra pantalla: exporta su PNG para revisarlo."
                self.heat_note.set_text(self.layer.heat_caption)
            if event["samples"]>=60000:self.status_text("Registro detenido: límite de 60 000 muestras. Exporta y limpia los datos.",True)
            self.layer.area.queue_draw()

        def save_interview(self,event):
            kind=event["format"]
            payload=event["data"].encode("utf-8") if kind=="csv" else base64.b64decode(event["data"])
            dialog=Gtk.FileDialog(title="Exportar registro" if kind=="csv" else "Exportar mapa transparente")
            dialog.set_initial_name(event.get("name") or "lingua-entrevista-"+time.strftime("%Y%m%d-%H%M%S")+"."+kind)
            def done(dialog,result):
                try:
                    file=dialog.save_finish(result)
                    if file is None:return
                    if file.get_path() is None:raise ValueError("Elige un archivo local.")
                    file.replace_contents(payload,None,False,Gio.FileCreateFlags.PRIVATE,None)
                    self.status_text("Exportación completada. Los registros siguen en memoria.")
                except (GLib.Error,ValueError) as exc:
                    if not isinstance(exc,GLib.Error) or not exc.matches(Gtk.dialog_error_quark(),Gtk.DialogError.DISMISSED):self.status_text(str(exc),True)
            dialog.save(self.window,None,done)

        def monitor_context(self):
            index = self.monitor_select.get_selected()
            monitor = self.monitors.get_item(index)
            if not monitor:
                raise RuntimeError("La pantalla seleccionada ya no está disponible.")
            geo = monitor.get_geometry()
            scale = monitor.get_scale() if hasattr(monitor, "get_scale") else monitor.get_scale_factor()
            return dict(monitor_id=monitor.get_connector() or monitor.get_model() or f"monitor-{index}",
                        monitor_width=round(geo.width * scale), monitor_height=round(geo.height * scale),
                        scale=float(scale), logical_width=geo.width, logical_height=geo.height)

        def launch_worker(self):
            read_fd, write_fd = os.pipe()
            try:
                interpreter=HERE / (".venv-reference/bin/python" if args.backend=="gazefollower" else ".venv/bin/python")
                self.worker = subprocess.Popen([str(interpreter), str(HERE / "engine.py"),
                    "--events-fd", str(write_fd),"--backend",args.backend], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                    stderr=None, text=True, bufsize=1, pass_fds=(write_fd,))
            except Exception:
                os.close(read_fd)
                raise
            finally:
                os.close(write_fd)
            def read():
                with os.fdopen(read_fd) as stream:
                    for line in stream:
                        if len(line) > 64_000_000:
                            continue
                        try:
                            event = json.loads(line)
                            if event.get("type") in ("sample", "preview"):
                                with self.lock:
                                    if event["type"] == "sample":
                                        self.latest_sample = event
                                    else:
                                        self.latest_preview = event
                            else:
                                self.messages.put(event)
                        except ValueError:
                            continue
                self.messages.put(dict(type="worker_exit"))
            threading.Thread(target=read, daemon=True).start()

        def send(self, command, **fields):
            if self.worker and self.worker.poll() is None:
                try:
                    self.worker.stdin.write(json.dumps(dict(command=command, **fields), allow_nan=False) + "\n")
                    self.worker.stdin.flush()
                except (BrokenPipeError, OSError):
                    self.status_text("El motor se ha detenido. Cierra y vuelve a abrir la aplicación.", True)

        def start(self, _):
            if self.active or self.starting:
                self.send("stop")
                self.camera_ready = False
                self.layer.clear()
                self.set_controls()
                return
            index = self.camera_select.get_selected()
            if index >= len(self.devices):
                return
            width, height = (1280, 720) if self.resolution.get_selected() == 0 else (1920, 1080)
            self.starting = True
            self.visual_paused = False
            self.pause_btn.set_label("Pausar seguimiento")
            geometry=None
            if args.backend=="gazefollower":
                try:
                    geometry=self.current_geometry()
                    self.device_settings.save(self.devices[index]["id"],self.monitor_context()["monitor_id"],geometry)
                except (ValueError,OSError) as exc:
                    self.geometry_note.set_text(str(exc));self.geometry_expander.set_expanded(True)
            self.send("start", camera_id=self.devices[index]["id"], width=width, height=height, context=self.monitor_context(),geometry=geometry)
            self.status_text("Abriendo cámara y preparando el motor CPU…")
            self.layer.select_monitor(self.monitors.get_item(self.monitor_select.get_selected()))
            self.set_controls()

        def calibrate(self, _):
            if not self.alias.get_text().strip():
                self.status_text("Escribe un nombre corto o alias para guardar este ajuste.", True)
                self.alias.grab_focus()
                return
            self.send("calibrate", alias=self.alias.get_text())

        def verify(self, _):
            index = self.profile_select.get_selected()
            if index < len(self.profiles):
                self.send("verify", profile_id=self.profiles[index]["id"])

        def pause(self, button):
            paused = button.get_label() == "Pausar seguimiento"
            self.visual_paused = paused
            button.set_label("Continuar seguimiento" if paused else "Pausar seguimiento")
            self.layer.clear()
            self.send("pause", value=paused)

        def cancel_routine(self):
            self.send("cancel")
            self.layer.set_calibration(False)
            return True

        def toggle_diagnostic(self, widget):
            if not self.syncing_preview:
                self.layer.clear()
                self.send("diagnostic_preview", value=widget.get_active())

        def sync_diagnostic(self, enabled=False, allowed=None):
            if allowed is not None:
                self.preview_allowed = allowed
            self.syncing_preview = True
            self.diagnostic_check.set_active(enabled)
            self.syncing_preview = False
            self.layer.unverified = enabled
            self.layer.clear()

        def save_diagnostic(self, data):
            dialog = Gtk.FileDialog(title="Exportar diagnóstico numérico")
            dialog.set_initial_name("lingua-diagnostico-" + time.strftime("%Y%m%d-%H%M%S") + ".json")
            payload = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8")
            def done(dialog, result):
                try:
                    file = dialog.save_finish(result)
                    if file is None:
                        return
                    if file.get_path() is None:
                        self.status_text("Elige un archivo local para el diagnóstico.", True)
                        return
                    file.replace_contents(payload, None, False, Gio.FileCreateFlags.PRIVATE, None)
                    self.status_text("Diagnóstico numérico exportado. No contiene imágenes.")
                except GLib.Error as exc:
                    if not exc.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                        self.status_text(f"No se pudo exportar el diagnóstico: {exc.message}", True)
            dialog.save(self.window, None, done)

        def load_diagnostic(self, _):
            dialog = Gtk.FileDialog(title="Recuperar diagnóstico de la misma persona")
            def done(dialog, result):
                try:
                    file = dialog.open_finish(result)
                    if file is None:
                        return
                    if file.get_path() is None:
                        self.status_text("Elige un diagnóstico JSON local.", True)
                        return
                    self.import_previous_allowed = self.preview_allowed
                    self.send("diagnostic_preview", value=False)
                    self.sync_diagnostic(allowed=False)
                    self.importing = True
                    self.set_controls()
                    self.import_status.set_text("Recalculando el filtro con el entrenamiento guardado…")
                    self.status_text("Recalculando el filtro con el entrenamiento guardado…")
                    self.send("load_diagnostic", path=file.get_path())
                except GLib.Error as exc:
                    if not exc.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                        self.status_text(f"No se pudo abrir el diagnóstico: {exc.message}", True)
            dialog.open(self.window, None, done)

        def visual_options(self, _):
            self.layer.show_marker = self.marker_check.get_active()
            self.layer.show_trail = self.trail_check.get_active()
            self.layer.hidden_by_user = self.hide_check.get_active()
            if not self.layer.show_trail:
                self.layer.trail.clear()
            self.layer.area.queue_draw()

        def monitor_changed(self, *unused):
            self.layer.heat_surface=None
            self.layer.area.queue_draw()
            if self.active or self.starting or self.routine:
                self.send("stop")
                self.layer.set_calibration(False)
                self.layer.clear()
                self.status_text("Cambió la pantalla o su escala. Reactiva la cámara y verifica el perfil.", True)
            if unused and unused[0] is self.monitors:
                self.monitor_select.set_model(Gtk.StringList.new([
                    f"{self.monitors.get_item(i).get_connector() or 'Pantalla'}"
                    for i in range(self.monitors.get_n_items())]))
            index = self.monitor_select.get_selected()
            if index < self.monitors.get_n_items():
                self.layer.select_monitor(self.monitors.get_item(index))
            self.load_geometry()

        def show_picture(self, widget, encoded):
            if not encoded:
                widget.set_paintable(None)
                return
            try:
                loader = GdkPixbuf.PixbufLoader.new_with_type("jpeg")
                loader.write(base64.b64decode(encoded))
                loader.close()
                widget.set_paintable(Gdk.Texture.new_for_pixbuf(loader.get_pixbuf()))
            except (GLib.Error, ValueError):
                widget.set_paintable(None)

        def show_report(self, report):
            if "median_px" not in report:
                self.report.set_text(report.get("reason", "No se completó la comprobación."))
                return
            lines = [("VALIDACIÓN APTA PARA DEMOSTRACIÓN" if report.get("validation_policy") else "COMPROBACIÓN SUPERADA") if report["passed"] else "COMPROBACIÓN NO SUPERADA · overlay automático desactivado",
                "Salida del marcador (filtrada):",
                f"Error mediano: {report['median_px']:.0f} px · P90: {report['p90_px']:.0f} px",
                f"Mayor error por punto: {report['max_px']:.0f} px",
                f"Dispersión P90: {report['jitter_px']:.0f} px · Cobertura: {report['coverage']:.0%}",
                f"Captura → estimación: {report['latency_ms']:.0f} ms"]
            if report.get("replayed"):
                lines[0] = "REPRODUCCIÓN DEL JSON · sin verificación en vivo"
                lines[5] = f"Captura → estimación del intento original: {report['latency_ms']:.0f} ms"
                lines.append("Comparación con datos ya examinados; disponible solo como vista previa sin verificar.")
            if report.get("generic"):
                lines[0]="COMPROBACIÓN DEL MODO SIN CALIBRAR"
                lines.append("Medición independiente; el modelo y la geometría no se han ajustado. No crea un perfil personal.")
            failure_names = dict(median_px="error mediano", p90_px="error P90", max_px="mayor error",
                                 jitter_px="dispersión", coverage="cobertura", latency_ms="tiempo de cálculo", incomplete="rutina incompleta",filter_delay_ms="espera del filtro")
            if report.get("filter_delay_p90_ms") is not None:
                lines.append(f"Espera adicional del filtro: P90 {report['filter_delay_p90_ms']:.0f} ms · máximo {report['filter_delay_max_ms']:.0f} ms")
            if report.get("failed"):
                lines.append("Fuera de criterio: " + ", ".join(failure_names.get(k, k) for k in report["failed"]))
            if report.get("validation_policy"):
                lines.append("Criterio espacial: error mediano ≤150 px físicos de pantalla.")
            if report.get("warnings"):
                lines.append("Advertencias (no bloquean): "+", ".join(failure_names.get(k,k) for k in report["warnings"]))
            raw = report.get("raw", {})
            if "median_px" in raw:
                lines.extend(["", f"Sin filtrar: error {raw['median_px']:.0f} px · dispersión {raw['jitter_px']:.0f} px"])
            lines.extend(["", "Por punto: error original → filtrado · dispersión filtrada · desplazamiento del centro"])
            for index, row in enumerate(report["points"]):
                x, y = row["target"]
                original = raw.get("points", [])[index]["error_px"] if index < len(raw.get("points", [])) else row["error_px"]
                dx, dy = row.get("offset_px", [0, 0])
                lines.append(f"  ({x:.0%}, {y:.0%})  {original:.0f} → {row['error_px']:.0f} px · disp. {row['jitter_px']:.0f} px · centro ({dx:+.0f}, {dy:+.0f}) px")
            lines.append("\nCriterios operativos de la demo; no garantizan precisión sobre palabras.")
            self.report.set_text("\n".join(lines))

        def event(self, event):
            kind = event["type"]
            if kind == "ready":
                self.status_text(f"{event['engine']} preparado. Selecciona la cámara y pulsa «Activar cámara».")
            elif kind == "devices":
                self.devices = event["items"]
                self.camera_select.set_model(Gtk.StringList.new([d["label"] for d in self.devices] or ["No se encontraron cámaras"]))
                self.camera_select.set_selected(next((i for i,d in enumerate(self.devices)
                    if not any(word in d["label"].lower() for word in ("ir camera","infrared"))),0))
                self.load_geometry()
            elif kind == "tracking":
                if event.get("tracking_epoch",self.tracking_epoch)<self.tracking_epoch:return
                self.tracking_epoch=event.get("tracking_epoch",self.tracking_epoch)
                self.show_mode(event["tracking_mode"])
                self.layer.unverified=event["tracking_mode"]=="preview"
                if event["tracking_mode"]!="preview":
                    self.syncing_preview=True;self.diagnostic_check.set_active(False);self.syncing_preview=False
                self.layer.clear()
            elif kind == "profiles":
                self.profiles = event["items"]
                self.profile_select.set_model(Gtk.StringList.new([f"{p['alias']} · {p['context']['monitor_id']} · {p['context']['width']}×{p['context']['height']}" for p in self.profiles] or ["Sin perfiles guardados"]))
                if self.profiles:
                    self.profile_select.set_selected(len(self.profiles) - 1)
            elif kind == "status":
                self.status_text(event["message"])
            elif kind == "camera":
                self.active, self.starting, self.camera_ready = True, False, True
                self.context = event["context"]
                self.preview_box.set_visible(True)
                self.layer.present()
            elif kind == "stopped":
                self.tracking_epoch=event.get("tracking_epoch",self.tracking_epoch)
                self.importing = False
                self.active, self.camera_ready, self.routine, self.starting = False, False, False, False
                self.layer.set_calibration(False)
                self.layer.clear()
                self.status_text("Cámara desactivada")
                self.face_picture.set_paintable(None)
                self.eye_picture.set_paintable(None)
                self.preview_box.set_visible(False)
                self.sync_diagnostic(allowed=False)
                if event.get("interview"):self.show_interview(dict(event["interview"],verified=False))
                else:
                    self.interview_state.update(recording=False,verified=False)
                    self.layer.record_caption=""
                self.show_mode("pending");self.mode_status.set_text("Cámara apagada")
            elif kind == "interview":
                self.show_interview(event)
            elif kind == "interview_export":
                self.save_interview(event)
            elif kind == "target":
                self.routine = True
                self.visual_paused = False
                self.sync_diagnostic(allowed=False)
                self.layer.set_calibration(True)
                self.layer.target = event["point"]
                phase = "Calibración" if event["phase"] == "train" else "Comprobación"
                self.layer.message = f"{phase} · punto {event['index']} de {event['total']}"
                self.layer.area.queue_draw()
                # Acknowledge on a frame after realization, before the 650ms settling period.
                token = event["token"]
                self.layer.area.add_tick_callback(lambda *unused: (self.send("target_presented", token=token), False)[1])
            elif kind == "fitting":
                self.layer.target = None
                self.layer.fitting = f"Ajustando mirada y estabilidad · {event['current']} / {event['total']}"
                self.layer.message = "Puedes descansar la vista mientras se ajusta el modelo."
            elif kind == "routine_end":
                self.importing = False
                self.routine = False
                self.layer.set_calibration(False)
                self.pause_btn.set_label("Pausar seguimiento")
                self.sync_diagnostic(event.get("diagnostic_preview",False),allowed=event.get("preview_available", False))
                if event.get("report"):
                    self.show_report(event["report"])
                    chosen = event.get("selected") or {}
                    quality = event.get("quality") or {}
                    context = event.get("context") or {}
                    fps = quality.get("fps_median")
                    eye = quality.get("eye_width_px", {}).get("median")
                    configuration = chosen.get("configuration") or {}
                    mapping = {"affine": "afín", "quadratic": "cuadrático"}.get(chosen.get("kind"), "—")
                    filter_config = chosen.get("filter_configuration") or {}
                    selection = chosen.get("filter_selection") or {}
                    filter_description = (f"fijaciones · tau {filter_config['tau_seconds']:g} s · umbral {filter_config['gate_sigma']:g} σ"
                                          if filter_config.get("kind") == "fixation-v1" else
                                          f"corte {filter_config.get('min_cutoff', 0):g} Hz · beta {filter_config.get('beta', 0):g}")
                    filter_text = (f"Filtro personal · {filter_description}"
                                   if selection.get("status") == "personalized" else "Filtro original conservado")
                    response = (selection.get("selected") or {}).get("response") or {}
                    if response.get("max_ms") is not None:
                        filter_text += f" · respuesta simulada {response['max_ms']:.0f} ms"
                    if selection.get("status") != "personalized" and selection.get("reason"):
                        filter_text += "\n" + selection["reason"]
                    self.model_info.set_text(f"ETH-XGaze ResNet18 · CPU\nMapeo {mapping} · rayo 3D · regularización {chosen.get('strength', '—')}\n"
                        f"{filter_text}\nCámara: {context.get('width', '—')} × {context.get('height', '—')} · {fps or 0:.1f} fps · ojo {eye or 0:.0f} px")
                    if chosen.get("features")=="appearance_258":
                        n=filter_config.get("look_ahead",0)
                        response=(selection.get("selected") or {}).get("response",{})
                        self.model_info.set_text(f"GazeFollower v1.0.1 · MGazeNet · CPU\nSVR RBF oficial · 258 características\n"
                            f"Filtro heurístico oficial · espera de {n} fotograma(s) · respuesta simulada {response.get('max_ms',0):.0f} ms\n"
                            f"Cámara: {context.get('width','—')} × {context.get('height','—')} · {fps or 0:.1f} fps")
                    self.status_text("Seguimiento activo · comprobación superada" if event["report"]["passed"] else "Comprobación no superada. Consulta los criterios incumplidos o exporta el diagnóstico.", not event["report"]["passed"])
                    if event["report"].get("replayed"):
                        self.import_status.set_text("Diagnóstico recuperado · activa «Vista previa sin verificar» para observarlo.")
                        self.status_text("Diagnóstico recuperado. Activa «Vista previa sin verificar» para observar el filtro vigente.")
                    if event["report"].get("generic"):
                        self.model_info.set_text("MGazeNet genérico · conversión cm→px con geometría del equipo\nFiltro por cadencia: heurístico oficial / 1€ original.\nComprobación de nueve puntos; sin SVR personal ni entrenamiento.")
                        self.status_text("Comprobación del modo sin calibrar terminada. Consulta el error medido en Diagnóstico.")
                else:
                    self.status_text(event["message"])
                self.window.present()
            elif kind == "diagnostic_ready":
                self.has_diagnostic = True
            elif kind == "diagnostic":
                self.save_diagnostic(event["data"])
            elif kind == "diagnostic_preview":
                self.sync_diagnostic(event["enabled"])
                self.status_text("Sin verificar · vista previa diagnóstica" if event["enabled"] else "Vista previa desactivada")
            elif kind == "error":
                if self.importing:
                    self.sync_diagnostic(allowed=self.import_previous_allowed)
                    self.import_status.set_text("No se recuperó el diagnóstico: " + event["message"])
                self.importing = False
                self.starting = False
                self.status_text(event["message"], True)
            elif kind == "worker_exit":
                self.importing = False
                self.worker = None
                self.active = self.camera_ready = self.starting = False
                self.layer.set_calibration(False)
                self.layer.clear()
                self.sync_diagnostic(allowed=False)
                self.interview_state.update(recording=False,verified=False)
                self.layer.record_caption="Motor detenido · registro detenido"
                self.show_mode("pending");self.mode_status.set_text("Motor detenido")
                self.status_text("El motor se detuvo. Vuelve a abrir la aplicación.", True)
            self.set_controls()

        def sample(self, event):
            if not self.camera_ready:
                return
            if event.get("tracking_epoch",self.tracking_epoch)<self.tracking_epoch:return
            self.tracking_epoch=event.get("tracking_epoch",self.tracking_epoch)
            if event.get("tracking_mode"):self.show_mode(event["tracking_mode"])
            timestamp = event["timestamp"]
            point = event.get("point")
            current = time.monotonic()
            if not self.visual_paused and finite_point(point) and 0 <= current - timestamp <= STALE_SECONDS:
                self.layer.point, self.layer.stamp = point, timestamp
                self.layer.trail.append((*point, timestamp))
                self.layer.area.queue_draw()
            elif current - self.layer.stamp > STALE_SECONDS:
                self.layer.clear()
            self.sample_times.append(current)
            fps = ((len(self.sample_times) - 1) / (self.sample_times[-1] - self.sample_times[0])) if len(self.sample_times) > 1 and self.sample_times[-1] > self.sample_times[0] else 0
            fps = event.get("fps", fps)
            posture={"stable":"Estable respecto a la calibración","shift":"Cambió la posición del rostro",
                "distance":"Cambió la distancia a la cámara","tilt":"Cambió la inclinación lateral",
                "turn":"Posible giro de cabeza","pitch":"Posible inclinación vertical","unavailable":"Sin referencia o rostro disponible"}
            self.posture_status.set_text("Postura: "+posture.get(event.get("posture","unavailable"),"Sin referencia")+" · aviso orientativo")
            quality = event.get("quality")
            if quality:
                ctx = getattr(self, "context", {})
                warn = " · poco detalle" if quality["eye_width_px"] < 25 else ""
                self.quality.set_text(f"Recibida: {ctx.get('width', '—')} × {ctx.get('height', '—')} · {fps:.1f} fps · {event['latency_ms']:.0f} ms\n"
                    f"Ancho de ojo: {quality['eye_width_px']:.0f} px{warn} · Nitidez: {quality['sharpness']:.0f} · Luz: {quality['brightness']:.0f}/255\n"
                    f"Cola del filtro: {event.get('filter_delay_ms',0):.0f} ms · ventana: {event.get('filter_window',0)} fotograma(s)"+
                    (f" · {'1€' if event.get('filter_kind')=='one-euro' else 'Heurístico oficial'}" if event.get('tracking_mode')=='generic' else ""))
            if self.routine:
                if not event["valid"]:
                    self.layer.message = event["reason"] + " · mantén la vista en el círculo"
            else:
                suffix=f" · Registrando {self.interview_state['participant_id']}" if self.interview_state.get("recording") else ""
                self.status_text(event["reason"]+suffix)

        def pump(self):
            if self.stopping:
                return False
            for _ in range(50):
                try:
                    self.event(self.messages.get_nowait())
                except queue.Empty:
                    break
            with self.lock:
                sample, preview = self.latest_sample, self.latest_preview
                self.latest_sample = self.latest_preview = None
            if sample:
                self.sample(sample)
            if preview:
                self.show_picture(self.face_picture, preview["face"])
                self.show_picture(self.eye_picture, preview["eyes"])
            return True

        def smoke_end(self):
            # Never opens a camera.
            self.close(self.window)
            return False

        def check_ui(self):
            checks = []
            def check(condition, text):
                if not condition:
                    raise AssertionError(text)
                checks.append(text)
            try:
                check(not self.active and not self.camera_ready, "Abrir no activa la cámara")
                check(self.stack.get_visible_child_name()=="tracking" and len(self.pages)==3,"Tres pestañas; seguimiento al abrir")
                state=self.interview_state.copy()
                self.scene_name.set_text("Preparación conservada")
                self.stack.set_visible_child_name("interview")
                self.stack.set_visible_child_name("diagnostic")
                check(self.scene_name.get_text()=="Preparación conservada" and self.interview_state==state,"Cambiar pestañas conserva preparación y estado")
                self.scene_name.set_text("");self.stack.set_visible_child_name("tracking")
                group=self.pages["tracking"].get_first_child()
                while group and (not isinstance(group,Gtk.Expander) or group.get_child() is not self.learning):group=group.get_next_sibling()
                check(group is not None,"Grupo de perfiles accesible desde Seguimiento")
                group.set_expanded(True)
                check(self.calibrate_btn.get_parent() is self.learning and self.verify_btn.get_parent() is self.learning,"Calibración y verificación conservadas en el grupo de perfiles")
                group.set_expanded(False)
                self.geometry_source.set_selected(1)
                geometry=self.current_geometry()
                check(abs(math.hypot(geometry["width_cm"],geometry["height_cm"])/2.54-14)<1e-6,"Preset de 14 pulgadas sin datos de mirada")
                self.geometry_source.set_selected(2)
                geometry=self.current_geometry()
                check(abs(math.hypot(geometry["width_cm"],geometry["height_cm"])/2.54-15.6)<1e-6,"Preset de 15,6 pulgadas sin datos de mirada")
                self.geometry_source.set_selected(4)
                self.measured_width.set_value(31.);self.measured_height.set_value(17.44)
                self.camera_offset.set_value(-2.);self.camera_above.set_value(1.2)
                geometry=self.current_geometry()
                check(abs(geometry["camera_x_cm"]-13.5)<1e-6 and abs(geometry["camera_y_cm"]+1.2)<1e-6,"Medidas físicas y posición de lente sin objetivos de mirada")
                check(self.measured_width.get_sensitive() and not self.diagonal.get_sensitive(),"Solo se editan las dimensiones del método elegido")
                check("1 cm" in self.geometry_note.get_text() and "px" in self.geometry_note.get_text(),"Impacto de un error geométrico visible junto a los campos")
                self.load_geometry()
                self.show_mode("generic")
                check("Sin calibrar" in self.mode_status.get_text() and "SIN CALIBRAR" in self.layer.mode_caption,"Modo genérico visible en cabecera y overlay")
                self.show_mode("pending");self.mode_status.set_text("Cámara apagada")
                check(self.start_btn.get_label() == "Activar cámara", "Activación explícita")
                check(not self.calibrate_btn.get_sensitive(), "Calibrar requiere cámara activa")
                check(not self.verify_btn.get_sensitive(), "Verificar requiere cámara y perfil")
                check(not self.diagnostic_check.get_sensitive(), "Vista previa sin verificar requiere un intento terminado")
                check(not self.export_btn.get_sensitive(), "Exportar requiere diagnóstico disponible")
                check(not self.import_btn.get_sensitive(), "Recuperar diagnóstico requiere cámara activa")
                check(not self.record_btn.get_sensitive(),"Registrar requiere validación y cámara")
                check(not self.csv_btn.get_sensitive(),"CSV requiere muestras registradas")
                check(not self.heat_check.get_active(),"Mapa de calor inicialmente oculto")
                self.has_diagnostic = True
                self.set_controls()
                check(self.export_btn.get_sensitive(), "Diagnóstico exportable sin cámara activa")
                self.has_diagnostic = False
                self.sync_diagnostic(True, allowed=True)
                check(self.layer.unverified and self.diagnostic_check.get_active(), "Vista previa con rótulo Sin verificar")
                self.sync_diagnostic(allowed=False)
                check(not self.layer.unverified and not self.diagnostic_check.get_active(), "Desactivar elimina el modo sin verificar")
                fixture_report = dict(passed=False, median_px=100, p90_px=130, max_px=140,
                    jitter_px=70, coverage=.97, latency_ms=128, failed=["median_px", "jitter_px"],
                    raw=dict(median_px=131, jitter_px=150, points=[]), points=[])
                self.show_report(fixture_report)
                text = self.report.get_text()
                check("Salida del marcador (filtrada)" in text and "Sin filtrar" in text,
                      "Informe distingue salida original y filtrada")
                check("Fuera de criterio: error mediano, dispersión" in text,
                      "Informe identifica los criterios incumplidos")
                self.show_report(dict(fixture_report,passed=True,failed=[],validation_policy={"id":"demo-median-150-v1"},warnings=["jitter_px"]))
                check("VALIDACIÓN APTA" in self.report.get_text() and "≤150 px físicos" in self.report.get_text(),"Informe declara el criterio de demostración")
                check("Advertencias (no bloquean): dispersión" in self.report.get_text(),"Dispersión advertida sin bloquear")
                self.event(dict(type="routine_end", report=fixture_report,
                    selected=dict(features="ray_projection", kind="affine", strength=.001,
                        candidate_id="affine", configuration=dict(strength=.001)),
                    quality={}, context={}))
                check("ETH-XGaze ResNet18 · CPU" in self.model_info.get_text(), "Informe identifica el motor activo")
                check("Mapeo afín" in self.model_info.get_text() and "0.001" in self.model_info.get_text(), "Informe identifica el mapeo personal")
                check("Filtro original conservado" in self.model_info.get_text(), "Informe identifica el filtro antiguo")
                self.event(dict(type="routine_end", report=fixture_report,
                    selected=dict(kind="affine", strength=.001,
                        filter_configuration=dict(min_cutoff=.5,beta=16.),
                        filter_selection=dict(status="personalized",selected=dict(response=dict(max_ms=100.)))),
                    quality={},context={}))
                check("Filtro personal" in self.model_info.get_text() and "respuesta simulada 100 ms" in self.model_info.get_text(),
                      "Informe distingue filtro personal y respuesta simulada")
                self.event(dict(type="routine_end", report=dict(fixture_report,replayed=True),
                    selected=dict(kind="affine",strength=.001,
                        filter_configuration=dict(kind="fixation-v1",tau_seconds=.15,gate_sigma=2.5),
                        filter_selection=dict(status="personalized",selected=dict(response=dict(max_ms=139.)))),
                    quality={},context={},preview_available=True))
                check("fijaciones" in self.model_info.get_text(), "Informe identifica el filtro de fijaciones")
                self.event(dict(type="routine_end",report=dict(fixture_report,filter_delay_p90_ms=100.,filter_delay_max_ms=120.),
                    selected=dict(features="appearance_258",kind="upstream_svr",
                        filter_configuration=dict(kind="gazefollower-heuristic",look_ahead=1),
                        filter_selection=dict(status="reference",selected=dict(response=dict(max_ms=125.)))),
                    quality={},context={}))
                check("GazeFollower v1.0.1" in self.model_info.get_text() and "258 características" in self.model_info.get_text(),
                      "Informe identifica referencia GazeFollower y SVR")
                check("espera de 1 fotograma" in self.model_info.get_text(),"Espera del filtro oficial visible")
                check("Espera adicional del filtro: P90 100 ms" in self.report.get_text(),"Informe separa espera del filtro y cálculo")
                self.event(dict(type="routine_end",report=dict(fixture_report,replayed=True),selected={},quality={},context={}))
                check("REPRODUCCIÓN DEL JSON" in self.report.get_text(), "Recuperación distinguida de verificación en vivo")
                check(not self.layer.unverified and not self.diagnostic_check.get_active(), "Recuperar no activa el overlay automáticamente")
                self.camera_ready=True
                self.set_controls()
                check(self.import_btn.get_sensitive(), "Recuperar disponible con cámara activa")
                self.importing=True
                self.set_controls()
                check(not self.import_btn.get_sensitive() and not self.calibrate_btn.get_sensitive(), "Recuperación evita acciones simultáneas")
                self.import_previous_allowed=True
                self.event(dict(type="error",message="Cámara incompatible"))
                check("Cámara incompatible" in self.import_status.get_text() and self.preview_allowed and not self.importing,
                      "Fallo al recuperar conserva el acceso previo y explica el error junto al control")
                self.camera_ready,self.importing=False,False
                self.sync_diagnostic(allowed=False)
                self.import_status.set_text("Usa el JSON completo de la misma persona, cámara y pantalla.")
                self.model_info.set_text("")
                self.report.set_text("Todavía no hay una comprobación en esta sesión.")
                self.set_controls()
                surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,192,108)
                buffer=io.BytesIO();surface.write_to_png(buffer)
                scene=dict(id="S001",participant_id="P001",name="Correo",samples=2,valid_seconds=.1,context=self.monitor_context())
                interview=dict(type="interview",participant_id="P001",scene_id="S001",scene="Correo",samples=2,
                    duration_ms=1200,recording=False,verified=True,scenes=[scene],heat_scene="S001",heat=base64.b64encode(buffer.getvalue()).decode())
                self.camera_ready=True;self.event(interview)
                check(self.record_btn.get_sensitive() and self.csv_btn.get_sensitive(),"Registro verificado y exportación disponibles")
                check(self.layer.heat_surface is not None and "0.1 s válidos" in self.heat_note.get_text(),"Mapa decodificado y tiempo válido visibles")
                self.event(dict(interview,verified=False,tracking_mode="generic",recordable=True))
                check(self.record_btn.get_sensitive() and "Sin calibrar" in self.mode_status.get_text(),"Registro genérico permitido con identificación visible")
                self.event(dict(interview,recording=True))
                check(self.pause_record_btn.get_sensitive() and not self.clear_record_btn.get_sensitive(),"Registro activo permite pausa y protege las muestras")
                other=dict(scene,context=dict(scene["context"],scale=-1))
                self.event(dict(interview,scenes=[other],recording=False,verified=False))
                check(self.layer.heat_surface is None and "otra pantalla" in self.heat_note.get_text(),"Mapa incompatible no se superpone")
                check(not self.record_btn.get_sensitive(),"Cambiar a estado sin verificar impide registrar")
                self.camera_ready=False
                self.event(dict(interview,scenes=[],samples=0,duration_ms=0,recording=False,verified=False,heat=None))
                self.show_mode("pending");self.mode_status.set_text("Cámara apagada")
                self.layer.record_caption="";self.heat_note.set_text("Selecciona una escena para revisar su mapa.")
                self.layer.present()
                check(Layer.get_keyboard_mode(self.layer) == Layer.KeyboardMode.NONE, "Overlay sin captura de teclado")
                check(Layer.get_exclusive_zone(self.layer) == -1, "Overlay sin reservar espacio")
                self.layer.set_calibration(True)
                check(Layer.get_keyboard_mode(self.layer) == Layer.KeyboardMode.EXCLUSIVE, "Calibración recibe Escape")
                check(self.layer.cancel.get_visible(), "Cancelar visible durante calibración")
                self.layer.target = [.35, .65]
                self.layer.message = "Prueba de interfaz · punto sintético"
                self.layer.area.queue_draw()
                self.layer.set_calibration(False)
                check(Layer.get_keyboard_mode(self.layer) == Layer.KeyboardMode.NONE, "Salida de calibración restaura overlay")
                check(not self.layer.cancel.get_visible(), "Overlay normal sin controles interactivos")
                self.layer.point, self.layer.stamp = [.5, .5], time.monotonic()
                self.layer.trail.append((.4, .4, self.layer.stamp))
                self.layer.clear()
                check(self.layer.point is None and not self.layer.trail, "Limpiar elimina punto y estela")
                fixture = dict(timestamp=time.monotonic(), point=[.5, .5], quality=None,
                               valid=True, latency_ms=1, reason="Prueba sintética de interfaz")
                self.camera_ready, self.visual_paused = True, True
                self.sample(fixture)
                check(self.layer.point is None, "Pausa rechaza muestras pendientes")
                self.visual_paused = False
                self.sample(fixture)
                check(self.layer.point == [.5, .5], "Continuar acepta una muestra reciente")
                self.layer.clear()
                self.tracking_epoch=2
                self.sample(dict(fixture,tracking_epoch=1,tracking_mode="generic"))
                check(self.layer.point is None,"Una muestra pendiente de otra geometría o modo no reaparece")
                self.tracking_epoch=0
                self.camera_ready = False
                self.sample(fixture)
                check(self.layer.point is None, "Detener rechaza muestras pendientes")
                self.status_text(f"{self.engine_name} preparado. Selecciona la cámara y pulsa «Activar cámara».")
                self.hide_check.set_active(True)
                check(self.layer.hidden_by_user, "Ocultar sin activar cámara")
                self.hide_check.set_active(False)
                check(not self.layer.hidden_by_user, "Restaurar visualización")
                self.trail_check.set_active(False)
                check(not self.layer.show_trail, "Estela desactivable")
                self.trail_check.set_active(True)
                ctx = self.monitor_context()
                check(ctx["monitor_width"] > 0 and ctx["scale"] > 0, "Geometría real del monitor disponible")
                self.stack.set_visible_child_name(args.check_page)
                if args.check_geometry:
                    self.stack.set_visible_child_name("tracking")
                    self.geometry_source.set_selected(4);self.geometry_expander.set_expanded(True)
                print(json.dumps(dict(ok=True, checks=checks, camera_opened=False)), flush=True)
            except Exception as exc:
                print(json.dumps(dict(ok=False, error=str(exc), checks=checks)), flush=True)
                self.close(None)
            return False

        def close(self, *_):
            if self.stopping:
                return False
            self.stopping = True
            self.send("quit")
            worker = self.worker
            if worker:
                try:
                    worker.stdin.close()
                except OSError:
                    pass
                def reap():
                    try:
                        worker.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        worker.terminate()
                        try:
                            worker.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            worker.kill()
                threading.Thread(target=reap, daemon=False).start()
            self.layer.destroy()
            self.window.destroy()
            self.quit()
            return False

    app = Application()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: app.close(None))
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: app.close(None))
    app.run([])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--smoke-seconds", type=float, default=0, help="UI check without camera; closes automatically")
    parser.add_argument("--self-check-ui", action="store_true", help="Exercise overlay states without opening a camera")
    parser.add_argument("--check-geometry",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--check-page",choices=("tracking","interview","diagnostic"),default="tracking",help=argparse.SUPPRESS)
    parser.add_argument("--reduced-motion", action="store_true", help="Disable the trail initially")
    parser.add_argument("--backend",choices=("gazefollower","ethxgaze"),default="gazefollower")
    options = parser.parse_args()
    if not dependencies(options.backend):
        raise SystemExit(1)
    if options.diagnose:
        print("GTK4, Cairo, layer-shell e intérprete del motor disponibles. No se abrió la cámara.")
    else:
        run(options)
