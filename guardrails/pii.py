"""Detect and mask Aadhaar / PAN / phone / email using Presidio (local, no API cost)."""
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

ENTITIES = ["IN_PAN", "IN_AADHAAR", "PHONE_NUMBER", "EMAIL_ADDRESS"]

@lru_cache
def _analyzer() -> AnalyzerEngine:
    analyzer = AnalyzerEngine()
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity="IN_PAN",
        patterns=[Pattern(name="pan", regex=r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", score=0.9)],
    ))
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity="IN_AADHAAR",
        patterns=[Pattern(name="aadhaar", regex=r"\b\d{4}\s?\d{4}\s?\d{4}\b", score=0.85)],
    ))
    return analyzer

@lru_cache
def _anonymizer() -> AnonymizerEngine:
    return AnonymizerEngine()

def redact(text: str) -> str:
    """Replace Aadhaar, PAN, phone and email with <REDACTED>. Keeps amounts and claim numbers."""
    results = _analyzer().analyze(text=text, language="en", entities=ENTITIES)
    return _anonymizer().anonymize(
        text=text,
        analyzer_results=results,
        operators={"DEFAULT": OperatorConfig("replace", {"new_value": "<REDACTED>"})},
    ).text
