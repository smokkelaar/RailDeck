"""Local TSC-X input calibration. The owner pauses its input loop while open."""
import math
import tkinter as tk

if __package__:
    from .tscx import normalize
    from .keyart import ui_family
    from .locale_tsc import tr
else:
    from tscx import normalize
    from keyart import ui_family
    from locale_tsc import tr


ACTIONS = {'ack': 'Bevestig', 'release': 'Vrijgeven', 'override': 'Bevel',
           'horn': 'Tyfoon', 'sand': 'Zand', 'doors_l': 'Links',
           'doors_r': 'Rechts', 'lights': 'Frontlicht', 'wiper': 'Wissers',
           'safety': 'Beveiliging', 'emergency': 'Noodrem',
           'forward': 'Vooruit', 'centre': 'Neutraal / uit', 'reverse': 'Achteruit', 'master': 'Sleutel'}

_LEVERS = {'power': 'Tractie', 'brake': 'Treinrem', 'loco': 'Locrem'}
_BG, _CARD, _FIELD = '#071523', '#102639', '#19384f'
_TEXT, _MUTED, _CYAN, _GOLD = '#eef8ff', '#adc7db', '#51e1ed', '#ffce55'
_AUTO, _OFF = 'Automatisch', 'Geen'


def _label(parent, text='', color=_TEXT, size=10, bold=False, **kw):
    text = tr(text)
    return tk.Label(parent, text=text, fg=color, bg=parent['bg'], anchor='w',
                    font=(ui_family(text), size, 'bold' if bold else 'normal'), **kw)


def _button(parent, text, callback, color=_FIELD, **kw):
    text = tr(text)
    fg = _BG if color in (_GOLD, _CYAN) else _TEXT
    return tk.Button(parent, text=text, command=callback, fg=fg, bg=color,
                     activebackground=_CYAN, activeforeground=_BG, bd=0, relief='flat',
                     font=(ui_family(text), 9, 'bold'), padx=8, pady=4, cursor='hand2', **kw)


def _choice(parent, variable, width, placeholder):
    # The variable contains only the original name or ''. A real controller
    # may itself be named Automatic, so never compare translated values.
    control = tk.OptionMenu(parent, variable, variable.get())
    control.placeholder = tr(placeholder)
    control.configure(textvariable='', text=variable.get() or control.placeholder,
                      width=width, bg=_FIELD, fg=_TEXT, anchor='w',
                      activebackground=_FIELD, activeforeground=_CYAN,
                      highlightthickness=0, relief='flat', font=(ui_family(), 10))
    control['menu'].configure(bg=_FIELD, fg=_TEXT, activebackground=_CYAN,
                              activeforeground=_BG, bd=0, font=(ui_family(), 10))
    return control


def _options(control, variable, choices, callback):
    def select(choice):
        variable.set(choice)
        control.configure(text=choice or control.placeholder)
        callback(choice)

    menu = control['menu']
    menu.delete(0, 'end')
    for choice in dict.fromkeys(choices):
        menu.add_command(label=choice or control.placeholder, command=lambda c=choice: select(c))


