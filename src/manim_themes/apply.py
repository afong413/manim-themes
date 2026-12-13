from __future__ import annotations

import functools
import inspect
from collections.abc import Callable
from typing import Any, ClassVar

import manim as m
from manim.manager import Manager
from manim.mobject.opengl.opengl_mobject import OpenGLMobject
from manim.mobject.opengl.opengl_vectorized_mobject import OpenGLVMobject
from manim.renderer.opengl_renderer import OpenGLRenderer

from .theme import Theme

__all__ = ['ThemedScene', 'current_theme', 'reset_theme', 'set_theme']


_saved: dict[tuple[int, str], tuple[Any, Any]] = {}

_POSITIONAL = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)


def _set_attr(obj: Any, name: str, value: Any) -> None:
    key = (id(obj), name)
    if key not in _saved:
        # For classes, save the raw __dict__ entry so restoring is exact.
        _saved[key] = (obj, vars(obj)[name] if isinstance(obj, type) else getattr(obj, name))
    setattr(obj, name, value)


def _override(owner: type, name: str, **defaults: Any) -> None:
    if name not in vars(owner):
        raise TypeError(f'{owner.__name__} does not define {name} itself')
    original = getattr(owner, name)
    params = inspect.signature(original).parameters
    takes_kwargs = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
    unknown = [k for k in defaults if k not in params and not takes_kwargs]
    if unknown:
        raise TypeError(f'{owner.__name__}.{name} has no parameter(s) {unknown}')
    index = {n: i for i, n in enumerate(n for n, p in params.items() if p.kind in _POSITIONAL)}

    @functools.wraps(original)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        for key, value in defaults.items():
            i = index.get(key)
            if i is not None and i < len(args):
                if isinstance(value, dict) and isinstance(args[i], dict):
                    args = (*args[:i], {**value, **args[i]}, *args[i + 1 :])
            elif key in kwargs:
                if isinstance(value, dict) and (
                    kwargs[key] is None or isinstance(kwargs[key], dict)
                ):
                    kwargs[key] = {**value, **(kwargs[key] or {})}
            else:
                kwargs[key] = value
        return original(*args, **kwargs)

    _set_attr(owner, name, wrapper)


def _set_default(cls: type, **defaults: Any) -> None:
    _override(cls, '__init__', **defaults)


def _restore() -> None:
    for (_, name), (obj, value) in _saved.items():
        setattr(obj, name, value)
    _saved.clear()


