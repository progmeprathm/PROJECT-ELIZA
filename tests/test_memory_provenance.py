import unittest
import asyncio
from unittest.mock import patch, AsyncMock
import datetime
from typing import Any, List

from ecos.kernel.memory import MemoryManager
from ecos.db.models import MemoryFragment

class MockDB:
    def __init__(self) -> None:
        self.added: List[Any] = []
        
    def add(self, item: Any) -> None:
        self.added.append(item)
        
    async def commit(self) -> None:
        pass
        
    async def execute(self, query: Any) -> Any:
        class MockResult:
            def scalars(self) -> Any:
                class MockScalars:
                    def all(self) -> List[Any]:
                        return []
                return MockScalars()
        return MockResult()

class TestMemoryProvenance(unittest.TestCase):
    @patch('ecos.kernel.memory.llm_router.generate', new_callable=AsyncMock)
    @patch('ecos.kernel.memory.event_bus.publish', new_callable=AsyncMock)
    def test_memory_provenance(self, mock_publish: AsyncMock, mock_generate: AsyncMock) -> None:
        mock_generate.return_value = '["Fact 1"]'
        
        async def run_test() -> None:
            manager = MemoryManager()
            db = MockDB()
            
            context_dict = {"agent_id": "Agent-007", "goal_id": "Goal-1"}
            # We use type: ignore below to bypass strict type checking for the mock AsyncSession
            await manager.extract_and_store(db, context_dict, source="TestTool") # type: ignore
            
            self.assertEqual(len(db.added), 1)
            frag = db.added[0]
            self.assertEqual(frag.agent, "Agent-007")
            self.assertEqual(frag.goal, "Goal-1")
            self.assertEqual(frag.source, "TestTool")
            self.assertTrue(frag.created_at.startswith(str(datetime.datetime.now(datetime.timezone.utc).year)))
            
        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()
