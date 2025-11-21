"""LLM Provider Abstraction Layer"""
from abc import ABC, abstractmethod
from typing import Optional
import anthropic
import openai
import google.generativeai as genai
import json


class LLMProvider(ABC):
    """Base class for LLM providers"""
    
    @abstractmethod
    def evaluate_answer(self, question: str, correct_answer: str, user_answer: str):
        """
        Evaluate if user answer matches correct answer.
        Returns: (is_correct: bool, error_message: Optional[str])
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is properly configured and available"""
        pass


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.client = None
        if api_key:
            api_key = api_key.strip().replace('\n', '').replace('\r', '')
            if api_key.startswith('sk-ant-'):
                try:
                    self.client = anthropic.Anthropic(api_key=api_key)
                except Exception as e:
                    print(f"Error initializing Anthropic client: {e}")
    
    def is_available(self) -> bool:
        return self.client is not None
    
    def evaluate_answer(self, question: str, correct_answer: str, user_answer: str):
        if not self.client:
            return False, "Anthropic client not initialized"
        
        prompt = f"""Համեմատիր օգտատիրոջ պատասխանը ճիշտ պատասխանի հետ։

Հարց: {question}

Ճիշտ պատասխան: {correct_answer}

Օգտատիրոջ պատասխան: {user_answer}

Գնահատիր՝ արդյոք օգտատիրոջ պատասխանը ըստ էության համապատասխանում է ճիշտ պատասխանին։ 
Պատասխանիր միայն "CORRECT" կամ "INCORRECT" բառով, առանց որևէ այլ բացատրության։"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}]
            )
            evaluation = response.content[0].text.strip().upper()
            # Check for INCORRECT first to avoid matching it as CORRECT
            is_correct = 'INCORRECT' not in evaluation and 'CORRECT' in evaluation
            return is_correct, None
        except anthropic.AuthenticationError as e:
            return False, f"Authentication error: {e}"
        except anthropic.APIError as e:
            error_type = getattr(e, 'type', 'unknown')
            if 'overloaded' in str(e).lower() or error_type == 'overloaded_error':
                return False, "API temporarily overloaded"
            elif 'rate_limit' in str(e).lower() or error_type == 'rate_limit_error':
                return False, "Rate limit exceeded"
            return False, f"API error: {e}"
        except Exception as e:
            return False, f"Error: {e}"


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model
        self.client = None
        if api_key:
            api_key = api_key.strip().replace('\n', '').replace('\r', '')
            if api_key.startswith('sk-'):
                try:
                    self.client = openai.OpenAI(api_key=api_key)
                except Exception as e:
                    print(f"Error initializing OpenAI client: {e}")
    
    def is_available(self) -> bool:
        return self.client is not None
    
    def evaluate_answer(self, question: str, correct_answer: str, user_answer: str):
        if not self.client:
            return False, "OpenAI client not initialized"
        
        prompt = f"""Համեմատիր օգտատիրոջ պատասխանը ճիշտ պատասխանի հետ։

Հարց: {question}

Ճիշտ պատասխան: {correct_answer}

Օգտատիրոջ պատասխան: {user_answer}

Գնահատիր՝ արդյոք օգտատիրոջ պատասխանը ըստ էության համապատասխանում է ճիշտ պատասխանին։ 
Պատասխանիր միայն "CORRECT" կամ "INCORRECT" բառով, առանց որևէ այլ բացատրության։"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}]
            )
            evaluation = response.choices[0].message.content.strip().upper()
            # Check for INCORRECT first to avoid matching it as CORRECT
            is_correct = 'INCORRECT' not in evaluation and 'CORRECT' in evaluation
            return is_correct, None
        except openai.AuthenticationError as e:
            return False, f"Authentication error: {e}"
        except openai.RateLimitError as e:
            return False, "Rate limit exceeded"
        except openai.APIError as e:
            return False, f"API error: {e}"
        except Exception as e:
            return False, f"Error: {e}"


