"""Executable-line adapters. Missing file differs from uncovered line."""
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET


def normalize(path):
    return str(PurePosixPath(str(path).replace('\\', '/'))).removeprefix('./')


class CoverageReport:
    def __init__(self, files, commit_sha=None):
        self.files = {normalize(name): {'covered': set(data['covered']), 'uncovered': set(data['uncovered']) - set(data['covered'])}
                      for name, data in files.items()}
        self.commit_sha = commit_sha
        for data in self.files.values():
            if any(type(n) is not int or n < 1 for n in data['covered'] | data['uncovered']):
                raise ValueError('Invalid coverage line')

    def resolve(self, file):
        file = normalize(file)
        if file in self.files:
            return file
        candidates = [name for name in self.files if name.endswith('/' + file) or file.endswith('/' + name)]
        if len(candidates) == 1:
            return candidates[0]
        return None

    def get_covered_lines(self, file):
        key = self.resolve(file)
        return None if key is None else set(self.files[key]['covered'])

    def get_uncovered_lines(self, file):
        key = self.resolve(file)
        return None if key is None else set(self.files[key]['uncovered'])


def read_coverage(path):
    path = Path(path)
    if path.suffix == '.json':
        raw = json.loads(path.read_text(encoding='utf-8'))
        files = {name: {'covered': row['executed_lines'], 'uncovered': row['missing_lines']}
                 for name, row in raw['files'].items()}
        return CoverageReport(files, raw.get('meta', {}).get('commit_sha'))
    if path.suffix in ('.lcov', '.info'):
        files = {}
        current = None
        for row in path.read_text(encoding='utf-8').splitlines():
            if row.startswith('SF:'):
                current = normalize(row[3:])
                files.setdefault(current, {'covered': set(), 'uncovered': set()})
            elif row.startswith('DA:'):
                if current is None:
                    raise ValueError('LCOV DA without SF')
                line, hits, *_ = row[3:].split(',')
                if int(hits) < 0:
                    raise ValueError('Negative LCOV hit count')
                files[current]['covered' if int(hits) else 'uncovered'].add(int(line))
            elif row == 'end_of_record':
                current = None
        if not files:
            raise ValueError('Empty LCOV report')
        return CoverageReport(files)
    # ElementTree does not resolve external entities. JaCoCo's standard DOCTYPE
    # is permitted, but custom entity declarations are rejected.
    content = path.read_bytes()
    if b'<!ENTITY' in content:
        raise ValueError('Entity declarations are unsupported')
    root = ET.fromstring(content)
    files = {}
    def add(name, line, covered):
        data = files.setdefault(normalize(name), {'covered': set(), 'uncovered': set()})
        data['covered' if covered else 'uncovered'].add(int(line))
    if root.tag == 'coverage':
        for cls in root.findall('.//class'):
            name = cls.attrib['filename']
            for line in cls.findall('./lines/line'):
                hits = int(line.attrib['hits'])
                if hits < 0:
                    raise ValueError('Negative coverage hit count')
                add(name, line.attrib['number'], hits > 0)
    elif root.tag == 'report':
        for package in root.findall('./package'):
            for source in package.findall('./sourcefile'):
                name = package.attrib.get('name', '') + '/' + source.attrib['name']
                for line in source.findall('./line'):
                    missed, covered = int(line.attrib['mi']), int(line.attrib['ci'])
                    if missed < 0 or covered < 0:
                        raise ValueError('Negative JaCoCo instruction count')
                    if missed + covered:
                        add(name.lstrip('/'), line.attrib['nr'], covered > 0)
    else:
        raise ValueError('Unsupported coverage XML format')
    return CoverageReport(files)
