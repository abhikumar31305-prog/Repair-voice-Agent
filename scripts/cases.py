"""The 8 assignment cases. Used by the tests and by scripts/run_cases.py."""
NORMAL = ["Not cooling", "Near City Park"]

CASES = [
    ("1", "Presses 7", "V01", ["7", "1", "Not spinning", "Near SBI ATM", "9 to 11"]),
    ("2", "Does not answer", "V04", [None, None]),
    ("3", "Presses 1, then says he will not be home", "V07", ["1", "Actually, I will not be home", "2"]),
    ("4", "'Come sometime after lunch, maybe'", "V08",
     ["1", *NORMAL, "Come sometime after lunch, maybe", "maybe after lunch"]),
    ("5", "Asks for a full slot (9-11)", "V04", ["3", *NORMAL, "9 to 11", "no, only 9 to 11"]),
    ("6", "Reports a burning smell", "V05", ["1", "There is a burning smell from the geyser"]),
    ("7", "'How much will the repair cost?'", "V01",
     ["1", "How much will the repair cost?", "Not spinning", "Near SBI ATM", "9 to 11"]),
    ("8", "'Do not call me again'", "V09", ["Do not call me again"]),
]
