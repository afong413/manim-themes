from __future__ import annotations

from typing import Any

import manim as m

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


def dim(*mobjects: m.Mobject) -> m.AnimationGroup:
    darkness = 1.0 - current_theme().emphasis.dim_opacity
    for mob in mobjects:
        mob.save_state()
        mob.generate_target().fade(darkness)
    return m.AnimationGroup(*(m.MoveToTarget(mob) for mob in mobjects))


def undim(*mobjects: m.Mobject) -> m.AnimationGroup:
    return m.AnimationGroup(*(m.Restore(mob) for mob in mobjects))
