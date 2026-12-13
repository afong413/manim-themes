from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, Literal, Self, TypeVar

from attrs import Attribute, evolve, field, frozen
from attrs import validators as v
from manim import (
    BOLD,
    BOOK,
    DEFAULT_ARROW_TIP_LENGTH,
    DEFAULT_DASH_LENGTH,
    DEFAULT_DOT_RADIUS,
    DEFAULT_MOBJECT_TO_EDGE_BUFFER,
    DEFAULT_STROKE_WIDTH,
    HEAVY,
    LIGHT,
    MED_LARGE_BUFF,
    MED_SMALL_BUFF,
    MEDIUM,
    NORMAL,
    SEMIBOLD,
    SEMILIGHT,
    SMALL_BUFF,
    THIN,
    ULTRABOLD,
    ULTRAHEAVY,
    ULTRALIGHT,
    ArrowTip,
    ArrowTriangleFilledTip,
    CapStyleType,
    LineJointType,
    ManimColor,
    ParsableManimColor,
    TexTemplate,
    smooth,
)

if TYPE_CHECKING:
    from pygments.style import Style

__all__ = [
    'ArrowStyle',
    'AxesStyle',
    'CodeStyle',
    'Colors',
    'Emphasis',
    'Motion',
    'Palette',
    'Shapes',
    'Spacing',
    'TableStyle',
    'Theme',
    'ThreeDStyle',
    'Typography',
    'UnresolvedError',
]


class UnresolvedError(RuntimeError):
    pass


def _color(value: ParsableManimColor) -> ManimColor:
    return ManimColor(value)


def _colors(value: Iterable[ParsableManimColor]) -> tuple[ManimColor, ...]:
    # Reject single colors here for clearer error messages
    if isinstance(value, str) or not isinstance(value, Iterable):
        raise TypeError(
            f'expected a sequence of colors, e.g. ["#FF0000", BLUE], got a single color {value!r}'
        )
    return tuple(_color(c) for c in value)


def _opt_color(value: ParsableManimColor | None) -> ManimColor | None:
    return None if value is None else _color(value)


def _opt_colors(value: Iterable[ParsableManimColor] | None) -> tuple[ManimColor, ...] | None:
    return None if value is None else _colors(value)


def _n_colors(value: Iterable[ParsableManimColor], n: int, what: str) -> tuple[ManimColor, ...]:
    colors = _colors(value)
    if len(colors) != n:
        raise ValueError(f'{what} needs exactly {n} colors, got {len(colors)}')
    return colors


def _diverging_colors(
    value: Iterable[ParsableManimColor] | None,
) -> tuple[ManimColor, ManimColor, ManimColor] | None:
    if value is None:
        return None
    low, mid, high = _n_colors(value, 3, 'diverging')
    return (low, mid, high)


def _checkerboard_colors(
    value: Iterable[ParsableManimColor] | None,
) -> tuple[ManimColor, ManimColor] | None:
    if value is None:
        return None
    first, second = _n_colors(value, 2, 'checkerboard_colors')
    return (first, second)


_unit = [v.ge(0.0), v.le(1.0)]
_positive = v.gt(0.0)
_non_negative = v.ge(0.0)
_opt_non_negative = v.optional(_non_negative)

_WEIGHTS = frozenset(
    {
        THIN,
        ULTRALIGHT,
        LIGHT,
        SEMILIGHT,
        BOOK,
        NORMAL,
        MEDIUM,
        SEMIBOLD,
        BOLD,
        ULTRABOLD,
        HEAVY,
        ULTRAHEAVY,
    }
)
_weight = v.in_(_WEIGHTS)


def _line_spacing(_inst: Any, attr: Attribute[float], value: float) -> None:
    if value != -1 and value <= 0:
        raise ValueError(f'{attr.name} must be -1 (automatic) or > 0, got {value}')


