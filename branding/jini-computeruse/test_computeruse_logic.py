#!/usr/bin/env python3
"""JiniComputerUse.kt ke shudh logic ka mirror test (bina Android).

Kotlin file badlo to ye mirror bhi badlo — dono ek sach rakhen.
Chalao: python3 test_computeruse_logic.py
"""
KNOWN = {"whatsapp": "com.whatsapp", "youtube": "com.google.android.youtube"}
OPEN = ["kholo", "khol", "open", "chalao", "chala", "launch", "start karo", "shuru karo"]


def parse_open(text):
    low = text.lower()
    if not any(w in low for w in OPEN):
        return None
    for name, pkg in KNOWN.items():
        if name in low:
            return (name, pkg)
    return None


def choose(screen_on, locked, bg, virtual):
    if bg and virtual:
        return "VIRTUAL"
    if locked and virtual:
        return "VIRTUAL"
    if locked:
        return None
    if screen_on:
        return "MAIN"
    if virtual:
        return "VIRTUAL"
    return None


def wake(t):
    low = t.lower().strip()
    for p in ["hey jini", "he jini", "ae jini", "jini suno", "jini"]:
        i = low.find(p)
        if i >= 0:
            return low[i + len(p):].strip(" ,.!:-")
    return None


def may_offline(state, proof, told):
    return {"DONE": proof, "USER_STOPPED": True, "FAILED": told}.get(state, False)


def gate(action):
    hero = ["push", "install", "delete", "uninstall", "payment", "paisa",
            "send message", "message bhejo", "system change", "format"]
    return "HERO_TAP" if any(h in action.lower() for h in hero) else "AUTO"


# WhatsApp fix: seedha package, model bhatakna band
assert parse_open("WhatsApp open karo") == ("whatsapp", "com.whatsapp")
assert parse_open("whatsapp kholo") == ("whatsapp", "com.whatsapp")
assert parse_open("youtube chalao") == ("youtube", "com.google.android.youtube")
assert parse_open("whatsapp par message kya aaya") is None  # open-shabd nahi
assert parse_open("kuch kholo") is None                     # app naam nahi

# Dono screen
assert choose(True, False, False, True) == "MAIN"      # Hero dekh raha
assert choose(False, True, False, True) == "VIRTUAL"   # lock -> virtual
assert choose(False, True, False, False) is None       # lock + virtual nahi -> ruko
assert choose(True, False, True, True) == "VIRTUAL"    # Hero ne background bola

# Wake
assert wake("Hey Jini, WhatsApp kholo") == "whatsapp kholo"
assert wake("hey jini") == ""
assert wake("aaj mausam kaisa hai") is None

# Lease: kaam pura hue bina offline nahi
assert may_offline("RUNNING", True, True) is False
assert may_offline("DONE", False, True) is False       # proof bina done jhooth
assert may_offline("DONE", True, False) is True
assert may_offline("FAILED", False, False) is False    # sach bataye bina nahi
assert may_offline("USER_STOPPED", False, False) is True

# Khud code: auto vs Hero tap
assert gate("branch par patch aur test") == "AUTO"
assert gate("git push karo") == "HERO_TAP"
assert gate("naya APK install karo") == "HERO_TAP"

print("computeruse logic: saare test pass")
