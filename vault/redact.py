"""Strip passwords, codes, keys, card and account numbers from text.
Usage: python redact.py < in.txt > out.txt, or: from redact import clean"""
import re, sys, time

HIDDEN = "[removed]"
KEYS = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)|\b(?:sk|pk|rk)[-_][\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bxox[abprs]-[\w-]{10,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[\w-]{30,}|\bey[JK][\w-]{8,}\.[\w-]{8,}\.[\w-]*|(?<=://)[^\s/:@]+:[^\s/@]+(?=@)", re.S)
NAMED = re.compile(r"(?i)(?<![A-Za-z])(pass(?:word|code|phrase)|pwd|secret|api[ _-]?key|access[ _-]?token|auth[ _-]?token|token|bearer|pin|cvv|cvc|(?:security|verification|login|sign-in|one-time|confirmation|2fa|sms|email) code|otp)([\"'`]?\s*(?:is|was|=|:)\s*|\s+(?=\S*\d))([\"'`*]*)([^\s\"'`*,;]{4,})")
SETTING = re.compile(r"(?i)(?<![\w-])([\w-]*(?:secret|token|passwd|password|api_?key|access_?key|private_?key|credential)[\w-]*[\"']?\s*[=:]\s*[\"'`]?)(?!\d{1,6}\b)([^\s\"'`,;]{4,})")
ORDINARY = set("required needed wrong missing invalid correct incorrect expired empty hidden optional generated reset changed removed entered sent being always never handled typed stored saved kept only still also just both either that this what where when with from there then used asked checked encrypted hashed public private secret shared visible blank unknown valid weak strong safe over under longer shorter good".split())
APP = re.compile(r"(?i)(\bapp password\b\W+(?:is\W+)?)([a-z]{4}(?: [a-z]{4}){3})\b")
ACCOUNT = re.compile(r"(?i)(\b(?:account|acct|card|ssn|passport|routing)(?: number| no\.?)?(?: (?:is|was))?[ :#=]*)(?!\d{4}-\d\d-\d\d)(\d[\d -]{5,}\d)")
CODE = re.compile(r"(?i)(\bcode\b\s*(?:is|was|=|:)?\s*[\"'`*]*)(\d{3}[ -]\d{3}|\d{4,8})(?![\d%-])")
DIGITS = re.compile(r"(?<![\w.$/-])\d(?:[ -]?\d){8,18}(?![\w/-])")


def luhn(n): return sum(sum(divmod(int(c) * 2, 10)) if i % 2 else int(c) for i, c in enumerate(reversed(n))) % 10 == 0


def ordinary(m):
    """A plain word in a sentence such as 'the password is required'. An unknown word after 'is' counts as the secret."""
    word = m[4].rstrip(".!?)")
    return word.isalpha() and word.islower() and not re.search("[:=]", m[2]) and (word in ORDINARY or not re.search(r"\b(is|was)\b", m[2]))


def clean(text):
    def digits(m):
        n = re.sub(r"\D", "", m[0])
        return HIDDEN if len(n) in (9, 13, 14, 15, 16, 19) and luhn(n) else m[0]
    text = ACCOUNT.sub(lambda m: m[1] + HIDDEN, APP.sub(lambda m: m[1] + HIDDEN, text))
    text = NAMED.sub(lambda m: m[0] if ordinary(m) else m[1] + m[2] + HIDDEN, SETTING.sub(lambda m: m[1] + HIDDEN, KEYS.sub(HIDDEN, text)))
    return DIGITS.sub(digits, CODE.sub(lambda m: m[1] + HIDDEN, text))


if __name__ == "__main__":
    for t in ("my pass" + "word is Hunter2!x", "verification code is 482 913", "card 4" + "111 1111 1111 1111", "account number is 1234" + "5678"): assert HIDDEN in clean(t), t
    for t in ("the password is required for login", "PR 97, $4,500.00 on 2026-12-18", "phone 555 0199, max_tokens: 4000"): assert clean(t) == t, t
    assert HIDDEN in clean("DB_PASS" + "WORD=Hunter22x"); start = time.monotonic(); clean("a" * 100_000); assert time.monotonic() - start < 5, "one long line must not stall the script"
    sys.stdout.write(clean(sys.stdin.read()))