class Calibration:
    def __init__(self, parent, reader, config, on_save):
        self.reader, self.on_save = reader, on_save
        self.original = config.get('device') or ''
        self.axes, self.buttons, self.live = {}, {}, {}
        self.learning = self.timer = self.last_axes = None
        self.connected = self.ready = False
        w = self.window = tk.Toplevel(parent, bg=_BG)
        w.title(tr('RailDeck · TSC-X kalibreren'))
        w.transient(parent)
        w.protocol('WM_DELETE_WINDOW', self._cancel)
        w.bind('<Escape>', lambda e: self._learn(None) if self.learning else self._cancel())
        self.device = tk.StringVar(w, self.original)
        self.enabled = tk.BooleanVar(w, bool(config.get('enabled', False)))

        header = tk.Frame(w, bg=_BG)
        header.pack(fill='x', padx=18, pady=(13, 5))
        _label(header, 'TSC-X', _CYAN, 17, True).pack(side='left')
        _label(header, 'Kalibreren', _TEXT, 15, True).pack(side='left', padx=8)
        self.selector = _choice(header, self.device, 32, _AUTO)
        _button(header, 'Vernieuwen', self._refresh).pack(side='right')
        self.selector.pack(side='right', padx=8)
        self.status = _label(w, color=_CYAN, size=9)
        self.status.pack(fill='x', padx=20)
        self.raw = _label(w, color=_MUTED, size=9)
        self.raw.pack(fill='x', padx=20, pady=(0, 5))

        card = self._section('HENDELS', 'Kies de as en leg beide eindstanden vast met Los en Vol.')
        for i, caption in enumerate(('Functie', 'As', 'Ruwe positie', 'Los', 'Vol', '', 'Uitvoer')):
            _label(card, caption, _MUTED, 9).grid(row=0, column=i, sticky='w', padx=5)
        card.columnconfigure(2, weight=1)
        for row, (key, title) in enumerate(_LEVERS.items(), 1):
            name, low, high = config.get('axes', {}).get(key, ['', 0., 1.])
            var = tk.StringVar(w, name or '')
            drop = _choice(card, var, 8, _OFF)
            meter = tk.Canvas(card, width=138, height=20, bg=_BG, highlightthickness=0)
            zero = _button(card, '', lambda k=key: self._capture(k, 0), width=11)
            full = _button(card, '', lambda k=key: self._capture(k, 1), width=11)
            flip = _button(card, 'Omkeren', lambda k=key: self._flip(k))
            result = _label(card, '—', _CYAN, 10, True, width=6)
            self.axes[key] = (var, [float(low), float(high)], drop, meter, zero, full, result)
            self._values(key)
            for col, widget in enumerate((_label(card, title), drop, meter, zero, full, flip, result)):
                widget.grid(row=row, column=col, padx=5, pady=2, sticky='ew')

        card = self._section('KNOPPEN', 'Klik op Leer en druk één knop in, of vul een nummer in. Leeg is uit.')
        assigned = {action: num for num, action in config.get('buttons', {}).items()}
        # Leave room for the Windows taskbar and title bar on a 720p display.
        scale = max(1., w.winfo_fpixels('1i')/96)
        columns = 3 if w.winfo_screenheight()<800*scale and w.winfo_screenwidth()>1120*scale else 2
        rows = (len(ACTIONS)+columns-1)//columns
        for i, (action, title) in enumerate(ACTIONS.items()):
            col, row = (i // rows) * 4, i % rows
            card.columnconfigure(col, weight=1)
            color = _GOLD if action == 'emergency' else _TEXT
            _label(card, title, color).grid(row=row, column=col, sticky='w', padx=5)
            num = tk.StringVar(w, assigned.get(action, ''))
            entry = tk.Entry(card, textvariable=num, width=5, justify='center', bd=0,
                             fg=_TEXT, insertbackground=_CYAN, bg=_BG, font=(ui_family('1', 'Consolas'), 11))
            entry.grid(row=row, column=col+1, ipady=3, padx=5)
            learn = _button(card, 'Leer', lambda a=action: self._learn(a), width=8)
            learn.grid(row=row, column=col+2, padx=4, pady=1)
            _button(card, 'Wis', lambda a=action: self._clear(a)).grid(row=row, column=col+3, padx=(0, 12))
            self.buttons[action] = num, learn

        footer = tk.Frame(w, bg=_BG)
        footer.pack(side='bottom', fill='x', padx=18, pady=(4, 14))
        tk.Checkbutton(footer, text=tr('TSC-X inschakelen'), variable=self.enabled,
                       bg=_BG, selectcolor=_FIELD, activebackground=_BG, activeforeground=_CYAN,
                       fg=_TEXT, font=(ui_family(), 10, 'bold')).pack(side='left')
        _button(footer, 'Opslaan', self._save, _CYAN, width=12).pack(side='right')
        _button(footer, 'Annuleren', self._cancel).pack(side='right', padx=8)
        self.note = _label(w, color=_GOLD, size=9)
        self.note.pack(fill='x', padx=20, pady=5)
        self._refresh()
        self._poll()
        w.update_idletasks()
        w.minsize(w.winfo_reqwidth(), w.winfo_reqheight())
        w.grab_set()
        w.focus_set()

    def exists(self):
        try:
            return bool(self.window.winfo_exists())
        except tk.TclError:
            return False

    def _section(self, title, help_text):
        bar = tk.Frame(self.window, bg=_BG)
        bar.pack(fill='x', padx=18, pady=(6, 4))
        _label(bar, title, _CYAN, 10, True).pack(side='left')
        _label(bar, help_text, _MUTED, 9).pack(side='left', padx=10)
        frame = tk.Frame(self.window, bg=_CARD, padx=8, pady=6)
        frame.pack(fill='x', padx=18)
        return frame

    def _selected(self):
        return self.device.get()

    def _refresh(self):
        try:
            devices = self.reader.devices()
        except Exception:
            devices = []
        _options(self.selector, self.device, ['', *devices, self.device.get()], self._select)
        self._select()

    def _select(self, choice=None):
        self._learn(None)
        if choice is not None:
            self.enabled.set(False)
        self.connected, self.live = False, {}
        try:
            self.reader.select(self._selected())
        except Exception:
            self.note['text'] = tr('Apparaat niet beschikbaar. Sluit het aan en klik op Vernieuwen.')

    def _axis_changed(self, key):
        self.axes[key][1][:] = [0., 1.]
        self._values(key)

    def _values(self, key):
        _, ends, _, _, low, high, _ = self.axes[key]
        low['text'] = f"{tr('Los')} {ends[0]:.1%}"
        high['text'] = f"{tr('Vol')} {ends[1]:.1%}"

    def _capture(self, key, index):
        var, ends, *_ = self.axes[key]
        value = self.live.get(var.get())
        if value is None:
            self.note['text'] = tr('Kies eerst een beschikbare as.')
            return
        ends[index] = value
        self._values(key)
        self.note['text'] = tr('{lever} vastgelegd op {value}.', lever=tr(_LEVERS[key]), value=f'{value:.1%}')

    def _flip(self, key):
        self.axes[key][1].reverse()
        self._values(key)

    def _learn(self, action):
        if self.learning:
            self.buttons[self.learning][1].configure(text=tr('Leer'), bg=_FIELD, fg=_TEXT)
        self.learning = action if action != self.learning else None
        self.ready = False
        self.note['text'] = ''
        if self.learning:
            self.buttons[action][1].configure(text=tr('Stop'), bg=_GOLD, fg=_BG)
            self.note['text'] = tr('{action} · Laat alle knoppen los en druk daarna op één knop.',
                                   action=tr(ACTIONS[action]))

    def _clear(self, action):
        self._learn(None)
        self.buttons[action][0].set('')

    def _poll(self):
        try:
            sample = self.reader.read()
        except Exception:
            sample = None
        name, axes, pressed = sample or ('', {}, set())
        self.connected = bool(name and (not self._selected() or name == self._selected()))
        if not self.connected:
            self.ready = False
            axes, pressed = {}, set()
            self.status.configure(text=tr('Geen TSC-X verbonden. Sluit het apparaat aan en klik op Vernieuwen.'), fg=_GOLD)
        else:
            keys = ', '.join(map(str, sorted(pressed))) or '—'
            self.status.configure(text=f"{name}    ·    {tr('Ingedrukt')}   {keys}", fg=_CYAN)
            if self.learning and not pressed:
                self.ready = True
            elif self.learning and self.ready:
                self.ready = False
                if len(pressed) == 1:
                    action, number = self.learning, next(iter(pressed))
                    self.buttons[action][0].set(str(number))
                    self._learn(None)
                    self.note['text'] = tr('Knop {number} gekoppeld aan {action}.',
                                           number=number, action=tr(ACTIONS[action]))

        self.live = {n: v for n, v in axes.items() if math.isfinite(v) and 0 <= v <= 1}
        self.raw['text'] = '     '.join(f'{axis}   {value:.1%}' for axis, value in self.live.items())
        changed = tuple(self.live) != self.last_axes
        self.last_axes = tuple(self.live)
        for key, (var, ends, drop, meter, _, _, result) in self.axes.items():
            if changed:
                _options(drop, var, ['', *self.live, var.get()], lambda _, k=key: self._axis_changed(k))
            v = self.live.get(var.get())
            meter.delete('all')
            result['text'] = '—'
            if v is not None:
                meter.create_rectangle(0, 0, v*meter.winfo_width(), 20, fill='#14677b', width=0)
                meter.create_text(8, 10, anchor='w', text=f'{v:.1%}', fill=_TEXT, font=(ui_family('0', 'Consolas'), 10))
                span = ends[1] - ends[0]
                result['text'] = f'{normalize(v, *ends):.0%}' if abs(span) >= .05 else '!'
        self.timer = self.window.after(45, self._poll)

    def _config(self):
        enabled = self.enabled.get()
        if enabled and not self.connected:
            raise ValueError(tr('Sluit de TSC-X aan voordat je hem inschakelt.'))
        axes, buttons, used = {}, {}, set()
        for key, (var, ends, *_) in self.axes.items():
            name = var.get()
            if not name:
                continue
            if name in used:
                raise ValueError(tr('As {name} is dubbel toegewezen.', name=name))
            if enabled and name not in self.live:
                raise ValueError(tr('As {name} ontbreekt. Kies een beschikbare as of Geen.', name=name))
            if not all(0 <= v <= 1 for v in ends) or abs(ends[1]-ends[0]) < .05:
                raise ValueError(tr('{lever} · Leg Los en Vol verder uit elkaar vast.', lever=tr(_LEVERS[key])))
            used.add(name)
            axes[key] = [name, *ends]
        for action, (var, _) in self.buttons.items():
            text = var.get().strip()
            if not text:
                continue
            if not text.isdecimal() or len(text) > 2 or not 1 <= int(text) <= 32:
                raise ValueError(tr('{action} · Gebruik een knopnummer van 1 t/m 32.', action=tr(ACTIONS[action])))
            number = str(int(text))
            if number in buttons:
                raise ValueError(tr('Knop {number} is dubbel toegewezen.', number=number))
            buttons[number] = action
        if enabled and not (axes or buttons):
            raise ValueError(tr('Koppel eerst een as of knop.'))
        return dict(device=self._selected(), enabled=enabled, axes=axes, buttons=buttons)

    def _save(self):
        try:
            config = self._config()
        except ValueError as exc:
            self.note['text'] = str(exc)
            return
        try:
            self.on_save(config)
        except (ValueError, OSError):
            self.note['text'] = tr('Opslaan mislukt. Controleer de instellingen en probeer opnieuw.')
            return
        self._close()

    def _cancel(self):
        try:
            self.reader.select(self.original)
        finally:
            self._close()

    def _close(self):
        if self.timer:
            self.window.after_cancel(self.timer)
        self.window.destroy()
