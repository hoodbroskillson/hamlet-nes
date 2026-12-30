"""Draw the README timeline from cue timings. No images or ROM required."""

import csv
from itertools import groupby
from pathlib import Path

OUT = Path(__file__).resolve().parent / "evidence"


def render():
    with (OUT / "cues.csv").open(encoding="utf8") as stream:
        cues = list(csv.DictReader(stream))
    chart = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="320" viewBox="0 0 1080 320" role="img">',
        "<title>Who speaks in each act of Hamlet?</title>",
        "<desc>Timed cues. Gold represents Hamlet, mint the rest of the cast. The fourth act has little Hamlet dialogue.</desc>",
        '<rect width="1080" height="320" fill="#101621" rx="14"/>',
        '<g font-family="monospace" font-size="17" fill="#eef2f8">',
        '<text x="34" y="40" font-weight="bold">HAMLET   /   SPEAKING CUES</text>',
        '<text x="635" y="40" fill="#ffc65c">■ Hamlet</text><text x="750" y="40" fill="#72d9c1">■ Other roles</text>',
        '<text x="1048" y="40" text-anchor="end" fill="#b4c0d2">WORDS</text>',
    ]
    roles = ["I", "II", "III", "IV", "V"]
    for act, group in groupby(cues, key=lambda c: int(c["act"])):
        rows = list(group)
        first = int(rows[0]["start"])
        y = 70 + (act - 1) * 46
        length = sum(int(c["frames"]) for c in rows)
        words = sum(int(c["words"]) for c in rows)
        chart.append(
            f'<text x="34" y="{y + 19}">{roles[act - 1]}</text><rect x="95" y="{y}" width="{length / 155:.2f}" height="23" fill="#30394a"/>'
        )
        for person, run in groupby(
            rows, key=lambda c: 0 if not c["role"] else 1 if c["role"] == "HAMLET" else 2
        ):
            if not person:
                continue
            parts = list(run)
            x = 95 + (int(parts[0]["start"]) - first) / 155
            w = sum(int(c["frames"]) for c in parts) / 155
            color = "#ffc65c" if person == 1 else "#72d9c1"
            chart.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="23" fill="{color}"/>')
        chart.append(f'<text x="1048" y="{y + 19}" text-anchor="end">{words:,}</text>')
    chart.append(
        '<text x="95" y="303" fill="#b4c0d2" font-size="14">Each row starts at its act boundary. Width follows elapsed time. Grey marks stage cues and titles.</text></g></svg>'
    )
    return "\n".join(chart) + "\n"


if __name__ == "__main__":
    (OUT / "timeline.svg").write_text(render(), encoding="utf8", newline="\n")
