"""Build the README figure using the exported facts and predictions."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def figure(table: Path) -> str:
    with table.open(newline="", encoding="utf-8") as stream:
        rows = {row["world_id"]: row for row in csv.DictReader(stream)}
    svg = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="340" '
            'viewBox="0 0 1000 340" role="img" aria-labelledby="title description">'
        ),
        '<title id="title">One additional reading fact changes the shared-book interpretation</title>',
        (
            '<desc id="description">In W07 Alice reads Atlas and Bob reads Dune. In W08 Bob also '
            "reads Atlas. Both worlds satisfy the each-student reading. Only W08 has a shared book.</desc>"
        ),
        '<rect width="1000" height="340" rx="18" fill="#112f38"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif" fill="#f7fbfa">',
    ]

    def text(x, y, label, size=19, color="#f7fbfa", weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{label}</text>'
        )

    def line(x1, y1, x2, y2, color, width):
        svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round"/>'
        )

    line(500, 30, 500, 310, "#476069", 1)
    for offset, key, title in [(0, "W07", "Different books"), (500, "W08", "A shared book")]:
        row = rows[key]
        x = offset + 34
        text(x, 52, key, 19, "#92e0cc", 700)
        text(x + 76, 53, title, 25, weight=700)
        for i, person in enumerate(("Alice", "Bob")):
            for j, book in enumerate(("Atlas", "Dune")):
                fact = f"{person}_{book}".lower()
                if row[fact] == "1":
                    added = rows["W07"][fact] == "0"
                    line(
                        x + 104,
                        106 + i * 68,
                        x + 326,
                        106 + j * 68,
                        "#ffd28b" if added else "#96dacb",
                        4,
                    )
        for i, (person, book) in enumerate((("Alice", "Atlas"), ("Bob", "Dune"))):
            y = 106 + i * 68
            text(x + 77, y + 7, person, 20, anchor="end")
            text(x + 352, y + 7, book, 20)
            for cx in (x + 104, x + 326):
                svg.append(f'<circle cx="{cx}" cy="{y}" r="7" fill="#f7fbfa"/>')
        line(x, 213, x + 430, 213, "#476069", 1)
        for i, (field, label) in enumerate(
            (("pred_each", "Each reads a book"), ("pred_shared", "Both read the same book"))
        ):
            y = 253 + i * 45
            ok = row[field] == "1"
            text(x, y, label)
            text(
                x + 430,
                y,
                "TRUE" if ok else "FALSE",
                18,
                "#99ebd1" if ok else "#ffd28b",
                700,
                "end",
            )
    svg.extend(["</g>", "</svg>"])
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    result = figure(ROOT / "results/scope_predictions.csv")
    (ROOT / "docs/scope_contrast.svg").write_text(result, encoding="utf-8", newline="\n")