class GeminiProvider(LLMProvider):
    """Google Gemini provider"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-pro"):
        self.api_key = api_key
        self.model = model
        self.client = None
        if api_key:
            api_key = api_key.strip().replace('\n', '').replace('\r', '')
            try:
                genai.configure(api_key=api_key)
                self.client = genai.GenerativeModel(self.model)
            except Exception as e:
                print(f"Error initializing Gemini client: {e}")
    
    def is_available(self) -> bool:
        return self.client is not None
    
    def evaluate_answer(self, question: str, correct_answer: str, user_answer: str):
        if not self.client:
            return False, "Gemini client not initialized"
        
        prompt = f"""Համեմատիր օգտատիրոջ պատասխանը ճիշտ պատասխանի հետ։

Հարց: {question}

Ճիշտ պատասխան: {correct_answer}

Օգտատիրոջ պատասխան: {user_answer}

Գնահատիր՝ արդյոք օգտատիրոջ պատասխանը ըստ էության համապատասխանում է ճիշտ պատասխանին։ 
Պատասխանիր միայն "CORRECT" կամ "INCORRECT" բառով, առանց որևէ այլ բացատրության։"""

        try:
            response = self.client.generate_content(prompt)
            evaluation = response.text.strip().upper()
            # Check for INCORRECT first to avoid matching it as CORRECT
            is_correct = 'INCORRECT' not in evaluation and 'CORRECT' in evaluation
            return is_correct, None
        except Exception as e:
            error_str = str(e)
            if 'API_KEY' in error_str or 'authentication' in error_str.lower():
                return False, f"Authentication error: {e}"
            elif 'quota' in error_str.lower() or 'rate' in error_str.lower():
                return False, "Rate limit exceeded"
            return False, f"Error: {e}"


class GrokProvider(LLMProvider):
    """Grok (xAI) provider - using OpenAI-compatible API"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.x.ai/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.client = None
        if api_key:
            api_key = api_key.strip().replace('\n', '').replace('\r', '')
            try:
                self.client = openai.OpenAI(
                    api_key=api_key,
                    base_url=base_url
                )
            except Exception as e:
                print(f"Error initializing Grok client: {e}")
    
    def is_available(self) -> bool:
        return self.client is not None
    
    def evaluate_answer(self, question: str, correct_answer: str, user_answer: str):
        if not self.client:
            return False, "Grok client not initialized"
        
        prompt = f"""Համեմատիր օգտատիրոջ պատասխանը ճիշտ պատասխանի հետ։

Հարց: {question}

Ճիշտ պատասխան: {correct_answer}

Օգտատիրոջ պատասխան: {user_answer}

Գնահատիր՝ արդյոք օգտատիրոջ պատասխանը ըստ էության համապատասխանում է ճիշտ պատասխանին։ 
Պատասխանիր միայն "CORRECT" կամ "INCORRECT" բառով, առանց որևէ այլ բացատրության։"""

        try:
            response = self.client.chat.completions.create(
                model="grok-beta",
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}]
            )
            evaluation = response.choices[0].message.content.strip().upper()
            # Check for INCORRECT first to avoid matching it as CORRECT
            is_correct = 'INCORRECT' not in evaluation and 'CORRECT' in evaluation
            return is_correct, None
        except openai.AuthenticationError as e:
            return False, f"Authentication error: {e}"
        except openai.RateLimitError as e:
            return False, "Rate limit exceeded"
        except openai.APIError as e:
            return False, f"API error: {e}"
        except Exception as e:
            return False, f"Error: {e}"


def get_llm_provider(provider_name: str, api_key: Optional[str] = None, **kwargs) -> Optional[LLMProvider]:
    """Factory function to get LLM provider instance"""
    providers = {
        'anthropic': AnthropicProvider,
        'openai': OpenAIProvider,
        'gemini': GeminiProvider,
        'grok': GrokProvider,
    }
    
    provider_class = providers.get(provider_name.lower())
    if not provider_class:
        return None
    
    try:
        return provider_class(api_key=api_key, **kwargs)
    except Exception as e:
        print(f"Error creating {provider_name} provider: {e}")
        return None

