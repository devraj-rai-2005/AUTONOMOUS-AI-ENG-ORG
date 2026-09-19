from typing import Optional
from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import CODE_REVIEWER_PROMPT
from app.agents.schemas import CodeReviewOutput


class CodeReviewerAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.0)
        self.structured_llm = llm.with_structured_output(CodeReviewOutput)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", CODE_REVIEWER_PROMPT),
            (
                "human",
                "User Request:\n{user_request}\n\n"
                "Architecture Plan:\n{architecture_plan}\n\n"
                "Diff of Changes:\n{diff}\n\n"
                "Implemented Workspace Files:\n{code_context}",
            ),
        ])

    async def run(
        self,
        user_request: str,
        architecture_plan: str,
        diff: str,
        code_context: str = "",
    ) -> CodeReviewOutput:
        chain = self.prompt | self.structured_llm
        return await chain.ainvoke({
            "user_request": user_request,
            "architecture_plan": architecture_plan,
            "diff": diff if diff else "(see implemented workspace files)",
            "code_context": code_context if code_context else "(no files indexed)",
        })