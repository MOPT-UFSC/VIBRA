import logging
from pathlib import Path

import numpy as np
from molde.render_widgets.animated_render_widget import AnimatedRenderWidget
from PIL import Image
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QPushButton, QSpinBox

from vibra import app
from vibra.extensions import SUPPORTED_ANIMATION_EXTENSIONS, SUPPORTED_VIDEO_EXTENSIONS
from vibra.interface import error_title
from vibra.interface.formatters.icons import Icon
from vibra.interface.general.print_message_input import PrintMessageInput
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.ui_generated.plots.general.animation_widget_ui import AnimationWidget_UI
from vibra.interface.user_input.data_handler.file_dialog_service import FileDialogService
from vibra.interface.viewer_3d.plot_setup import (
    AllowablePulsationForScrewCompressorsPlotSetup,
    DisplacementFieldPlotSetupFrequency,
    DisplacementFieldPlotSetupTime,
    PlotSetup,
    PressureFieldPlotSetupFrequency,
    PressureFieldPlotSetupTime,
    StressFieldPlotSetupFrequency,
    StressFieldPlotSetupTime,
)
from vibra.utils.interface_utils import block_signals

logger = logging.getLogger(__name__)


class AnimationWidget(AnimationWidget_UI):
    def __init__(self, frame_factor_visible: bool = True):

        super().__init__()

        self.set_frame_factor_visible(frame_factor_visible)

        self._initialize()
        self._configure_icons()
        self._config_widgets()
        self._create_connections()
        self._configure_appearance()

        self.setWindowTitle("Animation toolbar")

    @property
    def phase_in_radians(self):
        return np.radians(self.phase_slider.value())

    @property
    def time(self):
        value = self.phase_slider.value()
        return (self.sampling_time / self.frames_number) * value

    @property
    def time_index(self):
        return min(self.phase_slider.value(), self.frames_number - 1)

    @property
    def magnification_factor(self):
        text = self.comboBox_multiplification_factor.currentText()
        if text == "True scale":
            return

        return float(text.replace("x", ""))

    @property
    def true_scale(self):
        return self.comboBox_multiplification_factor.currentText() == "True scale"

    def _initialize(self):
        self.frames_number = 1
        self.sampling_time = 1
        self.current_render_widget = None

        self._transient_plot = False
        self._current_frame = 0
        self.animation_timer = QTimer(self)
        self.animation_timer.setInterval(50)
        self.animation_timer.timeout.connect(self.animation_timer_callback)

    def _configure_icons(self):
        self.play_icon = Icon(":/icons/play.png")
        self.pause_icon = Icon(":/icons/pause.png")
        self.save_animation_icon = Icon(":/icons/create_video_icon.png")

    def _config_widgets(self):

        # QComboBox
        self.comboBox_multiplification_factor.setCurrentText("1.00x")

        # QLabel
        self.label_phase_angle.setFixedWidth(72)

        # QPushButton
        # self.pushButton_animate.setFixedSize(50, 30)
        self.pushButton_animate.setIcon(self.play_icon)
        self.pushButton_animate.setIconSize(QSize(20, 20))
        self.pushButton_animate.setCursor(Qt.PointingHandCursor)
        self.pushButton_animate.setToolTip("Play/Pause the animation")
        self.pushButton_animate.setCheckable(True)

        # self.pushButton_export_video.setFixedSize(50, 30)
        self.pushButton_export_video.setIcon(self.save_animation_icon)
        self.pushButton_export_video.setIconSize(QSize(20, 20))
        self.pushButton_export_video.setCursor(Qt.PointingHandCursor)
        self.pushButton_export_video.setToolTip("Save animation")

        self.pushButton_animation_loop.setCursor(Qt.PointingHandCursor)
        self.pushButton_animation_loop.setToolTip("Loop the animation")
        self.pushButton_animation_loop.setCheckable(True)

        # QSlider
        self.phase_slider.setOrientation(Qt.Orientation.Horizontal)
        self.phase_slider.setCursor(Qt.PointingHandCursor)
        self.phase_slider.setMinimum(0)
        self.phase_slider.setMaximum(360)

        # QSpinBox
        self.spinBox_cycles.setFixedSize(60, 30)
        self.spinBox_cycles.setAlignment(Qt.AlignHCenter)
        self.spinBox_cycles.setCursor(Qt.PointingHandCursor)
        self.spinBox_cycles.setMinimum(1)
        self.spinBox_cycles.setMaximum(10)
        self.spinBox_cycles.setSingleStep(1)
        self.spinBox_cycles.setValue(3)

        self.spinBox_frames.setFixedSize(60, 30)
        self.spinBox_frames.setAlignment(Qt.AlignHCenter)
        self.spinBox_frames.setCursor(Qt.PointingHandCursor)
        self.spinBox_frames.setMinimum(10)
        self.spinBox_frames.setMaximum(60)
        self.spinBox_frames.setSingleStep(10)
        self.spinBox_frames.setValue(20)

        self.update_phase_slider_steps()

    def _create_connections(self):

        # QComboBox connection
        self.comboBox_multiplification_factor.currentIndexChanged.connect(self.pause_animation)
        self.comboBox_multiplification_factor.currentIndexChanged.connect(self.magnification_factor_slider_callback)

        # QPushButton connections
        self.pushButton_animate.clicked.connect(self.process_animation)
        self.pushButton_export_video.clicked.connect(self.export_animation)
        self.pushButton_animation_loop.clicked.connect(self.animation_loop_callback)

        # QSlider connections
        self.phase_slider.sliderPressed.connect(self.pause_animation)
        self.phase_slider.valueChanged.connect(self.slider_moved_callback)
        self.phase_slider.sliderReleased.connect(self.slider_released_callback)

        # QSpinBox connection
        self.spinBox_frames.valueChanged.connect(self.frames_value_changed)
        self.spinBox_cycles.valueChanged.connect(self.clear_cache)

        app().main_window.render_widget_changed.connect(self.update_current_render_widget)
        app().main_window.results_render_widget.postprocessed_data_changed.connect(self.postprocessed_data_changed_callback)

    def set_frame_factor_visible(self, visible: bool = True):
        self.frame_factors.setVisible(visible)

    def update_current_render_widget(self):
        self.current_render_widget = app().main_window.render_widgets_stack.currentWidget()

    def _configure_appearance(self):

        self.stylesheet = """
            QToolBar {
                border-style: solid;
                border-width: 1px;
                border-color: #888888;
            }

            QToolBar::separator {
            width: 1px;
            }
            """

        self.setStyleSheet(self.stylesheet)

        font = QFont()
        for widget in [QLabel, QPushButton, QSpinBox]:
            for _widget in self.findChildren(widget):
                if _widget == self.label_phase_angle:
                    font.setPointSize(8)
                else:
                    font.setPointSize(10)

                _widget.setFont(font)

    def hide_true_scale_item(self):
        view = self.comboBox_multiplification_factor.view()
        view.setRowHidden(0, True)

    def set_visible(self, visible: bool):
        for action in self.actions():
            action.setVisible(visible)

        stylesheet = self.stylesheet if visible else "QToolBar { border: none; }"
        self.setStyleSheet(stylesheet)
        self.setMovable(visible)

    def frames_value_changed(self):
        self.update_phase_slider_steps()
        self.stop_animation()
        self.clear_cache()

    def slider_moved_callback(self):
        if self._transient_plot:
            self.update_time_frame_label()
        else:
            self.update_degree_label()

        moving_with_arrow = not self.phase_slider.isSliderDown()
        if app().project.mesh.is_small() or moving_with_arrow:
            self.update_color_and_deformation(loading=False)

    def slider_released_callback(self):
        if self._transient_plot:
            self.time_frame_slider_callback()
        else:
            self.phase_slider_released_callback()

    def phase_slider_released_callback(self):
        self.update_degree_label()
        self.update_color_and_deformation(clear_cache=False)

    def time_frame_slider_callback(self):
        self.update_time_frame_label()
        self.update_color_and_deformation(clear_cache=False)

    def configure_animation_widget_for_transient_plot(self, sampling_time: float, frames_number: int):
        self._transient_plot = True
        self.update_animation_parameters(sampling_time, frames_number)

    def postprocessed_data_changed_callback(self):
        data = app().main_window.results_render_widget.postprocessed_data
        self.update_multiplication_factor(None if data is None else data.mult_factor)

        if isinstance(data.time_vector, np.ndarray):
            time_vector = data.time_vector
            sampling_time = time_vector[-1] - time_vector[0]
            self.update_animation_parameters(sampling_time, time_vector.size)

    def update_multiplication_factor(self, value: float | None):
        if value is None:
            self.lineEdit_multiplication_factor.clear()
            return

        self.lineEdit_multiplication_factor.setText(f"{value: .6e}")

    def update_animation_parameters(self, sampling_time: float, frames_number: int):
        self.sampling_time = sampling_time
        self.frames_number = frames_number

        self.phase_slider.setMaximum(frames_number)
        self.spinBox_frames.setEnabled(False)
        self.spinBox_frames.setMaximum(frames_number)
        self.spinBox_frames.setValue(frames_number)

    def magnification_factor_slider_callback(self):
        self.update_color_and_deformation()

        if hasattr(self.current_render_widget, "update_deformations"):
            self.current_render_widget.update_deformations()

    def update_color_and_deformation(self, clear_cache: bool = True, loading: bool = True):
        plot_setup = app().main_window.results_render_widget.plot_setup

        match plot_setup:
            case PressureFieldPlotSetupFrequency():
                plot_setup.phase = self.phase_in_radians
            case DisplacementFieldPlotSetupFrequency() | StressFieldPlotSetupFrequency():
                plot_setup.phase = self.phase_in_radians
                plot_setup.magnification_factor = self.magnification_factor
            case DisplacementFieldPlotSetupTime() | StressFieldPlotSetupTime():
                plot_setup.time_index = self.time_index
                plot_setup.magnification_factor = self.magnification_factor
            case PressureFieldPlotSetupTime():
                plot_setup.time_index = self.time_index
            case AllowablePulsationForScrewCompressorsPlotSetup():
                pass
            case _:
                return

        def func():
            rrw = app().main_window.results_render_widget
            rrw.set_plot_setup(plot_setup)
            rrw.update_plot()

        if loading:
            LoadingWindow(func).run()
        else:
            func()

    def reset_sliders(self, plot_setup: None | PlotSetup = None):
        # block the slider signal to avoid multiple render updates
        self.phase_slider.blockSignals(True)

        # reset the phase slider value
        self.phase_slider.setValue(0)

        # update labels
        if isinstance(plot_setup, PressureFieldPlotSetupTime | DisplacementFieldPlotSetupTime | StressFieldPlotSetupTime):
            self.update_time_frame_label()
        else:
            self.update_degree_label()

        # unblocking the slider signals
        self.phase_slider.blockSignals(False)

    def pause_animation(self):
        self.update_animate_button_icons()

        if not isinstance(self.current_render_widget, AnimatedRenderWidget):
            return

        if (self.current_render_widget is not None) and self.current_render_widget.playing_animation:
            self.current_render_widget.stop_animation()

    def process_animation(self, button_pressed: bool):
        if button_pressed:
            self.start_animation()
        else:
            self.stop_animation()

    def start_animation(self):
        self.animation_timer.stop()

        finished = LoadingWindow(
            app().main_window.results_render_widget.cache_frames,
            app().main_window.results_render_widget.stop_animation_caching,
        ).run(self.frames)

        if not finished:
            self.stop_animation()
            return

        with block_signals(self.pushButton_animate):
            self.pushButton_animate.setChecked(True)
            self.update_animate_button_icons()

        self._current_frame = 0
        self.animation_timer.start()

    def stop_animation(self):
        with block_signals(self.pushButton_animate):
            self.pushButton_animate.setChecked(False)
            self.update_animate_button_icons()

        self.animation_timer.stop()

    def animation_timer_callback(self):
        if not self.isVisible():
            self.stop_animation()
            return

        frame = self._current_frame % self.frames
        cycle = self._current_frame // self.frames

        if (not self.in_loop) and (cycle >= self.cycles):
            self.stop_animation()
            return

        app().main_window.results_render_widget.show_frame(frame)
        self._current_frame += 1

    def update_animate_button_icons(self):
        if self.pushButton_animate.isChecked():
            self.pushButton_animate.setIcon(self.pause_icon)
        else:
            self.pushButton_animate.setIcon(self.play_icon)

    @property
    def frames(self) -> int:
        return self.spinBox_frames.value()

    @property
    def cycles(self) -> int:
        return self.spinBox_cycles.value()

    @property
    def in_loop(self) -> bool:
        return self.pushButton_animation_loop.isChecked()

    # def update_animation_settings(self):
    #     self.frames = self.spinBox_frames.value()
    #     self.cycles = self.spinBox_cycles.value()

    def update_degree_label(self):
        value = self.phase_slider.value()
        self.label_phase_angle.setText(f"{value}°")

    def update_time_frame_label(self):
        self.label_phase_angle.setText(f"{self.time: .4e}s")

    def update_phase_slider_steps(self):
        frames = self.spinBox_frames.value()
        single_step = int(360 / frames)
        self.phase_slider.setSingleStep(single_step)

    def animation_loop_callback(self):
        is_clicked = self.pushButton_animation_loop.isChecked()
        self.spinBox_cycles.setDisabled(is_clicked)
        self.stop_animation()

    def clear_cache(self):
        app().main_window.results_render_widget.clear_cache()

    def export_animation(self):
        extensions = SUPPORTED_VIDEO_EXTENSIONS + SUPPORTED_ANIMATION_EXTENSIONS
        file_path = FileDialogService.save_file(file_extensions=extensions, caption="Save As", last_folder="exported_animation_folder")

        if file_path is None:
            return

        if file_path.suffix.lower()[1:] in SUPPORTED_ANIMATION_EXTENSIONS:
            LoadingWindow(self.save_animation).run(file_path)
        else:
            cycles = self.cycles if (not self.in_loop) else 20
            LoadingWindow(self.save_video).run(file_path, cycles)

    def save_animation(self, path: str | Path):
        """
        Saves an animated image file of a animation cycle.
        Supported formats are WEBP and GIF.

        We strongly recomend you to use webp, because of the reduced
        file size and the superior visual quality.
        Despite that, gifs are usefull sometimes because of its popularity.
        """

        path = Path(path)
        is_gif = path.suffix == ".gif"
        rrw = app().main_window.results_render_widget

        # Stop animation to prevent conflicts
        self.stop_animation()
        rrw.cache_frames(self.frames)
        logger.info("Generating animation frames...")

        images: list[Image.Image] = []
        for frame in range(self.frames):
            logger.info(f"Generating frame [{frame}/{self.frames}]")
            rrw.show_frame(frame)
            screenshot = rrw.get_screenshot().convert("RGB").resize([1280, 720])
            if is_gif:
                screenshot = screenshot.quantize(method=Image.Quantize.FASTOCTREE, kmeans=2)
            images.append(screenshot)

        logger.info("Saving animation to file...")
        fps = int(1000 / self.animation_timer.interval())

        images[0].save(
            path,
            save_all=True,
            append_images=images[1:],
            duration=self.frames / fps,
            loop=0,
            optimize=True,
            lossless=True,
        )

    def save_video(self, path: str | Path, n_loops=20):
        """
        Saves a video of multiple cycles of the current animation.
        Supported formats are MP4, AVI, OGV, and WEBM.
        """
        from moviepy.editor import ImageSequenceClip

        path = Path(path)
        rrw = app().main_window.results_render_widget

        # Stop animation to prevent conflicts
        self.stop_animation()
        rrw.cache_frames(self.frames)
        logger.info("Generating video frames...")

        images: list[Image.Image] = []
        for frame in range(self.frames):
            logger.info(f"Generating frame [{frame}/{self.frames}]")
            rrw.show_frame(frame)
            screenshot = rrw.get_screenshot().resize([1920, 1080])
            images.append(screenshot)

        frames = [np.array(img) for img in images]
        fps = int(1000 / self.animation_timer.interval())

        logger.info("Saving video to file...")
        clip = ImageSequenceClip(frames, fps)
        clip = clip.loop(duration=clip.duration * n_loops)
        clip.write_videofile(str(path), preset="veryfast", logger=None)
