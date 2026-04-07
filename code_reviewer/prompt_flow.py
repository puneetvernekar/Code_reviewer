import logging
from typing import Optional as _Optional

import cohere

from code_reviewer.config import COHERE_API_KEY
from code_reviewer.search import search_code

logger = logging.getLogger(__name__)

# Initialize Cohere client with error handling
client: _Optional[cohere.Client]
try:
    if not COHERE_API_KEY:
        raise ValueError("Cohere API key not found")
    client = cohere.Client(api_key=COHERE_API_KEY)
    logger.info("Cohere client initialized for chat")
except Exception as e:
    logger.error(f"Failed to initialize Cohere client: {e}")
    client = None

SYSTEM_PROMPT = (
    "You are an expert coding assistant. Your task is to help users with their "
    "question. Use the retrieved code context to inform your responses, but feel "
    "free to suggest better solutions if appropriate."
)

PRE_PROMPT = (
    "Based on the user's query and the following code context, provide a helpful "
    "response. If improvements can be made, suggest them with explanations.\n\n"
    "User Query: {query}\n\n"
    "Retrieved Code Context:\n{code_context}\n\nYour response:"
)


def execute_rag_flow(user_query: str) -> str:
    """Execute the RAG flow for answering user queries.

    Args:
        user_query: The user's question or request

    Returns:
        AI-generated response based on code context
    """
    try:
        if not client:
            logger.error("Cohere client not initialized")
            return (
                "Error: AI service is not available. Please check your "
                "Cohere API key."
            )

        if not user_query or not user_query.strip():
            logger.warning("Empty query received")
            return "Please provide a question or request."

        logger.info(f"Processing query: '{user_query[:50]}...'")

        # Perform code search
        search_results = search_code(user_query)

        if not search_results:
            logger.info("No relevant code found for query")
            return (
                "No relevant code found for your query. The codebase might not be "
                "indexed yet or your query might be too specific."
            )

        logger.debug(f"Found {len(search_results)} search results")

        # Prepare code context with error handling
        try:
            code_context = "\n\n".join(
                [
                    (
                        f"File: {result['filename']}\n"
                        f"Path: {result['filepath']}\n"
                        # Cosine similarity (IndexFlatIP returns inner product)
                        f"Similarity: {max(0.0, min(1.0, result['distance'])):.3f}\n"
                        f"{result['content']}"
                    )
                    for result in search_results[:3]  # Limit to top 3 results
                ]
            )
        except (KeyError, TypeError) as e:
            logger.error(f"Error preparing code context: {e}")
            return "Error processing search results. Please try again."

        # Construct the full prompt
        full_prompt = PRE_PROMPT.format(query=user_query, code_context=code_context)

        # Generate response using Cohere Chat API with error handling
        try:
            logger.debug("Sending request to Cohere")
            # Construct the full prompt with system message
            full_prompt_with_system = f"{SYSTEM_PROMPT}\n\n{full_prompt}"

            # Rough heuristic: keep total under ~4000 tokens for Cohere
            est_prompt_tokens = max(1, len(full_prompt_with_system) // 4)
            max_completion = max(256, min(2000, 4000 - est_prompt_tokens))

            response = client.chat(
                model="command-r-08-2024",  # Cohere's current command model
                message=full_prompt_with_system,
                max_tokens=max_completion,
                temperature=0.3,
            )

            if not response.text:
                logger.error("Empty response from Cohere")
                return "Error: Received empty response from AI service."

            result = response.text.strip()
            logger.info("Successfully generated response")
            return result

        except Exception as e:
            logger.error(f"Cohere API error: {str(e)}")
            return "Error communicating with AI service. Please try again later."

    except Exception as e:
        logger.error(f"Unexpected error in RAG flow: {str(e)}")
        return "An unexpected error occurred. Please try again."
