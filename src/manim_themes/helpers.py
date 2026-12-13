from __future__ import annotations

from collections.abc import Callable
from typing import Any
from weakref import WeakKeyDictionary

import manim as m
from manim.mobject.opengl.opengl_vectorized_mobject import OpenGLVMobject

from .apply import current_theme

__all__ = ['body', 'caption', 'dim', 'heading', 'label', 'title', 'undim']


def title(text: str, **kwargs: Any) -> m.Text:
    t = current_theme().typography
    kwargs.setdefault('font_size', t.size_title)
    kwargs.setdefault('weight', t.weight_title)
    return m.Text(text, **kwargs)


def heading(text: str, **kwargs: Any) -> m.Text:
    t = current_theme().typography
    kwargs.setdefault('font_size', t.size_heading)
    kwargs.setdefault('weight', t.weight_heading)
    return m.Text(text, **kwargs)


def body(text: str, **kwargs: Any) -> m.Text:
    t = current_theme().typography
    kwargs.setdefault('font_size', t.size_body)
    kwargs.setdefault('weight', t.weight_body)
    return m.Text(text, **kwargs)


def caption(text: str, **kwargs: Any) -> m.Text:
    theme = current_theme()
    t = theme.typography
    kwargs.setdefault('font_size', t.size_caption)
    kwargs.setdefault('weight', t.weight_body)
    kwargs.setdefault('color', theme.colors.fg_muted)
    return m.Text(text, **kwargs)


def label(text: str, **kwargs: Any) -> m.Text:
    theme = current_theme()
    t = theme.typography
    kwargs.setdefault('font_size', t.size_label)
    kwargs.setdefault('weight', t.weight_body)
    kwargs.setdefault('color', theme.colors.fg_muted)
    return m.Text(text, **kwargs)


_undimmed: WeakKeyDictionary[m.VMobject | OpenGLVMobject, tuple[float, float]] = WeakKeyDictionary()

_Opacities = tuple[float, float]


def _get_opacities(mob: m.VMobject | OpenGLVMobject) -> _Opacities:
    return float(mob.get_fill_opacity()), float(mob.get_stroke_opacity())


def _set_opacities(mob: m.VMobject | OpenGLVMobject, fill: float, stroke: float) -> None:
    if isinstance(mob, OpenGLVMobject):
        mob.set_fill(opacity=fill, recurse=False)
        mob.set_stroke(opacity=stroke, recurse=False)
    else:
        mob.set_fill(opacity=fill, family=False)
        mob.set_stroke(opacity=stroke, family=False)


class _FadeOpacities(m.Animation):
    def __init__(
        self,
        mobject: m.Mobject,
        target: Callable[[m.VMobject | OpenGLVMobject], _Opacities | None],
        **kwargs: Any,
    ) -> None:
        self._target = target
        self._plan: list[tuple[m.VMobject | OpenGLVMobject, _Opacities, _Opacities]] = []
        super().__init__(mobject, **kwargs)

    def begin(self) -> None:
        self._plan = []
        for sub in self.mobject.family_members_with_points():
            # manim types self.mobject as OpenGLMobject regardless of renderer;
            # under Cario (the default) submobjects are VMobject at runtime
            if not isinstance(sub, (m.VMobject, OpenGLVMobject)):
                continue
            end = self._target(sub)
            if end is not None:
                self._plan.append((sub, _get_opacities(sub), end))
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        a = self.rate_func(alpha)
        for sub, (fill0, stroke0), (fill1, stroke1) in self._plan:
            _set_opacities(sub, m.interpolate(fill0, fill1, a), m.interpolate(stroke0, stroke1, a))


def dim(*mobjects: m.Mobject, **kwargs: Any) -> m.AnimationGroup:
    factor = current_theme().emphasis.dim_opacity

    def target(sub: m.VMobject | OpenGLVMobject) -> _Opacities:
        fill, stroke = _undimmed.setdefault(sub, _get_opacities(sub))
        return fill * factor, stroke * factor

    return m.AnimationGroup(*(_FadeOpacities(mob, target) for mob in mobjects), **kwargs)


def undim(*mobjects: m.Mobject, **kwargs: Any) -> m.AnimationGroup:
    def target(sub: m.VMobject | OpenGLVMobject) -> _Opacities | None:
        return _undimmed.pop(sub, None)

    return m.AnimationGroup(*(_FadeOpacities(mob, target) for mob in mobjects), **kwargs)