def _arrow_tip_class(_inst: Any, attr: Attribute[type[ArrowTip]], value: type[ArrowTip]) -> None:
    if not (isinstance(value, type) and issubclass(value, ArrowTip)):
        raise TypeError(f'{attr.name} must be an ArrowTip subclass, not {value!r}')


def _relative_luminance(color: ManimColor) -> float:
    def linear(channel: float) -> float:
        if channel <= 0.04045:
            return channel / 12.92
        return float(((channel + 0.055) / 1.055) ** 2.4)

    r, g, b = (float(x) for x in color.to_rgb())
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


_T = TypeVar('_T')


def _resolved(value: _T | None, name: str) -> _T:
    if value is None:
        raise UnresolvedError(f'{name} is unresolved; define it or build it through Theme')
    return value


def _or(value: _T | None, fallback: _T) -> _T:
    return fallback if value is None else value


@frozen(kw_only=True)
class Colors:
    bg: ManimColor = field(converter=_color)
    surface: ManimColor = field(converter=_color)
    surface_opacity: float = field(default=0.75, validator=_unit)
    border: ManimColor = field(converter=_color)
    fg: ManimColor = field(converter=_color)
    fg_muted: ManimColor = field(converter=_color)
    fg_subtle: ManimColor = field(converter=_color)
    primary: ManimColor = field(converter=_color)
    secondary: ManimColor = field(converter=_color)
    highlight: ManimColor = field(converter=_color)
    positive: ManimColor = field(converter=_color)
    negative: ManimColor = field(converter=_color)
    warning: ManimColor = field(converter=_color)


@frozen(kw_only=True)
class Palette:
    series: tuple[ManimColor, ...] = field(converter=_colors, validator=v.min_len(2))
    _sequential: tuple[ManimColor, ...] | None = field(
        default=None, converter=_opt_colors, validator=v.optional(v.min_len(2)), alias='sequential'
    )
    _diverging: tuple[ManimColor, ManimColor, ManimColor] | None = field(
        default=None, converter=_diverging_colors, alias='diverging'
    )

    @property
    def sequential(self) -> tuple[ManimColor, ...]:
        return _resolved(self._sequential, 'Palette.sequential')

    @property
    def diverging(self) -> tuple[ManimColor, ManimColor, ManimColor]:
        return _resolved(self._diverging, 'Palette.diverging')


@frozen(kw_only=True)
class Typography:
    font: str = ''
    font_mono: str = 'Monospace'
    # Strongly prefer tex_preamble over tex_template whenever possible.
    # tex_template overwrites any user-defined template and is unnecessary in
    # most cases.
    tex_preamble: str = ''
    tex_template: TexTemplate | None = field(
        default=None, validator=v.optional(v.instance_of(TexTemplate)), hash=False
    )
    line_spacing: float = field(default=-1.0, validator=_line_spacing)
    size_title: float = field(default=60.0, validator=_positive)
    size_heading: float = field(default=44.0, validator=_positive)
    size_body: float = field(default=36.0, validator=_positive)
    size_caption: float = field(default=28.0, validator=_positive)
    size_label: float = field(default=24.0, validator=_positive)
    size_math: float = field(default=40.0, validator=_positive)
    size_code: float = field(default=24.0, validator=_positive)
    weight_title: str = field(default=BOLD, validator=_weight)
    weight_heading: str = field(default=SEMIBOLD, validator=_weight)
    weight_body: str = field(default=NORMAL, validator=_weight)


