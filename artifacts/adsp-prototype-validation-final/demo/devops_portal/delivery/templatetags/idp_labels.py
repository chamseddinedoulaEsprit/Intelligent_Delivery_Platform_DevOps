"""French display labels for stored states and analysis names (display only)."""
import re

from django import template

from delivery.ui import label

register = template.Library()

# The 16 analyses are shown by name, never by number. Stored data, URLs and evidence keep the
# identifiers: only what the user reads is translated.
IDEA_ID = re.compile(r'(?<![\w.,])([1-4]\.\d{2})(?![\w.,]?\d)')


def idea_title(identifier):
    from delivery.registry import SPECS, title
    if identifier in SPECS:
        return title(identifier)
    from prototype_lab.catalog import IDEAS, LEGACY_IDEAS
    meta = IDEAS.get(identifier) or LEGACY_IDEAS.get(identifier)
    return meta['title'] if meta else None


@register.simple_tag
def asset(path):
    """Static URL with a content version (?v=…): a changed CSS/JS file is always re-downloaded,
    the browser never keeps running an old copy."""
    import hashlib
    from django.contrib.staticfiles import finders
    from django.templatetags.static import static
    found = finders.find(path)
    if not found:
        return static(path)
    key = (found, __import__('os').path.getmtime(found))
    if ASSET_VERSIONS.get(found, (None,))[0] != key:
        with open(found, 'rb') as handle:
            ASSET_VERSIONS[found] = (key, hashlib.sha256(handle.read()).hexdigest()[:12])
    return f'{static(path)}?v={ASSET_VERSIONS[found][1]}'


ASSET_VERSIONS = {}


@register.filter
def fr_status(state):
    return label(state)


@register.filter
def idea_name(identifier):
    """'4.09' -> 'Chemin critique'. Unknown values are returned unchanged."""
    return idea_title(str(identifier)) or identifier


@register.filter
def idea_names(text):
    """Replace analysis numbers inside a sentence with « name ». Use only on narrative text
    (explanations, notes, messages), never on measured values: the guardrails already refuse an
    analysis number used as a value in model text."""
    if not isinstance(text, str):
        return text
    return IDEA_ID.sub(lambda m: f'« {idea_title(m.group(1))} »' if idea_title(m.group(1)) else m.group(1), text)


@register.filter
def idea_names_list(values):
    return ', '.join(str(idea_name(v)) for v in values or [])
