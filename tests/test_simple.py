#!/usr/bin/env python3

# Simple test
from src.ontology.knowledge_graph import KnowledgeGraph

import pytest

pytestmark = [pytest.mark.unit]


def test_kg_loads():
    kg = KnowledgeGraph()
    assert kg.graph is not None
    assert len(kg.graph) > 0