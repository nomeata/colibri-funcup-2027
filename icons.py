# SVG icons for the achievements.
#
# Every page includes the sprite once (sprite()), and icons are then
# referenced with <use>. Tiered achievements are medals in the tier's metal,
# the others are badges in the group's color. Glyphs are drawn on a 32×32
# grid with strokes in currentColor.

from markupsafe import Markup, escape

import achievements

# Metal of the tiers: dark, base, highlight
TIER_COLORS = [
    ("#6e4523", "#b07a45", "#e2b98a"),  # Holz
    ("#86491a", "#cd7f32", "#f6c08c"),  # Bronze
    ("#6f7880", "#b9c0c7", "#f7f9fa"),  # Silber
    ("#8f6a00", "#e2b31c", "#fff3b0"),  # Gold
    ("#4f6496", "#b4c6ee", "#ffffff"),  # Platin
]
# Ribbon of untiered achievements
PLAIN_COLORS = ("#1b6e2f", "#2f9e48", "#8fdc9c")
GLYPHS = {
    "clock": '<circle cx="16" cy="16" r="8.5"/><path d="M16 10.5V16l3.5 2.5"/>',
    "altitude": '<path d="M5.5 24 12.5 13l4.5 6 2.5-3 5 8z"/><path d="M23 12V5m-2.75 2.75L23 5l2.75 2.75"/>',
    "gain": '<path d="m9 16.5 7-7 7 7M9 23.5l7-7 7 7"/>',
    "thermal": '<path d="M10 18.5a3.5 3.5 0 0 1 .3-7 5 5 0 0 1 9.4-1.2 4 4 0 0 1 2.3 8.2z"/>'
               '<path d="M16 27v-5.5m-2.5 2.5 2.5-2.5 2.5 2.5"/>',
    "line": '<circle cx="8.5" cy="23.5" r="1.6"/><path d="M10 22 24 8m-6.5 0H24v6.5"/>',
    "triangle": '<path d="M5.5 22.5h21l-7-10z"/><circle cx="5.5" cy="22.5" r="1"/><circle cx="26.5" cy="22.5" r="1"/><circle cx="19.5" cy="12.5" r="1"/>',
    "fai": '<path d="M16 6.5 25.5 23h-19z" fill="currentColor" fill-opacity=".3"/>',
    "turn-left": '<path d="M23 16a7 7 0 1 0-7 7"/><path d="m13 20 3 3-3 3"/>',
    "turn-right": '<g transform="matrix(-1 0 0 1 32 0)"><path d="M23 16a7 7 0 1 0-7 7"/><path d="m13 20 3 3-3 3"/></g>',
    "turn-both": '<path d="M16 16c-3-4.5-9.5-5.5-9.5 0s6.5 4.5 9.5 0 9.5-5.5 9.5 0-6.5 4.5-9.5 0z"/>',
    "lowsave": '<path d="M5 26.5h22" stroke-dasharray="2 2.5"/><path d="M7 6.5c1.5 11 4.5 15.5 8.5 15.5s7-4 8.5-13"/><path d="m21 10.5 3-3 2.5 3.3"/>',
    "elevator": '<rect x="9" y="5.5" width="14" height="21" rx="2"/><path d="M16 21.5v-11m-3.5 3.5 3.5-3.5 3.5 3.5"/>',
    "elevator-down": '<rect x="9" y="5.5" width="14" height="21" rx="2"/><path d="M16 10.5v11m-3.5-3.5 3.5 3.5 3.5-3.5"/>',
    "spiral": '<path d="M16 5.5c5.5 0 8.5 3 8 6.5-.5 3.8-6 5-10 3.3-3-1.3-2.7-5 .8-5.3 2.8-.2 3.6 2.2 1.7 3.3"/><path d="M16 19v7.5m-3-3 3 3 3-3"/>',
    "hike": '<path d="M10.5 5.5h6.5V14l6.5 3c2 .9 3 2.2 3 4.3V24H7v-3.5c1.7-1.3 3.5-3.3 3.5-6.5z"/><path d="M12.5 10h4.5m-4.5 3.5h4.5M7 20.5h19.5"/>',
    "camera": '<rect x="5.5" y="11" width="21" height="13.5" rx="2.5"/><circle cx="16" cy="17.5" r="4"/><path d="M12 11l1.5-3h5l1.5 3"/>',
    "gondola": '<path d="m4 7 24 4M16 9v4"/><rect x="10" y="13" width="12" height="11.5" rx="2"/><path d="M10 18h12"/>',
    "chapel": '<path d="M8.5 25.5v-10L16 9l7.5 6.5v10zM16 9V3.5m-2.5 2.5h5"/><path d="M14.5 25.5v-5a1.5 1.5 0 0 1 3 0v5"/>',
    "sunrise": '<path d="M5 22.5h22M10 22.5a6 6 0 0 1 12 0M16 9v3m-8.5 1.5 2 2m15-2-2 2M5.5 19H7m18 0h1.5"/>',
    "sun": '<circle cx="16" cy="16" r="5"/><path d="M16 5v3m0 16v3M5 16h3m16 0h3M8.2 8.2l2.1 2.1m11.4 11.4 2.1 2.1M8.2 23.8l2.1-2.1M21.7 10.3l2.1-2.1"/>',
    "moon": '<path d="M19 6.5a9.5 9.5 0 1 0 6.5 15A8 8 0 0 1 19 6.5z" fill="currentColor" fill-opacity=".3"/><path d="m23.5 6.5.8 1.8 1.8.8-1.8.8-.8 1.8-.8-1.8-1.8-.8 1.8-.8z" fill="currentColor"/>',
    "glider": '<path d="M4 11c5-3.5 19-3.5 24 0" stroke-width="3"/><path d="M6 11.5 16 21l10-9.5M16 21v3"/><path d="M5 27.5h22" stroke-dasharray="2 2.5"/>',
    "flag": '<path d="M9 27V5.5"/><path d="M9 6.5c4-2 7 2 11 0s4-1 4-1v9s-1 1-4 1-7-2-11 0" fill="currentColor" fill-opacity=".3"/>',
    "glide-far": '<path d="M3.5 9c4-2.8 11-2.8 15 0" stroke-width="2.6"/><path d="M5 9.5l6 6.5 6.5-6.5M11 16v2"/><path d="M14 22.5h13m-3.5-3.5 3.5 3.5-3.5 3.5"/>',
    "podium": '<path d="M5 26h22M12 26V16.5h8V26M5 26v-6h7m8 2.5h7V26"/><path d="m14.5 9.5 2-1.5v6"/>',
    "summit": '<path d="M3.5 27 13 18.5l3 3 3.5-4.5 9 10"/><path d="M7.5 7.5c4.5-3.5 12.5-3.5 17 0" stroke-width="3"/><path d="m8.5 8 7.5 6.5 7.5-6.5" stroke-width="1.4"/><circle cx="16" cy="15" r="1.8" fill="currentColor" stroke="none"/>',
    "axe": '<g transform="rotate(-35 16 16)"><path d="M14.5 4.5v23.5h-1"/><path d="M10 7.5h8c1.5-2.5 4-4 6.5-4-1.2 4-1.2 9.5 0 13.5-2.5 0-5-1.5-6.5-4h-8z" fill="currentColor"/></g>',
    "streak": '<rect x="4.5" y="8" width="23" height="18.5" rx="2.5"/><path d="M10 5.5V10m12-4.5V10"/><path d="M8 18.5h4v4H8zm6 0h4v4h-4zm6 0h4v4h-4z" fill="currentColor" stroke-width="1.2"/><path d="M8.5 14h15" stroke-width="2"/>',
    "bread": '<path d="M5 22.5c-1.5-4 0-9.5 5-11.5 4-1.6 8-1.6 12 0 5 2 6.5 7.5 5 11.5-.4 1.2-1.4 2-2.7 2H7.7c-1.3 0-2.3-.8-2.7-2z" fill="currentColor" fill-opacity=".3"/><path d="m10.5 15.5 2 4m3-5 2 4m3-3.5 2 4"/>',
    "calendar": '<rect x="5.5" y="8" width="21" height="18.5" rx="2.5"/><path d="M11 5.5V10m10-4.5V10"/>',
    "places": '<path d="M8 24.5c5 0 3-8.5 8-8.5s3-8.5 8-8.5" stroke-dasharray="2 2.5"/><circle cx="8" cy="24.5" r="2.3" fill="currentColor"/><circle cx="16" cy="16" r="2.3" fill="currentColor"/><circle cx="24" cy="7.5" r="2.3" fill="currentColor"/>',
    # places
    "place-schauinsland": '<path d="M4 25.5c4-5 8-7.5 12-7.5s8 2.5 12 7.5"/><path d="m14 18 1-11h2l1 11M13.5 7h5M16 7V4"/>',
    "place-kybfelsen": '<path d="M5 25 9.5 14l4-2.5 3.5 4 3.5-1.5L27 25z"/><path d="M13.5 11.5v-5m-2 2h4"/>',
    "place-wonnhalde": '<path d="M4.5 25.5h23"/><path d="m11 7-5.5 10.5h11zm0 10.5v8M21 11l-5 9.5h10zm0 9.5v5"/>',
    "place-rosskopf": '<path d="m16 14-1.2 12h2.4z"/><circle cx="16" cy="12.5" r="1.4"/><path d="M16 11V4m1.3 9.3 6 3.5m-8.6-3.5-6 3.5"/>',
    "place-muenster": '<path d="M16 3.5 19 13v13h-6V13zM13 19H8.5v7H13m6-7h4.5v7H19"/><path d="M16 14.5v3"/>',
    "place-feldberg": '<path d="M4 25.5c4-7 8-10 12-10s8 3 12 10"/><path d="M14.5 15.7V7.5h3v8.2M14 7.5h4"/>',
    "place-belchen": '<path d="M4 25.5c5-2 6-12.5 12-12.5s7 10.5 12 12.5"/><path d="M16 13V7m-2.2 2.2h4.4"/>',
    "place-blauen": '<path d="M4 25.5 12.5 15l3.5 3.5 3-3 9 10"/><path d="M19 15.5V5.5m-2.5 10 2.5-10 2.5 10m-4-4.5h3"/>',
    "place-schneeburg": '<path d="M9.5 26V10.5l2.5 2 2.5-3 2.5 3 2-2.5 1.5 1.5 2-1.5V26z"/><path d="M14 26v-4a2 2 0 0 1 4 0v4M14 15.5h1"/>',
    "place-notschrei": '<path d="M3.5 20c3-6.5 5.5-9 8.5-9s3 5 4 5 1-5 4-5 5.5 2.5 8.5 9"/><path d="m11.5 27 3-7m6 7-3-7"/>',
    "place-horben": '<path d="M5 26v-8.5l5-5 5 5V26M15 26v-6.5l6-5.5 6 5.5V26M4 26h24"/><path d="M8.5 26v-4h3v4"/>',
    # the hotel from above (its outline in OpenStreetMap)
    "place-luisenhoehe": '<path d="M22.8 22.5 21.3 23.4 18.3 25.0 15.7 26.1 13.3 27.0 11.3 27.4 10.0 27.5 8.7 27.3 7.7 27.0 6.5 26.1 5.6 25.1 5.1 24.1 4.8 23.0 4.7 21.8 4.8 20.6 5.2 18.8 5.7 17.7 6.2 16.6 6.6 16.0 8.3 13.8 9.4 12.0 10.2 10.6 10.9 8.9 11.4 7.4 11.5 6.9 13.9 6.4 14.3 5.3 17.6 4.5 16.8 6.6 18.0 8.2 16.9 10.2 14.1 14.0 10.6 17.6 9.2 19.3 8.6 20.4 8.6 21.7 9.2 22.6 10.1 23.2 11.6 23.5 13.3 23.3 15.5 22.4 18.2 21.1 20.8 19.6 21.4 20.2 22.6 19.5 23.4 18.8 27.3 18.8 26.5 19.5 22.8 22.5z" fill="currentColor" stroke-width="1.5"/>',
    "place-dreisamstadion": '<ellipse cx="16" cy="16.5" rx="12" ry="8"/><rect x="10" y="12.5" width="12" height="8" rx="1"/><path d="M16 12.5v8"/>',
    "place-stpeter": '<path d="M4.5 26h23M5.5 26V14h6v12m9 0V14h6v12"/><path d="M5 14c0-2.6 1.6-4.3 3.5-4.3S12 11.4 12 14zm15 0c0-2.6 1.6-4.3 3.5-4.3S27 11.4 27 14z" fill="currentColor"/><path d="M7.5 9.7V7.5h2v2.2m14-2.2v2.2m-1-2.2h2M8.5 7.5V5m15 2.5V5"/><path d="M11.5 19.5c2 0 2.5-3.5 4.5-5.5 2 2 2.5 5.5 4.5 5.5M14.5 26v-2.5a1.5 1.5 0 0 1 3 0V26"/>',
    "place-stmaergen": '<path d="M5 26h22M8.5 26V13h4.5v13m6 0V13h4.5v13M13 20l3-2.5 3 2.5"/><path d="M8 13c-2.2-1.6-1.6-4.6.6-6.2l2.15-1.3 2.15 1.3c2.2 1.6 2.8 4.6.6 6.2zm10.5 0c-2.2-1.6-1.6-4.6.6-6.2l2.15-1.3 2.15 1.3c2.2 1.6 2.8 4.6.6 6.2z" fill="currentColor"/><path d="M10.75 5.5V3m10.5 2.5V3"/>',
    "place-staufen": '<rect x="5.5" y="8" width="21" height="17.5" rx="1"/><path d="M5.5 14h6m7 0h8M5.5 20h4.5m8.5 0h8M11 8v6m10 0v6m-6 0v5.5"/><path d="m16.5 8-2.5 6 3.5 3-3 3.5 2 5"/>',
    "place-ravenna": '<path d="M3 11h26"/><path d="M4.5 26V11m23 15V11M4.5 26V18a3.8 3.8 0 0 1 7.6 0v8m0-8a3.9 3.9 0 0 1 7.8 0v8m0-8a3.8 3.8 0 0 1 7.6 0"/>',
    "place-sttrudpert": '<path d="M3.5 26h25M13 26V12h6v14M19 26V16.5h8.5V26M13 26v-7H5v7"/><path d="M12.5 12c-1.6-1.6-.6-4.2 3.5-6 4.1 1.8 5.1 4.4 3.5 6z" fill="currentColor"/><path d="M16 6V3M15 26v-3a1 1 0 0 1 2 0v3"/>',
    "place-hinterwaldkopf": '<path d="M3.5 26 7 20l1.5 1.2 2.5-5 1.5 1.2 3.5-8 3.5 8 1.5-1.2 2.5 5 1.5-1.2 3.5 6z" fill="currentColor" fill-opacity=".3"/><path d="M16 9.5V4.5"/>',
    "place-baerental": '<circle cx="9.5" cy="9" r="3.2"/><circle cx="22.5" cy="9" r="3.2"/><circle cx="16" cy="17" r="9.5" fill="currentColor" fill-opacity=".3"/><ellipse cx="16" cy="21" rx="3.8" ry="3"/><path d="M14.8 19.6h2.4" stroke-width="2.4"/><path d="M12 14.5h.01M20 14.5h.01" stroke-width="3.4"/>',
    "place-titisee": '<path d="M16 21V3.5"/><path d="M16 4.5 25 19.5h-9zm-1.5 3L8 19.5h6.5z" fill="currentColor" fill-opacity=".3"/><path d="M6 21.5h20l-3 3.5H9z" fill="currentColor"/><path d="M3.5 28.5c2-1.5 4-1.5 6 0s4 1.5 6 0 4-1.5 6 0 4 1.5 6 0" stroke-width="2"/>',
    "place-schluchsee": '<path d="M6.5 14c0-5.2 4.2-9 9.5-9s9.5 3.8 9.5 9c-1.6-1.3-3.2-1.3-4.8 0-1.6-1.3-3.2-1.3-4.7 0-1.5-1.3-3.1-1.3-4.7 0-1.6-1.3-3.2-1.3-4.8 0z" fill="currentColor" fill-opacity=".3"/><path d="M16 14v10M10 24h12"/><path d="M3.5 28c2-1.5 4-1.5 6 0s4 1.5 6 0 4-1.5 6 0 4 1.5 6 0" stroke-width="2"/>',
    "place-eduardshoehe": '<path d="M16 4v23M10.5 27h11"/><path d="M16 7h8.5l2.5 2.5-2.5 2.5H16zm0 7H7.5L5 16.5 7.5 19H16z" fill="currentColor" fill-opacity=".3"/>',
    "place-taubenkopf": '<path d="M7.5 27c0-6.5 2.5-10.5 6.5-13A5.3 5.3 0 1 1 21.5 11c-.5 3 0 5 2.5 8 2 2.5 2.5 5 2.5 8z" fill="currentColor" fill-opacity=".3"/><path d="m21.6 8.5 4.9 1.4-4.6 1.6" fill="currentColor"/><path d="M18 8.2h.01" stroke-width="3.2"/><path d="M13 17.5c3 1.8 7 1.8 10 0" stroke-width="2"/>',
    "place-vicky": '<path d="M8.5 11.5h12V25a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 8.5 25z" fill="currentColor" fill-opacity=".3"/><path d="M20.5 14h2.5a2.5 2.5 0 0 1 2.5 2.5v3.5a2.5 2.5 0 0 1-2.5 2.5h-2.5M12 15v8m5-8v8"/><path d="M7.5 11.5c-1.5-3 1-5.5 3.5-4.5 1-2.5 5-3 6.5-.5 2.5-1 5 1 4 5z" fill="currentColor"/>',
    "place-kandel": '<path d="M4.5 25.5 16 12l11.5 13.5"/><path d="M16 12V4.5m-2.5 2.5h5"/>',
}

