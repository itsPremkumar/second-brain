# NLP Pipeline for Second Brain

"""
Entity extraction, relationship extraction, and document chunking.
"""

from typing import List, Dict, Any, Optional
import re

try:
    import spacy
except ImportError:
    spacy = None


class NLPPipeline:
    """Main NLP pipeline for entity and relationship extraction."""

    def __init__(self, spacy_model: str = "en_core_web_sm"):
        self.nlp = None
        if spacy:
            try:
                self.nlp = spacy.load(spacy_model)
            except OSError:
                print(f"spaCy model '{spacy_model}' not found. Using rule-based fallback.")
        
        self.rel_patterns = [
            (r"([A-Z][a-zA-Z\s]+)\s+(?:works? at|employed by|is a\s+\w+\s+at)\s+([A-Z][a-zA-Z\s]+)",
             "works_at", {"subject": 1, "object": 2}),
            (r"([A-Z][a-zA-Z\s]+)\s+(?:is located in|is based in)\s+([A-Z][a-zA-Z\s]+)",
             "located_in", {"subject": 1, "object": 2}),
            (r"([A-Z][a-zA-Z\s]+)\s+(?:created|wrote|founded|built)\s+(?:the\s+)?([A-Z][a-zA-Z\s]+)",
             "created", {"subject": 1, "object": 2}),
        ]

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        entities = []
        if self.nlp:
            doc = self.nlp(text)
            for ent in doc.ents:
                entities.append({
                    "text": ent.text, "label": ent.label_,
                    "start": ent.start_char, "end": ent.end_char, "confidence": 0.9
                })
        else:
            for match in re.finditer(r'[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*', text):
                entities.append({
                    "text": match.group(), "label": "MISC",
                    "start": match.start(), "end": match.end(), "confidence": 0.5
                })
        return entities

    def extract_relationships(self, text: str) -> List[Dict[str, Any]]:
        relationships = []
        for pattern, predicate, mapping in self.rel_patterns:
            for match in re.finditer(pattern, text):
                groups = match.groups()
                relationships.append({
                    "subject": groups[mapping["subject"] - 1].strip(),
                    "predicate": predicate,
                    "object": groups[mapping["object"] - 1].strip(),
                    "confidence": 0.7, "source_text": match.group()
                })
        return relationships

    def create_chunks(self, text: str, doc_id: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Dict[str, Any]]:
        chunks = []
        start = 0
        index = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append({"text": text[start:end], "index": index, "start_offset": start, "end_offset": end, "doc_id": doc_id})
            start += chunk_size - chunk_overlap
            index += 1
        return chunks

    def process_document(self, text: str, doc_id: str = "unknown") -> Dict[str, Any]:
        return {
            "entities": self.extract_entities(text),
            "relationships": self.extract_relationships(text),
            "chunks": self.create_chunks(text, doc_id),
            "doc_id": doc_id
        }


_pipeline = None

def get_pipeline() -> NLPPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = NLPPipeline()
    return _pipeline

def process(text: str, doc_id: str = "unknown") -> Dict[str, Any]:
    return get_pipeline().process_document(text, doc_id)

def extract_entities(text: str) -> List[Dict[str, Any]]:
    return get_pipeline().extract_entities(text)

def extract_relationships(text: str) -> List[Dict[str, Any]]:
    return get_pipeline().extract_relationships(text)
