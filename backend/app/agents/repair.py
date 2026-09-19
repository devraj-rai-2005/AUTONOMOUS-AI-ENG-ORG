from typing import Optional, List
from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import REPAIR_ENGINEER_PROMPT
from app.agents.schemas import FailureAnalysisOutput
from app.engine.state import TestRunResult, ReviewFinding


class RepairAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.0)
        self.structured_llm = llm.with_structured_output(FailureAnalysisOutput)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", REPAIR_ENGINEER_PROMPT),
            (
                "human",
                "Repair Objective / Failure Context:\n"
                "Issue Classification: {classification}\n\n"
                "Code Review / Security Findings:\n{review_feedback}\n\n"
                "Test STDOUT:\n{stdout}\n\n"
                "Test STDERR:\n{stderr}\n\n"
                "Recent Code Modifications / Diff:\n{diff}\n\n"
                "Workspace Code Context:\n{code_context}",
            ),
        ])

    async def run(
        self,
        test_result: Optional[TestRunResult],
        current_diff: str,
        code_context: str,
        review_findings: Optional[List[ReviewFinding]] = None,
    ) -> FailureAnalysisOutput:
        chain = self.prompt | self.structured_llm

        feedback_str = "None"
        if review_findings:
            feedback_str = "\n".join(
                [f"- [{f.category.upper()}] {f.summary}: {f.suggestion}" for f in review_findings if hasattr(f, "summary")]
            ) or "Reviewer rejected the code (Approved=False)."

        classification = "CODE_REVIEW_REJECTION"
        stdout = ""
        stderr = ""
        if test_result:
            if not test_result.passed:
                classification = test_result.failure_classification or "TEST_FAILURE"
            stdout = (test_result.stdout or "")[-3000:]
            stderr = (test_result.stderr or "")[-3000:]

        return await chain.ainvoke({
            "classification": classification,
            "review_feedback": feedback_str,
            "stdout": stdout if stdout else "(no test errors)",
            "stderr": stderr if stderr else "(no stderr)",
            "diff": current_diff if current_diff else "(no diff available)",
            "code_context": code_context,
        })