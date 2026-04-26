import asyncio
import types

import pytest

from hindsight_api.engine.memory_engine import Budget, MemoryEngine
from hindsight_api.engine.response_models import RecallResult


class _ConfigResolver:
    async def get_bank_config(self, bank_id, request_context):
        return {
            "recall_budget_function": "fixed",
            "recall_budget_fixed_mid": 300,
            "recall_min_score": 0.2,
            "recall_min_relative_score": 0.7,
            "recall_max_observations": 1,
        }


@pytest.mark.asyncio
async def test_recall_passes_effective_retrieval_gates_to_search(monkeypatch):
    engine = object.__new__(MemoryEngine)
    engine._config_resolver = _ConfigResolver()
    engine._operation_validator = None
    engine._search_semaphore = asyncio.Semaphore(1)

    async def authenticate_tenant(self, request_context):
        return None

    captured = {}

    async def search_with_retries(self, *args, **kwargs):
        captured.update(kwargs)
        return RecallResult(results=[], entities={}, chunks={})

    engine._authenticate_tenant = types.MethodType(authenticate_tenant, engine)
    engine._search_with_retries = types.MethodType(search_with_retries, engine)

    await engine.recall_async(
        "bank",
        "query",
        budget=Budget.MID,
        request_context=None,
        min_score=0.4,
        min_relative_to_top=0.8,
        max_observations=2,
    )

    assert captured["min_score"] == 0.4
    assert captured["min_relative_to_top"] == 0.8
    assert captured["max_observations"] == 2
