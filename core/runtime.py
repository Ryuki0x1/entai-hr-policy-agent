"""Read-only evidence lookup. A model-backed agent is a later integration."""

import json
import re
from pathlib import Path
from time import perf_counter

from core.storage import Store

ROOT = Path(__file__).resolve().parent.parent

# A conservative English keyword baseline; this is not semantic entailment.
STOP_WORDS = frozenset('a an the is are was were be to for of in on and or i my me '
                       'you your we our it its they them their do does did what how '
                       'when where which who why should can could would will may '
                       'many much per as at by with this that these those policy '
                       'policies sample company requirements'.split())

# Small, transparent lexical equivalences, not embeddings or semantic inference.
# Keep these general: a missing policy category must not be mapped to another.
SYNONYMS = {
    'carry': {'carry', 'carried', 'carryover', 'saved'},
    'expire': {'expire', 'expires', 'expiry'},
    'travel': {'travel', 'trip', 'trips'},
    'night': {'night', 'nightly'},
    'day': {'day', 'days', 'daily'},
    'cap': {'cap', 'caps', 'capped', 'maximum', 'max', 'limit', 'limits', 'allowance', 'cost', 'spend'},
    'hotel': {'hotel', 'hotels', 'accommodation', 'lodging'},
    'flight': {'flight', 'flights', 'airfare'},
    'annual': {'annual', 'vacation'},
    'sick': {'sick', 'ill', 'illness'},
    'notify': {'notify', 'tell', 'inform'},
    'international': {'international', 'overseas'},
    'meal': {'meal', 'meals', 'dinner', 'lunch', 'breakfast'},
}
CANONICAL = {variant: canonical for canonical, variants in SYNONYMS.items() for variant in variants}
EXPANDED_STOP_WORDS = STOP_WORDS | {'into', 'next', 'work', 'each', 'available', 'provided',
                                    'happens', 'remaining', 'am', 'scheduled'}
# Terms common to several policies do not identify a policy topic on their own.
GENERIC_TITLE_TERMS = {'synthetic', 'sample', 'business', 'travel', 'cap', 'day',
                       'night', 'domestic', 'international', 'leave'}


def normalized_terms(text: str) -> set[str]:
    text = re.sub(r'\btime\s+off\b', 'leave', text.casefold())
    return {CANONICAL.get(term, term) for term in re.findall(r'[^\W_]+', text)
            if term not in EXPANDED_STOP_WORDS}


def expanded_query(terms: set[str], fallback: str) -> str:
    variants = set().union(*(SYNONYMS.get(term, {term}) for term in terms)) if terms else set()
    query = ' '.join(sorted(variants))
    # Bound work and preserve the existing search input limit.
    return fallback if len(query) > 2000 else query


def named_leave_types(question: str) -> set[str]:
    """Recognize leave categories near the word leave, not unrelated clauses.

    This is a narrow lexical hint, not an eligibility or entailment check.
    """
    question = re.sub(r'\btime\s+off\b', 'leave', question.casefold())
    question = re.sub(r'\bvacation\b', 'annual', question)
    words = re.findall(r'[^\W_]+', question)
    categories = {'annual', 'sick', 'maternity', 'paternity', 'parental', 'adoption',
                  'bereavement', 'jury', 'military', 'compassionate', 'sabbatical'}
    named = set()
    for i, word in enumerate(words):
        if word != 'leave':
            continue
        # Walk coordinated category lists, including "jury duty leave".
        j = i - 1
        if j >= 1 and words[j] == 'duty' and words[j - 1] == 'jury':
            named.add('jury')
            j -= 2
        elif j >= 2 and words[j] not in categories and words[j - 1] in {'and', 'or'} and words[j - 2] in categories:
            # "annual and volunteer leave" explicitly mentions annual leave,
            # while the unfamiliar category is not mapped to any known policy.
            named.add(words[j - 2])
            j -= 3
        while j >= 0 and words[j] in categories | {'and', 'or'}:
            if words[j] in categories:
                named.add(words[j])
            j -= 1
        # Narrow postposed form: "leave ... for adoption". Do not infer
        # a sick-leave entitlement from "leave to care for a sick child".
        after = words[i + 1:]
        for j, following in enumerate(after):
            if (following == 'for' and j + 1 < len(after) and after[j + 1] in categories
                    and (j + 2 == len(after) or after[j + 2] in
                         {'leave', 'day', 'days', 'week', 'weeks', 'allowance', 'policy', 'entitlement'})):
                named.add(after[j + 1])
    if named:
        # A second policy can omit the repeated word "leave", as in
        # "annual leave and sick days" or "annual leave and maternity allowance".
        # Requiring a policy-like noun avoids treating "and sick child" as a
        # separate sick-leave category.
        for i in range(len(words) - 1):
            connected = ((i > 0 and words[i - 1] in {'and', 'or'})
                         or (i + 2 < len(words) and words[i + 2] in {'and', 'or'}))
            if (connected and words[i] in categories
                    and words[i + 1] in {'day', 'days', 'week', 'weeks', 'allowance', 'policy', 'policies', 'entitlement'}):
                named.add(words[i])
    return named


