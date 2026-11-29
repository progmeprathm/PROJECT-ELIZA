import unittest
from ecos.kernel.resilience import CircuitBreaker, CircuitState

class TestCircuitBreaker(unittest.TestCase):
    def test_circuit_breaker_trip_and_recover(self) -> None:
        cb = CircuitBreaker("test_cb", failure_threshold=2, cooldown_seconds=0.1)
        
        def failing_func() -> None:
            raise ValueError("Intentional fail")
            
        def success_func() -> str:
            return "ok"
            
        # First failure
        with self.assertRaises(ValueError):
            cb.execute(failing_func)
        self.assertEqual(cb.state, CircuitState.CLOSED)
        
        # Second failure (trips)
        with self.assertRaises(ValueError):
            cb.execute(failing_func)
        self.assertEqual(cb.state, CircuitState.OPEN)
        
        # Requests blocked immediately
        with self.assertRaises(Exception) as ctx:
            cb.execute(success_func)
        self.assertIn("OPEN", str(ctx.exception))
        
        # Wait for cooldown
        import time
        time.sleep(0.2)
        
        # Should now allow a probe
        res = cb.execute(success_func)
        self.assertEqual(res, "ok")
        self.assertEqual(cb.state, CircuitState.CLOSED)

if __name__ == '__main__':
    unittest.main()
