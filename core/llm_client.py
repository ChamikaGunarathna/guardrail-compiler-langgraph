from openai import OpenAI

from core.config import Config
from utils.logger import logger


class XAIClient:
    """
    Thin wrapper around xAI's OpenAI-compatible chat API.

    The underlying OpenAI client is created on first use, so the app can start
    and run with already-compiled guardrails without an API key. A key is only
    needed when guardrail rules have to be (re)compiled.
    """

    def __init__(self):
        self.model = Config.XAI_CHAT_MODEL
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            if not Config.XAI_API:
                raise RuntimeError(
                    "XAI_API_KEY is not set. It is required to compile guardrail rules."
                )
            if not self.model:
                raise RuntimeError(
                    "XAI_CHAT_MODEL is not set. It is required to compile guardrail rules."
                )
            self._client = OpenAI(
                api_key=Config.XAI_API,
                base_url="https://api.x.ai/v1",
            )
        return self._client

    def close(self):
        """Close the underlying HTTP client, if one was created."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def chat(self, messages, temperature=0.7, max_tokens=None, printPrompt = False):
        '''
        Inputs: messages - Enter a list of dicts with 'role' and 'content' messages.
        ex:
            [
                {
                    "role":"system/user/assistant",
                    "content": "Relaed content for the role such as prompts, instructions etc."
                }
            ]

        '''
        completion = self.client.chat.completions.create(
          model= self.model,
          messages= messages,
          temperature=temperature,
          max_tokens=max_tokens,
        )

        # print the content messages
        if printPrompt:
            final_content = ""
            for message in messages:
                final_content+=message["content"]
            logger.info(f"\nOverall Prompt : \n{final_content}\n")

        logger.info("Chat request was successfully processed.")
        response = completion.choices[0].message.content

        return response
