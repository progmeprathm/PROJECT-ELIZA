"""
Layer 6, 7 & 11: Scientific and Engineering Collaboration Workflows.
Multi-agent distributed problem solver managing pipelines:
Scientist -> Planner -> Engineer -> Verifier.
"""

from typing import Any, Dict, List

from ecos.civilization.governance import ReputationEngine
from ecos.civilization.minds import SpecializedMind


class CognitiveCoordinator:
    """
    Orchestrates collective problem solving across specialized cognitive minds.
    """

    def __init__(self, reputation_engine: ReputationEngine) -> None:
        self.reputation_engine = reputation_engine
        self.registered_minds: List[SpecializedMind] = []

    def register_mind(self, mind: SpecializedMind) -> None:
        self.registered_minds.append(mind)
        self.reputation_engine.update_reputation(mind.mind_id, mind.reputation_score)

    def execute_collaborative_workflow(self, project_name: str, problem_statement: str) -> Dict[str, Any]:
        """
        Executes a multi-stage scientific & engineering collaborative pipeline:
        Scientist -> Planner -> Engineer -> Verifier.
        """
        scientist = self.reputation_engine.select_best_specialist(self.registered_minds, "Scientist")
        planner = self.reputation_engine.select_best_specialist(self.registered_minds, "Planner")
        engineer = self.reputation_engine.select_best_specialist(self.registered_minds, "Engineer")
        verifier = self.reputation_engine.select_best_specialist(self.registered_minds, "Simulator")

        results = {}

        # Stage 1: Scientific Hypothesis & Domain Formulation
        if scientist:
            results["Scientist"] = scientist.process_task(f"Formulate hypothesis for: '{problem_statement}'")

        # Stage 2: Strategic Goal Decomposition & Planning
        if planner:
            results["Planner"] = planner.process_task(f"Plan tasks for: '{problem_statement}'")

        # Stage 3: Engineering Implementation & Bytecode Construction
        if engineer:
            eng_res = engineer.process_task(f"Implement architecture for: '{problem_statement}'. Plan: {results.get('Planner', {}).get('result', '')}")
            results["Engineer"] = eng_res
            
            # Failure Handling: if Engineer fails, Planner replans
            if eng_res.get("status") == "failed" and planner:
                results["Planner_Replan"] = planner.process_task(f"Replanning required due to engineer failure: {eng_res.get('result', '')}")
                eng_res2 = engineer.process_task(f"Implement architecture with revised plan: {results.get('Planner_Replan', {}).get('result', '')}")
                results["Engineer_Retry"] = eng_res2

        # Stage 4: Simulation Verification & Audit
        if verifier:
            results["Verifier"] = verifier.process_task(f"Simulate & verify results for: '{problem_statement}'. Implementation: {results.get('Engineer_Retry', results.get('Engineer', {}))}")

        return {
            "project_name": project_name,
            "problem": problem_statement,
            "participants_count": len([m for m in [scientist, planner, engineer, verifier] if m]),
            "pipeline_outputs": results,
        }
