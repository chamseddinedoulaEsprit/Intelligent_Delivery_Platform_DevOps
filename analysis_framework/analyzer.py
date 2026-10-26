"""Domain extension points: collection and calculations never belong to the LLM."""
from abc import ABC, abstractmethod


class NeedsData(ValueError):
    """A required observation is missing; no fabricated replacement."""


class Analyzer(ABC):
    identifier: str
    schema: dict
    validators = ()  # Functions (analysis, facts) -> list of typed errors.

    @abstractmethod
    def collect(self, inputs):
        pass

    @abstractmethod
    def compute_facts(self, raw):
        """Return JSON facts, evidence_ids and optional status=needs_data/error."""

    @abstractmethod
    def build_prompt(self, facts):
        """Return (system, user); content contains only supplied facts."""

    @abstractmethod
    def template(self, facts):
        """A deterministic, validated explanation without missing observations."""

    def use_llm(self, facts):
        """Domain analyzers may restrict LLM calls (e.g. coverage_gaps only)."""
        return True


class Registry:
    def __init__(self):
        self._analyzers = {}

    def register(self, analyzer):
        if not isinstance(analyzer, Analyzer):
            raise TypeError('Analyzer instance required')
        if not isinstance(analyzer.identifier, str) or not analyzer.identifier:
            raise ValueError('analyzer identifier required')
        if analyzer.identifier in self._analyzers:
            raise ValueError('duplicate analyzer identifier')
        self._analyzers[analyzer.identifier] = analyzer
        return analyzer

    def get(self, identifier):
        return self._analyzers[identifier]

    def identifiers(self):
        return tuple(sorted(self._analyzers))


registry = Registry()
