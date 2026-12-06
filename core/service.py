"""Bounded, read-only LangGraph orchestration for policy answers."""
from threading import Lock
from time import perf_counter
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from core.runtime import PolicyAssistant
from core.storage import Store


class AnswerState(TypedDict):
    question: str
    mode: str
    domain: str
    result: dict


class AnswerService:
    def __init__(self, db_path, model=None, call_limit=10, domain_paths=None):
        self.db_path = db_path
        self.domain_paths = domain_paths or {'hr': db_path}
        self.model = model
        self.call_limit = call_limit
        self.calls = 0
        self.lock = Lock()
        graph = StateGraph(AnswerState)
        graph.add_node('retrieve', self._retrieve)
        graph.add_node('abstain', self._abstain)
        graph.add_node('answer', self._answer)
        graph.add_edge(START, 'retrieve')
        graph.add_conditional_edges('retrieve', self._route,
                                    {'done': END, 'abstain': 'abstain', 'answer': 'answer'})
        graph.add_edge('abstain', END)
        graph.add_edge('answer', END)
        self.graph = graph.compile()

    def ask(self, question, mode='baseline', domain='hr'):
        if not isinstance(domain, str) or domain not in self.domain_paths:
            raise ValueError('Unknown domain.')
        if mode not in ('baseline', 'model'):
            raise ValueError('Choose baseline or model mode.')
        # Disable inherited hosted tracing: the demo never exports questions or evidence.
        with tracing_context(enabled=False):
            state = self.graph.invoke({'question': question, 'mode': mode, 'domain': domain})
        return state['result']

    def _retrieve(self, state: AnswerState):
        with Store(self.domain_paths[state['domain']]) as store:
            result = PolicyAssistant(store).ask(state['question'])
        result['domain'] = state['domain']
        if state['mode'] == 'model':
            result.update(mode='model', answer='', citations=[], model_ms=0,
                          model=getattr(self.model, 'model', None))
        return {'result': result}

    @staticmethod
    def _route(state: AnswerState):
        if state['mode'] == 'baseline':
            return 'done'
        return 'answer' if state['result']['evidence'] else 'abstain'

    @staticmethod
    def _abstain(state: AnswerState):
        return {'result': {**state['result'], 'status': 'insufficient_evidence',
                           'answer': state['result']['message']}}

    def _answer(self, state: AnswerState):
        result = dict(state['result'])
        if self.model is None:
            result.update(status='model_unavailable',
                          message='Configure .env and confirm your API project is on the Free tier. Restart the server.',
                          answer='Model reasoning is not configured. Policy evidence is shown below.')
            return {'result': result}
        if not self.lock.acquire(blocking=False):
            raise ValueError('A model request is already running. Try again when it finishes.')
        try:
            if self.calls >= self.call_limit:
                raise ValueError('The 10-call demo budget is exhausted. Baseline mode is still available.')
            self.calls += 1
            started = perf_counter()
            from core.models import ModelError
            try:
                result.update(self.model.answer(state['question'], result['evidence']))
            except ModelError as exc:
                result.update(status='model_unavailable',
                              error_code=getattr(exc, 'code', 'unknown'),
                              answer='The model could not return a valid answer. Inspect the source excerpts or try baseline mode.',
                              message='Provider unavailable, quota exhausted, or response validation failed. No automatic retry was made.')
            result['model_ms'] = round((perf_counter() - started) * 1000, 3)
            return {'result': result}
        finally:
            self.lock.release()
