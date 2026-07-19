"""Icon geometry ported verbatim from the prototype's ``<symbol>`` sprite in
``index.html``. Each entry is the inner markup of one ``<symbol viewBox="0 0
24 24">`` — paths/circles/rects only, no wrapper — exactly as authored in
the prototype. :mod:`task_platform.ui.design.icons` wraps this markup in a
themed, colorable SVG document at render time.

Names match the prototype's ``i-*`` ids with the prefix dropped (e.g.
``i-grid`` -> ``"grid"``).

``logo`` is intentionally excluded: unlike every other icon (single-color,
``stroke=currentColor``), the prototype's logo mark is two-tone — a solid
badge with a cut-out cross in the surface color — and is rendered by the
dedicated :func:`task_platform.ui.design.icons.IconProvider.logo_mark`
instead of the generic single-color renderer.
"""

from __future__ import annotations

ICON_PATHS: dict[str, str] = {
    "grid": (
        '<rect x="3" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.5"/>'
    ),
    "layers": (
        '<path d="M12 3 2 8l10 5 10-5-10-5Z"/>'
        '<path d="M2 13l10 5 10-5"/>'
        '<path d="M2 18l10 5 10-5"/>'
    ),
    "user": (
        '<circle cx="12" cy="8" r="3.5"/>'
        '<path d="M4.5 20.5c1.4-4 4.2-6 7.5-6s6.1 2 7.5 6"/>'
    ),
    "braces": (
        '<path d="M8 3.5C6 3.5 5 4.6 5 6.5v3c0 1.4-.6 2.2-2 2.5 1.4.3 2 1.1 2 2.5v3c0 1.9 1 3 3 3"/>'
        '<path d="M16 3.5c2 0 3 1.1 3 3v3c0 1.4.6 2.2 2 2.5-1.4.3-2 1.1-2 2.5v3c0 1.9-1 3-3 3"/>'
    ),
    "tasks": (
        '<path d="M9 6h11M9 12h11M9 18h11"/>'
        '<path d="m4 6 1 1 2-2"/>'
        '<path d="m4 12 1 1 2-2"/>'
        '<path d="m4 18 1 1 2-2"/>'
    ),
    "sliders": (
        '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h13M21 18h-1"/>'
        '<circle cx="15" cy="6" r="2"/>'
        '<circle cx="7" cy="12" r="2"/>'
        '<circle cx="19" cy="18" r="2"/>'
    ),
    "search": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    "sun": (
        '<circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
        'M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'
    ),
    "moon": '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5Z"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "x": '<path d="m6 6 12 12M18 6 6 18"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "chevron-right": '<path d="m9 6 6 6-6 6"/>',
    "more": '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    "trash": (
        '<path d="M4 7h16"/>'
        '<path d="M9 7V4.5A1.5 1.5 0 0 1 10.5 3h3A1.5 1.5 0 0 1 15 4.5V7"/>'
        '<path d="M6 7l1 13.5A1.5 1.5 0 0 0 8.5 22h7a1.5 1.5 0 0 0 1.5-1.5L18 7"/>'
        '<path d="M10 11v7M14 11v7"/>'
    ),
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.5 2.5L16 9.5"/>',
    "alert": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 8v5"/>'
        '<circle cx="12" cy="16" r=".2" fill="currentColor" stroke-width="2.4"/>'
    ),
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "download": '<path d="M12 3v13"/><path d="m6 11 6 6 6-6"/><path d="M4 20h16"/>',
    "command": (
        '<path d="M8 4.5A2.5 2.5 0 1 1 10.5 7H7A2.5 2.5 0 1 1 4.5 4.5"/>'
        '<path d="M15.5 4.5A2.5 2.5 0 1 0 13 7v10a2.5 2.5 0 1 0 2.5 2.5"/>'
        '<path d="M4.5 15.5A2.5 2.5 0 1 0 7 18v-3.5H4.5"/>'
        '<path d="M20 8h-3.5v3.5H20A2.5 2.5 0 1 0 20 8Z"/>'
    ),
    "bell": '<path d="M6 10a6 6 0 0 1 12 0c0 4 1.5 5.5 1.5 5.5H4.5S6 14 6 10Z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    "panel": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M9.5 4v16"/>',
    "refresh": (
        '<path d="M20 11a8 8 0 0 0-14.6-4.6M4 4v5h5"/>'
        '<path d="M4 13a8 8 0 0 0 14.6 4.6M20 20v-5h-5"/>'
    ),
    "workspace-dot": '<circle cx="12" cy="12" r="5"/>',
    "import": '<path d="M4 4v16h16"/><path d="m8 14 4-4 3 3 5-6"/>',
    "play": '<path d="M7 5v14l12-7-12-7Z"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
    "copy": '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
    "empty": '<path d="M4 8h16l-1.5 11H5.5L4 8Z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
}
