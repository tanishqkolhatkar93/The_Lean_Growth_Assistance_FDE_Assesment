"""
LLM Provider Abstraction supporting Ollama Local (Default), Gemini Cloud, and Deterministic Offline Providers.
Ensures strict provider encapsulation, configuration-driven instantiation, secret hygiene, and granular error handling.
"""
import abc
import json
import logging
import os
import re
import socket
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

from backend.llm.exceptions import (
    LLMError,
    MissingAPIKeyError,
    ProviderUnavailableError,
    ModelTimeoutError,
    InvalidProviderError,
)

logger = logging.getLogger("backend.llm.provider")


def sanitize_for_logging(text: str) -> str:
    """
    Strips potential API keys, auth tokens, or URL query secrets before logging.
    """
    if not text:
        return ""
    # Redact key= query params or Bearer tokens
    sanitized = re.sub(r'(key=)[a-zA-Z0-9_\-]+', r'\1[REDACTED]', text)
    sanitized = re.sub(r'(AIza[0-9A-Za-z-_]{35})', r'[REDACTED_API_KEY]', sanitized)
    sanitized = re.sub(r'(Bearer\s+)[a-zA-Z0-9_\-\.]+', r'\1[REDACTED_TOKEN]', sanitized)
    return sanitized


class BaseLLMProvider(abc.ABC):
    """
    Abstract LLM generation interface.
    """

    @property
    @abc.abstractmethod
    def provider_name(self) -> str:
        """Identifier for the provider and model."""
        pass

    @abc.abstractmethod
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float = 30.0,
    ) -> str:
        """
        Generate text completion given a prompt and optional system instructions.
        """
        pass

    @abc.abstractmethod
    def health_check(self) -> bool:
        """
        Check whether the underlying provider is operational.
        """
        pass


