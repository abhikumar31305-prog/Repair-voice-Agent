"""Telephony adapter. Swap in Twilio/Exotel by implementing say/press/listen."""


class Phone:
    def __init__(self):
        self.transcript = []

    def say(self, text):
        self.transcript.append({"speaker": "agent", "text": text})

    def _heard(self, text):
        self.transcript.append({"speaker": "customer",
                                "text": "(no answer)" if text is None else text})
        return text


class ScriptedPhone(Phone):
    def __init__(self, inputs):
        super().__init__()
        self.inputs = list(inputs)

    def press(self):
        """A key or words; None means the call was not answered."""
        return self._heard(self.inputs.pop(0) if self.inputs else None)

    def listen(self):
        return self._heard(self.inputs.pop(0) if self.inputs else "") or ""


class ConsolePhone(Phone):
    """Live text simulation: you are the customer. Type 'na' for no answer."""

    def say(self, text):
        super().say(text)
        print(f"AGENT   : {text}")

    def press(self):
        value = input("YOU     : ").strip()
        return self._heard(None if value.lower() == "na" else value)

    def listen(self):
        return self._heard(input("YOU     : ").strip())
