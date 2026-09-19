from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import SECURITY_AUDITOR_PROMPT
from app.agents.schemas import SecurityAuditOutput


class SecurityAuditorAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.0)
        self.structured_llm = llm.with_structured_output(SecurityAuditOutput)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SECURITY_AUDITOR_PROMPT),
            ("human", "Current Uncommitted Diff to Review:\n{diff}\n\nFull Modified Context:\n{code_context}"),
        ])

    async def run(self, diff: str, code_context: str) -> SecurityAuditOutput:
        chain = self.prompt | self.structured_llm
        return await chain.ainvoke({
            "diff": diff if diff else "(clean workspace)",
            "code_context": code_context,
        })