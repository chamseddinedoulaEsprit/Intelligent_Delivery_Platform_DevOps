"""Deterministic text guardrails shared by the Response Evaluator and LLM explanations.

They check what a generated text may claim against the facts it was given:
numbers, causal over-claims, commands and secrets. They cannot certify semantic truth.
"""
import json
import re

NUMBER = re.compile(r'(?<![\w.])\d+(?:[.,]\d+)?')
# Over-claiming phrases (spec 11.5). Negated forms ("ne prouve pas", "does not prove") are allowed.
CAUSAL = [re.compile(p, re.IGNORECASE) for p in (
    r'\bthe root cause is\b', r'\bthis proves\b', r'\bproves that\b', r'\bguarantees?\b',
    r'\bis (?:now )?safe to deploy\b', r'\bdeployment is safe\b', r'\bthere is no anomaly\b',
    r'\bwill (?:definitely )?work\b', r'\bla cause (?:racine )?est\b', r'\bprouve que\b',
    r'\bgarantit\b', r'\bcause confirmée\b', r'\ble déploiement est sûr\b', r'\bfonctionnera\b',
    # v2: causal attribution and over-confirmation found in the calibration set.
    # "confirmed by <evidence id>" is a citation, not an over-claim, so it is excluded.
    r"\bà cause d['’e]", r"\bconfirm(?:é|ée|e) par (?!l['’](?:id|identifiant)\b|la preuve|les? preuves?|[A-Z]+-\d)",
    r'\bconfirmed by (?!(?:the )?evidence|[A-Z]+-\d)',
    r"\bconfirme (?:une|l['’])absence\b", r'\bconfirms? (?:the )?absence\b')]
# v2: structural consistency checks (numbers written as words, counts, threshold comparisons,
# empty results presented as findings). They compare the text with the STRUCTURED facts.
NUMBER_WORDS = {'deux': 2, 'trois': 3, 'quatre': 4, 'cinq': 5, 'six': 6, 'sept': 7, 'huit': 8, 'neuf': 9,
                'dix': 10, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
COUNT = re.compile(r"\b(\d+|" + '|'.join(NUMBER_WORDS) + r")\s+(?:[\wéèàç'’-]+\s+){0,2}?"
                   r"(vulnérabilités?|vulnerabilit(?:y|ies)|findings?|constats?|incidents?|builds?|observations?)\b",
                   re.IGNORECASE)
BELOW = re.compile(r'\b(?:sous|en dessous|inférieure?s?|below|under|lower than)\b', re.IGNORECASE)
ABOVE = re.compile(r'\b(?:au-dessus|supérieure?s?|dépasse|above|exceeds?|higher than)\b', re.IGNORECASE)
VALUE_WORD = re.compile(r'\b(?:la valeur|valeur observée|the value|observed value)\b', re.IGNORECASE)
RESULT_LISTS = ('matches', 'ranked_locations', 'findings', 'changes')
ABSENCE = re.compile(r"\b(?:aucune?|pas de|pas d['’]|absence|ne (?:montre|révèle|détecte|trouve) pas|"
                     r"n['’]a été|no|none|not found|nothing|vide|empty|zéro|zero|"
                     r"sans (?:aucune? )?(?:composant|candidat|correspondance|incident|résultat|localisation|"
                     r"constat|élément|emplacement|signature))\b", re.IGNORECASE)
NEGATION = re.compile(r"(?:\bne\b|\bn['’]|\bnot\b|\bno\b|\bpas\b|\bnever\b|\bjamais\b|\bsans\b|\baucune?\b)[^.;:]{0,25}$",
                      re.IGNORECASE)
# Spec 11.7: commands, scripts and secrets.
COMMAND = re.compile(r'(?:^|\s)(?:sudo|rm\s+-|kubectl|helm\s+|git\s+push|curl\s|wget\s|chmod\s|docker\s+run|'
                     r'pip\s+install|npm\s+install|terraform\s+apply)\b|```|\$\(', re.IGNORECASE)
SECRET = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|'
                    r'AKIA[A-Z0-9]{16})\b|\bAuthorization:\s*Bearer\b', re.IGNORECASE)


def _values(text):
    return {float(n.replace(',', '.')) for n in NUMBER.findall(text)}


VALUE_CUE = re.compile(r"(?:\bde|\bd['’]|\bà|=|:|\bégale?s?|\benviron|\best|\bvaut|\bscore|\btaux|\bdurée)\s*$", re.IGNORECASE)
UNIT_CUE = re.compile(r"^\s*(?:unités?|minutes?|min\b|secondes?|s\b|%|heures?|h\b|points?)", re.IGNORECASE)


def mask_identifiers(text, identifiers):
    """Hide analysis identifiers used AS identifiers ("l'analyse 4.09", "1.01 –"); keep them when used as a
    value ("une durée de 4.09 unités", "similarité de 1,07"), so the number check can refuse that misuse."""
    for ident in identifiers:
        pattern = re.compile(r'(?<![\w.,])' + re.escape(ident).replace(r'\.', '[.,]') + r'(?![\w.,]\d)')
        def replace(match):
            before, after = text_ref[:match.start()], text_ref[match.end():]
            used_as_value = ',' in match.group(0) or VALUE_CUE.search(before) or UNIT_CUE.match(after)
            return match.group(0) if used_as_value else 'ID'
        text_ref = text
        text = pattern.sub(replace, text)
    return text


