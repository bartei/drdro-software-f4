from kivy.uix.screenmanager import ScreenManager, FadeTransition
from kivy.properties import ListProperty
from kivy.logger import Logger
log = Logger.getChild(__name__)


class Manager(ScreenManager):
    previous = ListProperty()
    transition = FadeTransition()

    def __init__(self, **kv):
        from dro.app import MainApp
        self.app: MainApp = MainApp.get_running_app()
        super().__init__(**kv)
        self.transition.duration = .05

        from dro.components.screens.home_screen import HomePage
        self.add_widget(HomePage(name="home"))

        from dro.components.screens.setup_screen import SetupScreen
        self.add_widget(SetupScreen(name="setup_screen"))

        from dro.components.screens.connection_screen import ConnectionScreen
        self.add_widget(ConnectionScreen(name="connection"))

        from dro.components.screens.network_screen import NetworkScreen
        self.add_widget(NetworkScreen(name="network"))

        from dro.components.screens.formats_screen import FormatsScreen
        self.add_widget(FormatsScreen(name="formats"))

        # Add screen for color picker
        from dro.components.screens.color_picker_screen import ColorPickerScreen
        self.app.color_picker = ColorPickerScreen(name="color_picker")
        self.add_widget(self.app.color_picker)

        # Add screen for font picker
        from dro.components.screens.font_picker_screen import FontPickerScreen
        self.app.font_picker = FontPickerScreen(name="font_picker")
        self.add_widget(self.app.font_picker)

        # Add inputs listing screen and individual scale screens
        from dro.components.screens.inputs_setup_screen import InputsSetupScreen
        self.add_widget(InputsSetupScreen(name="inputs_setup"))

        # One page per input; MainApp re-syncs them when the board reports its scale count.
        self.sync_input_screens(self.app.inputs)

        # Add axes configuration screens
        from dro.components.screens.axes_setup_screen import AxesSetupScreen
        self.add_widget(AxesSetupScreen(name="axes_setup"))

        from dro.components.screens.axis_screen import AxisScreen
        for ax in self.app.axes:
            self.add_widget(AxisScreen(name=f"axis_{ax.id_override}", axis=ax))

        # Add screen for servo setup
        from dro.components.screens.servo_screen import ServoScreen
        self.add_widget(ServoScreen(name="servo", servo=self.app.servo))

        # Add screen for ELS setup
        from dro.components.screens.els_setup_screen import ElsSetupScreen
        self.add_widget(ElsSetupScreen(name="els_setup", els=self.app.els))

        from dro.components.screens.profiles_screen import ProfilesScreen
        self.add_widget(ProfilesScreen(name="profiles"))

        from dro.components.screens.update_screen import UpdateScreen
        self.add_widget(UpdateScreen(name="update"))

        from dro.components.screens.firmware_screen import FirmwareScreen
        self.add_widget(FirmwareScreen(name="firmware"))

        from dro.components.screens.stats_screen import StatsScreen
        self.add_widget(StatsScreen(name="stats"))

        from dro.components.screens.system_screen import SystemScreen
        self.add_widget(SystemScreen(name="system"))

        from dro.components.screens.logs_screen import LogsScreen
        self.add_widget(LogsScreen(name="logs"))

        from dro.components.screens.log_viewer_screen import LogViewerScreen
        self.app.log_viewer = LogViewerScreen(name="log_viewer")
        self.add_widget(self.app.log_viewer)

        from dro.components.screens.profiling_screen import ProfilingScreen
        self.add_widget(ProfilingScreen(name="profiling"))

        # Add screen for plot view
        from dro.components.plot.plot_screen import PlotScreen
        self.add_widget(PlotScreen(name="plot"))
        self.current = "home"

        from dro.components.popups.write_error import WriteErrorPopup
        self.write_errors = WriteErrorPopup()
        self.app.board.bind(write_error=lambda board, text: self.write_errors.show(text))

    def sync_input_screens(self, inputs):
        """Keep exactly one `input_<i>` page per board input.

        The pages are first built before the board connects, from the 4-input default; a v1.5
        board then reports 5 scales and Board._apply_scale_count grows the input list. Add the
        missing pages, re-point existing ones at the current InputDispatcher (a shrink + grow
        creates new ones), and drop pages past the end — off the screen and out of the back
        history, so neither can land on a page that no longer exists.
        """
        for i, inp in enumerate(inputs):
            name = f"input_{i}"
            if not self.has_screen(name):
                self.add_widget(self._make_input_screen(name, inp))
            elif self.get_screen(name).input is not inp:
                self.get_screen(name).input = inp

        stale = []
        while self.has_screen(f"input_{len(inputs) + len(stale)}"):
            stale.append(f"input_{len(inputs) + len(stale)}")
        if not stale:
            return
        if self.current in stale:
            self.current = "inputs_setup"
        self.previous = [name for name in self.previous if name not in stale]
        for name in stale:
            self.remove_widget(self.get_screen(name))

    def _make_input_screen(self, name, inp):
        from dro.components.screens.input_screen import InputScreen
        return InputScreen(name=name, input=inp)

    def set_previous(self, instance, value):
        self.previous.append(value)
        log.info(f"Previous history: {self.previous}")

    def back(self):
        # self.manager.transition.mode = "pop"
        self.current = self.previous.pop()
        log.debug(f"Back array {self.previous}")

    def goto(self, screen: str):
        # self.manager.transition.mode = "push"
        self.previous.append(self.current)
        log.debug(f"Goto array {self.previous}")
        self.current = screen
