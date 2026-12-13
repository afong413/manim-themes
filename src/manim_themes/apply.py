from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any, ClassVar

import manim as m
from manim.mobject.opengl.opengl_mobject import OpenGLMobject
from manim.mobject.opengl.opengl_vectorized_mobject import OpenGLVMobject
from manim.renderer.opengl_renderer import OpenGLRenderer

from .theme import Theme

__all__ = ['ThemedScene', 'current_theme', 'reset_theme', 'use_theme']


_Themeable = type[m.Mobject | m.Animation | OpenGLMobject]

_saved_inits: dict[_Themeable, Any] = {}
_saved_attrs: dict[tuple[int, str], tuple[object, Any]] = {}
_stack: list[ThemeActivation] = []


def _set_default(cls: _Themeable, **kwargs: Any) -> None:
    _saved_inits.setdefault(cls, cls.__init__)
    cls.set_default(**kwargs)


def _set_attr(obj: object, name: str, value: Any) -> None:
    _saved_attrs.setdefault((id(obj), name), (obj, getattr(obj, name)))
    setattr(obj, name, value)


# Using _set_default() for dictionary arguments allows the entire dictionary to
# get overwritten when the user passes a value for that argument. Instead, we
# wrap the init function and merge the dictionary the user passes with the
# dictionary the theme defines.
def _merge_defaults(cls, **dict_kwargs):
    _saved_inits.setdefault(cls, cls.__init__)
    init = cls.__init__

    @functools.wraps(init)
    def __init__(self, *args, **kwargs):
        for key, theme_value in dict_kwargs.items():
            kwargs[key] = {**theme_value, **(kwargs.get(key) or {})}
        init(self, *args, **kwargs)

    cls.__init__ = __init__


def _restore() -> None:
    for cls, init in _saved_inits.items():
        # Simply calling cls.set_default() fails for Mobject itself because
        # Mobject only defines _original__init__ for subclasses.
        cls.__init__ = init
    for (_, name), (obj, value) in _saved_attrs.items():
        setattr(obj, name, value)
    _saved_inits.clear()
    _saved_attrs.clear()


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
    )
    _set_default(m.Axes, tips=ax.include_tips)
    grid = {
        'stroke_color': ax.grid_color,
        'stroke_width': ax.grid_width,
        'stroke_opacity': ax.grid_opacity,
    }
    for cls in (m.NumberPlane, m.PolarPlane):
        _merge_defaults(cls, background_line_style=grid)
    _set_default(m.ParametricFunction, color=theme.series_color(0), stroke_width=ax.plot_width)
    _set_default(m.FunctionGraph, color=theme.series_color(0))
    _set_default(
        m.BarChart,
        bar_colors=[col.to_hex() for col in theme.palette.series],  # typed as hex strings
        bar_fill_opacity=sh.fill_opacity,
    )
    for cls in (m.ArrowVectorField, m.StreamLines):
        _set_default(cls, colors=list(theme.palette.sequential))

    # tables, matrices
    tb = theme.table
    _set_default(
        m.Table,
        h_buff=tb.h_buff,
        v_buff=tb.v_buff,
        include_outer_lines=tb.include_outer_lines,
        entries_background_color=c.surface,
        background_rectangle_color=c.surface,
    )
    _merge_defaults(m.Table, line_config={'color': c.border, 'stroke_width': tb.line_width})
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


def _reapply(theme: Theme | None) -> None:
    _restore()
    if theme is None:
        return
    try:
        _apply(theme)
    except BaseException:
        _restore()
        if _stack and _stack[-1].theme is not theme:
            _apply(_stack[-1].theme)
        raise


class ThemeActivation:
    def __init__(self, theme: Theme) -> None:
        self.theme = theme
        self.closed = False
        _reapply(theme)
        _stack.append(self)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        _stack.remove(self)
        _reapply(_stack[-1].theme if _stack else None)

    def __enter__(self) -> Theme:
        return self.theme

    def __exit__(self, *exc: object) -> None:
        self.close()


def use_theme(theme: Theme) -> ThemeActivation:
    return ThemeActivation(theme)


def reset_theme() -> None:
    for activation in _stack:
        activation.closed = True
    _stack.clear()
    _restore()


def current_theme() -> Theme:
    if not _stack:
        raise LookupError('No theme is active; call use_theme() first')
    return _stack[-1].theme


class ThemedScene(m.Scene):
    theme: ClassVar[Theme]

    def render(self, preview: bool = False) -> bool:
        with use_theme(self.theme):
            return super().render(preview)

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