@frozen(kw_only=True)
class Shapes:
    stroke_width: float = field(default=float(DEFAULT_STROKE_WIDTH), validator=_non_negative)
    stroke_width_thin: float = field(default=2.0, validator=_non_negative)
    stroke_width_thick: float = field(default=6.0, validator=_non_negative)
    fill_opacity: float = field(default=1.0, validator=_unit)
    fill_opacity_soft: float = field(default=0.25, validator=_unit)
    corner_radius: float = field(default=0.2, validator=_non_negative)
    dot_radius: float = field(default=DEFAULT_DOT_RADIUS, validator=_positive)
    dash_length: float = field(default=DEFAULT_DASH_LENGTH, validator=_positive)
    dashed_ratio: float = field(default=0.5, validator=_unit)
    cap_style: CapStyleType = field(
        default=CapStyleType.AUTO, validator=v.instance_of(CapStyleType)
    )
    joint_type: LineJointType = field(
        default=LineJointType.AUTO, validator=v.instance_of(LineJointType)
    )


@frozen(kw_only=True)
class Spacing:
    buff: float = field(default=MED_SMALL_BUFF, validator=_non_negative)
    buff_small: float = field(default=SMALL_BUFF, validator=_non_negative)
    buff_large: float = field(default=MED_LARGE_BUFF, validator=_non_negative)
    edge_buff: float = field(default=DEFAULT_MOBJECT_TO_EDGE_BUFFER, validator=_non_negative)


@frozen(kw_only=True)
class Motion:
    run_time: float = field(default=1.0, validator=_positive)
    run_time_fast: float = field(default=0.5, validator=_positive)
    run_time_slow: float = field(default=2.0, validator=_positive)
    rate_func: Callable[[float], float] = field(default=smooth, validator=v.is_callable())
    lag_ratio: float = field(default=0.1, validator=_unit)
    pause: float = field(default=1.0, validator=_non_negative)


@frozen(kw_only=True)
class Emphasis:
    scale_factor: float = field(default=1.2, validator=_positive)
    dim_opacity: float = field(default=0.3, validator=_unit)
    focus_opacity: float = field(default=0.2, validator=_unit)


@frozen(kw_only=True)
class AxesStyle:
    _axis_color: ManimColor | None = field(default=None, converter=_opt_color, alias='axis_color')
    axis_width: float = field(default=2.0, validator=_non_negative)
    tick_size: float = field(default=0.1, validator=_positive)
    include_tips: bool = True
    _grid_color: ManimColor | None = field(default=None, converter=_opt_color, alias='grid_color')
    grid_width: float = field(default=1.0, validator=_non_negative)
    grid_opacity: float = field(default=0.4, validator=_unit)
    _plot_width: float | None = field(default=None, validator=_opt_non_negative, alias='plot_width')
    area_opacity: float = field(default=0.3, validator=_unit)

    @property
    def axis_color(self) -> ManimColor:
        return _resolved(self._axis_color, 'AxesStyle.axis_color')

    @property
    def grid_color(self) -> ManimColor:
        return _resolved(self._grid_color, 'AxesStyle.grid_color')

    @property
    def plot_width(self) -> float:
        return _resolved(self._plot_width, 'AxesStyle.plot_width')


@frozen(kw_only=True)
class ArrowStyle:
    tip_shape: type[ArrowTip] = field(default=ArrowTriangleFilledTip, validator=_arrow_tip_class)
    tip_length: float = field(default=DEFAULT_ARROW_TIP_LENGTH, validator=_positive)
    _stroke_width: float | None = field(
        default=None, validator=_opt_non_negative, alias='stroke_width'
    )

    @property
    def stroke_width(self) -> float:
        return _resolved(self._stroke_width, 'ArrowStyle.stroke_width')


@frozen(kw_only=True)
class CodeStyle:
    _formatter_style: str | type[Style] | None = field(default=None, alias='formatter_style')
    bg: ManimColor | None = field(default=None, converter=_opt_color)
    frame: Literal['rectangle', 'window'] = field(
        default='rectangle', validator=v.in_(('rectangle', 'window'))
    )
    tab_width: int = field(default=4, validator=[v.instance_of(int), v.ge(1)])
    line_numbers: bool = False

    @property
    def formatter_style(self) -> str | type[Style]:
        return _resolved(self._formatter_style, 'CodeStyle.formatter_style')


