import re
SENS=["otp","password","passwd","pwd","passcode","cvv","upi","bank","card number","verification code","one time password","token","api key","api-key","secret","aadhaar","aadhar","pan card"]
def redact(d):
    low=d.lower()
    if any(w in low for w in SENS) or re.search(r"\bpin\b",low): return "[sensitive]"
    d=re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+","[email]",d)
    d=re.sub(r"(\d[ -]){3,}\d","[number]",d)
    d=re.sub(r"\d{4,}","[number]",d)
    return d[:300]
def stop(r,sw=False,rt=False):
    t="dono try kiye, " if sw and rt else "model try kiya, " if sw else "offline try kiya, " if rt else ""
    return f"Ruk gaya — {r}. {t}kaam pura nahi hua."
assert redact("shipping fast")=="shipping fast"
assert redact("pin 1234")=="[sensitive]"
assert redact("code 4 8 2 1 ok")=="code [number] ok"
assert redact("mail a@b.com x")=="mail [email] x"
assert redact("cvv hai")=="[sensitive]"
assert "try" not in stop("net band")
assert "dono" in stop("net band",True,True)
print("7/7 pass")
