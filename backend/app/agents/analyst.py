from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import PRODUCT_ANALYST_PROMPT
from app.agents.schemas import RequirementAnalysisOutput


class ProductAnalystAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.0)
        self.structured_llm = llm.with_structured_output(RequirementAnalysisOutput)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", PRODUCT_ANALYST_PROMPT),
            ("human", "User Request:\n{user_request}\n\nTechnical Constraints:\n{technical_constraints}"),
        ])

    async def run(self, user_request: str, constraints: list[str]) -> RequirementAnalysisOutput:
        chain = self.prompt | self.structured_llm
        return await chain.ainvoke({
            "user_request": user_request,
            "technical_constraints": "\n".join(constraints) if constraints else "None provided.",
        })