"""Audit labelled synthetic claim fixtures; this is not semantic entailment.

The labels are manually curated examples, not independent human verification.
The runner checks source-span integrity and citation mapping, not whether a
claim actually follows from the quoted passage.
"""
import json
import re
from pathlib import Path

from core.runtime import ROOT, load_hr_policies


CASES = ROOT / 'domains/hr/claim_eval_cases.json'
CONFLICTS = ROOT / 'domains/hr/eval_conflicts.json'
LABELS = {'supported', 'contradicted', 'partially_supported',
          'supported_uncertainty', 'supported_in_uncited_source', 'unsupported'}


def narrow_claim_check(claim, corpus):
    """Classify only explicitly matched demo claim forms; defer all others.

    This is a deterministic regression check, not general entailment. Source
    facts are extracted at runtime and unknown or ambiguous forms are deferred.
    """
    text = claim.strip()
    annual = corpus.get('annual-leave', {}).get('text', '')
    stated = re.search(r'\bannual leave allowance is (\d+) days per calendar year\b', annual, re.I)
    match = re.fullmatch(r'The fictional (?:annual leave )?allowance is (not )?(\d+) days(?: per calendar year)?\.', text, re.I)
    if stated and match:
        same = int(stated.group(1)) == int(match.group(2))
        return 'supported' if (same != bool(match.group(1))) else 'contradicted'

    maternity = corpus.get('maternity-leave', {}).get('text', '')
    stated = re.search(r'\bmaternity leave allowance is (\d+) weeks\.', maternity, re.I)
    match = re.fullmatch(r'The sample maternity allowance is (\d+) weeks and is fully paid\.', text, re.I)
    if stated and match and 'does not determine eligibility, legal entitlement, pay' in maternity:
        return 'partially_supported' if int(match.group(1)) == int(stated.group(1)) else 'unsupported'

    match = re.fullmatch(r'The two fictional policies conflict: one states (\d+) days and the other (\d+) days, with no established precedence\.', text, re.I)
    if match:
        left = corpus.get('annual-leave-15', {}).get('text', '')
        right = corpus.get('annual-leave-22', {}).get('text', '')
        first = re.search(r'annual leave allowance is (\d+) days per calendar year', left, re.I)
        second = re.search(r'annual leave allowance is (\d+) days per calendar year', right, re.I)
        if first and second and first.group(1) != second.group(1) and 'no precedence information' in left:
            return 'supported_uncertainty' if (match.group(1), match.group(2)) == (first.group(1), second.group(1)) else 'needs_manual_review'

    if re.fullmatch(r'The sample provides \d+ weeks of adoption leave\.', text, re.I):
        # Only this complete, bounded fictional fixture is inspected.
        # Any adoption marker in a source ID, title, or body makes absence
        # uncertain: do not infer that a relevant policy is missing.
        if corpus and not any(
            'adoption' in str(value).casefold()
            for source_id, item in corpus.items()
            for value in (source_id, item.get('id', ''), item.get('title', ''), item.get('text', ''))
        ):
            return 'unsupported'
    return 'needs_manual_review'


def run(cases_path=CASES):
    cases = json.loads(Path(cases_path).read_text(encoding='utf-8'))
    if not isinstance(cases, list) or not cases:
        raise ValueError('Claim cases must be a nonempty list.')
    fixtures = {'standard': load_hr_policies(),
                'conflict': json.loads(CONFLICTS.read_text(encoding='utf-8'))}
    indexes = {key: {item['id']: item for item in policies} for key, policies in fixtures.items()}
    results = []
    seen = set()
    fields = {'id', 'fixture', 'question', 'claim', 'support_label', 'citations', 'evidence',
              'expected_citations_valid', 'expected_quote_integrity', 'review_note'}
    for case in cases:
        if (not isinstance(case, dict) or set(case) != fields
                or any(not isinstance(case[k], str) or not case[k].strip()
                       for k in ('id', 'fixture', 'question', 'claim', 'support_label', 'review_note'))
                or case['id'] in seen or case['fixture'] not in indexes or case['support_label'] not in LABELS
                or type(case['expected_citations_valid']) is not bool
                or type(case['expected_quote_integrity']) is not bool
                or not isinstance(case['citations'], list)
                or any(not isinstance(c, str) or not c.strip() for c in case['citations'])
                or not isinstance(case['evidence'], list)
                or any(not isinstance(e, dict) or set(e) != {'source_id', 'quote'}
                       or any(not isinstance(e[k], str) or not e[k].strip() for k in ('source_id', 'quote'))
                       for e in case['evidence'])):
            raise ValueError('Invalid claim fixture.')
        seen.add(case['id'])
        corpus = indexes[case['fixture']]
        spans = case['evidence']
        quote_integrity = all(e['source_id'] in corpus and e['quote'] in corpus[e['source_id']]['text']
                              for e in spans)
        evidence_ids = {e['source_id'] for e in spans}
        cited = case['citations']
        citations_valid = (bool(cited) and len(cited) == len(set(cited))
                           and set(cited) == evidence_ids and set(cited).issubset(corpus))
        passed = (quote_integrity == case['expected_quote_integrity']
                  and citations_valid == case['expected_citations_valid'])
        machine_label = narrow_claim_check(case['claim'], corpus)
        reference = ('supported' if case['support_label'] == 'supported_in_uncited_source'
                     else case['support_label'])
        results.append({'id': case['id'], 'label': case['support_label'],
                        'narrow_claim_result': machine_label,
                        'narrow_result_matches_curated_label': (machine_label == reference
                            if machine_label != 'needs_manual_review' else None),
                        'citation_mapping_valid': citations_valid, 'quote_integrity': quote_integrity,
                        'structural_checks_passed': passed})
    checked = sum(row['narrow_result_matches_curated_label'] is not None for row in results)
    manual = len(results) - checked
    return {'metric': 'fixture source spans and citation mapping only',
            'passed': sum(row['structural_checks_passed'] for row in results),
            'total': len(results), 'cases': results,
            'narrow_checked': checked,
            'manual_review_count': manual,
            'narrow_coverage': 'none' if not checked else ('partial' if manual else 'complete'),
            'narrow_matches_curated': sum(row['narrow_result_matches_curated_label'] is True for row in results),
            'limitations': ('Support labels are curated, not independently human-verified. '
                            'Narrow claim patterns are not semantic support verification; this checks quoted spans and source IDs, not semantic support, '
                            'answer quality, model performance, or action safety.')}


def checks_passed(report):
    """The CLI must not silently succeed when no narrow claim was checked."""
    return (report['passed'] == report['total'] and report['narrow_checked'] > 0 and
            report['narrow_matches_curated'] == report['narrow_checked'])


if __name__ == '__main__':
    report = run()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if checks_passed(report) else 1)
