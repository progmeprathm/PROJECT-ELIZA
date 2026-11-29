import unittest
from ecos.kernel.resilience import RetryPolicy

class TestRetryPolicy(unittest.TestCase):
    def test_retry_eventual_success(self) -> None:
        policy = RetryPolicy(max_attempts=3, base_delay=0.01)
        
        self.attempts = 0
        def unreliable_func() -> str:
            self.attempts += 1
            if self.attempts < 3:
                raise Exception("Transient error")
            return "success"
            
        res = policy.execute(unreliable_func)
        self.assertEqual(res, "success")
        self.assertEqual(self.attempts, 3)

    def test_non_retryable_error(self) -> None:
        policy = RetryPolicy(max_attempts=3, base_delay=0.01, non_retryable_errors=["ValueError"])
        
        self.attempts = 0
        def fatal_func() -> None:
            self.attempts += 1
            raise ValueError("Bad input")
            
        with self.assertRaises(ValueError):
            policy.execute(fatal_func)
        
        self.assertEqual(self.attempts, 1)

if __name__ == '__main__':
    unittest.main()
