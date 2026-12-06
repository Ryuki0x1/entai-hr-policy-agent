"""Discover data-only domain packages; never import plugin Python code."""
import json
from pathlib import Path
import re

from core.runtime import ROOT


def catalog():
    result = {}
    for path in sorted((ROOT / 'domains').glob('*/manifest.json')):
        manifest = json.loads(path.read_text(encoding='utf-8'))
        slug = manifest.get('id')
        if (not isinstance(slug, str) or not re.fullmatch('[a-z][a-z0-9-]{0,30}', slug)
                or slug != path.parent.name or manifest.get('policies') != 'policies.json'
                or any(not isinstance(manifest.get(k), str) or not manifest[k].strip()
                       for k in ('name', 'description'))):
            raise ValueError('Invalid domain manifest.')
        result[slug] = manifest
    return result


def load_policies(domain):
    if not isinstance(domain, str) or domain not in catalog():
        raise ValueError('Unknown domain.')
    return json.loads((ROOT / 'domains' / domain / 'policies.json').read_text(encoding='utf-8'))
