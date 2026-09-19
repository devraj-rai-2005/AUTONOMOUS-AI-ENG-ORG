from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import SOFTWARE_DEVELOPER_PROMPT
from app.agents.schemas import CodeImplementationPlan


class DeveloperAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.0)
        self.structured_llm = llm.with_structured_output(CodeImplementationPlan)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SOFTWARE_DEVELOPER_PROMPT),
            (
                "human",
                "Architecture Plan:\n{architecture_plan}\n\n"
                "Target Task Breakdown:\n{tasks}\n\n"
                "Current Code Context:\n{code_context}",
            ),
        ])

    async def run(self, architecture_plan: str, tasks: list, code_context: str) -> CodeImplementationPlan:
        chain = self.prompt | self.structured_llm
        return await chain.ainvoke({
            "architecture_plan": architecture_plan,
            "tasks": "\n".join([f"- {t.title}: {t.description}" for t in tasks]),
            "code_context": code_context,
        })