import logging
import re
from collections.abc import Callable
from typing import Generic, ParamSpec, TypeVar

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication
from qtpy.QtCore import QEventLoop

from vibra import app
from vibra.interface.ui_generated.messages.loading_window_ui import LoadingWindow_UI

# Catches every message that contains something like [n/N]
PROGRESS_FRACTION_REGEX = re.compile(r"\[\d+/\d+\]")

# Catches every message that contains something like n%
PROGRESS_PERCENTAGE_REGEX = re.compile(r"\d+%")

T = TypeVar("T")
P = ParamSpec("P")


class LoadingWindow(LoadingWindow_UI, Generic[P, T]):
    """
    This function is intended to be called for functions that take
    a long time to run and should run together with a progress bar.

    The indended use is explained in the following example:
    ```
    def long_function(param_a, param_b=0):
        ...
        return value_c
    ```

    To run this function with a progress bar you just need to write
    ```
    value_c = LoadingWindow(long_function).run(param_a, param_b=1234)
    ```

    Disclaimers:
    This is a monstruosity, but it works.
    I hope no one ever needs to modify it.
    I am trying my best to explain every part of this code.

    An easier way to do it would be using a QWorker and a QThread,
    but it does not work for our Application.
    Qt manages the windows in the main thread, therefore the function
    to be loaded would need to run in a secondary thread.
    The problem is GMSH (wow, what a surprise).

    GMSH, for some reason, refuses to run in secondary thread.
    And GMSH is an important part of our software, that of course
    needs a progress bar when it is running.
    So this is an attempt to run everything (both GMSH and QT) in the
    main thread without conflicts.

    I also don't want to mix the interface code with the engine code
    because it can easily became a mess and make the creation of
    automated tests really hard.

    The idea was to use the logging callbacks and a bunch of regex to
    update the progress bar and progress label.
    """

    def __init__(self, _function: Callable[P, T], _interrupt=None, delayed: bool = True):
        super().__init__()

        self._function = _function
        self._interrupt = _interrupt
        self._delayed = delayed

        self._config_window()
        self._create_connections()

    def _config_window(self):
        self.setWindowIcon(app().main_window.vibra_icon)
        self.setWindowTitle("Loading")
        self.setWindowFlags(Qt.Window | Qt.CustomizeWindowHint | Qt.WindowTitleHint | Qt.WindowMinimizeButtonHint)
        self.setWindowModality(Qt.ApplicationModal)
        self.update_position()
        self.progress_bar.setValue(0)
        self.push_button_stop_processing.setVisible(self._interrupt is not None)

    def _create_connections(self):
        self.push_button_stop_processing.clicked.connect(self.stop_processing_callback)

    def stop_processing_callback(self):
        if self._interrupt is not None:
            self._interrupt()

    def update_position(self):
        """
        Place the window on the center of the screen.
        """
        desktop_geometry = app().primaryScreen().size()
        pos_x = int((desktop_geometry.width() - self.width()) / 2)
        pos_y = int((desktop_geometry.height() - self.height()) / 2)
        self.setGeometry(pos_x, pos_y, self.width(), self.height())

    def run(self, *args: P.args, **kwargs: P.kwargs) -> T:
        # delay_timer = QTimer()
        # delay_timer.setSingleShot(True)
        # delay_timer.timeout.connect(self.show)
        # delay_timer.start(300 if self._delayed else 0)
        # Creates a handler to update progress_bar and progress_label
        # every time a logging containing [n/N] appears
        progress_handler = ProgressBarLogUpdater(logging.DEBUG, loading_window=self)
        logging.getLogger().addHandler(progress_handler)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        self.show()
        paint_loop = QEventLoop()
        QTimer.singleShot(100, paint_loop.quit)
        paint_loop.exec()
        try:
            # Calls the actual function
            return_value = self._function(*args, **kwargs)

        finally:
            """
            This piece of code will run even if the function have errors.
            Because the error is not handled here it will propagate to the
            function that called it.
            The error should be threated there, here we are just mitigating
            things related to the loading window.
            """
            # delay_timer.stop()

            # Removes the ProgressBarLogUpdater
            logging.getLogger().removeHandler(progress_handler)

            self.hide()

        return return_value

    def __call__(self, *args: P.args, **kwargs: P.kwargs):
        return self.run(*args, **kwargs)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.stop_processing_callback()
        return super().keyPressEvent(event)


class ProgressBarLogUpdater(logging.Handler):
    """
    This class is an log observer. It is meant to watch logs
    and use it to update an instance of the loading window.
    """

    def __init__(self, level=0, *, loading_window: LoadingWindow) -> None:
        super().__init__(level)
        self.loading_window = loading_window

    def emit(self, record):
        """
        This function is fired when something is logged.
        If the log have a marker like [n/N] or "..." in its message it
        will update the LoadingWindow associated with this class.
        """

        # Updates QT to prevent freezing
        QApplication.processEvents()

        percent = self.get_percentage(record.msg)

        if percent is not None:
            self.loading_window.progress_label.setText(record.msg)
            self.loading_window.progress_bar.setValue(percent)

        elif "..." in record.msg:
            self.loading_window.progress_label.setText(record.msg)

        # Updates QT to show the window modifications
        QApplication.processEvents()

    def get_percentage(self, message: str):
        """
        Uses regex to check if the message have a marker like [2/10]
        If it does, it extracts the step (2) and the max_step (10) and
        calculates the percentage (20%).
        Otherwise it just returns None.
        """

        if not isinstance(message, str):
            return

        matches = PROGRESS_FRACTION_REGEX.findall(message)
        if matches:
            first_match: str = matches[0]
            step, max_step = first_match.strip("[]").split("/")
            percentage = 100 * int(step) // int(max_step)
            return percentage

        matches = PROGRESS_PERCENTAGE_REGEX.findall(message)
        if matches:
            first_match: str = matches[0]
            percentage = int(first_match.strip("%"))
            return percentage

        return None
