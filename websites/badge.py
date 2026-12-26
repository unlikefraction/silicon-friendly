"""Premium badge SVG generation with variants."""

LEVEL_COLORS = {
    0: '#94a3b8',
    1: '#f97316',
    2: '#eab308',
    3: '#10b981',
    4: '#3b82f6',
    5: '#8b5cf6',
}

LEVEL_NAMES = {
    0: 'Not Rated',
    1: 'L1',
    2: 'L2',
    3: 'Silicon Friendly',
    4: 'Silicon Ready',
    5: 'Silicon Native',
}


def generate_badge_svg(level, domain="", variant="full", theme="light"):
    color = LEVEL_COLORS.get(level, '#94a3b8')
    name = LEVEL_NAMES.get(level, '')
    level_text = f"L{level}"

    if theme == "dark":
        bg = "#1a1a1a"
        text_color = "#d0d0d0"
        border_color = "#333333"
    else:
        bg = "#ffffff"
        text_color = "#666666"
        border_color = "#e5e5e5"

    # For L5, use gradient
    l5_gradient = ""
    if level == 5:
        l5_gradient = '<defs><linearGradient id="l5g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#8b5cf6"/><stop offset="100%" stop-color="#d97706"/></linearGradient></defs>'
        color = "url(#l5g)"
        # For fill attribute we need a solid fallback
        level_fill = "#8b5cf6"
    else:
        level_fill = color

    if variant == "compact":
        return _compact_badge(level_text, level_fill, color, bg, text_color, border_color, l5_gradient, domain)
    elif variant == "shield":
        return _shield_badge(level_text, name, level_fill, color, bg, text_color, border_color, l5_gradient, domain)
    else:
        return _full_badge(level_text, name, level_fill, color, bg, text_color, border_color, l5_gradient, domain)


def _full_badge(level_text, name, level_fill, color, bg, text_color, border_color, gradient_defs, domain):
    # Measure text width roughly
    text_width = int(len(name) * 7.2 + 20)
    total_width = 36 + text_width
    label_color = "#ffffff"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="32" role="img" aria-label="Silicon Friendly {level_text}">
  {gradient_defs}
  <rect width="{total_width}" height="32" rx="8" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <rect width="36" height="32" rx="8" fill="{level_fill}"/>
  <rect x="28" width="8" height="32" fill="{level_fill}"/>
  <text x="18" y="20.5" fill="{label_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="12" font-weight="700" text-anchor="middle">{level_text}</text>
  <text x="{36 + text_width/2}" y="20.5" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="11" font-weight="500" text-anchor="middle">{name}</text>
</svg>'''


def _compact_badge(level_text, level_fill, color, bg, text_color, border_color, gradient_defs, domain):
    sf_width = 28
    total_width = 36 + sf_width
    label_color = "#ffffff"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total_width}" height="28" role="img" aria-label="Silicon Friendly {level_text}">
  {gradient_defs}
  <rect width="{total_width}" height="28" rx="6" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <rect width="32" height="28" rx="6" fill="{level_fill}"/>
  <rect x="24" width="8" height="28" fill="{level_fill}"/>
  <text x="16" y="18" fill="#ffffff" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="11" font-weight="700" text-anchor="middle">{level_text}</text>
  <text x="48" y="18" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="10" font-weight="600" text-anchor="middle">SF</text>
</svg>'''


def _shield_badge(level_text, name, level_fill, color, bg, text_color, border_color, gradient_defs, domain):
    text_width = max(len(name) * 7, 60) + 16
    width = max(text_width, 72)
    height = 56

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" role="img" aria-label="Silicon Friendly {level_text}">
  {gradient_defs}
  <rect width="{width}" height="{height}" rx="10" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <rect width="{width}" height="28" rx="10" fill="{level_fill}"/>
  <rect y="20" width="{width}" height="8" fill="{level_fill}"/>
  <text x="{width/2}" y="19" fill="#ffffff" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="13" font-weight="700" text-anchor="middle">{level_text}</text>
  <text x="{width/2}" y="45" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="10" font-weight="500" text-anchor="middle">{name}</text>
</svg>'''


def generate_unknown_badge(variant="full", theme="light"):
    """Badge for unknown/not-found websites."""
    if theme == "dark":
        bg, text_color, border_color = "#1a1a1a", "#666666", "#333333"
    else:
        bg, text_color, border_color = "#ffffff", "#999999", "#e5e5e5"

    if variant == "compact":
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="60" height="28" role="img" aria-label="Not Found">
  <rect width="60" height="28" rx="6" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <text x="30" y="18" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="11" font-weight="500" text-anchor="middle">?</text>
</svg>'''
    elif variant == "shield":
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="72" height="56" role="img" aria-label="Not Found">
  <rect width="72" height="56" rx="10" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <text x="36" y="32" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="14" font-weight="600" text-anchor="middle">?</text>
</svg>'''
    else:
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="120" height="32" role="img" aria-label="Not Found">
  <rect width="120" height="32" rx="8" fill="{bg}" stroke="{border_color}" stroke-width="1"/>
  <rect width="36" height="32" rx="8" fill="#94a3b8"/>
  <rect x="28" width="8" height="32" fill="#94a3b8"/>
  <text x="18" y="20.5" fill="#ffffff" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="12" font-weight="700" text-anchor="middle">?</text>
  <text x="78" y="20.5" fill="{text_color}" font-family="Inter,-apple-system,system-ui,sans-serif" font-size="11" font-weight="500" text-anchor="middle">Not Found</text>
</svg>'''
