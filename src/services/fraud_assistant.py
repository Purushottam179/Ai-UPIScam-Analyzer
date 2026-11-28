"""
AI Fraud Intelligence Assistant Orchestrator.

Manages conversational state, integrates context retrieval with response generation,
evaluates safety filters, and handles fallback gracefully.
Decoupled from UI rendering to facilitate automated testing.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from src.services.context_retriever import ContextRetriever
from src.services.response_generator import AssistantResponseGenerator

SUGGESTED_QUESTIONS = [
    "Why was this transaction classified as high risk?",
    "Is this transaction safe to proceed with?",
    "Explain the latest high-risk transaction.",
    "What are the warning signs of a fake KYC scam?",
    "Why is sending money after scanning an unknown QR code risky?",
    "Which suspicious patterns are most common in my dataset?",
    "Summarize my open investigation cases.",
    "How does the fraud detection model work?",
    "How can I protect myself from UPI scams?"
]


class FraudAssistant:
    """Core conversational intelligence assistant for UPI fraud inquiries."""

    def __init__(
        self,
        retriever: Optional[ContextRetriever] = None,
        generator: Optional[AssistantResponseGenerator] = None
    ):
        """
        Initialize the Fraud Assistant orchestrator.

        Args:
            retriever: ContextRetriever instance.
            generator: AssistantResponseGenerator instance.
        """
        self.retriever = retriever or ContextRetriever()
        self.generator = generator or AssistantResponseGenerator(retriever=self.retriever)

    def get_suggested_questions(self) -> List[str]:
        """Return curated sample queries for user guidance."""
        return list(SUGGESTED_QUESTIONS)

    def get_engine_status(self) -> Dict[str, Any]:
        """Return current response generation engine status."""
        provider = self.generator.llm_provider
        is_llm = provider in ("GEMINI", "OPENAI")
        mode_label = f"External LLM ({provider})" if is_llm else "Local Forensic & Educational Engine"

        return {
            "provider": provider,
            "is_external_llm": is_llm,
            "mode_label": mode_label,
            "zero_cost_local_fallback": True
        }

    def ask(
        self,
        user_message: str,
        active_transaction: Optional[Dict[str, Any]] = None,
        active_case: Optional[Dict[str, Any]] = None,
        history_transactions: Optional[List[Dict[str, Any]]] = None,
        force_local: bool = False
    ) -> Dict[str, Any]:
        """
        Process a user question and generate an auditable response.

        Args:
            user_message: User question string.
            active_transaction: Optional transaction context.
            active_case: Optional case record from SQLite.
            history_transactions: List of recent transactions.
            force_local: Whether to force local deterministic engine.

        Returns:
            Dict[str, Any]: Full response dictionary.
        """
        text = str(user_message).strip()
        if not text:
            return {
                "response_text": "Please provide a question or select one of the suggested prompts below.",
                "engine_mode": "VALIDATION_ERROR",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "is_safety_warning": False
            }

        return self.generator.generate_response(
            user_message=text,
            active_transaction=active_transaction,
            active_case=active_case,
            history_transactions=history_transactions,
            force_local=force_local
        )