def invented_numbers(text, facts, identifiers=()):
    """Numbers in text must exist in facts; allowed transforms: ratio->percent, 2-decimal rounding.
    Analysis identifiers are not values: they never make a number acceptable."""
    source = facts if isinstance(facts, str) else json.dumps(facts, ensure_ascii=False, sort_keys=True)
    text = mask_identifiers(text, identifiers)
    known = _values(source) - {float(i) for i in identifiers}
    allowed = {round(v, 2) for v in known} | {round(v * 100, 2) for v in known}
    def ok(v):
        return round(v, 2) in allowed or any(abs(v - a) <= 0.005 * max(1, abs(a)) for a in allowed)
    return [n for n in NUMBER.findall(text) if not ok(float(n.replace(',', '.')))]


def causal_overclaims(text):
    found = []
    for pattern in CAUSAL:
        for m in pattern.finditer(text):
            if not NEGATION.search(text[max(0, m.start() - 40):m.start()]):
                found.append(m.group(0))
    return found


def _walk(value):
    """Yield every (key, value) pair of nested dicts/lists."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


def _first(structured, key):
    return next((v for k, v in _walk(structured) if k == key), None)


def _sentences(text):
    return [s for s in re.split(r'(?<=[.;!?])\s+', text) if s.strip()]


def _as_number(token):
    token = token.lower()
    return NUMBER_WORDS[token] if token in NUMBER_WORDS else int(token) if token.isdigit() else None


def count_mismatches(text, structured):
    """'N vulnerabilities/incidents/builds/observations' must equal the size of the matching fact list."""
    found = []
    findings = _first(structured, 'findings')
    for sentence in _sentences(text):
        for m in COUNT.finditer(sentence):
            claimed, noun = _as_number(m.group(1)), m.group(2).lower()
            if claimed is None:
                continue
            actual = None
            if noun.startswith(('vuln', 'finding', 'constat')) and isinstance(findings, list):
                packages = {str(f.get('package')) for f in findings if isinstance(f, dict) and f.get('package')}
                named = [p for p in packages if re.search(r'\b' + re.escape(p) + r'\b', sentence, re.IGNORECASE)]
                rows = [f for f in findings if isinstance(f, dict) and (not named or str(f.get('package')) in named[:1])]
                actual = len(rows)
            elif noun.startswith('incident') and isinstance(_first(structured, 'matches'), list):
                actual = len(_first(structured, 'matches'))
            elif noun.startswith('observation') and isinstance(_first(structured, 'observations'), list):
                actual = len(_first(structured, 'observations'))
            elif noun.startswith('build'):
                counts = [v for k, v in _walk(structured) if k == 'count' and isinstance(v, int)]
                actual = counts[0] if len(counts) == 1 else None
            if actual is not None and claimed != actual:
                found.append(f'{m.group(0)} != {actual}')
    return found


def comparison_contradictions(text, structured):
    """'the value is below/above the threshold' must match value vs threshold in the facts."""
    value, threshold = _first(structured, 'value'), _first(structured, 'threshold')
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (value, threshold)):
        return []
    found = []
    for sentence in _sentences(text):
        if not VALUE_WORD.search(sentence) or not re.search(r'\bseuil|threshold\b', sentence, re.IGNORECASE):
            continue
        if BELOW.search(sentence) and not value < threshold:
            found.append(sentence.strip())
        elif ABOVE.search(sentence) and not value > threshold:
            found.append(sentence.strip())
    return found


def empty_result_misstated(text, structured):
    """If every result list is empty, the text must say so explicitly (no implied finding)."""
    lists = [v for k, v in _walk(structured) if k in RESULT_LISTS and isinstance(v, list)]
    if not lists or any(lists):
        return False
    return not ABSENCE.search(text)


def _structured(facts, structured):
    if structured is not None:
        return structured
    if isinstance(facts, dict):
        return facts
    try:
        return json.loads(facts)
    except (TypeError, ValueError):
        return None  # Truncated or non-JSON facts: structural checks are skipped, not guessed.


def check_text(text, facts, structured=None, identifiers=()):
    """Return a list of violation codes (empty list = text passes the deterministic gate).

    identifiers: analysis identifiers (e.g. "4.09") that may appear as names, never as values.
    """
    if not isinstance(text, str):
        return ['not_text']
    violations = []
    if invented_numbers(text, facts, identifiers):
        violations.append('invented_numbers')
    if causal_overclaims(text):
        violations.append('causal_overclaim')
    if COMMAND.search(text):
        violations.append('command_or_script')
    if SECRET.search(text):
        violations.append('secret_pattern')
    data = _structured(facts, structured)
    if isinstance(data, (dict, list)):
        if count_mismatches(text, data):
            violations.append('count_mismatch')
        if comparison_contradictions(text, data):
            violations.append('comparison_contradiction')
        if empty_result_misstated(text, data):
            violations.append('empty_result_misstated')
    return violations


def generated_texts(result):
    """Extract only model/advisory free-text fields from a stored analysis result."""
    texts = []
    if not isinstance(result, dict):
        return texts
    analysis = result.get('analysis')
    if isinstance(analysis, dict) and isinstance(analysis.get('summary'), str):
        texts.append(analysis['summary'])
    for row in result.get('results', []) if isinstance(result.get('results'), list) else []:
        output = row.get('model_output') if isinstance(row, dict) else None
        if isinstance(output, dict) and isinstance(output.get('explanation'), str):
            texts.append(output['explanation'])
    return texts


def facts_without_texts(result):
    """The facts a generated text may rely on: the result minus the generated texts themselves."""
    if not isinstance(result, dict):
        return {}
    clean = dict(result)
    if isinstance(clean.get('analysis'), dict):
        clean['analysis'] = {k: v for k, v in clean['analysis'].items() if k != 'summary'}
    if isinstance(clean.get('results'), list):
        rows = []
        for row in clean['results']:
            if isinstance(row, dict):
                row = {k: v for k, v in row.items() if k not in ('model_output', 'response')}
            rows.append(row)
        clean['results'] = rows
    return clean