def _glyph(a):
    # the glyphs are drawn for the full 32×32 box, shrink them into the disc
    out = ('<g transform="translate(16 13) scale(.68) translate(-16 -16)" fill="none" stroke="#fff" '
           'color="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">')
    out += GLYPHS[a.glyph]
    if a.label:
        size = 10 if len(a.label) <= 2 else 8.5
        out += (f'<text x="16" y="23" font-family="sans-serif" font-weight="bold" font-size="{size}" '
                f'text-anchor="middle" fill="#fff" stroke="none">{escape(a.label)}</text>')
    out += '</g>'
    return out

def _symbol(a):
    metal = f"url(#metal{a.tier})" if a.tier is not None else "url(#metalplain)"
    out = f'<symbol id="i-{a.id}" viewBox="0 0 32 32">'
    # ribbon tails, then the disc with a metal rim
    out += (f'<path d="M8.5 18.5 15 22l-3 9.5-2.3-2.8L6 30.5z" fill="{metal}"/>'
            f'<path d="M23.5 18.5 17 22l3 9.5 2.3-2.8 3.7 1.8z" fill="{metal}"/>'
            f'<circle cx="16" cy="13" r="12.5" fill="{metal}"/>'
            f'<circle cx="16" cy="13" r="10.3" fill="{a.group.color}"/>'
            '<path d="M5.7 13a10.3 10.3 0 0 1 20.6 0z" fill="#fff" fill-opacity=".13"/>')
    out += _glyph(a)
    out += '</symbol>'
    return out

def _gradient(id, dark, base, light):
    return (f'<linearGradient id="{id}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{light}"/><stop offset=".45" stop-color="{base}"/>'
            f'<stop offset="1" stop-color="{dark}"/></linearGradient>')

def sprite():
    # not display:none, as that breaks the gradients
    out = '<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true"><defs>'
    for i, colors in enumerate(TIER_COLORS):
        out += _gradient(f"metal{i}", *colors)
    out += _gradient("metalplain", *PLAIN_COLORS)
    out += '</defs>'
    for a in achievements.all_achievements:
        out += _symbol(a)
    out += '</svg>'
    return Markup(out)

def tooltip(a):
    t = a.title
    if a.tier is not None:
        t = f"{a.title} ({achievements.TIERS[a.tier]})"
    return f"{t}: {a.description}" if a.description else t

def icon(a, cls="", title=None):
    if title is None:
        title = tooltip(a)
    return Markup(f'<svg class="ach {cls}"><title>{escape(title)}</title><use href="#i-{a.id}"/></svg>')