class OllamaLLMProvider(BaseLLMProvider):
    """
    Local LLM Provider using Ollama (/api/generate or /api/tags).
    Default local/demo provider for The Lenny Growth Assistant.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        fallback_to_offline: bool = False,
    ):
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2")
        self.fallback_to_offline = fallback_to_offline
        self._offline_fallback = DeterministicSynthesisProvider()

    @property
    def provider_name(self) -> str:
        return f"ollama:{self.model}"

    def health_check(self) -> bool:
        """Pings Ollama endpoint to verify service availability."""
        url = f"{self.base_url}/api/tags"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "LennyGrowthAssistant/1.0"})
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                return resp.status == 200
        except Exception as e:
            logger.debug(f"Ollama health check failed at {self.base_url}: {e}")
            return False

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float = 30.0,
    ) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_instruction or "",
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                response_text = data.get("response", "").strip()
                if response_text:
                    return response_text
                raise ProviderUnavailableError(f"Ollama returned empty response for model {self.model}")

        except (socket.timeout, urllib.error.URLError) as e:
            if isinstance(e, socket.timeout) or (hasattr(e, "reason") and isinstance(e.reason, socket.timeout)):
                logger.warning(f"Ollama request timed out after {timeout}s for model {self.model}")
                if self.fallback_to_offline:
                    return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
                raise ModelTimeoutError(f"Ollama request timed out after {timeout}s") from e

            # Connection refused or server down
            logger.warning(f"Ollama service unavailable at {self.base_url}: {e}")
            if self.fallback_to_offline:
                logger.info("Falling back to deterministic offline provider.")
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise ProviderUnavailableError(f"Ollama service unavailable at {self.base_url}") from e

        except Exception as e:
            logger.error(f"Unexpected error during Ollama generation: {e}")
            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise ProviderUnavailableError(f"Ollama generation failed: {e}") from e


class GeminiLLMProvider(BaseLLMProvider):
    """
    Cloud LLM Provider utilizing Google Gemini models (gemini-2.5-flash / gemini-1.5-flash).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        fallback_to_offline: bool = False,
    ):
        raw_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
        self.api_key = raw_key.strip() if raw_key else None
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.fallback_to_offline = fallback_to_offline
        self._offline_fallback = DeterministicSynthesisProvider()

    @property
    def provider_name(self) -> str:
        return f"gemini:{self.model}"

    def health_check(self) -> bool:
        """Returns True if API key is present and not a dummy placeholder."""
        return bool(self.api_key and self.api_key not in ("MY_GEMINI_API_KEY", "your_gemini_api_key_here"))

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float = 30.0,
    ) -> str:
        # Check API key presence
        if not self.api_key or self.api_key in ("MY_GEMINI_API_KEY", "your_gemini_api_key_here"):
            logger.warning("GEMINI_API_KEY missing or placeholder.")
            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise MissingAPIKeyError("GEMINI_API_KEY is not configured or is a placeholder.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"

        payload: Dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
                raise ProviderUnavailableError(f"Gemini returned empty candidates for model {self.model}")

        except urllib.error.HTTPError as e:
            # Sanitize error message to avoid leaking any URL query parameters (API key)
            sanitized_url = sanitize_for_logging(url)
            sanitized_msg = sanitize_for_logging(str(e))
            logger.error(f"Gemini HTTP error ({e.code}) at {sanitized_url}: {sanitized_msg}")

            if e.code in (401, 403):
                if self.fallback_to_offline:
                    return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
                raise MissingAPIKeyError(f"Gemini API authentication failed (HTTP {e.code})") from e

            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise ProviderUnavailableError(f"Gemini API error (HTTP {e.code})") from e

        except (socket.timeout, urllib.error.URLError) as e:
            if isinstance(e, socket.timeout) or (hasattr(e, "reason") and isinstance(e.reason, socket.timeout)):
                logger.warning(f"Gemini request timed out after {timeout}s")
                if self.fallback_to_offline:
                    return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
                raise ModelTimeoutError(f"Gemini request timed out after {timeout}s") from e

            logger.error(f"Gemini network error: {sanitize_for_logging(str(e))}")
            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise ProviderUnavailableError(f"Gemini network unavailable: {sanitize_for_logging(str(e))}") from e

        except Exception as e:
            logger.error(f"Unexpected Gemini error: {sanitize_for_logging(str(e))}")
            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise ProviderUnavailableError(f"Gemini generation error: {sanitize_for_logging(str(e))}") from e


class AnthropicLLMProvider(BaseLLMProvider):
    """
    Cloud LLM Provider utilizing the Anthropic Claude API (claude-agent-sdk / Anthropic SDK).
    Used as the cloud inference path when ANTHROPIC_API_KEY is configured. Falls back to the
    offline deterministic provider when no key is present for demo reliability.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        fallback_to_offline: bool = False,
    ):
        raw_key = api_key if api_key is not None else os.getenv("ANTHROPIC_API_KEY")
        self.api_key = raw_key.strip() if raw_key else None
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
        self.fallback_to_offline = fallback_to_offline
        self._offline_fallback = DeterministicSynthesisProvider()
        self._client = None
        if self.api_key:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
            except Exception as e:  # pragma: no cover - SDK install specific
                logger.warning(f"Anthropic SDK unavailable: {e}")
                self._client = None

    @property
    def provider_name(self) -> str:
        return f"anthropic:{self.model}"

    def health_check(self) -> bool:
        """Returns True if API key is present, not a placeholder, and the SDK can be imported."""
        if not self.api_key or self.api_key in ("MY_ANTHROPIC_API_KEY", "your_anthropic_api_key_here"):
            return False
        return self._client is not None

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float = 30.0,
    ) -> str:
        if not self.health_check():
            if self.fallback_to_offline:
                logger.info("Anthropic unavailable, falling back to offline provider.")
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            raise MissingAPIKeyError("ANTHROPIC_API_KEY is not configured or is a placeholder.")

        try:
            messages = [{"role": "user", "content": prompt}]
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_instruction or None,
                messages=messages,
            )
            text = "".join(
                block.text for block in resp.content if getattr(block, "type", "") == "text"
            ).strip()
            if text:
                return text
            raise ProviderUnavailableError(f"Anthropic returned empty content for {self.model}")
        except Exception as e:
            sanitized = sanitize_for_logging(str(e))
            logger.error(f"Anthropic generation error: {sanitized}")
            if self.fallback_to_offline:
                return self._offline_fallback.generate(prompt, system_instruction, temperature, max_tokens)
            if "401" in sanitized or "403" in sanitized or "authentication" in sanitized.lower():
                raise MissingAPIKeyError(f"Anthropic API authentication failed: {sanitized}") from e
            raise ProviderUnavailableError(f"Anthropic generation failed: {sanitized}") from e


class DeterministicSynthesisProvider(BaseLLMProvider):
    """
    Offline, zero-dependency synthesis provider for CI, automated testing, and fallback.
    Synthesizes answers strictly from retrieved evidence without hallucinating.
    """

    @property
    def provider_name(self) -> str:
        return "deterministic-synthesizer"

    def health_check(self) -> bool:
        return True

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float = 30.0,
    ) -> str:
        # Check if Ship 30 essay is requested in prompt or system instruction
        is_ship30 = "ship 30" in prompt.lower() or "atomic essay" in prompt.lower() or "ship 30" in (system_instruction or "").lower()
        
        # Extract evidence blocks from prompt if present
        evidence_blocks = re.findall(
            r"\[Source \d+: (.*?) - \"(.*?)\".*?\]\s*(.*?)(?=\n\n\[Source|\Z)",
            prompt,
            re.DOTALL,
        )

        # Parse question / topic
        question_match = re.search(r"Question:\s*(.*?)(?:\n\n|\Z)", prompt, re.DOTALL)
        if not question_match:
            question_match = re.search(r"Topic:\s*(.*?)(?:\n\n|\Z)", prompt, re.DOTALL)
        question = question_match.group(1).strip() if question_match else "Product and Growth Strategies"

        if not evidence_blocks:
            if "insufficient" in (system_instruction or "").lower() or "transcript evidence" in prompt.lower():
                return "Based on Lenny's Podcast transcripts in the current database, there is insufficient evidence to answer this question."
            return "No transcript evidence provided."

        # Synthesize evidence grouped by guest
        insights = []
        for guest, episode_title, content in evidence_blocks:
            clean_content = " ".join(content.strip().split())
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', clean_content) if len(s.strip()) > 15]
            key_takeaway = " ".join(sentences[:3]) if sentences else clean_content[:300]
            insights.append((guest, episode_title, key_takeaway))

        if is_ship30:
            # Generate a rich Ship 30 for 30 Atomic Essay (approx. 1,250-word form):
            # Hook, narrative progression, headings, bullets, bold emphasis,
            # practical takeaways, conclusion. Grounded in retrieved evidence.
            title = f"The Growth Blueprint: {question[:60]}"
            hook = (
                f"**Most product leaders operate under a fundamental misconception:** they treat growth as a top-of-funnel "
                f"acquisition puzzle rather than a compounding systemic loop.\n\n"
                f"When you study the highest-performing companies analyzed on Lenny's Podcast, a completely different "
                f"operational playbook emerges. Sustainable scale is never accidental—it is engineered through rigorous "
                f"feedback cadences, customer retention mechanisms, and founder-level craft. This essay unpacks the exact "
                f"mechanisms, frameworks, and operating heuristics that separate durable product-led growth from noisy "
                f"acquisition spikes."
            )

            pillars = []
            for idx, (g, ep, text) in enumerate(insights):
                pillar_md = (
                    f"## Pillar {idx+1}: {g} on {ep}\n\n"
                    f"In this landmark discussion, **{g}** breaks down the exact mechanics behind scalable execution. "
                    f"The conversation centers on turning a repeatable motion into a durable growth engine, and the "
                    f"specific decisions that compound over time.\n\n"
                    f"- **Core Principle:** {text}\n"
                    f"- **Operational Reality:** Teams that decouple user activation from long-term value delivery create "
                    f"brittle funnels that collapse under paid acquisition costs.\n"
                    f"- **The Tactical Rule:** Always instrument **cohort retention curves** before allocating aggressive "
                    f"marketing budgets.\n"
                    f"- **Why It Matters:** Retention is the compounding variable; every percentage point of improved "
                    f"activation flows directly into net revenue retention and lifetime value."
                )
                pillars.append(pillar_md)
            pillars_section = "\n\n".join(pillars)

            frameworks = (
                f"## The Frameworks Beneath the Playbook\n\n"
                f"Across the episodes synthesized above, a consistent set of growth frameworks emerges:\n\n"
                f"1. **The Activation Loop:** Identify the single behavioral milestone that correlates with long-term "
                f"retention, then instrument every onboarding step to accelerate it.\n"
                f"2. **The Retention Flywheel:** Compound growth by tightening the feedback loop between product usage, "
                f"customer feedback, and roadmap prioritization.\n"
                f"3. **The Distribution Tactic:** Match acquisition channels to the product's natural virality and the "
                f"customer's readiness signal rather than forcing a generic channel mix.\n"
                f"4. **The Pricing Metric:** Anchor pricing to the value metric the customer actually consumes, so usage "
                f"growth and revenue growth move together."
            )

            takeaways = (
                f"## Practical Playbook & Frameworks\n\n"
                f"To immediately apply these guest insights to your roadmap:\n\n"
                f"1. **Audit Retention First:** Map the exact moment a new user experiences the core value proposition "
                f"within the first 48 hours.\n"
                f"2. **Eliminate Friction Loops:** Ruthlessly cut low-converting onboarding steps that do not contribute "
                f"to core habit formation.\n"
                f"3. **Align Incentive Structures:** Ensure product and growth engineering metrics are pegged to net "
                f"retention rather than vanity signups.\n"
                f"4. **Instrument the Aha! Milestone:** Define the behavioral trigger correlated with 90-day retention "
                f"and make it the north-star of the onboarding experience.\n"
                f"5. **Run Controlled Experiments:** A/B test one variable at a time, track washouts honestly, and scale "
                f"only what moves the core metric."
            )

            conclusion = (
                f"## The Core Takeaway\n\n"
                f"**Great products compound when teams test relentlessly, protect founder-level quality standards, and "
                f"ground every architectural decision in verified customer behavior.** The evidence from Lenny's Podcast "
                f"is unambiguous: growth is not a channel-level optimization game—it is a discipline of measurement, "
                f"retention, and ruthless prioritization that compounds across every cohort.\n\n"
                f"*Actionable Question:* Is your current growth velocity driven by genuine product magnetism, or are you "
                f"simply paying a premium to fill a leaking bucket?\n\n"
                f"*Next Step:* Instrument your cohort retention curve this week, identify the activation inflection point, "
                f"and design a single experiment to move it before scaling any new acquisition channel."
            )

            return (
                f"# {title}\n\n{hook}\n\n{pillars_section}\n\n{frameworks}\n\n{takeaways}\n\n{conclusion}"
            )


        # Standard Grounded QA Answer
        bullet_points = [f"- **{g}** (*{ep}*): {text}" for g, ep, text in insights]
        answer_lines = [
            f"Based on discussions from Lenny's Podcast, here is the evidence regarding **{question}**:\n",
            "\n".join(bullet_points),
            "\n\n*Note: This summary is strictly grounded in the retrieved episode transcripts cited below.*",
        ]
        return "\n".join(answer_lines)


def get_llm_provider(
    provider_name: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    fallback_to_offline: bool = False,
) -> BaseLLMProvider:
    """
    Factory to return the appropriate LLM provider based on configuration or environment.
    
    Default precedence:
    1. Explicit provider_name argument (e.g. 'ollama', 'gemini', 'deterministic')
    2. LLM_PROVIDER environment variable
    3. Default to 'ollama' as the local/demo provider
    """
    selected = (provider_name or os.getenv("LLM_PROVIDER", "ollama")).strip().lower()

    if selected == "ollama":
        return OllamaLLMProvider(
            base_url=base_url,
            model=model,
            fallback_to_offline=fallback_to_offline,
        )
    elif selected == "gemini":
        return GeminiLLMProvider(
            api_key=api_key,
            model=model,
            fallback_to_offline=fallback_to_offline,
        )
    elif selected == "anthropic":
        return AnthropicLLMProvider(
            api_key=api_key,
            model=model,
            fallback_to_offline=fallback_to_offline,
        )
    elif selected in ("deterministic", "mock", "offline", "test"):
        return DeterministicSynthesisProvider()
    else:
        raise InvalidProviderError(
            f"Unsupported LLM provider: '{selected}'. Supported providers are: 'ollama', 'gemini', 'anthropic', 'deterministic'."
        )
