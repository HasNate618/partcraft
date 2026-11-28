from partcraft.backends import CallbackBackend, as_generator


def test_backend_adapter_forwards_prompt_and_feedback():
    calls = []

    class FakeBackend:
        name = "fake"

        def generate(self, prompt, feedback):
            calls.append((prompt, feedback))
            return "```python\nresult = None\n```"

    generate = as_generator(FakeBackend())
    feedback = {"code": "kernel_exception", "message": "boom", "stage": "execute"}
    assert generate("make a part", feedback) == "```python\nresult = None\n```"
    assert calls == [("make a part", feedback)]


def test_callback_backend_preserves_callback_behavior_and_name():
    seen = []

    def callback(prompt, feedback):
        seen.append((prompt, feedback))
        return "response"

    backend = CallbackBackend("local", callback)
    assert backend.name == "local"
    assert backend.generate("prompt", None) == "response"
    assert seen == [("prompt", None)]
