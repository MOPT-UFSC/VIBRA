from datetime import datetime

from molde.colors.color import Color
from molde.render_widgets.common_render_widget import CommonRenderWidget
from PIL import Image
from vtkmodules.vtkRenderingCore import vtkCamera

from vibra import LOGO_DIR
from vibra.engine.model import Model
from vibra.engine.project import Project
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.interface.general.selection_handler import SelectionHandler
from vibra.interface.user_preferences import UserPreferences
from vibra.utils.image_functions import removes_image_background
from vibra.utils.interface_utils import SectionPlane, SectionPlaneMode, VisualizationFilter


class VibraRenderWidget(CommonRenderWidget):
    model: Model | None
    project: Project | None
    section_plane: SectionPlane | None
    user_preferences: UserPreferences
    visualization_filter: VisualizationFilter
    selection_handler: SelectionHandler | None
    entity_visibility_handler: EntityVisibilityHandler | None

    def __init__(self):
        super().__init__()

        self.model = None
        self.project = None
        self.section_plane = SectionPlane((0, 0, 0), (0, 0, 0), mode=SectionPlaneMode.DISABLED)
        self.user_preferences = UserPreferences()
        self.visualization_filter = VisualizationFilter()
        self.selection_handler = None
        self.entity_visibility_handler = None

        self._last_click_time = None
        self._last_click_position = (0, 0)
        self._is_double_click = False
        self._must_update = False

        self.renderer.UseDepthPeelingOn()
        self.renderer.GetActiveCamera().ParallelProjectionOn()

    def update_plot(self):
        self.update_logo()

    def update_visualization(self):
        pass

    def render(self):
        # render is a better name for this action
        # I will update it later inside Molde
        self.update()

    def get_camera(self) -> vtkCamera:
        camera = vtkCamera()
        camera.DeepCopy(self.renderer.GetActiveCamera())
        return camera

    def set_camera(self, camera: vtkCamera):
        self.renderer.SetActiveCamera(camera)
        self.renderer.ResetCameraClippingRange()
        self.renderer.GetActiveCamera().Modified()
        self.update()

    def set_model(self, model: Model | None):
        self.model = model

    def set_project(self, project: Project | None):
        self.project = project

    def set_section_plane(self, section_plane: SectionPlane):
        self.section_plane = section_plane

    def set_visualization_filter(self, visualization_filter: VisualizationFilter | None):
        if visualization_filter is None:
            visualization_filter = VisualizationFilter(faces=True, symbols=True)
        self.visualization_filter = visualization_filter

    def set_selection_handler(self, selection_handler: SelectionHandler | None):
        self.selection_handler = selection_handler

    def set_entity_visibility_handler(self, entity_visibility_handler: EntityVisibilityHandler | None):
        self.entity_visibility_handler = entity_visibility_handler

    def set_user_preferences(self, user_preferences: UserPreferences | None):
        if user_preferences is None:
            user_preferences = UserPreferences()
        self.user_preferences = user_preferences

    def click_start_callback(self, x0: int, y0: int):
        click_position = (x0, y0)
        click_time = datetime.now()
        self._is_double_click = False

        if self._last_click_time is not None:
            time_since_last_click = (click_time - self._last_click_time).total_seconds()

            x1, y1 = self._last_click_position
            moved_x = abs(x0 - x1) > self.user_preferences.click_dist_tolerance
            moved_y = abs(y0 - y1) > self.user_preferences.click_dist_tolerance
            mouse_moved = moved_x or moved_y

            self._is_double_click = (time_since_last_click < self.user_preferences.click_time_tolerance) and not mouse_moved

        self._last_click_time = click_time
        self._last_click_position = click_position

    def mouse_moved(self, x1: int, y1: int) -> bool:
        x0, y0 = self._last_click_position
        moved_x = abs(x0 - x1) > self.user_preferences.click_dist_tolerance
        moved_y = abs(y0 - y1) > self.user_preferences.click_dist_tolerance
        return moved_x or moved_y

    def get_thumbnail_without_background(self) -> Image.Image:
        thumbnail = self.get_thumbnail()

        camera = self.get_camera()

        self.render_interactor.GetRenderWindow().OffScreenRenderingOn()
        self.set_front_view()

        show_scale_bar = False
        if hasattr(self, "scale_bar_actor"):
            show_scale_bar = self.scale_bar_actor.GetVisibility()
            self.scale_bar_actor.VisibilityOff()

        color = Color(247, 0, 255).to_rgb_f()
        self.renderer.SetBackground(color)
        self.renderer.SetBackground2(color)

        thumbnail = self.get_thumbnail()
        thumbnail = removes_image_background(thumbnail)

        if show_scale_bar and hasattr(self, "scale_bar_actor"):
            self.scale_bar_actor.VisibilityOn()

        self.set_camera(camera)
        self.render_interactor.GetRenderWindow().OffScreenRenderingOff()
        self.update_visualization()

        return thumbnail

    def _update_theme(self):
        user_preferences = self.user_preferences
        bkg_1 = user_preferences.renderer_background_color_1
        bkg_2 = user_preferences.renderer_background_color_2
        font_color = user_preferences.renderer_font_color

        if bkg_1 is None:
            raise ValueError('Missing value "bkg_1"')
        if bkg_2 is None:
            raise ValueError('Missing value "bkg_2"')
        if font_color is None:
            raise ValueError('Missing value "font_color"')

        self.renderer.GradientBackgroundOn()
        self.renderer.SetBackground(bkg_1.to_rgb_f())
        self.renderer.SetBackground2(bkg_2.to_rgb_f())

        if hasattr(self, "text_actor"):
            self.text_actor.GetTextProperty().SetColor(font_color.to_rgb_f())

        if hasattr(self, "scale_bar_actor"):
            self.scale_bar_actor.GetLegendTitleProperty().SetColor(font_color.to_rgb_f())
            self.scale_bar_actor.GetLegendLabelProperty().SetColor(font_color.to_rgb_f())

        if hasattr(self, "colorbar_actor"):
            self.colorbar_actor.GetLabelTextProperty().SetColor(font_color.to_rgb_f())
            self.colorbar_actor.GetTitleTextProperty().SetColor(font_color.to_rgb_f())

    def update_logo(self):
        if hasattr(self, "vibra_logo"):
            self.renderer.RemoveViewProp(self.vibra_logo)

        path = LOGO_DIR / self.get_logo_for_current_theme()
        self.vibra_logo = self.create_logo(path)
        self.vibra_logo.SetPosition(0.895, 0.91)
        self.vibra_logo.SetPosition2(0.10, 0.10)

    def get_logo_for_current_theme(self) -> str:
        if self.user_preferences.interface_theme == "light":
            return "vibra_colored_light_background.png"

        return "vibra_colored_dark_background.png"

    def showEvent(self, event):
        super().showEvent(event)
        if self._must_update:
            self.update_plot()

    def _lazy_plot(self, forced: bool) -> bool:
        self._must_update = not (self.isVisible() or forced)
        return self._must_update
