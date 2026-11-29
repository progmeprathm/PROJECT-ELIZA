import unittest
import asyncio
from unittest.mock import patch, AsyncMock
from typing import Any, List

from ecos.kernel.memory import MemoryManager
from ecos.db.models import MemoryFragment

class MockResult:
    def __init__(self, existing: List[Any]) -> None:
        self.existing = existing
        
    def scalars(self) -> Any:
        class MockScalars:
            def __init__(self, items: List[Any]) -> None:
                self.items = items
            def first(self) -> Any:
                return self.items[0] if self.items else None
            def all(self) -> List[Any]:
                return self.items
        return MockScalars(self.existing)

class MockDB:
    def __init__(self) -> None:
        self.added: List[Any] = []
        self.existing: List[Any] = []
        
    def add(self, item: Any) -> None:
        self.added.append(item)
        
    async def commit(self) -> None:
        pass
        
    async def execute(self, query: Any) -> Any:
        return MockResult(self.existing)

class TestMemoryIdempotency(unittest.TestCase):
    @patch('ecos.kernel.memory.llm_router.generate', new_callable=AsyncMock)
    @patch('ecos.kernel.memory.event_bus.publish', new_callable=AsyncMock)
    def test_idempotent_write(self, mock_publish: AsyncMock, mock_generate: AsyncMock) -> None:
        mock_generate.return_value = '["Fact 1"]'
        
        async def run_test() -> None:
            manager = MemoryManager()
            db = MockDB()
            
            # First write
            await manager.extract_and_store(db, "test context", operation_id="op_123") # type: ignore
            self.assertEqual(len(db.added), 1)
            self.assertEqual(mock_generate.call_count, 1)
            
            # Simulate DB already having the record
            db.existing = db.added
            db.added = []
            
            # Second write with same operation_id
            await manager.extract_and_store(db, "test context", operation_id="op_123") # type: ignore
            self.assertEqual(len(db.added), 0)
            self.assertEqual(mock_generate.call_count, 1) # LLM shouldn't be called again
            
            # Write with new operation_id
            db.existing = []
            await manager.extract_and_store(db, "test context", operation_id="op_456") # type: ignore
            self.assertEqual(len(db.added), 1)
            self.assertEqual(mock_generate.call_count, 2)
            
        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()
