import json
from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.agents.prompts import SOFTWARE_ARCHITECT_PROMPT
from app.agents.schemas import ArchitecturePlanOutput


class SoftwareArchitectAgent:
    def __init__(self) -> None:
        llm = LLMFactory.get_chat_model(temperature=0.1)
        self.structured_llm = llm.with_structured_output(ArchitecturePlanOutput)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SOFTWARE_ARCHITECT_PROMPT),
            (
                "human",
                "User Request:\n{user_request}\n\n"
                "Acceptance Criteria:\n{acceptance_criteria}\n\n"
                "Repository Manifest & Symbols:\n{repo_manifest}\n\n"
                "Relevant Code Context:\n{code_context}",
            ),
        ])

    async def run(
        self,
        user_request: str,
        acceptance_criteria: list[str],
        repo_manifest: dict,
        code_context: str,
    ) -> ArchitecturePlanOutput:
        chain = self.prompt | self.structured_llm
        return await chain.ainvoke({
            "user_request": user_request,
            "acceptance_criteria": "\n".join(acceptance_criteria),
            "repo_manifest": json.dumps(repo_manifest, indent=2),
            "code_context": code_context,
        })