def _apply(theme: Theme) -> None:
    c = theme.colors
    ty = theme.typography
    sh = theme.shapes
    sp = theme.spacing
    mo = theme.motion
    em = theme.emphasis
    ax = theme.axes

    # canvas
    _set_attr(m.config, 'background_color', c.bg)
    base = m.config.tex_template if ty.tex_template is None else ty.tex_template
    tex = base.copy()
    if ty.tex_preamble:
        tex.add_to_preamble(ty.tex_preamble)
    _set_attr(m.config, 'tex_template', tex)

    # base defaults
    _set_default(m.Mobject, color=c.fg)
    _set_default(
        m.VMobject,
        stroke_width=sh.stroke_width,
        cap_style=sh.cap_style,
        joint_type=sh.joint_type,
    )
    _set_default(OpenGLMobject, color=c.fg)
    _set_default(OpenGLVMobject, stroke_width=sh.stroke_width, joint_type=sh.joint_type)

    # shapes: closed shapes use primary; open curves (Line, Arc, ...) inherit fg.
    for cls in (m.Circle, m.Rectangle, m.Polygram, m.Annulus, m.AnnularSector):
        _set_default(cls, color=c.primary)
    _set_default(m.RoundedRectangle, corner_radius=sh.corner_radius)
    _set_default(m.Dot, color=c.fg, radius=sh.dot_radius)
    _set_default(m.Dot3D, color=c.fg)
    _set_default(m.DashedLine, dash_length=sh.dash_length, dashed_ratio=sh.dashed_ratio)
    # No color: DashedVMobject copies the style of the mobject it dashes.
    _set_default(m.DashedVMobject, dashed_ratio=sh.dashed_ratio)
    _set_default(m.Cross, stroke_color=c.negative, stroke_width=sh.stroke_width_thick)
    _set_default(m.BackgroundRectangle, color=c.surface, fill_opacity=c.surface_opacity)
    _set_default(
        m.SurroundingRectangle,
        color=c.highlight,
        buff=sp.buff_small,
        corner_radius=sh.corner_radius,
    )

    # arrows
    _set_default(
        m.Arrow,
        stroke_width=theme.arrow.stroke_width,
        buff=sp.buff,
        tip_shape=theme.arrow.tip_shape,
        tip_length=theme.arrow.tip_length,
    )
    for cls in (m.CurvedArrow, m.CurvedDoubleArrow):
        _set_default(cls, tip_shape=theme.arrow.tip_shape)
    _set_default(m.TipableVMobject, tip_length=theme.arrow.tip_length)
    _override(m.TipableVMobject, 'add_tip', tip_shape=theme.arrow.tip_shape)

    # text
    text = {
        'color': c.fg,
        'font': ty.font,
        'font_size': ty.size_body,
        'weight': ty.weight_body,
        'line_spacing': ty.line_spacing,
    }
    for cls in (m.Text, m.MarkupText, m.Paragraph):
        _set_default(cls, **text)
    _set_default(m.Tex, color=c.fg, font_size=ty.size_body, tex_template=tex)
    _set_default(m.MathTex, color=c.fg, font_size=ty.size_math, tex_template=tex)
    _set_default(m.Typst, color=c.fg, font_size=ty.size_body)
    _set_default(m.DecimalNumber, color=c.fg, font_size=ty.size_body)

    # code
    _set_attr(
        m.Code,
        'default_paragraph_config',
        {**m.Code.default_paragraph_config, 'font': ty.font_mono, 'font_size': ty.size_code},
    )
    background = {**m.Code.default_background_config, 'stroke_color': c.border}
    if theme.code.bg is not None:
        background['fill_color'] = theme.code.bg
    _set_attr(m.Code, 'default_background_config', background)
    _set_default(
        m.Code,
        formatter_style=theme.code.formatter_style,
        background=theme.code.frame,
        tab_width=theme.code.tab_width,
        add_line_numbers=theme.code.line_numbers,
    )

    # axes, planes, plots
    _set_default(
        m.NumberLine,
        color=ax.axis_color,
        stroke_width=ax.axis_width,
        tick_size=ax.tick_size,
        font_size=ty.size_label,
        tip_shape=theme.arrow.tip_shape,
        tip_width=theme.arrow.tip_length,
        tip_height=theme.arrow.tip_length,
    )
    _set_default(m.Axes, tips=ax.include_tips)
    grid = {
        'stroke_color': ax.grid_color,
        'stroke_width': ax.grid_width,
        'stroke_opacity': ax.grid_opacity,
    }
    for cls in (m.NumberPlane, m.PolarPlane):
        _set_default(cls, background_line_style=grid)
    _set_default(m.ParametricFunction, color=theme.series_color(0), stroke_width=ax.plot_width)
    _set_default(m.FunctionGraph, color=theme.series_color(0))
    _set_default(
        m.BarChart,
        bar_colors=[col.to_hex() for col in theme.palette.series],  # typed as hex strings
        bar_fill_opacity=sh.fill_opacity,
    )
    for cls in (m.ArrowVectorField, m.StreamLines):
        _set_default(cls, colors=list(theme.palette.sequential))

    _override(m.CoordinateSystem, 'get_area', opacity=ax.area_opacity)

    for cls in (m.Mobject, OpenGLMobject):
        _override(cls, 'to_edge', buff=sp.edge_buff)
        _override(cls, 'to_corner', buff=sp.edge_buff)

    # tables, matrices
    tb = theme.table
    _set_default(
        m.Table,
        h_buff=tb.h_buff,
        v_buff=tb.v_buff,
        include_outer_lines=tb.include_outer_lines,
        entries_background_color=c.surface,
        background_rectangle_color=c.surface,
        line_config={'color': c.border, 'stroke_width': tb.line_width},
    )
    _set_default(m.Matrix, h_buff=tb.h_buff, v_buff=tb.v_buff)

    # 3D
    td = theme.three_d
    _set_default(
        m.Surface,
        checkerboard_colors=list(td.checkerboard_colors),
        fill_opacity=td.fill_opacity,
        stroke_color=c.border,
        stroke_width=td.stroke_width,
    )
    _set_default(m.Cube, fill_color=c.primary)

    # emphasis
    _set_default(m.Indicate, color=c.highlight, scale_factor=em.scale_factor)
    _set_default(m.Circumscribe, color=c.highlight, buff=sp.buff_small)
    _set_default(m.Flash, color=c.highlight)
    _set_default(m.FocusOn, color=c.fg_subtle, opacity=em.focus_opacity)

    # motion
    _set_default(m.Animation, run_time=mo.run_time, rate_func=mo.rate_func)
    _set_default(m.LaggedStart, lag_ratio=mo.lag_ratio)
    # Write and Wait pick their own run_time, so they ignore mo.run_time.


