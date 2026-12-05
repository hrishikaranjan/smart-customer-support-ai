"""Fake Gemini objects used by the tests (no network, fully deterministic)."""

from types import SimpleNamespace


def text_response(text):
    return SimpleNamespace(
        text=text, function_calls=[],
        candidates=[SimpleNamespace(content=SimpleNamespace(role="model", parts=[]))])


def tool_response(name, args):
    call = SimpleNamespace(name=name, args=args)
    return SimpleNamespace(
        text=None, function_calls=[call],
        candidates=[SimpleNamespace(content=SimpleNamespace(role="model", parts=[]))])


class ApiLikeError(Exception):
    """Looks like google.genai.errors.APIError (has a .code attribute)."""

    def __init__(self, code, message="boom"):
        super().__init__(message)
        self.code = code


class FakeModels:
    """generate_content() answers sentiment/summary prompts itself and pops scripted
    responses (or raises scripted exceptions) for the main chat calls (those with tools)."""

    def __init__(self, script):
        self.script = list(script)
        self.system_instructions = []

    def generate_content(self, model, contents, config=None):
        if config is None or not getattr(config, "tools", None):
            prompt = contents if isinstance(contents, str) else ""
            if "Classify the sentiment" in prompt:
                return text_response("angry" if "ridiculous" in prompt.lower() else "neutral")
            return text_response("Customer is upset about an unresolved issue; verify the order and refund.")
        self.system_instructions.append(config.system_instruction)
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class FakeClient:
    def __init__(self, script):
        self.models = FakeModels(script)