def other_leave_modifiers(question: str) -> set[str]:
    """Find explicit unfamiliar modifiers immediately before leave.

    Unknown qualifiers are only a conservative search hint; they are not an
    exhaustive list of policy types and do not establish answerability.
    """
    question = re.sub(r'\btime\s+off\b', 'leave', question.casefold())
    words = re.findall(r'[^\W_]+', question)
    generic = EXPANDED_STOP_WORDS | {
        'annual', 'sick', 'maternity', 'paternity', 'parental', 'adoption',
        'bereavement', 'jury', 'military', 'compassionate', 'sabbatical',
        'my', 'your', 'our', 'their', 'of', 'for', 'and', 'or', 'take',
        'request', 'schedule', 'report', 'need', 'use', 'get', 'submit',
        'paid', 'unpaid', 'remaining', 'unused', 'accrued', 'approved', 'scheduled',
        'employee', 'employees', 'company', 'work', 'any', 'some', 'duty',
        'manager', 'approval', 'vacation',
    }
    found = {words[i - 1] for i in range(1, len(words))
             if words[i] == 'leave' and words[i - 1] not in generic}
    # Only the immediate form "leave for <activity>" is interpreted here;
    # broader clauses such as "leave to care for a sick child" are not.
    for i in range(len(words) - 2):
        if words[i:i + 2] == ['leave', 'for'] and words[i + 2] not in generic:
            found.add(words[i + 2])
    return found


def keywords(text: str) -> set[str]:
    return set(re.findall(r'[^\W_]+', text.casefold())) - STOP_WORDS


def validate_question(query: str) -> None:
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        raise ValueError('Enter a nonempty policy question of at most 2000 characters.')
    if len(' '.join(sorted(keywords(query)))) > 2000:
        raise ValueError('Normalized policy question exceeds 2000 characters.')


def relevant(terms: set[str], item: dict, normalize=keywords) -> bool:
    if not terms:
        return False
    coverage = len(terms & normalize(item['title'] + ' ' + item['text'])) / len(terms)
    topic = normalize(item['title']) - {'synthetic'}
    # An explicit multiword policy title remains useful even when the question
    # adds a detail not covered by the source. The model must then abstain.
    return coverage >= 0.6 or (len(topic) >= 2 and topic.issubset(terms))


def load_hr_policies() -> list[dict]:
    return json.loads((ROOT / 'domains/hr/policies.json').read_text(encoding='utf-8'))


class PolicyAssistant:
    """Return source text as evidence; never infer approval or execute tools."""

    def __init__(self, store: Store, expand_synonyms: bool = True):
        self.store = store
        self.expand_synonyms = expand_synonyms

    def ask(self, query: str) -> dict:
        validate_question(query)
        started = perf_counter()
        normalize = normalized_terms if self.expand_synonyms else keywords
        terms = normalize(query)
        original_terms = ' '.join(sorted(keywords(query)))
        lookup = expanded_query(terms, original_terms) if self.expand_synonyms else original_terms
        # More candidates prevent a broad FTS hit from hiding a better policy.
        candidates = self.store.search(lookup, limit=100 if self.expand_synonyms else 3) if terms else []
        matches = [item for item in candidates if relevant(terms, item, normalize)]
        if self.expand_synonyms:
            # Explicitly named distinct topics may each be a clause of a mixed
            # question. Whole-question overlap alone can hide one clause.
            anchors = {item['id']: terms & (normalize(item['title']) - GENERIC_TITLE_TERMS)
                       for item in candidates}
            distinct = set().union(*anchors.values()) if anchors else set()
            named_types = named_leave_types(query)
            other_types = other_leave_modifiers(query)
            if len(distinct) >= 2:
                matches = [item for item in candidates if item in matches or anchors[item['id']]]
            if named_types:
                matches = [item for item in matches
                           if 'leave' not in keywords(item['title'] + ' ' + item['text'])
                           or named_types & keywords(item['title'] + ' ' + item['text'])]
            elif other_types:
                # An unfamiliar explicit category must not be answered using a
                # different leave policy just because both contain "leave".
                # Match its label in a title; this can miss generic titles.
                matches = [item for item in matches
                           if 'leave' not in keywords(item['title'] + ' ' + item['text'])
                           or other_types & keywords(item['title'])]
            generic_leave = 'leave' in terms and not named_types and not other_types and not distinct
            if generic_leave:
                # A generic leave question should not return unrelated travel
                # policies merely because those policies mention managers.
                matches = [item for item in matches if 'leave' in normalize(item['title'])]
            # When generic words yield several candidate policies, prefer those
            # with a specific title term in the question. If none has one,
            # avoid presenting a broad, unrelated bundle as supporting evidence.
            if len(matches) >= 3 and not generic_leave:
                specific = [item for item in matches
                            if terms & (normalize(item['title']) - GENERIC_TITLE_TERMS)]
                matches = specific
            matches.sort(key=lambda item: -len(terms & normalize(item['title'] + ' ' + item['text'])))
        matches = matches[:3]
        return {
            'mode': 'extractive_baseline',
            'relevance_rule': ('60% normalized keyword coverage or complete multiword title; limited lexical synonyms.'
                               if self.expand_synonyms else '60% keyword coverage or a complete multiword policy title match.'),
            'status': 'evidence_found' if matches else 'no_evidence',
            'message': (
                'These keyword matches may help. They are source excerpts, not a decision.'
                if matches else 'No matching evidence found. Ask the responsible team; do not assume a policy.'
            ),
            'evidence': matches,
            'retrieval_ms': round((perf_counter() - started) * 1000, 3),
        }
