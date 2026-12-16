"""The standalone page's JavaScript scorer must answer like the Python scorer used by the deployed API.

Both read the committed model in deploy/model/, so this needs no dataset. It needs Node.js.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy" / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from _lite import Lite
from build_standalone import model_data

# CI must not skip this silently, so a missing Node.js is only excused on a developer's machine.
pytestmark = pytest.mark.skipif(shutil.which("node") is None and not os.environ.get("CI"), reason="needs Node.js")

SCAM = "Your KYC has expired. Click http://bank-kyc-update.xyz and share the OTP now or your account will be blocked today."

RUN_JS = """
const fs = require("fs");
const { createScorer } = require(process.argv[1]);
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const scorer = createScorer(input.data);
console.log(JSON.stringify(input.texts.map((t) => ({ ...scorer.predict([t], false)[0], raw: scorer.rawProbability(t) }))));
"""


def styled(text: str, upper: int, lower: int) -> str:
    """The same words written with look-alike Unicode letters, as used to slip past filters."""
    return "".join(chr(upper + ord(c) - ord("A")) if "A" <= c <= "Z" else chr(lower + ord(c) - ord("a")) if "a" <= c <= "z" else c for c in text)


FULLWIDTH = styled(SCAM, 0xFF21, 0xFF41)
MATH_BOLD = styled(SCAM, 0x1D400, 0x1D41A)


def js_predict(texts: list[str]) -> list[dict]:
    done = subprocess.run(
        ["node", "-e", RUN_JS, str(ROOT / "scripts" / "scorer.js")],
        input=json.dumps({"data": model_data(), "texts": texts}), capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return json.loads(done.stdout)


def test_javascript_scorer_matches_python():
    texts = [
        SCAM, FULLWIDTH, MATH_BOLD,
        "Mom I reached the hostel safely, will call you after dinner.",
        "आपका खाता आज बंद हो जाएगा। तुरंत OTP भेजें।",
        "Sir aapka bijli connection aaj raat kat jayega 🚨 turant call karein",
        "", "ok", "a" * 1500,
        # characters Python and JavaScript disagree about being whitespace
        *(f"share{sep}otp{sep}now your account blocked" for sep in ("\ufeff", "\x85", "\x1c", "\u3000", "\u200b", "\u2026")),
    ]
    for text, js, py in zip(texts, js_predict(texts), Lite(ROOT / "deploy" / "model").predict(texts)):
        raw, _ = js.pop("raw"), js.pop("threshold")
        assert js == py, repr(text)
        assert round(raw, 3) == py["scam_probability"], repr(text)


def test_styled_letters_do_not_hide_a_scam():
    plain, fullwidth, bold = js_predict([SCAM, FULLWIDTH, MATH_BOLD])
    assert plain["verdict"] == "scam"
    assert fullwidth == plain
    assert bold == plain
