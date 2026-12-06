"""Preview fictional local policy text and export a reviewed, isolated JSON file.

This prototype does not import into the running app or authenticate customers.
Only synthetic data belongs here. Source text is untrusted data.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_DOCUMENT_BYTES = 256_000
MAX_FILES = 20
MAX_SECTIONS = 200
HEADING = re.compile(r'^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*$')


def _heading_title(line):
    match = HEADING.match(line)
    if not match:
        return None
    return re.sub(r'[ \t]+#+[ \t]*$', '', match.group(1)).strip()


def _digest(policies):
    content = json.dumps(policies, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(content).hexdigest()


def _slug(name):
    slug = re.sub(r'[^a-z0-9]+', '-', name.casefold()).strip('-')
    return slug[:60] or 'document'


def preview(files, version):
    """Read local files for the CLI and build a reviewable preview."""
    files = list(files)
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError('Supply between 1 and 20 files.')
    documents = []
    for entry in files:
        path = Path(entry)
        if path.suffix.lower() not in {'.md', '.txt'} or not path.is_file():
            raise ValueError('Each input must be an existing .txt or .md file.')
        with path.open('rb') as f:
            raw = f.read(MAX_DOCUMENT_BYTES + 1)
        if len(raw) > MAX_DOCUMENT_BYTES:
            raise ValueError('An input document exceeds the 256 KB limit.')
        try:
            content = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise ValueError('Documents must contain UTF-8 text.') from None
        documents.append({'name': path.name, 'content': content})
    return preview_documents(documents, version)


def preview_documents(documents, version):
    """Preview in-memory synthetic documents without accessing client paths."""
    if (not isinstance(version, str) or not version.strip() or len(version) > 100
            or any(ord(c) < 32 for c in version)):
        raise ValueError('Version must be nonempty, at most 100 characters, and contain no controls.')
    if not isinstance(documents, list) or not 1 <= len(documents) <= MAX_FILES:
        raise ValueError('Supply between 1 and 20 files.')
    names = set()
    slugs = set()
    policies = []
    warnings = []
    for entry in documents:
        if not isinstance(entry, dict) or set(entry) != {'name', 'content'}:
            raise ValueError('Each document must have a name and text.')
        name, content = entry['name'], entry['content']
        if (not isinstance(name, str) or not name or len(name) > 200
                or '/' in name or '\\' in name or any(ord(c) < 32 for c in name)):
            raise ValueError('Document name must be a simple file name.')
        path = Path(name)
        if path.name != name or path.suffix.lower() not in {'.md', '.txt'}:
            raise ValueError('Document name must end in .txt or .md.')
        if not isinstance(content, str):
            raise ValueError('Documents must contain UTF-8 text.')
        try:
            raw_size = len(content.encode('utf-8'))
        except UnicodeEncodeError:
            raise ValueError('Documents must contain UTF-8 text.') from None
        if raw_size > MAX_DOCUMENT_BYTES:
            raise ValueError('An input document exceeds the 256 KB limit.')
        key = path.name.casefold()
        slug = _slug(path.stem)
        if key in names or slug in slugs:
            raise ValueError('Input filenames must have distinct names and identifiers.')
        names.add(key)
        slugs.add(slug)
        if not content.strip() or '\x00' in content:
            raise ValueError('Documents must be nonempty text without NUL characters.')
        lines = content.splitlines()
        # Markdown headings inside fenced code blocks are content, not sections.
        starts = []
        fence_char, fence_length = None, 0
        if path.suffix.lower() == '.md':
            for i, line in enumerate(lines):
                fence = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
                if fence:
                    marker, suffix = fence.groups()
                    if fence_char is None:
                        fence_char, fence_length = marker[0], len(marker)
                    elif marker[0] == fence_char and len(marker) >= fence_length and not suffix.strip():
                        fence_char, fence_length = None, 0
                    continue
                if fence_char is None and _heading_title(line):
                    starts.append(i)
        if not starts or starts[0] != 0:
            starts.insert(0, 0)
        sections = []
        for index, start in enumerate(starts):
            end = starts[index + 1] if index + 1 < len(starts) else len(lines)
            text = '\n'.join(lines[start:end]).strip()
            if not text:
                continue
            heading = _heading_title(lines[start])
            title = heading if heading else path.stem
            if heading and not '\n'.join(lines[start + 1:end]).strip():
                warnings.append(f'{path.name}: heading at line {start + 1} has no body; review it.')
            if len(title) > 200:
                raise ValueError('A section title exceeds 200 characters.')
            sections.append({'id': f'{slug}-{len(sections) + 1}', 'title': title,
                             'text': text, 'source': f'{path.name}#L{start + 1}-L{end}',
                             'version': version.strip()})
        policies.extend(sections)
        if len(policies) > MAX_SECTIONS:
            raise ValueError('The import exceeds 200 sections.')
        if len(sections) == 1:
            warnings.append(f'{path.name}: one section; review its boundaries and metadata.')
    return {'synthetic_only': True, 'policies': policies, 'warnings': warnings,
            'review_digest': _digest(policies)}


def export_preview(review, destination, confirmed_digest):
    """Create a new JSON export only after review of the exact preview."""
    if (not isinstance(review, dict) or review.get('synthetic_only') is not True
            or not isinstance(review.get('policies'), list) or not review['policies']):
        raise ValueError('A valid synthetic preview is required.')
    actual = _digest(review['policies'])
    if actual != review.get('review_digest') or actual != confirmed_digest:
        raise ValueError('Preview digest does not match the confirmed digest.')
    path = Path(destination)
    if path.suffix.lower() != '.json':
        raise ValueError('Export path must end in .json.')
    # Exclusive creation protects existing files, including the active policy JSON.
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(review['policies'], f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic', action='store_true', required=True,
                        help='Confirm that all documents are fictional.')
    parser.add_argument('--version', required=True, help='Version label for every document')
    parser.add_argument('--files', nargs='+', required=True, help='Local UTF-8 .txt or .md files')
    parser.add_argument('--export', help='Create a new JSON file after reviewing the preview')
    parser.add_argument('--confirm-digest', help='Exact review_digest from the prior preview')
    args = parser.parse_args()
    if bool(args.export) != bool(args.confirm_digest):
        parser.error('--export and --confirm-digest must be used together.')
    try:
        review = preview(args.files, args.version)
        if args.export:
            path = export_preview(review, args.export, args.confirm_digest)
            print(json.dumps({'exported': str(path), 'sections': len(review['policies']),
                              'review_digest': review['review_digest']}, indent=2))
        else:
            print(json.dumps(review, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Import failed: {exc}\n')


if __name__ == '__main__':
    main()
