"""Run the forensic prompt through the Anthropic API: the verbatim prompt plus the output contract as the system
prompt, one company's input document as the user turn. Needs ANTHROPIC_API_KEY and `pip install -e .[llm]`.

The committed outputs/analysis/*.json were produced in a Claude session with the same prompt, contract and inputs
(no API key was available); this runner reproduces that step for anyone who has one.
"""
from __future__ import annotations

import json
import re
import sys

from fsad.sec import ROOT, universe

MODEL = "claude-sonnet-5-5"
OUT = ROOT / "outputs" / "analysis"


def system_prompt() -> str:
    return ((ROOT / "prompts" / "forensic_prompt.txt").read_text().strip() + "\n\n"
            + (ROOT / "prompts" / "output_contract.txt").read_text().strip())


def parse(text: str) -> dict:
    """The JSON object in a reply, tolerating a fenced block."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in the reply")
    return json.loads(m.group(0))


def run(ticker: str, client=None) -> dict:  # pragma: no cover - network
    import anthropic

    client = client or anthropic.Anthropic()
    doc = (ROOT / "data" / "inputs" / f"{ticker}.md").read_text()
    msg = client.messages.create(model=MODEL, max_tokens=8000, system=system_prompt(),
                                 messages=[{"role": "user", "content": doc}])
    result = parse("".join(b.text for b in msg.content if b.type == "text"))
    result["model"] = MODEL
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{ticker}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
    return result


if __name__ == "__main__":  # pragma: no cover
    for t in sys.argv[1:] or list(universe()["companies"]):
        print(t, run(t)["composite_risk_score"])