# The active theme is the innermost `with theme:` block, else the set_theme() base.
_base: Theme | None = None
_stack: list[Theme] = []


def _active() -> Theme | None:
    return _stack[-1] if _stack else _base


def _sync() -> None:
    _restore()
    theme = _active()
    if theme is not None:
        try:
            _apply(theme)
        except BaseException:
            _restore()
            raise


def _push(theme: Theme) -> None:
    _stack.append(theme)
    try:
        _sync()
    except BaseException:
        _stack.pop()
        _sync()
        raise


def _pop(theme: Theme) -> None:
    # `with` blocks exit in reverse order, so remove the last occurrence of theme.
    i = len(_stack) - 1 - _stack[::-1].index(theme)
    del _stack[i]
    _sync()


def set_theme(theme: Theme | None) -> None:
    global _base
    previous, _base = _base, theme
    try:
        if theme is not None and _stack:
            # A `with` block's theme is on top, so _sync() would not apply this
            # theme. Instead, we try it manually here so a failure raises here
            # rather than when the block exits.
            _restore()
            _apply(theme)
        _sync()
    except BaseException:
        _base = previous
        _sync()
        raise


def reset_theme() -> None:
    global _base
    _base = None
    _stack.clear()
    _sync()


def current_theme() -> Theme:
    theme = _active()
    if theme is None:
        raise LookupError('No theme is active; use `with theme:` or set_theme(theme) first')
    return theme


class ThemedScene(m.Scene):
    theme: ClassVar[Theme]

    def setup(self) -> None:
        super().setup()
        if isinstance(self.renderer, OpenGLRenderer):
            self.renderer.background_color = self.theme.colors.bg
        elif isinstance(self.camera, m.Camera):
            self.camera.background_color = self.theme.colors.bg

    def wait(
        self,
        duration: float | None = None,
        stop_condition: Callable[[], bool] | None = None,
        frozen_frame: bool | None = None,
    ) -> None:
        if duration is None:
            duration = self.theme.motion.pause
        super().wait(duration, stop_condition=stop_condition, frozen_frame=frozen_frame)

    def pause(self, duration: float | None = None) -> None:
        # Scene.pause always passes a duration to wait(), so override it as well.
        if duration is None:
            duration = self.theme.motion.pause
        super().pause(duration)


# Applying the theme in Manager.render() covers every way a ThemedScene can be
# rendered. It is patched once at import.
_manager_render = Manager.render


@functools.wraps(_manager_render)
def _themed_manager_render(self: Manager[Any], preview: bool = False) -> bool:
    if isinstance(self.scene, ThemedScene):
        with self.scene.theme:
            return _manager_render(self, preview)
    return _manager_render(self, preview)


Manager.render = _themed_manager_render  # ty: ignore[invalid-assignment]