@frozen(kw_only=True)
class TableStyle:
    line_width: float = field(default=1.0, validator=_non_negative)
    h_buff: float = field(default=1.3, validator=_non_negative)
    v_buff: float = field(default=0.8, validator=_non_negative)
    include_outer_lines: bool = False


@frozen(kw_only=True)
class ThreeDStyle:
    _checkerboard_colors: tuple[ManimColor, ManimColor] | None = field(
        default=None, converter=_checkerboard_colors, alias='checkerboard_colors'
    )
    fill_opacity: float = field(default=1.0, validator=_unit)
    stroke_width: float = field(default=0.5, validator=_non_negative)

    @property
    def checkerboard_colors(self) -> tuple[ManimColor, ManimColor]:
        return _resolved(self._checkerboard_colors, 'ThreeDStyle.checkerboard_colors')


@frozen(kw_only=True)
class Theme:
    name: str
    colors: Colors
    _palette: Palette = field(alias='palette')
    typography: Typography = field(factory=Typography)
    shapes: Shapes = field(factory=Shapes)
    spacing: Spacing = field(factory=Spacing)
    motion: Motion = field(factory=Motion)
    emphasis: Emphasis = field(factory=Emphasis)
    _axes: AxesStyle = field(factory=AxesStyle, alias='axes')
    _arrow: ArrowStyle = field(factory=ArrowStyle, alias='arrow')
    _code: CodeStyle = field(factory=CodeStyle, alias='code')
    table: TableStyle = field(factory=TableStyle)
    _three_d: ThreeDStyle = field(factory=ThreeDStyle, alias='three_d')

    # Resolved here with fully new copies rather than simply editing individual
    # attributes to preserve which attributes were deliberately set and which
    # derived. Otherwise, a modified theme made with evolve() would be unable to
    # recognize what needs to be overwritten.
    palette: Palette = field(init=False, eq=False, repr=False)
    axes: AxesStyle = field(init=False, eq=False, repr=False)
    arrow: ArrowStyle = field(init=False, eq=False, repr=False)
    code: CodeStyle = field(init=False, eq=False, repr=False)
    three_d: ThreeDStyle = field(init=False, eq=False, repr=False)

    def __attrs_post_init__(self) -> None:
        c = self.colors
        set_ = object.__setattr__

        p = self._palette
        set_(
            self,
            'palette',
            evolve(
                p,
                sequential=_or(p._sequential, (c.fg_subtle, c.primary)),
                diverging=_or(p._diverging, (c.negative, c.surface, c.positive)),
            ),
        )
        ax = self._axes
        set_(
            self,
            'axes',
            evolve(
                ax,
                axis_color=_or(ax._axis_color, c.fg),
                grid_color=_or(ax._grid_color, c.border),
                plot_width=_or(ax._plot_width, self.shapes.stroke_width),
            ),
        )
        ar = self._arrow
        set_(
            self,
            'arrow',
            evolve(ar, stroke_width=_or(ar._stroke_width, self.shapes.stroke_width)),
        )
        co = self._code
        default_style = 'monokai' if self.is_dark else 'friendly'
        set_(
            self,
            'code',
            evolve(co, formatter_style=_or(co._formatter_style, default_style)),
        )
        td = self._three_d
        set_(
            self,
            'three_d',
            evolve(
                td,
                checkerboard_colors=_or(
                    td._checkerboard_colors,
                    (c.primary, c.primary.interpolate(c.bg, 0.35)),
                ),
            ),
        )

    def __enter__(self) -> Self:
        from .apply import _push  # apply.py imports this module

        _push(self)
        return self

    def __exit__(self, *exc: object) -> None:
        from .apply import _pop

        _pop(self)

    @property
    def is_dark(self) -> bool:
        return _relative_luminance(self.colors.bg) < 0.179

    def series_color(self, i: int) -> ManimColor:
        return self.palette.series[i % len(self.palette.series)]
