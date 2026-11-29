"""
Reliability and Fault Tolerance Module (v1.2).
Provides CircuitBreakers, Retry Policies, and Resource Governance.
"""
import time
from typing import Callable, Any, Dict, List, Optional
from enum import Enum
from ecos.kernel.event_bus import event_bus

class CircuitState(Enum):
    CLOSED = "CLOSED"      # Healthy, allow requests
    OPEN = "OPEN"          # Failing, block requests
    HALF_OPEN = "HALF_OPEN" # Probing recovery

class CircuitBreaker:
    def __init__(self, name: str, failure_threshold: int = 3, cooldown_seconds: float = 30.0):
        self.name = name
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0.0
        
    def check_state(self):
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.cooldown_seconds:
                self.state = CircuitState.HALF_OPEN
                event_bus.publish_sync("telemetry", {
                    "event": "CircuitBreakerHalfOpen",
                    "circuit": self.name
                })
            else:
                raise Exception(f"CircuitBreaker {self.name} is OPEN. Requests blocked.")

    def record_success(self):
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            event_bus.publish_sync("telemetry", {
                "event": "CircuitBreakerClosed",
                "circuit": self.name
            })
        elif self.state == CircuitState.CLOSED:
            self.failure_count = 0

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN or self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            event_bus.publish_sync("telemetry", {
                "event": "CircuitBreakerOpen",
                "circuit": self.name,
                "failure_count": self.failure_count
            })

    def execute(self, func: Callable, *args, **kwargs) -> Any:
        self.check_state()
        try:
            result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise e

class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 10.0, 
                 non_retryable_errors: List[str] = None):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.non_retryable_errors = non_retryable_errors or ["PermissionDeniedError", "ValueError"]

    def execute(self, func: Callable, *args, **kwargs) -> Any:
        attempt = 0
        while attempt < self.max_attempts:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_type = type(e).__name__
                if error_type in self.non_retryable_errors:
                    raise e
                    
                attempt += 1
                if attempt >= self.max_attempts:
                    raise e
                    
                delay = min(self.max_delay, self.base_delay * (2 ** (attempt - 1)))
                event_bus.publish_sync("telemetry", {
                    "event": "OperationRetry",
                    "attempt": attempt,
                    "delay": delay,
                    "error": str(e)
                })
                time.sleep(delay)

class ResourceLimitExceeded(Exception):
    pass

class ResourceGovernor:
    def __init__(self, limits: Dict[str, Any]):
        self.limits = limits
        self.usage = {k: 0 for k in limits.keys()}
        self.start_time = time.time()

    def check_and_consume(self, resource: str, amount: int = 1):
        if resource not in self.limits:
            return
            
        current = self.usage.get(resource, 0) + amount
        
        # Special case for time
        if resource == "max_runtime_seconds":
            current = time.time() - self.start_time
            
        if current > self.limits[resource]:
            event_bus.publish_sync("telemetry", {
                "event": "ResourceLimitExceeded",
                "resource": resource,
                "limit": self.limits[resource],
                "attempted_usage": current
            })
            raise ResourceLimitExceeded(f"Budget exceeded for {resource}: {current} > {self.limits[resource]}")
            
        self.usage[resource] = current
