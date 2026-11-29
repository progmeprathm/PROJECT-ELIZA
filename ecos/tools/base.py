from typing import Dict, Any, Optional
from enum import Enum

class ToolRisk(Enum):
    READ_ONLY = "READ_ONLY"
    REVERSIBLE = "REVERSIBLE"
    IRREVERSIBLE = "IRREVERSIBLE"
    EXTERNAL_SIDE_EFFECT = "EXTERNAL_SIDE_EFFECT"

class Tool:
    name: str = ""
    description: str = ""
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    risk_level: ToolRisk = ToolRisk.READ_ONLY
    required_permission: Optional[str] = None

    def prepare(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Phase 1: Validation and planning of side effects."""
        return arguments
        
    def execute(self, arguments: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Phase 2: Actual execution."""
        raise NotImplementedError
